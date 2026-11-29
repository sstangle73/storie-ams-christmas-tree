"""Storie AMS Christmas tree: one object, four filaments, ornaments printed in place.

Run:  .venv\\Scripts\\python make_tree.py            (writes Storie_AMS_Christmas_Tree.3mf + preview/parts.npz)

AMS slots (any PLA; the project uses Bambu Generic PLA):
  1 White  - tree          2 Black - base
  3 Orange - star, tip, middle ornament ring
  4 Red    - bottom and top ornament rings

Design rules: no supports (every overhang <= 45 deg from vertical except the
small star edges), flat bottom, ornaments only in a few short height bands so
colour swaps happen on few layers.  Change the numbers in CONFIG and re-run.
"""
import json
import math
import os
import shutil
import sys
import uuid
import zipfile

import numpy as np
from manifold3d import CrossSection, Manifold, Mesh

HERE = os.path.dirname(os.path.abspath(__file__))

CONFIG = dict(
    height=152.4,           # overall height to the star tip (mm); None = design size (~110 mm). 152.4 = 6 in
    seg=240,                # circle segments (enough for pointed branch tips)
    base_r=38.0, base_h=3.0,  # black base disc (wider than the 37.1 mm branch tips)
    # tiers: (z_bottom, r_rim, z_top, r_top, branch_tips, ornaments, ornament_extruder)
    # The first tier sits flat on the base. Each higher tier starts inside the one below
    # and flares out to its rim along a 1:1.1 underside cone (<= 45 deg, no supports).
    tiers=[
        (3.0, 34.0, 40.0, 11.0, 14, 7, 4),
        (24.0, 27.0, 64.0, 8.5, 12, 6, 3),
        (50.0, 20.5, 84.0, 6.5, 10, 5, 4),
        (73.0, 15.0, 96.0, 5.5, 8, 0, None),
    ],
    underside_slope=1.1,    # dz/dr under each rim (>=1 means overhang <= 45 deg)
    flare=0.75,             # <1 makes each tier's slope concave, flaring out at the rim like branches
    tip_amp=0.14,           # how far the pointed branch tips stick out (fraction of radius) at the rim
    tip_fade=0.75,          # tips fade by this fraction towards the top of each tier
    orn_d=5.5,              # ornament diameter
    orn_zsquash=0.85,       # <1 squashes ornaments vertically (fewer colour layers)
    orn_sink=0.35,          # fraction of the diameter buried in the tree
    orn_frac=0.30,
    orn_shapes=("ball", "gem", "star"),  # cycled around each ring
    orn_star_inner=0.48,    # chubby star so it reads at ~5 mm
    orn_star_depth=3.6,     # star thickness (radial)
    orn_star_proud=1.7,     # how far the star face stands out from the branch          # where on each tier slope the ring sits (0=rim, 1=tier top)
    star_sink=0.2,          # star's lower points rest this far into the white tree top (points stay visible)
    star_edge=0.0,          # straight (unbevelled) thickness round the outline; 0 = faceted star as printed
    star_bevel=0.55,        # faces bevel to this fraction of the outline (faceted look)
    pin_w=1.1, pin_t=0.45,  # hidden white blade (half-width, half-thickness) from the tree top up into the star
    pin_top=1.0,            # blade top, as a fraction of the way from the notch to the star centre (0 = no pin)
    star_r=9.0, star_inner=0.42, star_thick=4.5, star_cz=None,  # star centre z (None = auto)
    base_layer=0.20, band_layer=0.28,  # variable layer height: coarse only inside ornament bands
    flush_into_infill=1,
)


def revolve_profile(pts, seg):
    cs = CrossSection([pts])
    return Manifold.revolve(cs, seg)


def tier_geom(cfg):
    """Resolve each tier: inner radius where it leaves the tier below, rim height."""
    out = []
    for i, (zb, rmax, zt, rtop, tips, norn, ext) in enumerate(cfg["tiers"]):
        if i == 0:
            rin = rmax
        else:
            rin = max(1.0, base_radius(out[-1], cfg, zb) - 1.5)
        zr = zb + (rmax - rin) * cfg["underside_slope"]
        out.append(dict(zb=zb, rin=rin, rmax=rmax, zr=zr, zt=zt, rtop=rtop, tips=tips, norn=norn, ext=ext))
    R = cfg["star_r"]
    # notch between the star's lower points sits (cos36 - inner) * R above those points
    # +0.4 buries the apex inside the star (apex exactly on the notch corner gave knife-edge geometry)
    out[-1]["point_h"] = R * (math.cos(math.pi / 5) - cfg["star_inner"]) - cfg["star_sink"] + 0.4
    return out


