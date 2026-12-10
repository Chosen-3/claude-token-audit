"""readme_kit: the project-neutral layer of the premium-readme skill.

Copy this file unchanged to <repo>/.github/readme/readme_kit.py, beside build.py.
Nothing in here knows about any project: every colour, typeface and word arrives from
build.py through setup(). If you find yourself editing this file to make one README
look right, the change belongs in build.py.

What it does: text is shaped with HarfBuzz from Google Fonts files pinned to one
instance and written out as <path> outlines, so GitHub renders the exact typeface in
every browser with no font loading. Motion is plain CSS inside each SVG and stops under
prefers-reduced-motion; every element's resting style is its final state.

    py -m pip install fonttools brotli uharfbuzz pillow          (Python 3.10+)
"""

import base64
import hashlib
import html
import io
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.dom.minidom
from dataclasses import dataclass, fields
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

PANEL_MAX_KB = 300          # per SVG; above this the README starts to feel slow
TOTAL_MAX_MB = 6            # every asset in the build folder, together
ROLES = ("head", "head-i", "label", "label-b")   # face keys the helpers below use by default
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0 Safari/537.36")   # Google Fonts serves woff2 only to a browser UA


@dataclass(frozen=True)
class Theme:
    """The six colours the helpers need. Take them from the project's own design tokens;
    build.py keeps any further tokens (surfaces, status colours) as its own constants."""
    bg: str         # panel background
    line: str       # hairlines: the card frame, rules
    head: str       # headline text
    dim: str        # secondary text
    faint: str      # labels and captions
    accent: str     # the one accent
    width: int = 1280
    radius: int = 20


HERE = CACHE = THEME = None
FACES, FAMILIES, SUBSETS = {}, {}, {}
W = 1280
_faces, _built = {}, []


def setup(here, theme, faces, families, subsets=None):
    """Bind the kit to one build.

    here      folder the assets are written to (the folder build.py sits in)
    theme     Theme(...)
    faces     {key: (family, "normal" | "italic", {axis: value})}; must include ROLES
    families  {family: css2 family query} for variable latin files
    subsets   {family: (css2 family query, characters)} for CJK and other non-latin text
    """
    global HERE, CACHE, THEME, FACES, FAMILIES, SUBSETS, W
    bad = [f.name for f in fields(Theme) if f.type == "str"
           and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(getattr(theme, f.name)))]
    if bad:
        raise SystemExit(f"Theme: {', '.join(bad)} must be #rrggbb colours taken from the project's own "
                         "design tokens (SKILL.md step 2).")
    missing = [r for r in ROLES if r not in faces]
    if missing:
        raise SystemExit(f"FACES is missing the role(s) {', '.join(missing)}. Map each to one of the "
                         "project's own typefaces (SKILL.md step 2).")
    HERE, CACHE, THEME, W = Path(here), Path(here) / ".cache", theme, theme.width
    FACES, FAMILIES, SUBSETS = dict(faces), dict(families), dict(subsets or {})
    _faces.clear()
    _built.clear()


# ---------------------------------------------------------------- fonts
def _get(url, tries=3):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500 or attempt == tries - 1:      # a 4xx will not get better
                raise SystemExit(f"font fetch failed ({e.code}): {url}") from e
        except OSError as e:                               # URLError, timeout, reset
            if attempt == tries - 1:
                raise SystemExit(f"font fetch failed ({e}): {url}") from e
        time.sleep(2 ** attempt)


def _key(*parts):
    """Short content hash for cache names, so editing a face, family query or subset
    refetches instead of silently reusing the old file."""
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:10]


def _font_url(css, what):
    m = re.search(r"url\((.*?)\)", css)
    if not m:
        raise SystemExit(f"no font url in the Google Fonts css for {what}")
    return m.group(1)


def _variable_file(family, style):
    CACHE.mkdir(exist_ok=True)
    base = "https://fonts.googleapis.com/css2?family="
    slug = family.replace(" ", "")
    if family in SUBSETS:
        spec, chars = SUBSETS[family]
        path = CACHE / f"{slug}-{style}-{_key(spec, chars)}.woff2"
        if not path.exists():
            css = _get(base + spec + "&text=" + urllib.parse.quote(chars)).decode()
            path.write_bytes(_get(_font_url(css, family)))
        return path
    if family not in FAMILIES:
        raise SystemExit(f"{family!r} is used in FACES but has no entry in families / subsets")
    path = CACHE / f"{slug}-{style}-{_key(FAMILIES[family])}.woff2"
    if not path.exists():
        css = _get(base + FAMILIES[family]).decode()
        for block in re.findall(r"@font-face\s*{(.*?)}", css, re.S):
            if f"font-style: {style}" in block and "U+0000-00FF" in block:
                path.write_bytes(_get(_font_url(block, f"{family} {style}")))
                break
        else:
            raise SystemExit(f"no latin {style} file for {family}")
    return path


