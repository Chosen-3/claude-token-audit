"""README graphics for claude-token-audit, built with the premium-readme skill.

readme_kit.py sits beside this file, copied unchanged from the skill. Everything that makes
these panels look like this project lives here.

Design brief, with the source of each decision:
- Palette: the report's own dark theme in token_audit/template.html
  (`@media (prefers-color-scheme: dark)`): --surface #1a1a19 (BG), --panel #232321 (SURFACE),
  --line #383835 (LINE), --text #f0efec (HEAD), --text-2 #c3c2b7 (DIM), --muted #9c9a92 (FAINT),
  --bar #3987e5 (ACCENT, the one accent), --track #2c2c2a (TRACK).
- Typefaces: the report sets text in "Segoe UI" and code in Consolas / "Cascadia Mono".
  Segoe UI is not on Google Fonts, so text uses Open Sans, the closest match there.
  Cascadia Mono is on Google Fonts and is used as is.
- Motif: the plugin icon (.claude-plugin/icon.png) is four descending bars, and the report is
  bar charts plus a ranked list of trims. The panels draw bars. No photo, no hero image.
- Voice: the report's plain English ("Where your Claude Code tokens go", "The short version").
- Signature panel: pileup(). Every step re-sends the start-up load and the whole conversation,
  which is the report's first finding ("Claude re-reads everything on every step").
- Figures: only the ones README.md states for one real month (about 78,000 calls). Trim titles
  and effort labels are copied from token_audit/report.py trims().
- No quotes. No product clip: the report is a static page, and docs/*.png already show it.

    py -m pip install fonttools brotli uharfbuzz pillow          (Python 3.10+)
    python .github/readme/build.py              # every panel, then the checks
    python .github/readme/build.py hero         # only the named panels
"""

import sys
from pathlib import Path

from readme_kit import T, Theme, d, document, eyebrow, face, label, para, run, runs, setup, toks

HERE = Path(__file__).resolve().parent

# ================================================================ 1. the project
NAME = "claude-token-audit"
KIND = "Claude Code token audit"
HEADLINE = "See where your Claude Code tokens go and *what to cut first*"
TAGLINE = ("It reads the session logs already on your computer and ranks the changes "
           "that would save you the most tokens.")
FLOW_LABEL = "How it works"
STAGES = [
    ("~/.claude", "Read",
     "Reads your session logs and the setup that loads before you type. Nothing leaves your computer."),
    ("scan.py", "Count",
     "Counts model calls, the start-up load, helper agents, models, cache rebuilds and unused add-ons."),
    ("routing.py", "Route",
     "Replays each session’s first prompt against your routes file and checks what the session used."),
    ("ccusage", "Price",
     "Adds dollar figures at API list price when Node.js is installed. Leave it out with --no-ccusage."),
    ("report.py", "Rank",
     "Sorts the changes by how much they save and writes REPORT.html, PROMPT.md and scan.json."),
]
# trims() in token_audit/report.py: (title, effort). The bar lengths are illustrative.
TRIMS = [
    ("Make Sonnet the default for helpers", "one setting"),
    ("Shrink the start-up load", "an hour"),
    ("Cut cache rebuilds", "a habit"),
    ("Ask for shorter replies", "five minutes"),
]
ICON_BARS = [1, .70, .40, .19]          # bar heights in .claude-plugin/icon.png: 470, 330, 190, 90 px
ICON_ALPHA = [1, .82, .66, .5]          # the icon's bars fade the same way
MONTH = "One real month, ~78,000 calls"  # README.md, "What usually helps most"
STATS = [("~57%", "of all tokens were the start-up load, sent again with each step."),
         ("~14%", "of the cost was Claude’s replies, which most token-saving tips go after.")]
FOOT = "MIT License"

# ================================================================ 2. the look
BG = "#1a1a19"
SURFACE = "#232321"
LINE = "#383835"
HEAD = "#f0efec"
DIM = "#c3c2b7"
FAINT = "#9c9a92"
ACCENT = "#3987e5"
TRACK = "#2c2c2a"

FAMILIES = {
    "Open Sans": "Open+Sans:ital,wdth,wght@0,75..100,300..800;1,75..100,300..800",
    "Cascadia Mono": "Cascadia+Mono:wght@200..700",
}
FACES = {
    "head": ("Open Sans", "normal", {"wght": 700, "wdth": 100}),
    "head-i": ("Open Sans", "normal", {"wght": 700, "wdth": 100}),   # the report has no italic: emphasis is colour
    "body": ("Open Sans", "normal", {"wght": 400, "wdth": 100}),
    "body-b": ("Open Sans", "normal", {"wght": 600, "wdth": 100}),
    "label": ("Cascadia Mono", "normal", {"wght": 400}),
    "label-b": ("Cascadia Mono", "normal", {"wght": 700}),
}
SUBSETS = {}