def base_radius(g, cfg, z):
    """Radius of the plain (no branch tips) tier surface at height z."""
    if z <= g["zr"]:
        if g["zr"] == g["zb"]:
            return g["rmax"]
        return g["rin"] + (z - g["zb"]) / cfg["underside_slope"]
    s = min(1.0, (z - g["zr"]) / (g["zt"] - g["zr"]))
    return g["rmax"] - (g["rmax"] - g["rtop"]) * s ** cfg["flare"]


def tip_factor(g, cfg, z, th):
    s = min(1.0, max(0.0, (z - g["zr"]) / (g["zt"] - g["zr"])))
    a = cfg["tip_amp"] * (1 - cfg["tip_fade"] * s)
    u = (g["tips"] * th / (2 * math.pi)) % 1.0
    tri = abs(2 * u - 1)  # 1 at a branch tip, 0 between
    return 1.0 + a * (tri ** 1.5 - 0.35)


def tier_solid(g, cfg):
    pts = [(0.0, g["zb"]), (g["rin"], g["zb"])]
    if g["rmax"] > g["rin"]:
        pts.append((g["rmax"], g["zr"]))
    n = 24
    for i in range(1, n + 1):
        z = g["zr"] + (g["zt"] - g["zr"]) * i / n
        pts.append((base_radius(g, cfg, z), z))
    # last tier: a white point rises from where the star's lower points rest
    # up into the notch between them (and fills the notch's overhang)
    pts.append((0.0, g["zt"] + g.get("point_h", 0.0)))
    m = revolve_profile(pts, cfg["seg"])

    def warp(v):
        x, y, z = v
        f = tip_factor(g, cfg, z, math.atan2(y, x) % (2 * math.pi))
        return (x * f, y * f, z)

    return m.warp(warp)


def star_prism(R, ratio, thick, edge=0.0, bevel=0.7):
    pts = []
    for i in range(10):
        ang = math.pi / 2 + i * math.pi / 5
        r = R if i % 2 == 0 else R * ratio
        pts.append((r * math.cos(ang), r * math.sin(ang)))
    cs = CrossSection([pts])
    # bevelled faces both ways (pillow-ish star) around a straight core, so the
    # outline keeps `edge` mm of thickness instead of tapering to a knife edge
    half = Manifold.extrude(cs, thick / 2, scale_top=(bevel, bevel))
    star = half + half.mirror((0, 0, 1))
    if edge > 0:
        star = star + Manifold.extrude(cs, edge).translate((0, 0, -edge / 2))
    # stand it up: XY plane -> XZ plane
    return star.rotate((90, 0, 0))


