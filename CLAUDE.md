# affinemess-lego: rules for every Claude session

This repo is the Lego Models applet of affinemess.com, served by GitHub Pages at https://lego.affinemess.com
(`CNAME`; DNS: a CNAME record `lego` → `alonamit1729.github.io` at Squarespace Domains). The website itself lives in
`alonamit1729/affinemess-website` (until 2026-12-05 `affinemess-applets`, now archived); its Applets tab has the card that opens this applet, and its old paths
(`lego-models.html`, `tools/lego-models/…`) are small redirect pages to here. Lego work goes in this repo, not there.

## Layout
- `index.html` contents page; `<model>/index.html` instructions; `<model>/steps[-<scheme>]/` step pictures (webp);
  `img/` renders and cards; `viewer.html` 3D viewer; `render.html` renders; `schemes.js` colour schemes.
- Links home go to `https://affinemess.com/#applets/lego-models`; links inside the applet are relative.
- Keep the affine·mess look (the `affinemess-applet-style` tokens and fonts).

## Pictures and size
Every committed version of a picture stays in history, and Pages publishes everything on `main`.
- Re-render and commit pictures only when they actually change; never re-encode unchanged pictures.
- A full instruction set is about 20–35 MB per colour scheme. Say how many MB a push adds when it adds more than ~10 MB.
- Never rewrite history or force-push: GitHub keeps the old pictures anyway, so it saves nothing, and it breaks
  every clone.
- This repo's history is disposable (Alon, 2026-12-05): nothing cites its commits. When it gets big, it is replaced
  by a fresh copy with a single commit: Alon renames this repo to `affinemess-lego-old`, creates a new empty
  `affinemess-lego`, a session pushes the current files as one commit, and Alon moves the custom domain
  `lego.affinemess.com` over (Settings → Pages: remove it from the old repo first), then deletes the old repo.
  The weekly workflow `repo-size-watch` says when: a warning above 400 MB, a failed run (email to Alon) above 500 MB.

## Before every push
1. `git fetch origin main` and rebase onto it; never force-push.
2. `git add` only the paths you meant to change (never `git add -A` / `git add .`); `git diff --stat origin/main`
   must list only those.
3. Open the changed pages in a headless browser (instructions page, `viewer.html?model=…`, `render.html`) and check
   for console errors before pushing; after pushing, check the Pages build went green.
