"""README graphics for claude-token-audit, built with the premium-readme skill.

readme_kit.py sits beside this file, copied unchanged from the skill. Everything that makes
these panels look like this project lives here.

Design brief, with the source of each decision:
- Palette: the report's own tokens in token_audit/template.html. Light is its `:root`
  (the report's default), dark is its `@media (prefers-color-scheme: dark)` block. Both are in
  PALETTES below, token for token, and every panel is built in both.
- Typefaces: the report sets text in "Segoe UI" and code in Consolas / "Cascadia Mono".
  Segoe UI is not on Google Fonts, so text uses Open Sans, the closest match there.
  Cascadia Mono is on Google Fonts and is used as is, only for file names, in their own case.
  Labels are sentence case, as in the report: no tracked capitals, no numbered eyebrows.
- Motif: the plugin icon (.claude-plugin/icon.png) is four descending bars, and the report is
  bar charts plus a ranked list. No photo, no hero image.
- Voice: the report's plain English ("Where your Claude Code tokens go", "The short version").
- Signature panel: pileup(). Every step re-sends the start-up load and the whole conversation,
  which is the report's first finding ("Claude re-reads everything on every step"). Each step's
  new work becomes part of the next step's history, and the blocks are sized so the start-up
  share of the drawing equals the ~57% that STATS states.
- Figures: only the ones README.md states for one real month (about 78,000 calls). The hero's
  ranked rows are copied from the demo report that docs/report-trims.png shows
  (tests/fixture.py build_demo, then token_audit/report.py trims()); keep the two in step.
- Motion: text is drawn from the first frame, so a frozen or background tab still shows the
  whole panel. The hero's mark grows once; the pileup is the one loop, and its loop starts from
  the finished picture. Reduced motion shows the finished picture with nothing moving.
- Widths: GitHub shows the README column at about 838 px on desktop and 324 px on a phone.
  Each panel is built at 1280 (desktop) and 640 (narrow, picked by the README's
  `<picture>` below 600 px) so its words stay readable on both.
- No quotes. No product clip: report tools show their report as stills (docs/*.png).
- Maker: the footer carries the Chosen Systems lockup as chosen-systems.net draws it: the red brush
  character from the site's favicon.svg (BRUSH_D) and "Chosen Systems" in Newsreader italic 500,
  optical size 60, tracking -0.02 em (the site's #wordmark). The licence moves to the line under it.

    py -m pip install fonttools brotli uharfbuzz pillow          (Python 3.10+)
    python .github/readme/build.py              # every panel in every variant, then the checks
    python .github/readme/build.py hero         # only the named panels
"""

import sys
from pathlib import Path

from readme_kit import T, Theme, check, d, document, face, para, runs, setup, toks

HERE = Path(__file__).resolve().parent

# ================================================================ 1. the project
NAME = "claude-token-audit"
HEADLINE = "See where your Claude Code tokens go and *what to cut first*"
TAGLINE = ("It reads the session logs already on your computer and ranks the changes "
           "that would save you the most tokens.")
PILE_HEAD = "Claude re-reads everything *on every step*"
FLOW_HEAD = "From your logs to *a ranked list*"
FLOW_LABEL = "How it works"
# (file or folder, stage, what it does in a few words, optional stage)
STAGES = [
    ("~/.claude", "Read", "Your logs and setup, read only", False),
    ("scan.py", "Count", "Calls, start-up load, agents and models", False),
    ("routing.py", "Route", "First prompts against your routes", False),
    ("ccusage", "Price", "Dollar figures, when Node.js is there", True),
    ("report.py", "Rank", "Changes ranked by what they save", False),
]
# The demo report's ranked list (docs/report-trims.png): (rank, title, size, effort).
TRIMS_TITLE, TRIMS_NOTE = "Ranked changes", "Demo report"
TRIMS = [
    (1, "Make Sonnet the default for helpers", "up to about $45 a month", "one setting"),
    (2, "Shrink the start-up load", "about 6% of all tokens per 10k cut", "an hour"),
    (3, "Use Sonnet for routine work", "about $41 a month if half moves", "a habit"),
    (7, "Ask for shorter replies", "about 1% to 4%", "five minutes"),
]
ICON_BARS = [1, .70, .40, .19]          # bar heights in .claude-plugin/icon.png: 470, 330, 190, 90 px
ICON_ALPHA = [1, .82, .66, .5]          # the icon's bars fade the same way
MONTH = "One real month, about 78,000 calls"  # README.md, "What usually helps most"
STATS = [("~57%", "of all tokens were the start-up load, sent again with each step."),
         ("~14%", "of the cost was Claude’s replies, which most token-saving tips go after.")]