def ornament(shape, cfg, rs, th, zo, drdz):
    """One ornament on the branch surface (radius rs) at angle th, height zo.
    Every shape is orn_d * orn_zsquash tall, so all shapes share the same colour band."""
    d = cfg["orn_d"]
    h = d * cfg["orn_zsquash"]
    if shape == "ball":
        rc = rs + d / 2 - cfg["orn_sink"] * d
        o = Manifold.sphere(d / 2, 48).scale((1, 1, cfg["orn_zsquash"]))
        return o.translate((rc * math.cos(th), rc * math.sin(th), zo))
    if shape == "gem":
        # brilliant-cut style: small flat table, girdle, deep pointed bottom.
        # Bottom cone is steeper than 45 deg, so it prints without support.
        r = d / 2
        crown = h * 0.34
        zg = h / 2 - crown
        pts = []
        for i in range(8):
            a = 2 * math.pi * i / 8 + math.pi / 8
            pts.append((r * math.cos(a), r * math.sin(a), zg))
            pts.append((0.5 * r * math.cos(a + math.pi / 8), 0.5 * r * math.sin(a + math.pi / 8), h / 2))
        pts.append((0.0, 0.0, -h / 2))
        o = Manifold.hull_points(pts)
        rc = rs + r - cfg["orn_sink"] * d
        return o.rotate((0, 0, math.degrees(th))).translate((rc * math.cos(th), rc * math.sin(th), zo))
    if shape == "star":
        # 5-point star facing outwards, tilted to lie flat on the branch slope
        R = h / (1 + math.cos(math.pi / 5))
        pts = []
        for i in range(10):
            a = math.pi / 2 + i * math.pi / 5
            rr = R if i % 2 == 0 else R * cfg["orn_star_inner"]
            pts.append((rr * math.cos(a), rr * math.sin(a)))
        depth = cfg["orn_star_depth"]
        o = Manifold.extrude(CrossSection([pts]), depth).translate((0, 0, -depth / 2))
        o = o.rotate((90, 0, 0))                       # star in the XZ plane, thickness along Y
        o = o.translate((0, 0, -(R - h / 2)))          # centre the star's height on zo
        o = o.rotate((math.degrees(math.atan(-drdz)), 0, 0))  # lean the top back with the slope
        o = o.rotate((0, 0, math.degrees(th) - 90))    # +Y now points outwards at angle th
        rc = rs + cfg["orn_star_proud"] - depth / 2
        return o.translate((rc * math.cos(th), rc * math.sin(th), zo))
    raise ValueError(shape)


def build(cfg):
    base = Manifold.cylinder(cfg["base_h"], cfg["base_r"], cfg["base_r"], cfg["seg"])
    tree = Manifold()
    ornaments = {3: Manifold(), 4: Manifold()}
    rings = []
    geoms = tier_geom(cfg)
    for g in geoms:
        tree = tree + tier_solid(g, cfg)
        print(f"  tier z {g['zb']:.1f}-{g['zt']:.1f}  rim z {g['zr']:.1f} r {g['rmax']:.1f}  underside {g['zr']-g['zb']:.1f} mm")
        if not g["norn"]:
            continue
        zo = g["zr"] + cfg["orn_frac"] * (g["zt"] - g["zr"])
        d = cfg["orn_d"]
        step = g["tips"] // g["norn"]
        # slope of the branch surface at the ring (for tilting the stars flat against it)
        drdz = (base_radius(g, cfg, zo + 0.5) - base_radius(g, cfg, zo - 0.5))
        for k in range(g["norn"]):
            th = 2 * math.pi * (k * step) / g["tips"]
            rs = base_radius(g, cfg, zo) * tip_factor(g, cfg, zo, th)
            shape = cfg["orn_shapes"][(k + len(rings)) % len(cfg["orn_shapes"])]
            o = ornament(shape, cfg, rs, th, zo, drdz)
            # keep every ornament inside its ring's height band (the tilted stars'
            # buried backs would otherwise add colour-change layers)
            hh = cfg["orn_d"] * cfg["orn_zsquash"] / 2
            o = o ^ Manifold.cube((200, 200, 2 * hh)).translate((-100, -100, zo - hh))
            ornaments[g["ext"]] = ornaments[g["ext"]] + o
        rings.append((zo, g["ext"], g["norn"]))
    # star standing on the white point of the last tier
    top_z = geoms[-1]["zt"]
    R = cfg["star_r"]
    cz = cfg["star_cz"] or (top_z - cfg["star_sink"] + R * math.cos(math.pi / 5))
    star = star_prism(R, cfg["star_inner"], cfg["star_thick"], cfg["star_edge"], cfg["star_bevel"]).translate((0, 0, cz))
    notch_z = cz - R * cfg["star_inner"]
    band_top = top_z + geoms[-1]["point_h"]
    if cfg["pin_top"] > 0:
        # hidden white blade: a dowel from the tree top up inside the star, in the star's plane,
        # so snapping the star off means breaking white too (the printed v7 star hung on ~21 mm2)
        pin_z = notch_z + cfg["pin_top"] * (cz - notch_z)
        w, t = cfg["pin_w"], cfg["pin_t"]
        pin = Manifold.cube((2 * w, 2 * t, pin_z - top_z + 1.0)).translate((-w, -t, top_z - 1.0))
        exposed = pin - star - tree
        print(f"  pin: top z {pin_z:.2f} (design), white showing outside the star/tree: {exposed.volume():.3f} mm3 (design units)")
        tree = tree + pin
        star = star - pin
        band_top = max(band_top, pin_z)
    # the layers where white and the star share a layer
    cfg["_extra_bands"] = [(cz - R * math.cos(math.pi / 5), band_top)]
    orange = star + ornaments[3]
    red = ornaments[4] - orange
    tree = tree - orange - red
    orange = orange - base
    tree = tree - base
    parts = [
        ("tree_white", tree, 1),
        ("base_black", base, 2),
        ("star_orange_ornaments", orange, 3),
        ("red_ornaments", red, 4),
    ]
    # scale the whole design so the star tip lands at cfg["height"]
    k = cfg["height"] / (cz + R) if cfg.get("height") else 1.0
    cfg["scale"] = k
    if k != 1.0:
        parts = [(n, m.scale((k, k, k)), e) for n, m, e in parts]
        rings = [(zo * k, e, c) for zo, e, c in rings]
        cfg["_extra_bands"] = [(lo * k, hi * k) for lo, hi in cfg.get("_extra_bands", [])]
    return parts, rings, (cz + R) * k


