"""Regenerate the README screenshots in docs/ from fake demo data (needs: pip install playwright pillow).

Each shot is one part of the demo report, cut to that part's own box with some padding, then given the
report's border colour and rounded corners. Dates are pinned to the fixture's NOW, so a re-run on another
day draws the same picture.
"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

from tests.fixture import NOW, build_demo  # noqa: E402
from token_audit.report import load_ccusage, render  # noqa: E402
from token_audit.scan import scan  # noqa: E402

SCALE, PAD, RADIUS = 2, 24, 12               # device pixels per CSS pixel; padding and corner radius in CSS pixels
VIEW = {'width': 928, 'height': 1200}        # the report's 880 px column plus its margins
LINE = {'light': (0xe2, 0xe0, 0xda), 'dark': (0x38, 0x38, 0x35)}   # --line in token_audit/template.html

# name: JavaScript that returns [first element, last element] of the part to show
PARTS = {
    'report-demo': "[document.querySelector('h1'), document.querySelector('.chart').nextElementSibling]",
    'report-trims': "(() => { const h = [...document.querySelectorAll('h2')].find(e => e.textContent.startsWith('2.'));"
                    " return [h, h.nextElementSibling.nextElementSibling]; })()",
    'report-routing': "(() => { const h = [...document.querySelectorAll('h3')].find(e => e.textContent.startsWith('Routing'));"
                      " let last = h; while (last.nextElementSibling && last.nextElementSibling.tagName !== 'H2')"
                      " last = last.nextElementSibling; return [h, last]; })()",
    'report-prompt': "(() => { const h = [...document.querySelectorAll('h2')].find(e => e.textContent.startsWith('4.'));"
                     " return [h, document.querySelector('.prompt-wrap')]; })()",
}


def frame(path: Path, scheme: str) -> None:
    """Round the corners (transparent outside) and draw a 1 px border in the report's line colour."""
    im = Image.open(path).convert('RGBA')
    w, h, r = im.width, im.height, RADIUS * SCALE
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
    im.putalpha(mask)
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, outline=LINE[scheme] + (255,), width=SCALE)
    im.save(path, optimize=True)


def shoot(page, js: str, path: Path, scheme: str) -> None:
    box = page.evaluate(f"""(() => {{
        const [a, b] = {js};
        const main = document.querySelector('main').getBoundingClientRect();
        const st = getComputedStyle(a), edge = a.getBoundingClientRect().top + scrollY;
        const rule = edge + parseFloat(st.borderTopWidth);       // just below a heading's own top rule, if it has one
        const y = Math.max(rule + parseFloat(st.paddingTop) - {PAD}, parseFloat(st.borderTopWidth) ? rule + 1 : -Infinity);
        const bottom = b.getBoundingClientRect().bottom + scrollY + {PAD};
        return {{x: main.left, y: y, width: main.width, height: bottom - y}};
    }})()""")
    page.screenshot(path=str(path), clip=box, full_page=True)
    frame(path, scheme)


with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    claude, cc = build_demo(home)
    out = home / 'out'
    out.mkdir()
    result = scan(claude, 31, None, now=NOW)
    page_html, _ = render(result, load_ccusage(cc), 'token-audit-out')
    (out / 'REPORT.html').write_text(page_html, encoding='utf-8')
    written = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme, tail in (('light', ''), ('dark', '-dark')):
            pg = b.new_page(viewport=VIEW, device_scale_factor=SCALE, color_scheme=scheme)
            pg.goto((out / 'REPORT.html').as_uri())
            pg.wait_for_timeout(300)
            for name, js in PARTS.items():
                path = ROOT / 'docs' / f'{name}{tail}.png'
                shoot(pg, js, path, scheme)
                written.append(path.name)
            pg.close()
        b.close()
print(f'wrote {len(written)} screenshots in docs/:', ', '.join(written))
