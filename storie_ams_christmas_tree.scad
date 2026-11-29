// Storie AMS Christmas Tree, by Steven Storie (StorieDev). CC BY-NC-SA 4.0
// A one-piece, multi-colour Christmas tree for AMS / multi-material printers.
// Ornaments print in place (nothing to glue, hang or press in).
//
// Colour-change budget: every ornament ring sits in one horizontal band and uses one
// colour, so swaps happen only on the layers of those bands (one swap per layer).
// Each ornament shape is the same height, so mixing shapes costs nothing extra.
//
// Filament slots (assign in your slicer):
//   1 = tree   2 = base   3 = ornament colour A + top star   4 = ornament colour B
//
// Tip: in Bambu/Orca, use variable layer height 0.28 mm across each ornament band and the star
// and 0.20 mm elsewhere: about a third fewer colour changes.

/* [Size] */
// Overall height including the star (mm). 112 = original, 152.4 = 6 inches
height = 152.4; // [80:1:220]

/* [Ornaments] */
// Ornament width in the original 112 mm design (scales with height)
ornament_size = 5.5; // [4:0.1:8]
// Vertical squash (<1 = fewer colour-change layers)
ornament_squash = 0.85; // [0.6:0.05:1]
// Use round balls
use_balls = true;
// Use diamond gems
use_gems = true;
// Use small 5-point stars
use_stars = true;
// Ornaments on the bottom ring (0 = none)
ring1_count = 7; // [0:14]
// Colour slot for the bottom ring
ring1_slot = 4; // [3:A (slot 3), 4:B (slot 4)]
// Ornaments on the middle ring (0 = none)
ring2_count = 6; // [0:12]
// Colour slot for the middle ring
ring2_slot = 3; // [3:A (slot 3), 4:B (slot 4)]
// Ornaments on the top ring (0 = none)
ring3_count = 5; // [0:10]
// Colour slot for the top ring
ring3_slot = 4; // [3:A (slot 3), 4:B (slot 4)]
// Where each ring sits on its tier (0 = rim, 1 = tier top)
ring_position = 0.30; // [0.1:0.05:0.7]

/* [Top star] */
// Star radius in the original 112 mm design (scales with height)
star_radius = 9; // [6:0.5:12]
// Inner/outer radius ratio (smaller = spikier)
star_inner = 0.42; // [0.3:0.02:0.6]
// Star thickness (original design mm)
star_thickness = 4.5; // [3:0.5:8]
// Hidden tree-colour pin inside the star, so it can't snap off its tips
star_pin = true;

/* [Branches] */
// How far the pointed branch tips stick out (fraction of radius)
branch_tip_amount = 0.14; // [0:0.01:0.25]
// Flare at each tier's rim (<1 = more flare, 1 = straight cone)
flare = 0.75; // [0.5:0.05:1]

/* [Preview colours (for looks only)] */
tree_colour = "WhiteSmoke";
base_colour = "#262626";
slot3_colour = "#F2771F";
slot4_colour = "#C8102E";

/* [Export] */
// Which part to render. Export each slot as its own STL, or use "all" with a 3MF-colour-aware OpenSCAD.
part = "all"; // [all, tree:Slot 1 tree, base:Slot 2 base, slot3:Slot 3 ornaments + star, slot4:Slot 4 ornaments]
// Smoothness (circle segments)
segments = 240; // [96:24:360]

