"""Draw .claude-plugin/icon.png (1024x1024) — an original bar-chart mark. Needs: pip install playwright."""
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HTML = """<html><body style="margin:0;background:transparent">
<div style="width:1024px;height:1024px;border-radius:224px;background:linear-gradient(160deg,#1f62b3,#2a78d6 55%,#3987e5);
display:flex;align-items:flex-end;justify-content:center;gap:56px;box-sizing:border-box;padding:0 0 230px">
<div style="width:120px;height:470px;background:#fcfcfb;border-radius:24px 24px 8px 8px;opacity:.95"></div>
<div style="width:120px;height:330px;background:#fcfcfb;border-radius:24px 24px 8px 8px;opacity:.8"></div>
<div style="width:120px;height:190px;background:#fcfcfb;border-radius:24px 24px 8px 8px;opacity:.65"></div>
<div style="width:120px;height:90px;background:#fcfcfb;border-radius:24px 24px 8px 8px;opacity:.5"></div>
</div></body></html>"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1024, 'height': 1024})
    pg.set_content(HTML)
    pg.screenshot(path=str(ROOT / '.claude-plugin' / 'icon.png'), omit_background=True)
    b.close()
print('wrote .claude-plugin/icon.png')