STEPS = 6
# Six steps hold 15 history blocks and 6 new-work blocks (21 in all). A start-up bar of 4.64
# blocks makes the start-up share 6 x 4.64 / (6 x 4.64 + 21) = 57%, the first figure in STATS.
START_BLOCKS = 4.64
MAKER_LEAD, MAKER = "Made by", "Chosen Systems"

# ================================================================ 2. the look
PALETTES = {
    "dark": {"BG": "#1a1a19", "SURFACE": "#232321", "LINE": "#383835", "HEAD": "#f0efec",
             "DIM": "#c3c2b7", "FAINT": "#9c9a92", "ACCENT": "#3987e5"},
    "light": {"BG": "#fcfcfb", "SURFACE": "#f4f3f0", "LINE": "#e2e0da", "HEAD": "#0b0b0b",
              "DIM": "#52514e", "FAINT": "#75736e", "ACCENT": "#2a78d6"},
}
# (file suffix, palette, width). The README's <picture> picks one per theme and width.
VARIANTS = [("", "dark", 1280), ("-light", "light", 1280),
            ("-narrow", "dark", 640), ("-narrow-light", "light", 640)]

FAMILIES = {
    "Open Sans": "Open+Sans:ital,wdth,wght@0,75..100,300..800;1,75..100,300..800",
    "Cascadia Mono": "Cascadia+Mono:wght@200..700",
    "Newsreader": "Newsreader:ital,opsz,wght@1,6..72,200..800",
}
FACES = {
    "head": ("Open Sans", "normal", {"wght": 700, "wdth": 100}),
    "head-i": ("Open Sans", "normal", {"wght": 700, "wdth": 100}),   # the report has no italic: emphasis is colour
    "body": ("Open Sans", "normal", {"wght": 400, "wdth": 100}),
    "body-b": ("Open Sans", "normal", {"wght": 600, "wdth": 100}),
    "label": ("Cascadia Mono", "normal", {"wght": 400}),
    "label-b": ("Cascadia Mono", "normal", {"wght": 700}),
    "maker": ("Newsreader", "italic", {"wght": 500, "opsz": 60}),   # chosen-systems.net #wordmark
}
SUBSETS = {}

