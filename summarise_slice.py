"""Summarise a Bambu CLI slice folder: time, grams (model vs purge), colour changes, layers."""
import json
import os
import re
import sys

d = sys.argv[1]
r = json.load(open(os.path.join(d, "result.json")))
p = r["sliced_plates"][0]
g = open(os.path.join(d, "plate_1.gcode"), encoding="utf-8", errors="replace").read()
model = sum(f["main_used_g"] for f in p["filaments"])
total = sum(f["total_used_g"] for f in p["filaments"])
hdr = re.search(r"; model printing time: ([^;\n]+); total estimated time: ([^\n]+)", g)
layers = len(re.findall(r"^;LAYER_CHANGE", g, re.M))
tool = len(re.findall(r"^M620 S\d+A", g, re.M))
heights = sorted({round(float(h), 2) for h in re.findall(r"^;\s*Z_HEIGHT: [\d.]+\n;\s*LAYER_HEIGHT: ([\d.]+)", g, re.M)} or
                 {round(float(h), 2) for h in re.findall(r"^; LAYER_HEIGHT: ([\d.]+)", g, re.M)})
summary = dict(
    result=r["error_string"],
    warning=p.get("warning_message", ""),
    colour_changes=p["filament_change_times"],
    total_h=round(p["total_predication"] / 3600, 2),
    header_time=hdr.groups() if hdr else None,
    model_g=round(model, 1), purge_g=round(total - model, 1), total_g=round(total, 1),
    per_filament=[(f["id"], round(f["main_used_g"], 1), round(f["total_used_g"] - f["main_used_g"], 1)) for f in p["filaments"]],
    flush_min=round(p["feature_type_times"].get("Flush", 0) / 60), tower_min=round(p["feature_type_times"].get("Prime tower", 0) / 60),
    layers=layers, m620=tool, layer_heights=heights,
)
for k, v in summary.items():
    print(f"{k:15s} {v}")
json.dump(summary, open(os.path.join(d, "summary.json"), "w"), indent=1)