def layer_profile(rings, cfg, top):
    """z;h pairs: base_layer everywhere, band_layer across each ornament band."""
    b, c = cfg["base_layer"], cfg["band_layer"]
    if abs(b - c) < 1e-6:
        return None
    half = cfg["orn_d"] * cfg["orn_zsquash"] * cfg.get("scale", 1.0) / 2 + 0.4
    pts = [(0.0, b)]
    bands = [(zo - half, zo + half) for zo, _, _ in rings] + [(lo - 0.3, hi + 0.3) for lo, hi in cfg.get("_extra_bands", [])]
    for lo, hi in sorted(bands):
        pts += [(lo - 0.01, b), (lo, c), (hi, c), (hi + 0.01, b)]
    pts.append((top, b))  # last z must equal the object height or Bambu drops the profile
    return ";".join(f"{z:.6f};{h:.6f}" for z, h in pts)


def to_np(m):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float64)
    f = np.asarray(mesh.tri_verts).astype(np.int64)
    return v, f


# ---------------------------------------------------------------- 3MF writer
NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
      'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06"')


def mesh_xml(v, f, oid):
    out = [f'  <object id="{oid}" p:UUID="{uuid.uuid4()}" type="model">\n   <mesh>\n    <vertices>\n']
    out += [f'     <vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>\n' for x, y, z in v]
    out.append('    </vertices>\n    <triangles>\n')
    out += [f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in f]
    out.append('    </triangles>\n   </mesh>\n  </object>\n')
    return "".join(out)


