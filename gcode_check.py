"""Side view of the sliced G-code coloured by AMS slot (checks ornaments/star landed in the slice)."""
import re, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
g = open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines()
tool = 0; x = y = z = 0.0; pts = {0: [], 1: [], 2: [], 3: []}
for ln in (l.strip() for l in g):
    if ln.startswith("T") and ln[1:].strip().isdigit():
        t = int(ln[1:]); tool = t if t < 4 else tool; continue
    if ln.startswith(("G1 ", "G0 ")):
        m = dict((k, float(v)) for k, v in re.findall(r"([XYZE])(-?[\d.]+)", ln))
        nx, ny, z = m.get("X", x), m.get("Y", y), m.get("Z", z)
        if m.get("E", 0) > 0 and ("X" in m or "Y" in m) and 85 < nx < 171 and 85 < ny < 171:
            pts[tool].append((nx, ny, z))
        x, y = nx, ny
col = {0: "#DDDDDD", 1: "#222222", 2: "#F2771F", 3: "#C8102E"}
fig, ax = plt.subplots(figsize=(6, 8))
ax.set_facecolor("#6F8AA3")
for t in (0, 1, 2, 3):
    a = np.array(pts[t])
    if len(a):
        front = a[a[:, 1] < 128]  # near half only
        ax.scatter(front[:, 0], front[:, 2], s=0.3, c=col[t], label=f"T{t} ({len(a)} moves, z {a[:,2].min():.1f}-{a[:,2].max():.1f})")
ax.legend(fontsize=7, markerscale=15); ax.set_aspect("equal")
fig.savefig(sys.argv[2], dpi=100)
for t in pts: 
    a = np.array(pts[t]); print(t, len(a), (a[:,2].min(), a[:,2].max()) if len(a) else "")