/* [Hidden] */
// ---------------------------------------------------------------------------
// Design in the original 112 mm units, then scaled to `height`.
// tiers: [z_bottom, r_rim, z_top, r_top, branch_tips]
TIERS = [
    [3.0, 34.0, 40.0, 11.0, 14],
    [24.0, 27.0, 64.0, 8.5, 12],
    [50.0, 20.5, 84.0, 6.5, 10],
    [73.0, 15.0, 96.0, 5.5, 8],
];
RING_COUNT = [ring1_count, ring2_count, ring3_count];
RING_SLOT  = [ring1_slot,  ring2_slot,  ring3_slot];
BASE_R = 38.0; BASE_H = 3.0;
UNDERSIDE = 1.1;     // dz/dr under each rim (>= 1 keeps overhangs <= 45 deg)
TIP_FADE = 0.75;
SINK = 0.35;
STAR_SINK = 0.2;   // star's lower point tips sink this far into the tree top
STAR_BEVEL = 0.55; // faces bevel to this fraction of the outline (faceted look)
PIN_W = 1.1; PIN_T = 0.45;  // hidden pin half-width / half-thickness (in the star's plane)
STAR_DEPTH = 3.6; STAR_PROUD = 1.7; STAR_ORN_INNER = 0.48;
PROFILE_STEPS = 24;
SHAPES = concat(use_balls ? ["ball"] : [], use_gems ? ["gem"] : [], use_stars ? ["star"] : []);
NSHAPES = len(SHAPES) > 0 ? len(SHAPES) : 1;
SHAPE_LIST = len(SHAPES) > 0 ? SHAPES : ["ball"];
C36 = cos(36);
N = segments;

// ---------- tier geometry (same maths as make_tree.py)
function zb(i) = TIERS[i][0];
function rmax(i) = TIERS[i][1];
function zt(i) = TIERS[i][2];
function rtop(i) = TIERS[i][3];
function tips(i) = TIERS[i][4];
function rin(i) = i == 0 ? rmax(0) : max(1, base_r(i - 1, zb(i)) - 1.5);
function zr(i) = zb(i) + (rmax(i) - rin(i)) * UNDERSIDE;
function base_r(i, z) =
    z <= zr(i)
        ? (zr(i) == zb(i) ? rmax(i) : rin(i) + (z - zb(i)) / UNDERSIDE)
        : rmax(i) - (rmax(i) - rtop(i)) * pow(min(1, (z - zr(i)) / (zt(i) - zr(i))), flare);
function sfrac(i, z) = min(1, max(0, (z - zr(i)) / (zt(i) - zr(i))));
function tri(i, th) = let(u = (tips(i) * th / 360) % 1) abs(2 * u - 1);
function tipf(i, z, th) = 1 + branch_tip_amount * (1 - TIP_FADE * sfrac(i, z)) * (pow(tri(i, th), 1.5) - 0.35);
LAST = len(TIERS) - 1;
POINT_H = star_radius * (C36 - star_inner) - STAR_SINK + 0.4;  // apex buried 0.4 mm inside the star
STAR_CZ = zt(LAST) - STAR_SINK + star_radius * C36;
TOP = STAR_CZ + star_radius;
K = height / TOP;

// profile heights for tier i: bottom, rim (if any), then the slope samples
function prof_z(i) = concat(
    [zb(i)],
    zr(i) > zb(i) ? [zr(i)] : [],
    [for (s = [1:PROFILE_STEPS]) zr(i) + (zt(i) - zr(i)) * s / PROFILE_STEPS]);

module tier(i) {
    zs = prof_z(i);
    nr = len(zs);
    pts = concat(
        [for (a = [0:nr - 1]) for (j = [0:N - 1])
            let(th = 360 * j / N, z = zs[a], r = (a == 0 ? rin(i) : base_r(i, z)) * tipf(i, z, th))
            [r * cos(th), r * sin(th), z]],
        [[0, 0, zb(i)], [0, 0, zt(i) + (i == LAST ? POINT_H : 0)]]);
    bc = nr * N; tc = bc + 1;
    faces = concat(
        [for (a = [0:nr - 2]) for (j = [0:N - 1])
            [a * N + j, (a + 1) * N + j, (a + 1) * N + (j + 1) % N, a * N + (j + 1) % N]],
        [for (j = [0:N - 1]) [bc, j, (j + 1) % N]],
        [for (j = [0:N - 1]) [tc, (nr - 1) * N + (j + 1) % N, (nr - 1) * N + j]]);
    polyhedron(pts, faces, convexity = 6);
}

module tree_body() { union() for (i = [0:LAST]) tier(i); }

// ---------- ornaments
function ring_z(i) = zr(i) + ring_position * (zt(i) - zr(i));
ORN_H = ornament_size * ornament_squash;

module star2d(R, inner) {
    polygon([for (k = [0:9]) let(a = 90 + k * 36, r = k % 2 == 0 ? R : R * inner) [r * cos(a), r * sin(a)]]);
}

