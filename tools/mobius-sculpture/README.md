# Möbius Sculpture

Builds everything of the Möbius Sculpture model (2026-12-30): a Möbius strip in the pose of a cast brass sculpture, measured from five photos.
38 layers, 60 × 44 × 37 cm, no pillars, no baseplate; two temporary props while building. Two colour schemes with the same bricks: red, and
gold (bright light orange: real metallic gold isn't made in these brick sizes).

- `design/`: how the bricks were found. Run the scripts inside `design/`.
  - `fit.py`, `fit5.py`, `fitj.py`, `run6.py`: a smooth band (centre line, half-width vector, curved cross-section, all Fourier series) and five
    cameras fitted to the traced edges and outlines → `shape.npy`. (The photos are not in the repo; the traced points are in the scripts.)
  - `vox.py`: the band as studs and layers. `brick0.py`, `brick.py`, `make2.py`: each layer tiled by an integer program.
  - `imp2.py`, `imp3.py`: local search that retiles the hardest-pulled layers. `spr.py` (equal springs, pessimistic) and `lpstate.py`
    (linear program, best case): the pull on each stud. `prop*.py`: where to put the props.
  - `design.json`: the result, with the bricks pressed on from below (`hang`) and the props.
- `mkmodel.py`: `design/design.json` → `model.json`, and checks that every brick clips onto something already there.
- `export_site.py`: `model.json` + `page_template.html` → `mobius-sculpture/index.html`, and the entry in `viewer.html`; prints the counts for
  `COUNTS` in `render.html`. The brick count also stands in `index.html` and `render.html`. Then run `tools/stamp.py`.
- `steps.html`, `shoot.js`: step pictures, views from underneath, turntable (three.js). `render.py`: the photo-real renders (Blender, `photo/lego.py`).
  `schemes.py`: the colours, the same as in `schemes.js`. `make_pictures.py`: makes every picture; see its header.

Decisions: only 1×1, 1×2, 1×3, 1×4, 1×6, 2×2 and 2×4 bricks, because 2×3 is hardly made in bright light orange. The bricks along the arch's
low edge that have nothing under them stay (pressed on from below): leaving them out made that edge too arched.

Checks (computed, not test-built): one connected piece; balanced at every layer, the centre of gravity at least 10 studs inside the footing; tips at
about 29°. Pull on the worst stud (a stud holds about 3 N): finished, 0.5 N at best and 3.0 N with the pessimistic spring model; pressing with 5 N on
the outermost brick of layer 13, 2.1 N at best (no prop yet), of layer 18, 2.5 N at best even without the props. By the spring model the props
bring the pull at the back end of the band, at 4 N of pressing, down from about 10 N to about 4 N.
