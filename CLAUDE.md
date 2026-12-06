# affinemess-lego: rules for every Claude session

This repo is the Lego Models applet of affinemess.com, served by GitHub Pages at https://lego.affinemess.com
(`CNAME`; DNS: a CNAME record `lego` → `alonamit1729.github.io` at Squarespace Domains). The website itself lives in
`alonamit1729/affinemess-applets`; its Applets tab has the card that opens this applet, and its old paths
(`lego-models.html`, `tools/lego-models/…`) are small redirect pages to here. Lego work goes in this repo, not there.

## Layout
- `index.html` contents page; `<model>/index.html` instructions; `<model>/steps[-<scheme>]/` step pictures (webp);
  `img/` renders and cards; `viewer.html` 3D viewer; `render.html` renders; `schemes.js` colour schemes.
- Links home go to `https://affinemess.com/#applets/lego-models`; links inside the applet are relative.
- Keep the affine·mess look (the `affinemess-applet-style` tokens and fonts).

## Pictures and size
Every committed version of a picture stays in history forever, and Pages publishes everything on `main`.
- Re-render and commit pictures only when they actually change; never re-encode unchanged pictures.
- A full instruction set is about 20–35 MB per colour scheme. Say how many MB a push adds when it adds more than ~10 MB.
- Never rewrite history or force-push.

## Before every push
1. `git fetch origin main` and rebase onto it; never force-push.
2. `git add` only the paths you meant to change (never `git add -A` / `git add .`); `git diff --stat origin/main`
   must list only those.
3. Open the changed pages in a headless browser (instructions page, `viewer.html?model=…`, `render.html`) and check
   for console errors before pushing; after pushing, check the Pages build went green.
