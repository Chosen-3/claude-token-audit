"""claude-token-audit: measure where your Claude Code tokens go.

    python -m token_audit                       # scan ~/.claude, last 30 days
    python -m token_audit --days 14 --out audit # custom window and output folder
    python -m token_audit --no-ccusage          # skip money figures (no Node.js needed)
    python -m token_audit --routes routes.json  # replay first prompts against another routes file
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import __version__
from .report import load_ccusage, render
from .scan import scan

CCUSAGE = 'ccusage@20.1.2'  # pinned: a known-good version, not whatever is newest today


def run_ccusage(claude_dir: Path, days: int, dest: Path, attempts: int = 2) -> Path:
    npx = shutil.which('npx')
    if not npx:
        raise FileNotFoundError('npx (Node.js) is not on PATH; install Node.js or pass --no-ccusage')
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime('%Y%m%d')
    cmd = [npx, '-y', CCUSAGE, 'claude', 'daily', '--since', since, '--breakdown', '--json']
    env = {**os.environ, 'CLAUDE_CONFIG_DIR': str(claude_dir)}
    last = None
    for i in range(1, attempts + 1):
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', env=env, timeout=900)
        if r.returncode == 0 and r.stdout.strip().startswith('{'):
            dest.write_text(r.stdout, encoding='utf-8')
            return dest
        last = f'exit {r.returncode}: {(r.stderr or r.stdout).strip()[:500]}'
        print(f'warning: ccusage attempt {i}/{attempts} failed ({last})', file=sys.stderr)
        time.sleep(3 * i)
    raise RuntimeError(f'ccusage failed after {attempts} attempts: {last}. Re-run with --no-ccusage to skip money figures.')


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog='token_audit', description='Measure where your Claude Code tokens go.')
    p.add_argument('--claude-dir', type=Path, default=Path(os.environ.get('CLAUDE_CONFIG_DIR', Path.home() / '.claude')),
                   help='Claude Code folder (default: $CLAUDE_CONFIG_DIR or ~/.claude)')
    p.add_argument('--claude-json', type=Path, default=None, help='path to .claude.json (default: next to the Claude folder)')
    p.add_argument('--days', type=int, default=30, help='how many days back to read (default 30)')
    p.add_argument('--out', type=Path, default=Path('token-audit-out'), help='output folder (default ./token-audit-out)')
    p.add_argument('--no-ccusage', action='store_true', help='skip ccusage; the report shows tokens but no money')
    p.add_argument('--ccusage-json', type=Path, default=None, help='use an existing `ccusage claude daily --json` file')
    p.add_argument('--routes', type=Path, default=None,
                   help='routes file to replay first prompts against (default: <claude-dir>/hooks/session-routes.json when present)')
    p.add_argument('--version', action='version', version=f'claude-token-audit {__version__}')
    a = p.parse_args(argv)

    if a.days < 1:
        p.error('--days must be at least 1')
    a.out.mkdir(parents=True, exist_ok=True)
    print(f'Scanning {a.claude_dir} (last {a.days} days)...')
    t0 = time.time()
    result = scan(a.claude_dir, a.days, a.claude_json, routes_path=a.routes)
    (a.out / 'scan.json').write_text(json.dumps(result, indent=1, default=str), encoding='utf-8')
    sc = result['scope']
    print(f"  {sc['files']:,} transcript files, {sc['calls']:,} model calls, {time.time() - t0:.0f}s")

    cc_path = a.ccusage_json
    if not cc_path and not a.no_ccusage:
        print(f'Running {CCUSAGE} for money figures (use --no-ccusage to skip)...')
        cc_path = run_ccusage(a.claude_dir, a.days, a.out / 'ccusage.json')
    cc = load_ccusage(cc_path) if cc_path else None

    page, prompt = render(result, cc, a.out.resolve().as_posix())
    (a.out / 'REPORT.html').write_text(page, encoding='utf-8')
    (a.out / 'PROMPT.md').write_text(prompt + '\n', encoding='utf-8')
    print(f'Done. Open {a.out.resolve() / "REPORT.html"}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
