# Möbius strip: working on the step pictures

The program that first drew `mobius/steps/` is lost (2026-12). These scripts work on the published pictures instead.

- `stepcam.py`: the camera of the step pictures, recovered from them. Orthographic, azimuth 25°, elevation 30° (`dirs(az, el)` gives the
  screen vectors per stud, stud and layer); only scale and offset change from picture to picture. Good to about a pixel.
- `recolour.py`: finds scale and offset of each picture from its silhouette, works out which brick shows at each pixel, and redraws
  chosen bricks in the same flat style (front face 123, side face 104, outlines 56 grey, about 3 px wide). `frames` lists every
  picture with the bricks in it. Used on 2026-12-29 to turn the 17 bricks between the pillars and the ring grey.
- `closeups.json`: scale and offset of the close-ups (`hoverz_*`) that show a pillar.

Needs numpy, scipy, pillow. Output goes to `build/` (not committed); look at it, then copy it over `mobius/steps/`.

The 17 bricks: layers 19 to 22 on pillar A, layers 51 to 53 on pillar B (`plan.pillars[].later` in `mobius/index.html`, role 3 in
`viewer.html`). They were picked by fitting the ideal band to the bricks: those layers stick out of the band by more than about 2 mm.

## The temporary prop (2026-12-29)

`DATA.props` in `mobius/index.html`: a 4×4-stud column, 31 layers high (30 of crossed 2×4 pairs, then plates and tiles, the last tile
loose), in before layer 32, out after layer 63 (`k`, `out`; `at` = [i, j, w, h] in the brick data's own studs). `prop.py` paints it into
the pictures of layers 32 to 63 and makes `prop_in` and `prop_out`; run it on pictures without the prop (the versions in commit e01e6a5).

Why there: Alon's build tipped at layer 32, leaned from about 35 to 50 and needed holding until about 54. The numbers agree. Without a prop and
without counting the grip of the baseplates, the model's centre of gravity is only 2.2 studs inside its footing at layer 32 and reaches the
edge at layer 50, just before pillar B; pressing with 4 N (layer 32) or less on the left side tips it. With the prop that takes over 50 N at
every layer from 32 on. Rigid-brick model, own weight: the largest pull on a stud at layer 54 is 2.8 N without the prop and 0.5 N with it
(a stud holds about 3 N), so it stays in after pillar B is up, until the ring closes in step 63.