def fmt(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


class Face:
    def __init__(self, key):
        if THEME is None:
            raise SystemExit("readme_kit.setup(...) has not been called")
        if key not in FACES:
            raise SystemExit(f"no face {key!r} in FACES (have: {', '.join(FACES)})")
        family, style, axes = FACES[key]
        self.key = key
        source = _variable_file(family, style)
        path = CACHE / f"{key}-{_key(source.name, sorted(axes.items()))}.ttf"
        if not path.exists():
            font = TTFont(source)
            if "fvar" in font:
                loc = {}
                for a in font["fvar"].axes:
                    v = axes.get(a.axisTag, a.defaultValue)
                    loc[a.axisTag] = min(max(v, a.minValue), a.maxValue)
                font = instantiateVariableFont(font, loc)
            font.flavor = None
            font.save(path)
        self.tt = TTFont(path)
        self.hb = hb.Font(hb.Face(hb.Blob(path.read_bytes())))
        self.upem = self.tt["head"].unitsPerEm
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": True})
        missing = sorted({text[i.cluster] for i in buf.glyph_infos if i.codepoint == 0})
        if missing:                                  # .notdef would be written as a blank or a box
            raise SystemExit(f"face {self.key!r} ({FACES[self.key][0]}) has no glyph for {' '.join(missing)!r} "
                             f"({', '.join(f'U+{ord(c):04X}' for c in missing)}) in {text!r}. "
                             "Reword it, or add the characters to subsets.")
        return list(zip(buf.glyph_infos, buf.glyph_positions, strict=True))

    def width(self, text, size, track=0.0):
        g = self.shape(text)
        return sum(p.x_advance for _, p in g) * size / self.upem + track * max(len(g) - 1, 0)

    def outline(self, text, size, x, y, track=0.0):
        s = size / self.upem
        pen = SVGPathPen(self.glyphs, ntos=fmt)
        cx = x
        for info, pos in self.shape(text):
            t = TransformPen(pen, (s, 0, 0, -s, cx + pos.x_offset * s, y - pos.y_offset * s))
            self.glyphs[self.order[info.codepoint]].draw(t)
            cx += pos.x_advance * s + track
        return pen.getCommands()


def face(key):
    if key not in _faces:
        _faces[key] = Face(key)
    return _faces[key]


# ---------------------------------------------------------------- text
def T(key, size, text, x, y, fill, anchor="start", track=0.0, attrs=""):
    """One run of text as a <path>. track is in em. Returns (svg, x0, width)."""
    f = face(key)
    tr = track * size
    w = f.width(text, size, tr)
    x0 = x - w if anchor == "end" else x - w / 2 if anchor == "middle" else x
    path = f.outline(text, size, x0, y, tr)
    return f'<path d="{path}" fill="{fill}"{(" " + attrs) if attrs else ""}/>', x0, w


def runs(parts, size, x, y, anchor="start"):
    """Consecutive runs on one baseline: parts = [(face, text, fill, attrs)]. Returns (svg, spans)."""
    widths = [face(k).width(t, size) for k, t, *_ in parts]
    total = sum(widths)
    cx = x - total if anchor == "end" else x - total / 2 if anchor == "middle" else x
    out, spans = [], []
    for (k, t, fill, *rest), w in zip(parts, widths, strict=True):
        svg, x0, _ = T(k, size, t, cx, y, fill, attrs=rest[0] if rest else "")
        out.append(svg)
        spans.append((x0, w))
        cx += w
    return "".join(out), spans


def wrap(key, size, text, maxw):
    f, lines, cur = face(key), [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and f.width(trial, size) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def para(key, size, text, x, y, maxw, lh, fill, attrs=""):
    """Wrapped paragraph. Returns (svg, line_count)."""
    out = []
    for i, line in enumerate(wrap(key, size, text, maxw)):
        out.append(T(key, size, line, x, y + i * lh, fill, attrs=attrs)[0])
    return "".join(out), len(out)


def label(text, x, y, fill=None, size=13, anchor="start", key="label"):
    """Tracked caps. Drawn 1.18x the stated size so it survives the ~0.69x downscale to GitHub's column."""
    return T(key, size * 1.18, text.upper(), x, y, fill or THEME.faint, anchor=anchor, track=0.28)


def d(delay):
    return f'style="animation-delay:{delay:.2f}s"'


def toks(text, key="head", ekey="head-i", fill=None, efill=None):
    """Text to styled words; *starred* spans take the emphasis face in the accent."""
    out = []
    for i, seg in enumerate(text.split("*")):
        k, f = (ekey, efill or THEME.accent) if i % 2 else (key, fill or THEME.head)
        out += [(k, w, f) for w in seg.split()]
    return out


def qwrap(tokens, size, x, y, maxw, lh, anchor="start", delay=.2, step=.05, space_key="head"):
    """Wrap styled words to maxw, revealing word by word. Returns (svg, last_baseline)."""
    sp = face(space_key).width(" ", size)
    lines, cur, w = [], [], 0.0
    for t in tokens:
        ww = face(t[0]).width(t[1], size)
        if cur and w + sp + ww > maxw:
            lines.append((cur, w))
            cur, w = [], 0.0
        w = ww if not cur else w + sp + ww
        cur.append((t, ww))
    lines.append((cur, w))
    out, k = [], 0
    for i, (ln, lw) in enumerate(lines):
        cx = x - lw / 2 if anchor == "middle" else x
        for (key, word, fill), ww in ln:
            out.append(f'<g class="word" {d(delay + k * step)}>{T(key, size, word, cx, y + i * lh, fill)[0]}</g>')
            cx += ww + sp
            k += 1
    return "".join(out), y + (len(lines) - 1) * lh


def quote_head(body, text, source, size=42, y=154, lh=52, x=64):
    """Panel headline as a sourced quote; returns how far the panel content must move down."""
    q, last = qwrap(toks(text), size, x, y, W - 2 * x, lh)
    body.append(q)
    body.append(f'<g class="fade" {d(1)}>{label(source, x, last + 40, size=12)[0]}</g>')
    return last + 40


def shift(body, head, dy):
    """Move everything appended after index `head` down by dy."""
    if dy > 0:
        body[head:] = [f'<g transform="translate(0 {dy:.0f})">'] + body[head:] + ["</g>"]
    return max(dy, 0)


def eyebrow(num, text, x, y, delay=0.1):
    """Section marker: accent number, short rule, tracked label."""
    s1, _, w = T("label-b", 13, num, x, y, THEME.accent, track=0.2)
    s2 = label(text, x + w + 34, y, THEME.dim)[0]
    rule = (f'<line x1="{x + w + 10}" y1="{y - 4.5}" x2="{x + w + 24}" y2="{y - 4.5}" '
            f'stroke="{THEME.accent}" stroke-width="1.5"/>')
    return f'<g class="up" {d(delay)}>{s1}{rule}{s2}</g>'


# ---------------------------------------------------------------- drawing helpers
def rng(seed):
    """Tiny deterministic LCG so builds are reproducible."""
    state = [seed]

    def r(lo=0.0, hi=1.0):
        state[0] = (state[0] * 1103515245 + 12345) % 2**31
        return lo + (hi - lo) * state[0] / 2**31
    return r


def squiggle(x0, x1, y, amp=2.2, period=7):
    """Wavy underline path from x0 to x1."""
    pts, x = [], x0
    while x <= x1:
        pts.append(f"{fmt(x)} {fmt(y + amp * math.sin((x - x0) / period * 2 * math.pi))}")
        x += 1.5
    return "M" + " L".join(pts)


def photo(path, w, h, scale=1.5, quality=72):
    """Centre-crop an image to w:h and return it as a data: URI for <image href>."""
    from PIL import Image                            # only builds that embed a photo need Pillow

    src = Image.open(path).convert("RGB")
    if src.width * h > src.height * w:               # too wide: trim the sides
        cw = round(src.height * w / h)
        box = ((src.width - cw) // 2, 0, (src.width - cw) // 2 + cw, src.height)
    else:                                            # too tall: trim top and bottom
        ch = round(src.width * h / w)
        box = (0, (src.height - ch) // 2, src.width, (src.height - ch) // 2 + ch)
    buf = io.BytesIO()
    src.crop(box).resize((round(w * scale), round(h * scale)), Image.LANCZOS).save(
        buf, "JPEG", quality=quality, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


# ---------------------------------------------------------------- document shell
BASE_CSS = """
.up{animation:up .9s cubic-bezier(.2,.75,.15,1) both}
.word{animation:word .8s cubic-bezier(.2,.7,.2,1) both}
@keyframes word{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
.fade{animation:fade 1s ease both}
.rise{animation:rise 1s cubic-bezier(.2,.75,.15,1) both}
.draw{animation:draw 1s cubic-bezier(.6,0,.2,1) both}
.grow{transform-box:fill-box;transform-origin:0 50%;animation:grow 1s cubic-bezier(.6,0,.2,1) both}
.growy{transform-box:fill-box;transform-origin:50% 0;animation:growy 1.2s cubic-bezier(.6,0,.2,1) both}
@keyframes up{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}
@keyframes rise{from{transform:translateY(112px)}to{transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes draw{to{stroke-dashoffset:0}}
@keyframes grow{from{transform:scaleX(0)}to{transform:none}}
@keyframes growy{from{transform:scaleY(0)}to{transform:none}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important}.draw{stroke-dashoffset:0}}
"""


def _grain():
    """Film grain tinted with the headline colour."""
    r, g, b = (int(THEME.head[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return ('<filter id="grain" x="0" y="0" width="100%" height="100%" filterUnits="userSpaceOnUse">'
            '<feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch" seed="7"/>'
            f'<feColorMatrix values="0 0 0 0 {r:.2f} 0 0 0 0 {g:.2f} 0 0 0 0 {b:.2f} .9 0 0 0 -.38"/></filter>')


def document(name, h, alt, body, css="", defs="", card=True, bg=None, grain=False):
    """Write one panel. alt is plain text (escaped here); pass "" for a decorative panel.
    card wraps the panel in a rounded, framed card; grain lifts blacks to grey, so leave it
    off for true black."""
    frame = ""
    if card:
        defs = (f'<clipPath id="card"><rect width="{W}" height="{h}" rx="{THEME.radius}"/></clipPath>'
                f'{_grain() if grain else ""}{defs}')
        noise = f'<rect width="{W}" height="{h}" filter="url(#grain)" opacity=".22"/>' if grain else ""
        body = f'<g clip-path="url(#card)"><rect width="{W}" height="{h}" fill="{bg or THEME.bg}"/>{body}{noise}</g>'
        frame = (f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="{THEME.radius}" '
                 f'fill="none" stroke="{THEME.line}"/>')
    if alt:
        a11y = f'role="img" aria-label="{html.escape(alt, quote=True)}"><title>{html.escape(alt, quote=False)}</title>'
    else:
        a11y = 'aria-hidden="true">'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" {a11y}'
           f"<style>{BASE_CSS}{css}</style><defs>{defs}</defs>{body}{frame}</svg>")
    data = svg.encode("utf-8")
    (HERE / name).write_bytes(data)                  # bytes, so Windows does not turn \n into \r\n
    _built.append(name)
    print(f"{name:22} {len(data) / 1024:7.1f} KB")


def check():
    """Post-build gate: every SVG written this run parses as XML and fits the size budget."""
    problems = []
    for name in _built:
        try:
            xml.dom.minidom.parse(str(HERE / name))
        except Exception as e:                       # expat raises several types
            problems.append(f"{name}: not well-formed XML ({e})")
        kb = (HERE / name).stat().st_size / 1024
        if kb > PANEL_MAX_KB:
            problems.append(f"{name}: {kb:.0f} KB is over the {PANEL_MAX_KB} KB panel budget")
    assets = [p for p in HERE.iterdir() if p.suffix.lower() in (".svg", ".jpg", ".jpeg", ".png", ".webp", ".gif")]
    total = sum(p.stat().st_size for p in assets) / 1024 / 1024
    if total > TOTAL_MAX_MB:
        problems.append(f"assets total {total:.1f} MB, over the {TOTAL_MAX_MB} MB budget")
    print(f"{'total':22} {total * 1024:7.1f} KB in {len(assets)} files")
    if problems:
        raise SystemExit("check failed:\n  " + "\n  ".join(problems))


def run(panels, argv):
    """Build the named panels (all of them when argv is empty), then check()."""
    names = argv or list(panels)
    unknown = [n for n in names if n not in panels]
    if unknown:
        raise SystemExit(f"unknown panel(s): {', '.join(unknown)}. Known: {', '.join(panels)}")
    for n in names:
        panels[n]()
    check()
