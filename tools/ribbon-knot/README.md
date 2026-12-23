# Ribbon Knot

Builds everything of the Ribbon Knot model (2026-12-23): our own knotted ribbon, in the spirit of Anton Bakker's bronzes, not a copy.
The knot is 8_18 (Turk's head, 3 leads × 4 bights): 4 feet, 4 loops, exact 4-fold symmetry; 4,436 bricks, 53 layers, 48 × 48 × 51 cm,
on four white 32×32 baseplates. No pillars in the finished model; eight temporary props while building.

- `design/`: how the bricks were found. `knot.py` (curve and ribbon) → `brick.py` (voxels, one quarter tiled by an integer program
  (`opt.py`) and rotated four times) → `bricks.json`; `sym.py` symmetry, `geo.py` weight and tipping, `ident.py` leg of each brick,
  `props.py`, `cand*.py`, `combo.py`, `mkprops.py` the props and the stud-pull checks (rigid blocks, linear programs).
  Run them inside `design/`; `brick.py` writes `V.npy`, which the later ones read.
- `mkmodel.py`: design → `model.json` (`bricks` = [i, j, layer, w, h, leg], studs from the front-left corner; `props`).
- `export_site.py`: `model.json` + `page_template.html` → `ribbon-knot/index.html`, and the entry in `viewer.html`. Then run `tools/stamp.py`.
- `steps.html`, `shoot.js`: step pictures and the turntable (three.js). `render.py`: the photo-real renders (Blender, `photo/lego.py`).
  `schemes.py`: the colours, the same as in `schemes.js`. `make_pictures.py`: makes every picture; see its header.

Decisions: only 1×1, 1×2, 1×3, 1×4, 1×6, 2×2, 2×3 and 2×4 bricks, because longer ones are missing or scarce in medium nougat and sand green.
Checks (rigid-block model): each brick has a stud under it; the four legs join in layer 48; finished, the largest pull is 1.4 N per stud
(a stud holds about 3 N); it tips at about 35°. Before the loops close the legs depend on the baseplates and the props.