module ornament(shape, i, th) {
    z = ring_z(i);
    rs = base_r(i, z) * tipf(i, z, th);
    d = ornament_size; h = ORN_H;
    drdz = base_r(i, z + 0.5) - base_r(i, z - 0.5);
    intersection() {
        // keep each ornament inside its ring's height band
        translate([-200, -200, z - h / 2]) cube([400, 400, h]);
        if (shape == "ball") {
            rc = rs + d / 2 - SINK * d;
            translate([rc * cos(th), rc * sin(th), z]) scale([1, 1, ornament_squash]) sphere(d = d, $fn = 48);
        } else if (shape == "gem") {
            rc = rs + d / 2 - SINK * d;
            zg = h / 2 - h * 0.34;
            translate([rc * cos(th), rc * sin(th), z]) rotate([0, 0, th]) hull() {
                translate([0, 0, zg]) rotate([0, 0, 22.5]) cylinder(r = d / 2, h = 0.01, $fn = 8);
                translate([0, 0, h / 2 - 0.01]) cylinder(r = d / 4, h = 0.01, $fn = 8);
                translate([0, 0, -h / 2]) cylinder(r = 0.01, h = 0.01, $fn = 4);
            }
        } else {
            R = h / (1 + C36);
            rc = rs + STAR_PROUD - STAR_DEPTH / 2;
            translate([rc * cos(th), rc * sin(th), z])
                rotate([0, 0, th - 90]) rotate([atan(-drdz), 0, 0])
                    translate([0, 0, -(R - h / 2)]) rotate([90, 0, 0])
                        linear_extrude(STAR_DEPTH, center = true) star2d(R, STAR_ORN_INNER);
        }
    }
}

module ring_ornaments(slot) {
    for (i = [0:2]) if (RING_COUNT[i] > 0 && RING_SLOT[i] == slot) {
        step = floor(tips(i) / RING_COUNT[i]) > 0 ? floor(tips(i) / RING_COUNT[i]) : 1;
        for (k = [0:RING_COUNT[i] - 1])
            ornament(SHAPE_LIST[(k + i) % NSHAPES], i, 360 * (k * step) / tips(i));
    }
}

module top_star() {
    // faceted star: faces bevel both ways from the outline
    translate([0, 0, STAR_CZ]) rotate([90, 0, 0]) {
        linear_extrude(star_thickness / 2, scale = STAR_BEVEL) star2d(star_radius, star_inner);
        mirror([0, 0, 1]) linear_extrude(star_thickness / 2, scale = STAR_BEVEL) star2d(star_radius, star_inner);
    }
}

// Hidden pin: a flat blade of tree colour from the tree top up to the star's centre,
// in the star's plane, so the star is held by more than its two lower point tips.
module star_pin() {
    if (star_pin)
        translate([-PIN_W, -PIN_T, zt(LAST) - 1]) cube([2 * PIN_W, 2 * PIN_T, STAR_CZ - zt(LAST) + 1]);
}

module base_disc() { cylinder(r = BASE_R, h = BASE_H, $fn = N); }

// ---------- parts (each colour is the solid minus everything printed in other colours)
module slot3_raw() { union() { difference() { top_star(); star_pin(); } ring_ornaments(3); } }
module slot4_raw() { ring_ornaments(4); }

module part_tree() { difference() { union() { tree_body(); star_pin(); } base_disc(); slot3_raw(); slot4_raw(); } }
module part_base() { base_disc(); }
module part_slot3() { difference() { slot3_raw(); base_disc(); } }
module part_slot4() { difference() { slot4_raw(); slot3_raw(); base_disc(); } }

// Each part is its own top-level object, so OpenSCAD's lazy-union 3MF export
// (and MakerWorld's multi-colour export) keeps them as separate coloured parts.
if (part == "all" || part == "tree")  scale(K) color(tree_colour)  part_tree();
if (part == "all" || part == "base")  scale(K) color(base_colour)  part_base();
if (part == "all" || part == "slot3") scale(K) color(slot3_colour) part_slot3();
if (part == "all" || part == "slot4") scale(K) color(slot4_colour) part_slot4();
