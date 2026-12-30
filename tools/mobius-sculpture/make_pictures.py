"""Every picture of the Möbius Sculpture on the site:  python3 make_pictures.py [steps] [cards] [render]
  mobius-sculpture/steps[-<scheme>]/step_NN.webp, prop_A.webp, prop_B.webp, prop_out.webp, under_NN.webp   (1400 x 1120, steps.html)
  img/render-mobius-sculpture[-<scheme>].webp                                               (render.py, Blender)
  img/card-mobius-sculpture-{render,3d,3d-still,steps,steps-still}[-<scheme>].webp          (480 x 360)
Serve the repo root first (python3 -m http.server 8765). THREE_DIR: a local three@0.187.0 if the CDN is out of reach.
'cards' needs the steps and renders."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from schemes import COLORS
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
TMP = os.path.join(HERE, 'build'); IMG = os.path.join(REPO, 'img'); SLUG = 'mobius-sculpture'
M = json.load(open(os.path.join(HERE, 'model.json'))); N = M['layers']; os.makedirs(TMP, exist_ok=True)
sfx = lambda s: '' if s == 'classic' else '-' + s
steps_dir = lambda s: os.path.join(REPO, SLUG, 'steps' + sfx(s))
only = sys.argv[1:]

def shoot(name, jobs):
    f = os.path.join(TMP, name + '.json'); json.dump(jobs, open(f, 'w')); subprocess.run(['node', os.path.join(HERE, 'shoot.js'), f], check=True)
def save(im, dst, q=80): im.save(dst, 'WEBP', quality=q, method=6)

def steps(s):
    png = os.path.join(TMP, s); standing = lambda k: ''.join(p['name'] for p in M['props'] if p['in'] <= k); jobs = []
    for k in range(N): jobs.append(dict(out=f'{png}/step_{k + 1:02d}.png', layers=k + 1, now=k, props=standing(k), color=COLORS[s]))
    for p in M['props']: jobs.append(dict(out=f"{png}/prop_{p['name']}.png", layers=p['in'], newProps=p['name'], props=standing(p['in'] - 1), color=COLORS[s]))
    jobs.append(dict(out=f'{png}/prop_out.png', layers=N, color=COLORS[s]))
    # steps with bricks pressed on from below: the layer seen from underneath
    for k in sorted({b[5] for b in M['bricks'] if b[6]}): jobs.append(dict(out=f'{png}/under_{k + 1:02d}.png', now=k, layers=k + 1, under=True, el=-52, color=COLORS[s]))
    shoot('steps-' + s, jobs); os.makedirs(steps_dir(s), exist_ok=True)
    for j in jobs: save(Image.open(j['out']).convert('RGB'), os.path.join(steps_dir(s), os.path.basename(j['out'])[:-3] + 'webp'))

def cards(s):
    card = lambda kind: os.path.join(IMG, f'card-{SLUG}-{kind}{sfx(s)}')
    jobs = [dict(out=f'{TMP}/{s}/turn_{n:02d}.png', layers=N, color=COLORS[s], w=960, h=720, az=-25 + 10 * n, el=22, fit='round') for n in range(36)]
    shoot('turn-' + s, jobs)
    ims = [Image.open(j['out']).convert('RGB').resize((480, 360), Image.LANCZOS) for j in jobs]
    ims[0].save(card('3d') + '.webp', 'WEBP', save_all=True, append_images=ims[1:], duration=110, loop=0, quality=58, method=6); save(ims[0], card('3d') + '-still.webp')
    ims = [Image.open(os.path.join(TMP, s, f'step_{k:02d}.png')).convert('RGB').crop((0, 35, 1400, 1085)).resize((480, 360), Image.LANCZOS) for k in range(1, N + 1, 3)]
    ims.append(Image.open(os.path.join(TMP, s, 'prop_out.png')).convert('RGB').crop((0, 35, 1400, 1085)).resize((480, 360), Image.LANCZOS))
    ims[0].save(card('steps') + '.webp', 'WEBP', save_all=True, append_images=ims[1:], duration=[450] * (len(ims) - 1) + [1500], loop=0, quality=75, method=6); save(ims[7], card('steps') + '-still.webp')
    im = Image.open(os.path.join(IMG, f'render-{SLUG}{sfx(s)}.webp')).convert('RGB')
    w, h = im.size; c = min(w, h * 4 / 3); im = im.crop((int((w - c) / 2), int((h - c * .75) / 2), int((w + c) / 2), int((h + c * .75) / 2)))
    save(im.resize((480, 360), Image.LANCZOS), card('render') + '.webp')

def render(s):
    png = os.path.join(TMP, f'render-{s}.png'); subprocess.run([sys.executable, os.path.join(HERE, 'render.py'), s, png], check=True, stdout=subprocess.DEVNULL)
    save(Image.open(png).convert('RGB'), os.path.join(IMG, f'render-{SLUG}{sfx(s)}.webp'), 85)

with ThreadPoolExecutor(2) as ex:
    if not only or 'steps' in only: list(ex.map(steps, COLORS))
if not only or 'render' in only: [render(s) for s in COLORS]
with ThreadPoolExecutor(2) as ex:
    if not only or 'cards' in only: list(ex.map(cards, COLORS))
