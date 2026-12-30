/* Colour schemes for the Lego models, shared by the contents page, the renders, the 3D view and the instructions.
   Every brick has a role: 0 = side A (the whole surface, for one-sided ones), 1 = side B, 2 = rim, 3 = pillar,
   4 = double curve (where an immersed surface crosses itself), 5 and 6 = second and third rims (links).
   A scheme gives each role a Lego colour [hex, name]; roles a model doesn't use are null.
   Images for a scheme live next to the default ones with "-<id>" appended (steps-<id>/, render-<model>-<id>.webp, ...);
   the first scheme of each model is the default and has no suffix.
   A scheme may instead colour every brick on its own: palette [[hex, name], ...], per = one letter per brick
   ("a" = palette[0], ...) in the order of the model's steps file, counts = [[2x4, 2x2], ...] per palette colour.
   style "true": the step pictures and maps show new bricks in their own colours (with bold outlines) rather than
   in the highlight yellow / blue of the default Möbius pages. */
(function () {
  const RED = ["#c91a09", "bright red"], WHITE = ["#f4f4f4", "white"], DBG = ["#6c6e68", "dark bluish grey"];
  const TAN = ["#e4cd9e", "tan"], BLACK = ["#05131d", "black"];
  const MODELS = {
    mobius: [   // the stud-resolution model (2026-11-28); other colour schemes to be redone for it
      { id: "classic", name: "Red", colors: [RED, null, RED, DBG] },
    ],
    trefoil: [   // the stud-resolution model (2026-11-29); both schemes' step pictures are in full colour
      { id: "classic", name: "Orange, azure, white", style: "true", colors: [["#fe8a18", "orange"], ["#36aebf", "medium azure"], WHITE, DBG] },
      { id: "navy-tan", name: "Navy and tan, red knot", style: "true", colors: [["#0a3463", "dark blue"], ["#e4cd9e", "tan"], RED, ["#a0a5a9", "light bluish grey"]] },
    ],
    antioloid: [   // the stud-resolution model (2026-11-30): role 2 = the upright circle, role 5 = the level circle
      { id: "classic", name: "Orange, azure", style: "true", colors: [["#fe8a18", "orange"], ["#36aebf", "medium azure"], WHITE, DBG, null, ["#0a3463", "dark blue"]] },
      { id: "yellow-azure", name: "Yellow and azure, white and black circles", style: "true", colors: [["#f2cd37", "yellow"], ["#078bc9", "dark azure"], WHITE, ["#a0a5a9", "light bluish grey"], null, ["#05131d", "black"]] },
    ],
    borromean: [   // the stud-resolution model (2026-11-29): roles 2, 5 and 6 = the three rings; no pillars
      { id: "classic", name: "Black, white, grey rings", style: "true", colors: [["#fe8a18", "orange"], ["#36aebf", "medium azure"], ["#05131d", "black"], null, null, WHITE, DBG] },
      { id: "primary-greys", name: "Red, blue, yellow rings on greys", style: "true", colors: [["#a0a5a9", "light bluish grey"], DBG, RED, null, null, ["#0055bf", "blue"], ["#f2cd37", "yellow"]] },
    ],
    boy: [   // the stud-resolution model (2026-11-29): one-sided, no side B; no pillars; role 4 is the double curve
      { id: "classic", name: "Azure, orange curve", style: "true", colors: [["#36aebf", "medium azure"], null, WHITE, null, ["#fe8a18", "orange"]] },
      { id: "white-blue-red", name: "White, blue rim, red curve", style: "true", colors: [WHITE, null, ["#0055bf", "blue"], null, RED] },
    ],
    "drawing-hands": [   // Drawing Hands (2026-12-23): 0 skin, 1 sleeves, 2 dark support fill (the shadow under the palms),
                         // 3 pillars inside the hollow hands, 4 the drawing (black tiles on the white baseplates)
      { id: "classic", name: "Nougat hands, white sleeves", style: "true", colors: [["#f6d7b3", "light nougat"], WHITE, DBG, ["#a0a5a9", "light bluish grey"], BLACK] },
    ],
    "ribbon-knot": [   // the ribbon knot (2026-12-23): roles 0-3 = the four equal parts, one per foot
      { id: "classic", name: "Blue, green, tan, dark orange", style: "true", colors: [["#0a3463", "dark blue"], ["#708e7c", "sand green"], TAN, ["#a95500", "dark orange"]] },
      { id: "nougat", name: "Medium nougat", style: "true", colors: [["#aa7d55", "medium nougat"], ["#aa7d55", "medium nougat"], ["#aa7d55", "medium nougat"], ["#aa7d55", "medium nougat"]] },
      { id: "orange", name: "Orange", style: "true", colors: [["#fe8a18", "orange"], ["#fe8a18", "orange"], ["#fe8a18", "orange"], ["#fe8a18", "orange"]] },
    ],
    "mobius-sculpture": [   // the Möbius strip in the pose of a brass sculpture (2026-12-30): one side, one colour
      { id: "classic", name: "Red", style: "true", colors: [RED] },
      { id: "gold", name: "Gold", style: "true", colors: [["#f8bb3d", "bright light orange"]] },
    ],
    bonsai: [   // the bonsai (2026-12-30): roles as in bonsai/data.js (tools/bonsai/export_site.py)
      { id: "classic", name: "Ficus", style: "true", colors: [["#582a12", "reddish brown"], ["#352100", "dark brown"], TAN, ["#958a73", "dark tan"], ["#184632", "dark green"], ["#237841", "green"], ["#f2cd37", "yellow"], ["#a0bcac", "sand green"], WHITE] },
    ],
    penrose: [   // Penrose stairs (2026-12-01): 0 walls, 1 parapet, 2 trim (plinth and string course), 3 windows, 4 door,
                 // 5-12 the stair treads, three steps per role, from the lowest step up
      { id: "classic", name: "Tan and white", style: "true", colors: [TAN, TAN, ["#958a73", "dark tan"], BLACK, ["#582a12", "reddish brown"], WHITE, WHITE, WHITE, WHITE, WHITE, WHITE, WHITE, WHITE] },
      { id: "rainbow", name: "White, rainbow steps", style: "true", colors: [WHITE, WHITE, ["#a0a5a9", "light bluish grey"], BLACK, ["#582a12", "reddish brown"], RED, ["#fe8a18", "orange"], ["#f2cd37", "yellow"], ["#bbe90b", "lime"], ["#237841", "green"], ["#078bc9", "dark azure"], ["#0055bf", "blue"], ["#923978", "magenta"]] },
    ],
  };
  function get(model, id) {
    const list = MODELS[model];
    if (id === undefined) { try { id = new URLSearchParams(location.search).get("scheme"); } catch (_) { id = null; } }
    return list.find(s => s.id === id) || list[0];
  }
  const suffix = s => (s.id === "classic" ? "" : "-" + s.id);
  // the URL of this page with ?scheme= set (or removed for the default), keeping the hash
  function url(s, hash) {
    const p = new URLSearchParams(location.search);
    if (s.id === "classic") p.delete("scheme"); else p.set("scheme", s.id);
    const q = p.toString();
    return location.pathname + (q ? "?" + q : "") + (hash === undefined ? location.hash : hash);
  }
  // the colour [hex, name] of brick n (index in the steps file) with role `role`
  const colorOf = (s, n, role) => (s.per ? s.palette[s.per.charCodeAt(n) - 97] : s.colors[role]);
  // distinct colours of a scheme, in role (or palette) order, with the roles that use each
  function distinct(s) {
    if (s.palette) return s.palette.map((c, i) => ({ hex: c[0], name: c[1], roles: [], counts: s.counts[i] }));
    const out = [];
    s.colors.forEach((c, role) => {
      if (!c) return;
      const hit = out.find(o => o.hex === c[0]);
      if (hit) hit.roles.push(role); else out.push({ hex: c[0], name: c[1], roles: [role] });
    });
    return out;
  }
  // a small row of colour dots for a scheme picker
  const dots = s => distinct(s).map(c => `<i style="background:${c.hex}"></i>`).join("");
  // mix a hex colour towards another by t (0..1); light() says whether it's a pale colour that needs a grey edge
  function mix(h, to, t) {
    const a = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), b = [1, 3, 5].map(i => parseInt(to.slice(i, i + 2), 16));
    return "#" + a.map((v, i) => Math.round(v + (b[i] - v) * t).toString(16).padStart(2, "0")).join("");
  }
  const light = h => [1, 3, 5].every(i => parseInt(h.slice(i, i + 2), 16) > 0xd8);
  const edge = h => (light(h) ? "#8a8a86" : mix(h, "#000000", 0.6));
  // pickers are hidden (hidden attribute) when a model has a single scheme; keep that winning over display rules
  try { const st = document.createElement("style"); st.textContent = "[hidden]{display:none !important}"; document.head.appendChild(st); } catch (_) {}
  /* Inside the affinemess.com viewer (an iframe), a link from one of these pages to another would add an entry to
     the browser's joint session history, and the site's "← Applets" button (history.back()) would then step back
     through the pages instead of closing the viewer. So when framed, links within the applet replace the current
     entry instead. Standalone, links behave normally. */
  let framed = false;
  try { framed = window.self !== window.top; } catch (_) { framed = true; }
  if (framed) document.addEventListener("click", e => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const a = e.target.closest && e.target.closest("a[href]");
    if (!a || (a.target && a.target !== "_self") || a.hasAttribute("download")) return;
    const u = new URL(a.href, location.href);
    if (u.origin !== location.origin) return;
    e.preventDefault();
    location.replace(u.href);
  });
  window.LEGO_SCHEMES = { MODELS, get, suffix, url, distinct, colorOf, dots, mix, light, edge };
})();