# The red brush character from chosen-systems.net/favicon.svg, without its dark tile. Box: x 0..194, y -1..277.
BRUSH_RED, BRUSH_BOX = "#c8281e", (0, -1, 194, 278)
BRUSH_D = "M148.5 89.7Q156.5 89.7 158.8 93.1Q159.9 97.7 159.9 98.8Q158.8 100 154.8 105.1Q150.8 110.2 148.5 111.3Q146.3 112.4 142.9 115.3Q139.5 118.1 136.1 119.2Q132.7 120.4 123 129.4Q113.4 138.5 111.1 144.2L104.3 153.2Q100.9 160.1 95.8 168Q90.7 175.9 90.7 177.1Q90.7 179.3 93 179.3Q96.4 178.2 100.9 177.1Q106.6 174.8 114 170.3Q121.3 165.7 124.7 164.6Q125.9 163.5 125.9 156.6Q127 147.6 129.3 139.6Q131.5 131.7 136.1 129.4Q139.5 127.2 141.7 129.4Q146.3 130.6 147.4 130.6Q150.8 130.6 154.2 138.5Q155.4 145.3 156.5 147Q157.6 148.7 157.6 151.5Q157.6 154.4 156.5 156.6Q156.5 157.8 152 162.3Q147.4 166.9 146.3 168Q140.6 172.5 140 173.1Q139.5 173.7 140.6 184.4Q141.7 195.2 141.7 199.7V203.1L147.4 205.4Q155.4 209.9 155.4 213.3Q155.4 217.9 147.4 229.2Q144 233.8 141.7 237.7Q139.5 241.7 136.1 244Q127 251.9 128.1 254.2Q128.1 254.2 129.8 254.2Q131.5 254.2 138.3 253Q156.5 249.6 167.8 251.9Q170.1 253 171.8 253.6Q173.5 254.2 173.5 257.6Q174.6 259.8 172.4 262.1Q170.1 264.4 167.8 266.6Q157.6 271.2 154.2 272.3Q150.8 273.4 148.5 275.1Q146.3 276.9 145.1 275.1Q144 273.4 146.3 271.2Q148.5 268.9 148 268.3Q147.4 267.8 140 268.9Q132.7 270 125.9 270H117.9L113.4 267.8Q111.1 266.6 109.4 262.7Q107.7 258.7 108.9 251.9Q108.9 248.5 108.3 246.2Q107.7 244 104.3 244Q103.2 244 96.4 239.4Q89.6 234.9 89.6 232.6Q88.4 224.7 93 221.3Q98.7 214.5 112.3 209.9Q120.2 206.5 121.3 206Q122.5 205.4 122.5 204.3Q124.7 202 124.7 191.8V181.6L122.5 182.7Q120.2 182.7 111.1 185Q94.1 191.8 88.4 188.4Q85 187.3 82.2 182.2Q79.4 177.1 79.4 173.7Q81.6 160.1 111.1 129.4Q121.3 118.1 127 110.2Q131.5 104.5 132.7 103.4Q134.9 102.2 134.9 101.1Q134.9 100 132.7 100Q131.5 100 125.9 101.1Q96.4 112.4 88.4 118.1Q71.4 127.2 65.8 129.4Q49.9 141.9 36.3 145.3Q21.5 148.7 9.1 140.8Q5.7 138.5 2.8 135.7Q0 132.8 0 131.7Q0 131.7 0.6 131.7Q1.1 131.7 2.3 131.7Q3.4 131.7 4.5 131.7Q5.7 131.7 9.1 131.7Q17 132.8 22.1 132.3Q27.2 131.7 52.2 121.5Q82.8 112.4 120.2 97.7Q125.9 93.1 133.2 91.4Q140.6 89.7 148.5 89.7ZM138.3 137.4Q138.3 141.9 138.3 147.6Q138.3 153.2 138.9 153.8Q139.5 154.4 141.7 151Q144 148.7 145.1 148.1Q146.3 147.6 146.3 144.2Q146.3 138.5 143.4 136.8Q140.6 135.1 140 135.7Q139.5 136.2 138.3 137.4ZM124.7 214.5Q122.5 212.2 121.3 212.2Q117.9 213.3 108.3 216.8Q98.7 220.2 97.5 221.3Q94.1 223.6 96.4 225.8Q97.5 228.1 103.2 232.1Q108.9 236 111.1 236Q119.1 234.9 121.3 232.6Q122.5 230.4 123.6 223Q124.7 215.6 124.7 214.5ZM55.6 56.9Q56.7 59.1 55.6 62.5Q54.4 73.9 55.6 79.5Q56.7 81.8 60.1 82.9Q64.6 85.2 73.1 84.1Q81.6 82.9 102.1 75Q125.9 67.1 134.9 67.1Q137.2 67.1 137.8 67.1Q138.3 67.1 138.3 69.3Q138.3 70.5 137.2 71Q136.1 71.6 132.7 73.9Q129.3 75 124.2 78.4Q119.1 81.8 117.9 81.8Q117.9 81.8 108.9 85.2L98.7 89.7L93 92Q89.6 93.1 79.4 97.7Q68 98.8 56.7 95.4Q47.6 92 44.2 84.1Q42 80.7 42 72.7Q42 64.8 44.2 58Q46.5 51.2 47.1 48.9Q47.6 46.7 48.8 46.7Q49.9 46.7 52.7 50.6Q55.6 54.6 55.6 56.9ZM167.8 0.2Q184.8 -1 188.2 5.8Q193.9 12.6 182.6 25.1Q167.8 42.1 158.8 51.2Q156.5 53.5 148.5 59.7Q140.6 65.9 139.5 65.9Q138.3 65.9 140.6 61.4Q158.8 42.1 164.4 35.3Q164.4 31.9 170.7 22.8Q176.9 13.8 177.5 10.4Q178 7 176.9 5.8Q174.6 4.7 170.7 4.7Q166.7 4.7 163.3 7Q155.4 9.2 142.3 18.3Q129.3 27.4 128.1 30.8Q128.1 31.9 126.4 35.3Q124.7 38.7 124.7 42.1Q124.7 45.5 117.9 48.9Q110 52.3 104.3 46.7Q103.2 45.5 100.9 44.4Q98.7 43.3 95.3 39.3Q91.9 35.3 89.6 30.8Q88.4 27.4 88.4 20Q88.4 12.6 89.6 12.6Q90.7 12.6 94.7 14.3Q98.7 16 104.3 21.7Q110 27.4 111.1 27.4Q116.8 27.4 148.5 8.1Q158.8 0.2 167.8 0.2Z"

