"""Write photo/data/<model>.json: every brick of a model (from viewer.html's DATA) with its colour in the
model's default scheme (from schemes.js), in the units scene.py uses. Run from the repo root:
    python3 photo/extract.py
Needs node (to evaluate schemes.js)."""
import json, os, subprocess, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
html = open(os.path.join(ROOT, "viewer.html"), encoding="utf-8").read()
line = next(l for l in html.splitlines() if l.startswith("const DATA = "))
DATA = json.loads(line[len("const DATA = "):].rstrip().rstrip(";"))
js = """const fs=require('fs');global.window={};global.location={search:'',pathname:'',hash:''};
global.document={createElement:()=>({}),head:{appendChild(){}},addEventListener(){}};global.window.self=1;global.window.top=1;
eval(fs.readFileSync(process.argv[1],'utf8'));const S=window.LEGO_SCHEMES;
const out={};for(const m in S.MODELS)out[m]=S.MODELS[m].map(s=>({id:s.id,name:s.name,colors:s.colors||null,palette:s.palette||null,per:s.per||null}));
console.log(JSON.stringify(out));"""
SCHEMES = json.loads(subprocess.check_output(["node", "-e", js, os.path.join(ROOT, "schemes.js")]))
os.makedirs(os.path.join(ROOT, "photo", "data"), exist_ok=True)
for name, d in DATA.items():
    types = d.get("types") or [[2, 1], [1, 2], [1, 1]]
    G = 1 if d.get("unit") == "stud" else 2
    flat = d["bricks"]
    out = {"name": name, "view": d.get("view"), "magic": d.get("magic"), "plate": d.get("plate"), "schemes": {}}
    bricks = []
    for t in range(len(flat) // 5):
        i, j, k, o, c = flat[5 * t:5 * t + 5]
        w, h = types[o][0] * G, types[o][1] * G
        bricks.append([i * G, j * G, k, w, h, c])          # studs, studs, layer, size in studs, role
    out["bricks"] = bricks
    for s in SCHEMES[name]:
        if s["per"]:
            cols = [s["palette"][ord(ch) - 97][0] for ch in s["per"]]
        else:
            cols = [s["colors"][b[5]][0] for b in bricks]
        out["schemes"][s["id"]] = cols
    json.dump(out, open(os.path.join(ROOT, "photo", "data", name + ".json"), "w"), separators=(",", ":"))
    print(name, len(bricks), "bricks, schemes", list(out["schemes"]))
