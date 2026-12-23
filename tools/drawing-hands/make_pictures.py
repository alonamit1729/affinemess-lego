"""Render the Drawing Hands pictures for the site with steps.html (headless Chromium, via shoot.js):

  drawing-hands/steps/step_NN.webp      one per step (1400 x 1120)
  drawing-hands/steps/under_NN.webp     steps with plates pressed on from below: the layer seen from underneath
  img/render-drawing-hands.webp          the finished model (cover of the instructions, Render page)
  img/card-drawing-hands-{render,3d,3d-still,steps,steps-still}.webp   the contents page's cards (480 x 360)

Serve the repo root first: python3 -m http.server 8765 (from the repo root). If the three.js CDN is out of reach,
set THREE_DIR to a local copy of the three package (0.187.0). Run export_site.py before this.
"""
import json, os, subprocess, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
TMP = os.path.join(HERE, 'build', 'png')
VIEW = 'az=-30&el=45'
N = json.load(open(os.path.join(HERE, 'build', 'steps.json')))['nsteps']

def shoot(queries):
    subprocess.run(['node', os.path.join(HERE, 'shoot.js'), TMP] + queries, check=True)
    return [os.path.join(TMP, q.replace('&', '_').replace('=', '_') + '.png') for q in queries]

def webp(src, dst, size=None, q=80):
    im = Image.open(src).convert('RGB')
    if size: im = im.resize(size, Image.LANCZOS)
    im.save(dst, 'WEBP', quality=q, method=6)
    return im

only = sys.argv[1:]
steps_dir = os.path.join(REPO, 'drawing-hands', 'steps'); os.makedirs(steps_dir, exist_ok=True)
img = os.path.join(REPO, 'img')
if not only or 'steps' in only:
    pngs = shoot([f'step={s}&{VIEW}&zoom=1.35' for s in range(N)])
    for s, f in enumerate(pngs):
        webp(f, os.path.join(steps_dir, f'step_{s + 1:02d}.webp'))
if not only or 'under' in only:
    # steps with plates pressed on from below: the layer from underneath, those plates outlined
    bricks = json.load(open(os.path.join(HERE, 'build', 'steps.json')))['bricks']
    ups = sorted({b[5] for b in bricks if b[6]})
    pngs = shoot([f'step={s}&under=1&az=-30&el=-55' for s in ups])
    for s, f in zip(ups, pngs):
        webp(f, os.path.join(steps_dir, f'under_{s + 1:02d}.webp'))
if not only or 'render' in only:
    [f] = shoot([f'step=all&w=2400&h=1800&{VIEW}&zoom=1.3'])
    webp(f, os.path.join(img, 'render-drawing-hands.webp'), q=85)
    webp(f, os.path.join(img, 'card-drawing-hands-render.webp'), (480, 360))
if not only or 'cards' in only:
    # 3D card: a turntable, 36 frames
    frames = shoot([f'step=all&w=960&h=720&az={-30 + 10 * n}&el=40&fit=round&zoom=1.3&studs=0' for n in range(36)])
    ims = [Image.open(f).convert('RGB').resize((480, 360), Image.LANCZOS) for f in frames]
    ims[0].save(os.path.join(img, 'card-drawing-hands-3d.webp'), 'WEBP', save_all=True, append_images=ims[1:], duration=110, loop=0, quality=58, method=6)
    ims[0].save(os.path.join(img, 'card-drawing-hands-3d-still.webp'), 'WEBP', quality=80, method=6)
    # steps card: the model going up, every third step
    pick = list(range(0, N, 3)) + [N - 1]
    ims = [Image.open(os.path.join(steps_dir, f'step_{s + 1:02d}.webp')).convert('RGB').crop((100, 112, 1300, 1012)).resize((480, 360), Image.LANCZOS) for s in pick]
    ims[0].save(os.path.join(img, 'card-drawing-hands-steps.webp'), 'WEBP', save_all=True, append_images=ims[1:], duration=[500] * (len(ims) - 1) + [1500], loop=0, quality=75, method=6)
    ims[len(ims) // 2].save(os.path.join(img, 'card-drawing-hands-steps-still.webp'), 'WEBP', quality=80, method=6)