# Set by use() for each variant.
BG = SURFACE = LINE = HEAD = DIM = FAINT = ACCENT = ""
W, X, SUF, NARROW = 1280, 64, "", False


def configure():
    """Refuse to build until sections 1 and 2 are filled in from the target repo."""
    blank = [n for n in ("NAME", "HEADLINE", "TAGLINE", "PILE_HEAD", "FLOW_HEAD", "STAGES", "TRIMS", "MAKER",
                         "FAMILIES", "FACES") if not globals()[n]]
    blank += [f"PALETTES[{p}][{k}]" for p, pal in PALETTES.items() for k, v in pal.items() if not v]
    if blank:
        raise SystemExit("build.py is not filled in yet: " + ", ".join(blank) + ".")
    if not 3 <= len(STAGES) <= 6:
        raise SystemExit(f"STAGES has {len(STAGES)} entries; the flow panel takes 3 to 6.")
    history, new = STEPS * (STEPS - 1) / 2, STEPS      # blocks over all steps: 0+1+...+5 history, one new each
    share = STEPS * START_BLOCKS / (STEPS * START_BLOCKS + history + new)
    stated = int(STATS[0][0].strip("~%"))
    if round(share * 100) != stated:
        raise SystemExit(f"pileup draws a {share:.1%} start-up share but STATS says ~{stated}%; fix START_BLOCKS.")


def use(suffix, palette, width):
    """Bind the globals and the kit to one variant."""
    global W, X, SUF, NARROW
    globals().update(PALETTES[palette])
    W, SUF, NARROW = width, suffix, width < 900
    X = 40 if NARROW else 64
    setup(HERE, Theme(bg=BG, line=LINE, head=HEAD, dim=DIM, faint=FAINT, accent=ACCENT, width=W,
                      radius=16 if NARROW else 20), FACES, FAMILIES, SUBSETS)


def plain(text):
    return text.replace("*", "")


def fit(key, size, text, maxw, where):
    """Stop the build when a line would run past its box."""
    w = face(key).width(text, size)
    if w > maxw:
        raise SystemExit(f"{where}{SUF}: {text!r} is {w:.0f} px wide at {size}px, over its {maxw:.0f} px box.")
    return w


def head_lines(text, size, maxw):
    """Split a headline with *emphasis* into lines of (face, word, fill) runs."""
    out, cur, w = [], [], 0.0
    for key, word, fill in toks(text):
        ww = face(key).width(word + " ", size)
        if cur and w + ww > maxw:
            out.append(cur)
            cur, w = [], 0.0
        cur.append((key, word + " ", fill))
        w += ww
    return out + [cur]


def headline(text, size, x, y, maxw, lh=1.12):
    """Static headline (drawn from the first frame). Returns (svg, baseline of the last line)."""
    lines = head_lines(text, size, maxw)
    svg = "".join(runs(parts, size, x, y + i * size * lh)[0] for i, parts in enumerate(lines))
    return svg, y + (len(lines) - 1) * size * lh