W = 1280
X = 64


def configure():
    """Refuse to build until sections 1 and 2 are filled in from the target repo."""
    blank = [n for n in ("NAME", "KIND", "HEADLINE", "TAGLINE", "FLOW_LABEL", "STAGES", "FOOT",
                         "BG", "SURFACE", "LINE", "HEAD", "DIM", "FAINT", "ACCENT", "FAMILIES", "FACES")
             if not globals()[n]]
    if blank:
        raise SystemExit("build.py is not filled in yet: " + ", ".join(blank) + ".")
    if not 3 <= len(STAGES) <= 6:
        raise SystemExit(f"STAGES has {len(STAGES)} entries; the flow panel takes 3 to 6.")
    setup(HERE, Theme(bg=BG, line=LINE, head=HEAD, dim=DIM, faint=FAINT, accent=ACCENT, width=W),
          FACES, FAMILIES, SUBSETS)


def plain(text):
    return text.replace("*", "")


def mono(text, x, y, fill, size=13.0, anchor="start", key="label"):
    """Mono text kept in its own case (paths and file names), at the same 1.18x as label()."""
    return T(key, size * 1.18, text, x, y, fill, anchor=anchor)[0]


def mark(x, y, h, fill=ACCENT):
    """The plugin icon's four descending bars, bottom-aligned at y."""
    bw, gap = h * .26, h * .12
    out = []
    for i, (frac, alpha) in enumerate(zip(ICON_BARS, ICON_ALPHA, strict=True)):
        bh = h * frac
        out.append(f'<rect x="{x + i * (bw + gap):.1f}" y="{y - bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" '
                   f'rx="{bw * .2:.1f}" fill="{fill}" fill-opacity="{alpha}"/>')
    return "".join(out)


# ================================================================ 3. panels
def hero():
    """Left: name, headline, tagline. Right: the report's ranked trims, drawn as the icon's bars."""
    split = 724
    colw = split - X - 36

    def lines_at(size):
        out, cur, w = [], [], 0.0
        for key, word, fill in toks(HEADLINE):
            ww = face(key).width(word + " ", size)
            if cur and w + ww > colw:
                out.append(cur)
                cur, w = [], 0.0
            cur.append((key, word + " ", fill))
            w += ww
        return out + [cur]

    size = 64
    while len(lines_at(size)) > 3 and size > 40:
        size -= 2
    lines = lines_at(size)
    lh = size * 1.12
    base = [168 + size + i * lh for i in range(len(lines))]

    body, defs = [], []
    name = T("label-b", 17 * 1.18, NAME, X + 56, 92, HEAD)[0]
    body.append(f'<g class="fade" {d(.15)}>{mark(X, 94, 30)}{name}{label(KIND, X + 2, 134, size=11)[0]}</g>')
    for i, (parts, y) in enumerate(zip(lines, base, strict=True)):
        defs.append(f'<clipPath id="ln{i}"><rect x="0" y="{y - size:.0f}" width="{split}" height="{size * 1.3:.0f}"/></clipPath>')
        body.append(f'<g clip-path="url(#ln{i})"><g class="rise" {d(.4 + i * .13)}>{runs(parts, size, X, y)[0]}</g></g>')
    ty = base[-1] + 64
    tag, n = para("body", 21, TAGLINE, X, ty, colw, 32, DIM)
    body.append(f'<g class="up" {d(1.1)}>{tag}</g>')
    h = round(ty + (n - 1) * 32 + 72)

    # the ranked-trims card
    cx0, cx1, cy0 = split + 8, W - X, 64
    cw, ch = cx1 - cx0, h - 2 * cy0
    card = [f'<rect x="{cx0}" y="{cy0}" width="{cw}" height="{ch}" rx="16" fill="{SURFACE}" stroke="{LINE}"/>',
            label("Ranked trims", cx0 + 28, cy0 + 46, size=11)[0],
            label("Example", cx1 - 28, cy0 + 46, size=10, anchor="end", fill=ACCENT)[0],
            f'<line x1="{cx0 + 28}" y1="{cy0 + 66.5}" x2="{cx1 - 28}" y2="{cy0 + 66.5}" stroke="{LINE}"/>']
    body.append(f'<g class="up" {d(.6)}>{"".join(card)}</g>')
    top = cy0 + 104
    pitch = (ch - 104 - 60) / (len(TRIMS) - 1)       # last bar ends ~32 px above the card's bottom edge
    bx, bw = cx0 + 28, cw - 56 - 128                 # the effort label sits right of the bar
    for i, ((title, effort), frac, alpha) in enumerate(zip(TRIMS, ICON_BARS, ICON_ALPHA, strict=True)):
        y = top + i * pitch
        row = (T("label-b", 13 * 1.18, f"{i + 1:02d}", bx, y, ACCENT)[0]
               + T("body-b", 17, title, bx + 40, y, HEAD)[0]
               + label(effort, cx1 - 28, y + 27, size=9.5, anchor="end")[0])
        body.append(f'<g class="up" {d(.8 + i * .12)}>{row}</g>')
        body.append(f'<rect x="{bx}" y="{y + 18}" width="{bw}" height="10" rx="5" fill="{TRACK}"/>')
        body.append(f'<rect class="grow" {d(1.1 + i * .15)} x="{bx}" y="{y + 18}" width="{bw * frac:.1f}" height="10" '
                    f'rx="5" fill="{ACCENT}" fill-opacity="{alpha}"/>')

    alt = (f"{NAME}. {plain(HEADLINE)}. {TAGLINE} Example of the ranked trims: "
           + "; ".join(f"{i + 1}. {t} ({e})" for i, (t, e) in enumerate(TRIMS)) + ".")
    document("hero.svg", h, alt, "".join(body), "", "".join(defs))


