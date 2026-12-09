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
FOOT = "MIT License"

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

# Set by use() for each variant.
BG = SURFACE = LINE = HEAD = DIM = FAINT = ACCENT = ""
W, X, SUF, NARROW = 1280, 64, "", False


def configure():
    """Refuse to build until sections 1 and 2 are filled in from the target repo."""
    blank = [n for n in ("NAME", "HEADLINE", "TAGLINE", "PILE_HEAD", "FLOW_HEAD", "STAGES", "TRIMS", "FOOT",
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


def footer():
    """A plain closing rule: the mark and the name, and the licence."""
    s = {"name": 26 if NARROW else 20, "foot": 21 if NARROW else 16, "mark": 30 if NARROW else 24}
    base = 70 if NARROW else 62
    body = [f'<line x1="{X}" y1="12.5" x2="{W - X}" y2="12.5" stroke="{LINE}"/>',
            mark(X, base + 2, s["mark"]),
            T("label-b", s["name"], NAME, X + s["mark"] * 1.75, base, HEAD)[0],
            T("body", s["foot"], FOOT, W - X, base, FAINT, anchor="end")[0]]
    document(f"footer{SUF}.svg", base + 34, f"{NAME}. {FOOT}.", "".join(body), card=False)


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