def mark(x, y, h, fill=None, grow=False):
    """The plugin icon's four descending bars, bottom-aligned at y."""
    bw, gap = h * .26, h * .12
    out = []
    for i, (frac, alpha) in enumerate(zip(ICON_BARS, ICON_ALPHA, strict=True)):
        bh = h * frac
        cls = f' class="barup" {d(.15 + i * .1)}' if grow else ""
        out.append(f'<rect{cls} x="{x + i * (bw + gap):.1f}" y="{y - bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" '
                   f'rx="{bw * .2:.1f}" fill="{fill or ACCENT}" fill-opacity="{alpha}"/>')
    return "".join(out)


BAR_UP = (".barup{transform-box:fill-box;transform-origin:50% 100%;"
          "animation:growy .8s cubic-bezier(.2,.75,.15,1) both}")


# ================================================================ 3. panels
def hero():
    """Name, headline and tagline, then the demo report's ranked list as a card (beside or below)."""
    s = {"name": 24 if NARROW else 20, "head": 46 if NARROW else 64, "tag": 22 if NARROW else 21,
         "tag_lh": 33 if NARROW else 32, "card_t": 20 if NARROW else 16, "row_t": 22 if NARROW else 18,
         "row_s": 20 if NARROW else 15, "num": 20 if NARROW else 15, "row_gap": 30 if NARROW else 25}
    colw = W - 2 * X if NARROW else 724 - X - 36
    body = [mark(X, 96, 34 if NARROW else 30, grow=True),
            T("label-b", s["name"], NAME, X + (62 if NARROW else 56), 94, HEAD)[0]]
    head, last = headline(HEADLINE, s["head"], X, 140 + s["head"], colw)
    body.append(head)
    tag, n = para("body", s["tag"], TAGLINE, X, last + (54 if NARROW else 60), colw, s["tag_lh"], DIM)
    body.append(tag)
    text_bottom = last + (54 if NARROW else 60) + (n - 1) * s["tag_lh"]

    # the ranked-changes card
    row_h = s["row_t"] + s["row_gap"] + s["row_s"] + (34 if NARROW else 30)
    if NARROW:
        cx0, cx1, cy0 = X, W - X, text_bottom + 56
        ch = 72 + len(TRIMS) * row_h + 12
        h = cy0 + ch + 40
    else:
        h = round(text_bottom + 72)
        cx0, cx1, cy0 = 732, W - X, 64
        ch = h - 2 * cy0
    pad = 24 if NARROW else 28
    body.append(f'<rect x="{cx0}" y="{cy0}" width="{cx1 - cx0}" height="{ch}" rx="16" fill="{SURFACE}" stroke="{LINE}"/>')
    body.append(T("body-b", s["card_t"], TRIMS_TITLE, cx0 + pad, cy0 + 44, DIM)[0])
    body.append(T("body", s["card_t"] - 1, TRIMS_NOTE, cx1 - pad, cy0 + 44, FAINT, anchor="end")[0])
    body.append(f'<line x1="{cx0 + pad}" y1="{cy0 + 64.5}" x2="{cx1 - pad}" y2="{cy0 + 64.5}" stroke="{LINE}"/>')
    rows_top, rows_h = cy0 + 64, ch - 64
    pitch = rows_h / len(TRIMS)
    nx, tx = cx0 + pad, cx0 + pad + (44 if NARROW else 36)
    inner = cx1 - pad - tx
    for i, (rank, title, size, effort) in enumerate(TRIMS):
        y = rows_top + i * pitch + (pitch - s["row_gap"] - s["row_t"] * .2) / 2 + s["row_t"] * .4
        fit("body-b", s["row_t"], title, inner, "hero title")
        ew = fit("body", s["row_s"], effort, inner, "hero effort")
        fit("body", s["row_s"], size, inner - ew - 20, "hero size")
        body.append(T("label-b", s["num"], str(rank), nx, y, ACCENT)[0])
        body.append(T("body-b", s["row_t"], title, tx, y, HEAD)[0])
        body.append(T("body", s["row_s"], size, tx, y + s["row_gap"], DIM)[0])
        body.append(T("body", s["row_s"], effort, cx1 - pad, y + s["row_gap"], FAINT, anchor="end")[0])
        if i < len(TRIMS) - 1:
            ly = rows_top + (i + 1) * pitch + .5
            body.append(f'<line x1="{tx}" y1="{ly:.1f}" x2="{cx1 - pad}" y2="{ly:.1f}" stroke="{LINE}" stroke-opacity=".6"/>')

    alt = (f"{NAME}. {plain(HEADLINE)}. {TAGLINE} {TRIMS_TITLE}, from the demo report: "
           + "; ".join(f"{r}. {t}, {sz}, {e}" for r, t, sz, e in TRIMS) + ".")
    document(f"hero{SUF}.svg", round(h), alt, "".join(body), BAR_UP)