def pileup():
    """Signature panel: each step re-sends the start-up load and the whole conversation so far."""
    steps, pitch, bh = 6, 46, 24
    top, lx, bx = 222, X, X + 104
    start, grow, new = 168, 76, 26
    seg_gap = 3
    body = [eyebrow("01", "Where the tokens go", X, 84)]
    words = toks("Claude re-reads everything *on every step*")
    head, _ = runs([(k, w + (" " if i < len(words) - 1 else ""), f) for i, (k, w, f) in enumerate(words)], 44, X, 154)
    body.append(f'<g class="up" {d(.25)}>{head}</g>')
    for i in range(steps):
        y = top + i * pitch
        conv = i * grow
        parts = [f'<rect x="{bx}" y="{y}" width="{start}" height="{bh}" rx="4" fill="{ACCENT}"/>']
        x = bx + start + seg_gap
        if conv:
            parts.append(f'<rect x="{x}" y="{y}" width="{conv - seg_gap}" height="{bh}" rx="4" fill="{FAINT}" fill-opacity=".42"/>')
            x += conv
        parts.append(f'<rect x="{x}" y="{y}" width="{new}" height="{bh}" rx="4" fill="{HEAD}"/>')
        body.append(f'<g class="fade" {d(.5 + i * .16)}>{label(f"Step {i + 1}", lx, y + 18, size=10.5)[0]}</g>')
        body.append(f'<g class="grow" {d(.55 + i * .16)}>{"".join(parts)}</g>')
    ly = top + steps * pitch + 36
    x = bx
    legend = []
    for fill, op, text in ((ACCENT, 1, "Start-up load"), (FAINT, .42, "Conversation so far"), (HEAD, 1, "New work")):
        legend.append(f'<rect x="{x}" y="{ly - 13}" width="16" height="16" rx="3" fill="{fill}" fill-opacity="{op}"/>')
        svg, _, w = T("body", 16, text, x + 26, ly, DIM)
        legend.append(svg)
        x += 26 + w + 36
    body.append(f'<g class="fade" {d(1.6)}>{"".join(legend)}</g>')

    rx0 = 848
    body.append(f'<line x1="{rx0 - 40}.5" y1="{top - 6}" x2="{rx0 - 40}.5" y2="{ly + 6}" stroke="{LINE}" class="fade" {d(.8)}/>')
    body.append(f'<g class="fade" {d(.9)}>{label(MONTH, rx0, top + 12, size=10.5)[0]}</g>')
    sy = top + 92
    for i, (num, text) in enumerate(STATS):
        fill = ACCENT if i == 0 else HEAD
        stat = T("head", 60, num, rx0, sy, fill)[0]
        blurb, n = para("body", 17, text, rx0, sy + 38, W - X - rx0, 26, DIM)
        body.append(f'<g class="up" {d(1.1 + i * .25)}>{stat}{blurb}</g>')
        sy += 38 + n * 26 + 78
    h = max(ly, sy - 78) + 56

    alt = ("Where the tokens go. Claude re-reads everything on every step. Diagram: six steps, each one sending the "
           "start-up load and the conversation so far again, plus a little new work, so every bar is longer than the "
           f"last. {MONTH}: " + " ".join(f"{num} {text}" for num, text in STATS))
    document("pileup.svg", round(h), alt, "".join(body))


