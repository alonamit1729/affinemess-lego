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