def pileup():
    """Signature panel: each step re-sends the start-up load and the whole conversation so far."""
    s = {"head": 40 if NARROW else 44, "step": 20 if NARROW else 15, "legend": 20 if NARROW else 16,
         "month": 20 if NARROW else 15, "num": 56 if NARROW else 60, "blurb": 21 if NARROW else 17,
         "blurb_lh": 30 if NARROW else 26}
    head, last = headline(PILE_HEAD, s["head"], X, 64 + s["head"], W - 2 * X)
    body = [head]
    top = last + (56 if NARROW else 60)
    lw = 96 if NARROW else 84
    bx = X + lw
    span = (W - 2 * X - lw) if NARROW else (808 - 56 - bx)
    gap = 3
    u = span / (START_BLOCKS + STEPS)
    pitch, bh = (52, 30) if NARROW else (46, 24)
    cycle, hold, fade, first, every = 10, 30, 4, 38, 6
    css = [BAR_UP]
    for i in range(STEPS):
        y = top + i * pitch
        parts = [f'<rect x="{bx}" y="{y}" width="{u * START_BLOCKS - gap:.1f}" height="{bh}" rx="4" fill="{ACCENT}"/>']
        x0 = bx + u * START_BLOCKS
        for j in range(i):                                    # history: every earlier step's new work
            parts.append(f'<rect x="{x0 + j * u:.1f}" y="{y}" width="{u - gap:.1f}" height="{bh}" rx="4" '
                         f'fill="{FAINT}" fill-opacity=".45"/>')
        parts.append(f'<rect x="{x0 + i * u:.1f}" y="{y}" width="{u - gap:.1f}" height="{bh}" rx="4" fill="{HEAD}"/>')
        on = first + i * every
        css.append(f"@keyframes s{i}{{0%,{hold}%{{opacity:1;transform:none}}"
                   f"{hold + fade}%,{on}%{{opacity:0;transform:translateX(-12px)}}"
                   f"{on + 3}%,100%{{opacity:1;transform:none}}}}"
                   f".s{i}{{animation:s{i} {cycle}s cubic-bezier(.2,.7,.2,1) infinite}}")
        body.append(T("body", s["step"], f"Step {i + 1}", X, y + bh * .5 + s["step"] * .36, FAINT)[0])
        body.append(f'<g class="s{i}">{"".join(parts)}</g>')
    ly = top + STEPS * pitch + (38 if NARROW else 34)
    legend, x, row = [], bx if not NARROW else X, 0
    for fill, op, text in ((ACCENT, 1, "Start-up load"), (FAINT, .45, "Conversation so far"), (HEAD, 1, "New work")):
        tw = face("body").width(text, s["legend"])
        if NARROW and x + 26 + tw > W - X:
            x, row = X, row + 1
        yy = ly + row * (s["legend"] + 16)
        sw = s["legend"]
        legend.append(f'<rect x="{x}" y="{yy - sw * .8:.1f}" width="{sw}" height="{sw}" rx="3" fill="{fill}" fill-opacity="{op}"/>')
        legend.append(T("body", s["legend"], text, x + sw + 10, yy, DIM)[0])
        x += sw + 10 + tw + 36
    body.extend(legend)
    legend_bottom = ly + row * (s["legend"] + 16)

    if NARROW:
        sy0 = legend_bottom + 64
        body.append(f'<line x1="{X}" y1="{sy0 - 26.5}" x2="{W - X}" y2="{sy0 - 26.5}" stroke="{LINE}"/>')
        body.append(T("body", s["month"], MONTH, X, sy0 + 8, FAINT)[0])
        colw = (W - 2 * X - 32) / 2
        bottom = 0
        for i, (num, text) in enumerate(STATS):
            x = X + i * (colw + 32)
            sy = sy0 + 8 + 70
            body.append(T("head", s["num"], num, x, sy, ACCENT if i == 0 else HEAD)[0])
            blurb, n = para("body", s["blurb"], text, x, sy + 40, colw, s["blurb_lh"], DIM)
            body.append(blurb)
            bottom = max(bottom, sy + 40 + (n - 1) * s["blurb_lh"])
        h = bottom + 48
    else:
        rx0 = 848
        body.append(f'<line x1="{rx0 - 40}.5" y1="{top - 6}" x2="{rx0 - 40}.5" y2="{legend_bottom + 6}" stroke="{LINE}"/>')
        body.append(T("body", s["month"], MONTH, rx0, top + 12, FAINT)[0])
        sy = top + 92
        for i, (num, text) in enumerate(STATS):
            body.append(T("head", s["num"], num, rx0, sy, ACCENT if i == 0 else HEAD)[0])
            blurb, n = para("body", s["blurb"], text, rx0, sy + 38, W - X - rx0, s["blurb_lh"], DIM)
            body.append(blurb)
            sy += 38 + n * s["blurb_lh"] + 78
        h = max(legend_bottom, sy - 78) + 56

    alt = ("Where the tokens go. Claude re-reads everything on every step. Diagram: six steps. Each one sends the "
           "start-up load again, then the conversation so far, then a little new work, and that new work becomes part "
           f"of the conversation the next step sends, so every bar is longer than the last. {MONTH}: "
           + " ".join(f"{num} {text}" for num, text in STATS))
    document(f"pileup{SUF}.svg", round(h), alt, "".join(body), "".join(css))


