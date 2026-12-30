# Bonsai: the model and its pages

A life-size Lego bonsai, our own design from three photos of a real ficus with a looped trunk (Alon, 2026-12-30). 3,370 pieces,
265 leaves on clip hinges. Not test-built.

- `design.json`: the approved design. `parts` = pieces (x right, y away from the viewer, in studs; z up, in plates; `H` height in
  plates; `cells` covered; a `clip` piece carries a hinged `leaf` = plate 60478 + leaf tile). `E` = clutches `[lower, upper, x, y, z]`.
- `design/`: how it was made and checked (scratch scripts, paths under /tmp/b): `model3.py 7` (generator), `lp3.py` (stud pull),
  `stage.py` + `st2.py` (stud pull while building, without and with the early leaf clusters), `audit.py` (collisions).
- `plan.py`: the building order (layers, sub-builds, plates pressed on from below, leaf clusters, temporary prop); asserts that
  every piece goes on once and held. Run it for a summary, including the least tipping angle (about 21°).
- `export_site.py`: `bonsai/data.js`, `bonsai/index.html` (from `page_template.html`), `bonsai/parts.csv`. Then `python3 tools/stamp.py`.
- `steps.html`, `shoot.js`, `make_pictures.py`, `views.js` (which side shows each leaf cluster best): pictures, about 2 minutes.
- `render.py`: the photo-real render (pip `bpy`; LDraw shapes from `ldraw.py`, run in `build/`, needs an `ld/` folder there):
  `python3 ldraw.py 2417 2423 66857 1126 54200 6141 14769 61252 60478`, then
  `python3 render.py design.json -90 17 build/render.png 2200 1760 48 4 1.95`.
- `../../lego-pieces.js`: shapes of the special pieces, shared by the 3D viewer and `steps.html`.

Computed checks (2026-12-30): finished tree one connected piece, no collisions, largest stud pull 1.8 N (a stud holds about 3 N);
bare tree at most 1.2 N at any sampled layer, 0.9 N with the early leaf clusters on. Pressing on an arm with 3 N can reach that
limit without a finger under it. Hinge friction can't be computed.
