# Storie AMS Christmas Tree

A one-piece, four-colour Christmas tree for an AMS or other multi-material printer. The ornaments and the star print in place, so there's nothing to glue, hang or press in. It prints with no supports.

**Download the ready-to-print project on [MakerWorld](https://makerworld.com/en/models/3734316-print-in-place-ams-christmas-tree-4-colours).**

![The tree from two sides, with a key to the four filament slots](images/preview.png)

| Slot | Colour (as designed) | Part |
|---|---|---|
| 1 | White | the tree, and a hidden pin inside the star |
| 2 | Black | the base disc |
| 3 | Orange | the top star and the middle ring of ornaments (6) |
| 4 | Red | the bottom ring (7) and the top ring (5) |

Any four colours work; the slicer decides which filament each part gets.

## Printing it

Open `Storie_AMS_Christmas_Tree.3mf` in Bambu Studio or OrcaSlicer. It's set up for a Bambu Lab P1S with the 0.4 mm nozzle, Generic PLA in all four slots, a prime tower and no supports. On a P1S with an AMS:

- **Size:** 103 × 103 × 152 mm (6 in tall)
- **Time:** about 7 h 37 m
- **Filament:** 98 g in the model plus 88 g of purge (the prime tower and flushing)
- **Colour changes:** 108

On another printer, change the printer profile and keep the parts' filament slots.

## How the colour changes are kept down

Colour changes cost time and filament on every layer that has more than one colour, so the design keeps those layers few:

- Each ring of ornaments sits in one short horizontal band and uses one colour, so a band costs one swap per layer and only within its height.
- Ornaments are slightly squashed (4.7 mm tall at the original 112 mm size), and every ornament shape is the same height, so mixing balls, gems and stars costs nothing extra.
- The project prints the ornament bands and the star at 0.28 mm layers and everything else at 0.20 mm (variable layer height, saved in the 3MF). That's about a third fewer colour changes than 0.20 mm all the way up.
- The prime tower is 30 mm wide rather than 35.

## The top star

The star is faceted, and its two lower points rest on the tree's tip. On its own that joint is only the two point tips, so a flat white blade (3 × 1.25 mm, in the star's plane) runs from the tree top up to the star's centre, like a dowel. From the front it can't be seen.

![The star from the front, and cut in half to show the white pin](images/star_pin.png)

## Customising it

### OpenSCAD (`storie_ams_christmas_tree.scad`)

Open it in OpenSCAD and use the Customizer to change:
- the overall height
- ornament size, squash and shape mix (ball, gem, star), and each ring's count, colour slot and position
- the top star's size, spikiness, thickness and hidden pin
- the branch tips, flare and smoothness

To export:
- **One coloured 3MF** (an OpenSCAD development snapshot): `openscad --backend=manifold --enable=lazy-union -O export-3mf/color-mode=model -o tree.3mf storie_ams_christmas_tree.scad` gives four coloured objects.
- **Separate STLs** (any OpenSCAD): set `part` to tree, base, slot3 and slot4 in turn and export each one. Load them in the slicer as parts of one object and give each its filament.

OpenSCAD can't save the 0.28 mm layers in the colour bands; set those in the slicer, or use the Python generator. In OpenSCAD 2021.01 the tree takes about 4 minutes to render; a snapshot with the Manifold backend takes about 15 seconds.

### Python (`make_tree.py`)

This is the original generator; the OpenSCAD file is a port of it and gives the same parts to within 0.01 cm³. It writes a ready-to-print Bambu project 3MF, including the variable layer heights and the print settings in `reference_project_settings.config`.

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python make_tree.py
```

Change `CONFIG` at the top of the file and re-run it. Other scripts:
- `render_preview.py out.png "a line" ...`: draws the labelled preview from `preview/parts.npz`. Every colour has a glyph and a label as well, so it reads without colour vision.
- `slice.ps1 -Out <folder>`: slices the project with the Bambu Studio command line (Windows) and prints the time, grams and colour changes via `summarise_slice.py`. It never sends anything to a printer.
- `gcode_check.py`: plots a side view of the sliced toolpaths by filament.

## License

[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), see [LICENSE](LICENSE): you can share and remix it with credit, not for commercial use, and remixes use the same licence.

## Support

This is free and staying that way. If you enjoy it, you can [buy me a coffee](https://buymeacoffee.com/stevenstorie).

Made by [Steven Storie](https://gitlab.com/sstangle73) (StorieDev).
