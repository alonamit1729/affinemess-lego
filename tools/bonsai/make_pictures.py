"""Pictures for the site, from steps.html (headless Chromium, shoot.js) and render.py (Blender):
  bonsai/steps/step_NNN.webp   the model after page NNN;  alone_NNN  a sub-build or leaf cluster on the table;
  under_NNN  a layer seen from below, with the plates pressed on from underneath in blue
  img/card-bonsai-*.webp, img/render-bonsai.webp (from build/render.png, made by render.py)
Serve the repo root first (python3 -m http.server 8765); THREE_DIR as in shoot.js. Arguments: steps | cards | render."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(HERE, '..', '..')); TMP = os.path.join(HERE, 'build'); os.makedirs(TMP, exist_ok=True)
D = json.loads(open(os.path.join(REPO, 'bonsai', 'data.js')).read().split('window.BONSAI = ')[1].rstrip(';\n')); P = D['pages']
STEPS, IMG = os.path.join(REPO, 'bonsai', 'steps'), os.path.join(REPO, 'img'); os.makedirs(STEPS, exist_ok=True)
def shoot(jobs, nproc=3):
    def one(q):
        f = os.path.join(TMP, f'jobs{q}.json'); json.dump(jobs[q::nproc], open(f, 'w')); subprocess.run(['node', os.path.join(HERE, 'shoot.js'), TMP, f], check=True, stdout=subprocess.DEVNULL)
    with ThreadPoolExecutor(nproc) as ex: list(ex.map(one, range(nproc)))
png = lambda f: Image.open(os.path.join(TMP, f + '.png')).convert('RGB')
only = sys.argv[1:] or ['steps', 'render', 'cards']
if 'steps' in only:
    J = []
    for n, p in enumerate(P):
        if p['t'] != 'unit': J.append(dict(n=n, kind='step', file=f'step_{n + 1:03d}'))
        if p['t'] in ('unit', 'leaves'): J.append(dict(n=n, kind='alone', file=f'alone_{n + 1:03d}'))
        if p.get('up'): J.append(dict(n=n, kind='under', file=f'under_{n + 1:03d}'))
    shoot(J)
    for j in J: png(j['file']).save(os.path.join(STEPS, j['file'] + '.webp'), 'WEBP', quality=76, method=6)
if 'render' in only:
    im = png('render'); im.save(os.path.join(IMG, 'render-bonsai.webp'), 'WEBP', quality=86, method=6)
    w, h = im.size; im.resize((480, round(480 * h / w)), Image.LANCZOS).crop((0, round((480 * h / w - 360) / 2), 480, round((480 * h / w - 360) / 2) + 360)).save(os.path.join(IMG, 'card-bonsai-render.webp'), 'WEBP', quality=82, method=6)
if 'cards' in only:
    shoot([dict(n=0, kind='all', w=960, h=720, o=dict(az=10 * q, el=18, half=330), file=f'turn_{q:02d}') for q in range(36)])
    def anim(name, ims, dur, still, q):
        ims[0].save(os.path.join(IMG, f'card-bonsai-{name}.webp'), 'WEBP', save_all=True, append_images=ims[1:], duration=dur, loop=0, quality=q, method=6)
        still.save(os.path.join(IMG, f'card-bonsai-{name}-still.webp'), 'WEBP', quality=80, method=6)
    ims = [png(f'turn_{q:02d}').resize((480, 360), Image.LANCZOS) for q in range(36)]; anim('3d', ims, 110, ims[2], 58)
    pick = [n for n, p in enumerate(P) if p['t'] != 'unit']; pick = pick[::9] + [pick[-1]]
    shoot([dict(n=n, kind='step', w=960, h=720, o=dict(el=18, whole=1, full=1, half=330), file=f'grow_{n:03d}') for n in pick])
    ims = [png(f'grow_{n:03d}').resize((480, 360), Image.LANCZOS) for n in pick]; anim('steps', ims, [350] * (len(ims) - 1) + [1500], ims[len(ims) // 2], 72)