def arrow(x0, y0, x1, y1):
    """A plain arrow from (x0, y0) to (x1, y1), horizontal or vertical."""
    if y0 == y1:
        head = f"M{x1 - 7} {y1 - 5}L{x1} {y1}L{x1 - 7} {y1 + 5}"
    else:
        head = f"M{x1 - 5} {y1 - 7}L{x1} {y1}L{x1 + 5} {y1 - 7}"
    return (f'<path d="M{x0} {y0}L{x1} {y1}{head}" fill="none" stroke="{FAINT}" stroke-width="1.6" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


def flow():
    """The real pipeline: one card per stage, arrows between them; the optional stage is dashed."""
    s = {"head": 40 if NARROW else 44, "tag": 19 if NARROW else 15, "title": 34 if NARROW else 30,
         "line": 21 if NARROW else 17, "line_lh": 29 if NARROW else 24}
    head, last = headline(FLOW_HEAD, s["head"], X, 64 + s["head"], W - 2 * X)
    body = [head]
    top = last + (48 if NARROW else 56)
    n = len(STAGES)

    def card(x, y, w, h, optional):
        dash = ' stroke-dasharray="7 6"' if optional else ""
        return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="14" fill="{SURFACE}" stroke="{LINE}"{dash}/>'

    if NARROW:
        cw, gap = W - 2 * X, 40
        lines = [para("body", s["line"], line, 0, 0, cw - 48, s["line_lh"], DIM) for _, _, line, _ in STAGES]
        y = top
        for i, ((tag, title, _, optional), (svg, nl)) in enumerate(zip(STAGES, lines, strict=True)):
            ch = 92 + nl * s["line_lh"]
            body.append(card(X, y, cw, ch, optional))
            body.append(T("head", s["title"], title, X + 24, y + 50, HEAD)[0])
            body.append(T("label", s["tag"], tag, W - X - 24, y + 46, FAINT, anchor="end")[0])
            body.append(f'<g transform="translate({X + 24} {y + 86})">{svg}</g>')
            y += ch
            if i < n - 1:
                body.append(arrow(W / 2, y + 8, W / 2, y + gap - 8))
                y += gap
        h = y + 44
    else:
        gap = 36
        cw = (W - 2 * X - gap * (n - 1)) / n
        lines = [para("body", s["line"], line, 0, 0, cw - 44, s["line_lh"], DIM) for _, _, line, _ in STAGES]
        for _, _, line, _ in STAGES:
            for word in line.split():
                fit("body", s["line"], word, cw - 44, "flow line")
        ch = 124 + max(nl for _, nl in lines) * s["line_lh"]
        for i, ((tag, title, _, optional), (svg, _)) in enumerate(zip(STAGES, lines, strict=True)):
            x = X + i * (cw + gap)
            fit("label", s["tag"], tag, cw - 44, "flow tag")
            body.append(card(x, top, cw, ch, optional))
            body.append(T("label", s["tag"], tag, x + 22, top + 40, FAINT)[0])
            body.append(T("head", s["title"], title, x + 22, top + 88, HEAD)[0])
            body.append(f'<g transform="translate({x + 22:.1f} {top + 124})">{svg}</g>')
            if i < n - 1:
                ay = top + ch / 2
                body.append(arrow(round(x + cw + 9, 1), ay, round(x + cw + gap - 9, 1), ay))
        h = top + ch + 56

    alt = (f"{FLOW_LABEL}. {plain(FLOW_HEAD)}. "
           + "; ".join(f"{i + 1}. {title} ({tag}): {line}{', optional' if opt else ''}"
                       for i, (tag, title, line, opt) in enumerate(STAGES)) + ".")
    document(f"flow{SUF}.svg", round(h), alt, "".join(body))


def maker(x, y, size, anchor="end"):
    """"Made by", the brush character and "Chosen Systems", on a text baseline at y. Returns (svg, width)."""
    lead = size * .64
    bh = size * 1.5
    bw = bh * BRUSH_BOX[2] / BRUSH_BOX[3]
    g1, g2 = size * .42, size * .28
    lw = face("body").width(MAKER_LEAD, lead)
    nw = face("maker").width(MAKER, size, -.02 * size)
    total = lw + g1 + bw + g2 + nw
    x0 = x - total if anchor == "end" else x
    k = bh / BRUSH_BOX[3]
    top = y + size * .2 - bh
    svg = (T("body", lead, MAKER_LEAD, x0, y, FAINT)[0]
           + f'<path transform="translate({x0 + lw + g1:.1f} {top:.1f}) scale({k:.4f}) translate(0 {-BRUSH_BOX[1]})" '
             f'd="{BRUSH_D}" fill="{BRUSH_RED}"/>'
           + T("maker", size, MAKER, x0 + lw + g1 + bw + g2, y, HEAD, track=-.02)[0])
    return svg, total


def footer():
    """A plain closing rule: the project's mark and name, and who made it."""
    s = {"name": 26 if NARROW else 20, "maker": 30 if NARROW else 24, "mark": 30 if NARROW else 24}
    base = 70 if NARROW else 64
    body = [f'<line x1="{X}" y1="12.5" x2="{W - X}" y2="12.5" stroke="{LINE}"/>',
            mark(X, base + 2, s["mark"]),
            T("label-b", s["name"], NAME, X + s["mark"] * 1.75, base, HEAD)[0]]
    if NARROW:
        row2 = base + 66
        body.append(maker(X, row2, s["maker"], anchor="start")[0])
        h = row2 + 30
    else:
        body.append(maker(W - X, base, s["maker"])[0])
        h = base + 36
    document(f"footer{SUF}.svg", h, f"{NAME}. {MAKER_LEAD} {MAKER}.", "".join(body), card=False)


PANELS = {
    "hero": hero,
    "pileup": pileup,
    "flow": flow,
    "footer": footer,
}


def main(argv):
    names = argv or list(PANELS)
    unknown = [n for n in names if n not in PANELS]
    if unknown:
        raise SystemExit(f"unknown panel(s): {', '.join(unknown)}. Known: {', '.join(PANELS)}")
    for suffix, palette, width in VARIANTS:
        use(suffix, palette, width)
        for n in names:
            PANELS[n]()
    check()


if __name__ == "__main__":
    configure()
    main(sys.argv[1:])