def write_3mf(parts, path, ref_settings, overrides, obj_settings, layer_profile=None, cx=128.0, cy=128.0):
    meshes = [(n, *to_np(m), e) for n, m, e in parts if not m.is_empty()]
    allv = np.vstack([v for _, v, _, _ in meshes])
    zmin = allv[:, 2].min()
    center = (allv.min(0) + allv.max(0)) / 2
    center[2] = (allv[:, 2].max() + zmin) / 2
    objmodel = [f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {NS} requiredextensions="p">\n'
                ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n']
    comps = []
    for i, (n, v, f, e) in enumerate(meshes, start=1):
        objmodel.append(mesh_xml(v - center, f, i))
        comps.append(f'    <component p:path="/3D/Objects/object_1.model" objectid="{i}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n')
    objmodel.append(' </resources>\n <build/>\n</model>\n')
    oid = len(meshes) + 1
    main = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {NS} requiredextensions="p">\n'
            ' <metadata name="Application">BambuStudio-02.09.02.62</metadata>\n'
            ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
            ' <metadata name="Title">Storie AMS Christmas Tree</metadata>\n'
            f' <resources>\n  <object id="{oid}" p:UUID="{uuid.uuid4()}" type="model">\n   <components>\n'
            + "".join(comps) +
            '   </components>\n  </object>\n </resources>\n'
            f' <build p:UUID="{uuid.uuid4()}">\n'
            f'  <item objectid="{oid}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 {cx} {cy} {center[2] - zmin}" printable="1"/>\n'
            ' </build>\n</model>\n')
    ms = ['<?xml version="1.0" encoding="UTF-8"?>\n<config>\n', f'  <object id="{oid}">\n',
          '    <metadata key="name" value="Storie AMS Christmas Tree"/>\n',
          '    <metadata key="extruder" value="1"/>\n']
    for k, val in obj_settings.items():
        ms.append(f'    <metadata key="{k}" value="{val}"/>\n')
    for i, (n, v, f, e) in enumerate(meshes, start=1):
        ms.append(f'    <part id="{i}" subtype="normal_part">\n'
                  f'      <metadata key="name" value="{n}"/>\n'
                  '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                  f'      <metadata key="extruder" value="{e}"/>\n'
                  f'      <mesh_stat face_count="{len(f)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                  '    </part>\n')
    ms.append('  </object>\n  <plate>\n    <metadata key="plater_id" value="1"/>\n'
              '    <metadata key="plater_name" value="Christmas tree"/>\n'
              '    <metadata key="locked" value="false"/>\n'
              '    <model_instance>\n'
              f'      <metadata key="object_id" value="{oid}"/>\n'
              '      <metadata key="instance_id" value="0"/>\n'
              '      <metadata key="identify_id" value="100"/>\n'
              '    </model_instance>\n  </plate>\n'
              '  <assemble>\n'
              f'   <assemble_item object_id="{oid}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 {cx} {cy} {center[2] - zmin}" offset="0 0 0" />\n'
              '  </assemble>\n</config>\n')
    settings = json.load(open(ref_settings, encoding="utf-8"))
    settings.update(overrides)
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
          ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
          ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
          ' <Default Extension="png" ContentType="image/png"/>\n'
          ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>\n')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
            ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
    mrels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
             ' <Relationship Target="/3D/Objects/object_1.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", main)
        z.writestr("3D/_rels/3dmodel.model.rels", mrels)
        z.writestr("3D/Objects/object_1.model", "".join(objmodel))
        z.writestr("Metadata/model_settings.config", "".join(ms))
        z.writestr("Metadata/project_settings.config", json.dumps(settings, indent=4))
        if layer_profile:
            z.writestr("Metadata/layer_heights_profile.txt", "object_id=1|" + layer_profile + "\n")
    return meshes, zmin


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "Storie_AMS_Christmas_Tree.3mf")
    ref = os.path.join(HERE, "reference_project_settings.config")
    parts, rings, top = build(CONFIG)
    n = 4
    overrides = {
        "enable_support": "0",
        "enable_prime_tower": "1",
        "wipe_tower_x": ["30"] * n,
        "wipe_tower_y": ["200"] * n,
        "brim_type": "auto_brim",
        "prime_tower_width": "25" if CONFIG["scale"] <= 1.0 + 1e-9 else "30",  # narrower tower saves purge; wider when it gets tall
    }
    overrides["flush_into_infill"] = str(CONFIG["flush_into_infill"])
    obj_settings = {}
    allz = max(m.bounding_box()[5] for _, m, _ in parts if not m.is_empty())
    prof = layer_profile(rings, CONFIG, allz)
    meshes, zmin = write_3mf(parts, out, ref, overrides, obj_settings, prof)
    pv = os.path.join(HERE, "preview")
    os.makedirs(pv, exist_ok=True)
    np.savez(os.path.join(pv, "parts.npz"),
             **{f"{n}__{e}__v": v for n, v, f, e in meshes},
             **{f"{n}__{e}__f": f for n, v, f, e in meshes},
             rings=np.array([(zo - zmin, e, k) for zo, e, k in rings]),
             star_top=np.array([top - zmin]))
    allz = np.vstack([v for _, v, _, _ in meshes])[:, 2]
    print("height %.1f mm  (z %.2f..%.2f)" % (allz.max() - allz.min(), allz.min(), allz.max()))
    for n_, m, e in parts:
        print(f"  {n_:28s} extruder {e}  volume {m.volume()/1000:.2f} cm3  genus {m.genus()}")
    for zo, e, k in rings:
        print(f"  ring z={zo:.1f} extruder {e} x{k}  layers ~{CONFIG['orn_d']*CONFIG['orn_zsquash']*CONFIG['scale']/CONFIG['band_layer']:.0f}")
    print("wrote", out)
