# Drawing Hands: the model and its pages

Two hands rising from white baseplates, each holding a pencil and drawing the other's sleeve, after M. C. Escher's
*Drawing Hands* (1948), at 1.5× life size. Everything is generated from our own 3D model; nothing is traced from
Escher's picture (it is under copyright until the end of 2042/2043, so don't publish it or a tracing of it here).

## Files

- `hbm/hand.npz`: the hand mesh, Blender Studio's *Human Base Meshes* "Hand - Realistic" (CC0), exported with
  `hbm/export_blend.py` (pip `bpy`) from the bundle's .blend file.
- `hand_mesh.py`: our own joints and linear-blend skinning to pose that mesh.
- `opt_place.py` (with `model3.py`): finds where the hands go (each pencil's point on the other's straight sleeve edge,
  no collisions; differential evolution, a few minutes). Writes `placement.json`, which `model.py` reads.
- `model.py`: poses the hands, voxelizes them on the Lego grid (stud 8 mm, plate 3.2 mm), hollows them (2-stud walls,
  3-plate roofs, 2×2 pillars), tiles each layer with plates (tiles where nothing sits on top), props or drops pieces
  until everything is one connected piece, cuts a tunnel for each pencil (a 2×2 round brick, checked against every
  point of every cell), and draws the flat sleeves as black tiles. Writes `model.json`. Settings by environment:
  `SCALE` (1.5), `BASE_W`/`BASE_H` (96 × 64 studs, six 32×32 baseplates), `PAD`, `SPREAD`, `EXTRA`, `HOLLOW`.
- `export_site.py`: `model.json` → `../../drawing-hands/index.html` (from `page_template.html`), the model's entry in
  `../../viewer.html`, and `build/steps.json`. Works out the steps: the drawing first, then one plate layer per step,
  then the pencils; a plate with nothing under it goes on with the plate above it ("pressed on from below").
- `steps.html` + `shoot.js` + `make_pictures.py`: the step pictures, the cover/render and the contents page's cards
  (three.js in headless Chromium).
- `preview.html`: quick renders of `model.json` with any camera (`?view=top|front|upper|lower` or `&pos=&look=&fov=`,
  `&cuty=` for a cutaway).

## Rebuilding

```sh
python3 model.py                       # ~2 s → model.json
python3 export_site.py                 # page, viewer entry, build/steps.json
(cd ../.. && python3 -m http.server 8765 &)
python3 make_pictures.py               # steps, render, cards (or: steps | render | cards)
```

`make_pictures.py` needs Playwright (Chromium) and reaches three.js on cdn.jsdelivr.net; where that is blocked, set
`THREE_DIR` to a local `three@0.187.0` package (`npm pack three@0.187.0`). Re-render and commit pictures only when the
model changed.

## The photo

The contents page's first card says "Render" until there is a lifestyle photo. To add one: save it as
`img/photo-drawing-hands.webp` (2336 × 1752), and add `"drawing-hands": 1` to `PHOTO` in `../../index.html` and
`../../render.html`.