def flow():
    """The real pipeline as a row of cards on a rail, with a pulse travelling stage to stage."""
    n, gap, top = len(STAGES), 16, 136
    cw = (W - 2 * X - gap * (n - 1)) / n
    tsize = 30
    blurbs = [para("body", 16.5, blurb, 0, 0, cw - 48, 25, DIM) for _, _, blurb in STAGES]
    ch = 150 + max(lines for _, lines in blurbs) * 25
    rail_y = top + ch + 44
    span = W - 2 * X
    css = [".pulse{animation:pulse 8s linear 1.2s infinite}"
           f"@keyframes pulse{{from{{transform:translateX(0)}}to{{transform:translateX({span}px)}}}}"
           "@media (prefers-reduced-motion:reduce){.pulse{display:none}}"]
    body = [eyebrow("02", FLOW_LABEL, X, 84),
            f'<line class="grow" {d(.4)} x1="{X}" y1="{rail_y}" x2="{W - X}" y2="{rail_y}" stroke="{LINE}"/>']
    for i, (tag, title, _) in enumerate(STAGES):
        x = X + i * (cw + gap)
        cx, dl = x + cw / 2, .4 + i * .14
        at = (cx - X) / span * 100
        css.append(f"@keyframes lit{i}{{0%,{max(at - 6, 0):.1f}%{{opacity:0}}{at:.1f}%{{opacity:1}}"
                   f"{min(at + 16, 99):.1f}%,100%{{opacity:0}}}}.lit{i}{{animation:lit{i} 8s linear 1.2s infinite;opacity:0}}")
        card = [f'<rect x="{x:.1f}" y="{top}" width="{cw:.1f}" height="{ch}" rx="14" fill="{SURFACE}" stroke="{LINE}"/>',
                f'<rect class="lit{i}" x="{x:.1f}" y="{top}" width="{cw:.1f}" height="{ch}" rx="14" fill="{ACCENT}" '
                f'fill-opacity=".07" stroke="{ACCENT}" stroke-opacity=".8"/>',
                T("label-b", 14, f"{i + 1:02d}", x + 24, top + 44, ACCENT, track=.1)[0],
                mono(tag, x + cw - 24, top + 44, FAINT, size=11.5, anchor="end"),
                T("head", tsize, title, x + 24, top + 100, HEAD)[0],
                f'<g transform="translate({x + 24:.1f} {top + 136})">{blurbs[i][0]}</g>']
        body.append(f'<g class="up" {d(dl)}>{"".join(card)}</g>')
        body.append(f'<circle cx="{cx:.1f}" cy="{rail_y}" r="4" fill="{BG}" stroke="{DIM}" stroke-width="1.5" class="fade" {d(dl)}/>')
    body.append(f'<g class="pulse"><circle cx="{X}" cy="{rail_y}" r="14" fill="{ACCENT}" opacity=".18"/>'
                f'<circle cx="{X}" cy="{rail_y}" r="4.5" fill="{ACCENT}"/></g>')
    alt = f"{FLOW_LABEL}: " + "; ".join(f"{i + 1}. {title} ({tag}): {blurb}" for i, (tag, title, blurb) in enumerate(STAGES))
    document("flow.svg", rail_y + 56, alt, "".join(body), "\n".join(css))


def footer():
    body = [f'<line x1="{X}" y1="40.5" x2="{W - X}" y2="40.5" stroke="{LINE}" class="grow" {d(.2)}/>',
            f'<g class="fade" {d(.5)}>{mark(X, 92, 24)}{T("label-b", 17 * 1.18, NAME, X + 46, 90, HEAD)[0]}'
            f'{label(FOOT, W - X, 88, size=11.5, anchor="end")[0]}</g>']
    document("footer.svg", 128, f"{NAME}. {FOOT}.", "".join(body))


PANELS = {
    "hero": hero,
    "pileup": pileup,
    "flow": flow,
    "footer": footer,
}

if __name__ == "__main__":
    configure()
    run(PANELS, sys.argv[1:])
