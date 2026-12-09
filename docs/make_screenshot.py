"""Regenerate the README screenshots in docs/ from fake demo data (needs: pip install playwright)."""
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from tests.fixture import build_demo  # noqa: E402
from token_audit.__main__ import main  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    claude, cc = build_demo(home, now=datetime.now(timezone.utc) - timedelta(hours=1))
    out = home / 'out'
    main(['--claude-dir', str(claude), '--days', '31', '--out', str(out), '--ccusage-json', str(cc)])
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme, name in (('light', 'report-demo.png'), ('dark', 'report-demo-dark.png')):
            pg = b.new_page(viewport={'width': 1100, 'height': 1500}, device_scale_factor=2, color_scheme=scheme)
            pg.goto((out / 'REPORT.html').as_uri())
            pg.wait_for_timeout(300)
            pg.screenshot(path=str(ROOT / 'docs' / name))
            pg.close()
        for scheme, tail in (('light', ''), ('dark', '-dark')):
            pg = b.new_page(viewport={'width': 1100, 'height': 900}, device_scale_factor=2, color_scheme=scheme)
            pg.goto((out / 'REPORT.html').as_uri())
            pg.evaluate("document.querySelectorAll('h2')[1].scrollIntoView()")
            pg.wait_for_timeout(200)
            pg.screenshot(path=str(ROOT / 'docs' / f'report-trims{tail}.png'))
            pg.evaluate("[...document.querySelectorAll('h3')].find(h => h.textContent.startsWith('Routing')).scrollIntoView()")
            pg.wait_for_timeout(200)
            pg.screenshot(path=str(ROOT / 'docs' / f'report-routing{tail}.png'))
            pg.close()
        b.close()
print('wrote docs/report-demo.png, docs/report-trims.png and docs/report-routing.png, each with a -dark twin')
