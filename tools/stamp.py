#!/usr/bin/env python3
"""License notice for the Lego Models pages: a copy of stamp() from affinemess-website/tools/license/stamp.py
(Alon, 2026-12-18). Content (instructions, pictures, text): CC BY-NC-SA 4.0; code: MIT (LICENSE).

Every page gets a comment with the terms after <!DOCTYPE html>; pages with an About drawer (index.html, render.html)
also get a "License" section in it. Idempotent.
  python3 tools/stamp.py           stamp every page
  python3 tools/stamp.py --check   exit 1 if a page's notice is missing or old
Change the wording in the website repo first, then copy it here.
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
YEAR = '2026'
CC_URL = 'https://creativecommons.org/licenses/by-nc-sa/4.0/'
CODE_URL = 'https://github.com/alonamit1729/affinemess-lego/blob/main/LICENSE'

# (website list, unused here) Not: index.html (the site; its footer states the terms), redirect stubs,
# desmos-geometry.html (shows other people's Desmos constructions), papers/ and quora/ (not licensed this way).


def head_block(code_url=CODE_URL):
    return ('<!-- am-license v1\n'
            f'  © {YEAR} Alon Amit · affine·mess · https://affinemess.com\n'
            '  Text, figures and mathematical content: Creative Commons Attribution-NonCommercial-ShareAlike 4.0\n'
            f'  (CC BY-NC-SA 4.0), {CC_URL}\n'
            f'  Code (HTML, CSS, JavaScript): MIT License, {code_url}\n'
            '  Libraries loaded by this page keep their own licenses.\n'
            '  Credit as: Alon Amit, affinemess.com\n'
            'am-license v1 -->\n')


def about_block(code_url=CODE_URL):
    a = 'target="_blank" rel="noopener"'
    return ('<!-- am-license-about v1 BEGIN -->\n'
            '<h3>License</h3>\n'
            f'<p>&copy; {YEAR} Alon Amit. The text, figures and mathematics here are licensed under '
            f'<a href="{CC_URL}" {a}>CC BY-NC-SA 4.0</a>: you may share and adapt them for non-commercial purposes, '
            'crediting <em>Alon Amit, affinemess.com</em>, and share your version under the same license. '
            f'The code is under the <a href="{code_url}" {a}>MIT License</a>. '
            'Libraries the page loads keep their own licenses.</p>\n'
            '<!-- am-license-about v1 END -->\n')


HEAD_RE = re.compile(r'<!-- am-license v\d+\n.*?\nam-license v\d+ -->\n', re.S)
ABOUT_RE = re.compile(r'<!-- am-license-about v\d+ BEGIN -->\n.*?<!-- am-license-about v\d+ END -->\n', re.S)
DOCTYPE_RE = re.compile(r'<!doctype html>[ \t]*\n?', re.I)


def about_close(html):
    """Index of the tag that closes the About drawer (the element with id="am-about"), or -1."""
    i = html.find('id="am-about"')
    if i < 0:
        return -1
    start = html.rfind('<', 0, i)
    tag = re.match(r'<([a-zA-Z0-9]+)', html[start:]).group(1)
    depth = 0
    for m in re.finditer(r'<(/?)%s\b' % tag, html[start:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return start + m.start()
    return -1


def stamp(html, code_url=CODE_URL):
    html = HEAD_RE.sub('', html)
    html = ABOUT_RE.sub('', html)
    m = DOCTYPE_RE.match(html)
    if not m:
        raise ValueError('page does not start with <!DOCTYPE html>')
    doc = m.group(0) if m.group(0).endswith('\n') else m.group(0) + '\n'
    html = doc + head_block(code_url) + html[m.end():]
    j = about_close(html)
    if j < 0:                   # pages without an About drawer (instructions, viewer) carry the comment only
        return html
    line_start = html.rfind('\n', 0, j) + 1
    if html[line_start:j].strip() == '':      # the closing tag starts its own line: insert before that line
        j = line_start
    else:
        html = html[:j] + '\n' + html[j:]
        j += 1
    return html[:j] + about_block(code_url) + html[j:]


def pages():
    return sorted(p for p in [ROOT / 'index.html', ROOT / 'render.html', ROOT / 'viewer.html', *ROOT.glob('*/index.html')]
                  if p.exists())


if __name__ == '__main__':
    check = '--check' in sys.argv
    bad = []
    for p in pages():
        old = p.read_text(); new = stamp(old)
        if new != old:
            if check: bad.append(p)
            else: p.write_text(new); print('stamped', p.relative_to(ROOT))
    if bad:
        print('license notice missing or old:', *[str(b.relative_to(ROOT)) for b in bad]); sys.exit(1)
