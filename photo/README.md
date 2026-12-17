# Lifestyle photo renders (Blender, Cycles)

Scripts that render the Lego models as photos in a modern home, with a person. Not published pages: Pages serves
this folder, but nothing links to it. Rebuilt 2026-12-17 (the original render setup was lost with an old machine).

- `extract.py`: writes `data/<model>.json` (every brick + its colour per scheme) from `viewer.html` and `schemes.js`.
  `data/` and `out/` are not committed (regenerate them).
- `lego.py`: brick meshes (bevelled bodies, only visible studs, per-brick shade).
- `room.py`: the room: oak floor, plaster and board-formed concrete walls, steel-framed glass wall, sheers,
  furniture, sky + sun. All procedural (Poly Haven etc. are blocked in the cloud sandbox).
- `person.py`: the woman, made with MPFB (MakeHuman for Blender): base mesh, macros, skin, default rig; our own
  clothes (MPFB's skirt helper + a top and flats cut from the body), eyes and strand hair (low bun).
- `scene.py <model>`: one shot per model (`SHOTS`), e.g. `python3 photo/scene.py mobius --w 1600 --h 1200 --spp 128`.
  `--fast` for quick previews, `--noperson` to leave her out. Penrose is shot along its magic direction.

Setup: `pip install bpy` (Blender 5.3 as a Python module), node, and MPFB installed as an extension:
`git clone --depth 1 https://github.com/makehumancommunity/mpfb2`, zip `src/mpfb`, then in bpy
`bpy.ops.extensions.package_install_files(filepath=zip, repo='user_default', enable_on_install=True)` and
`bpy.ops.wm.save_userpref()`. CPU render: ~10 min at 1600x1200, 128 samples, 4 cores.
