---
name: claude-token-audit
description: Run, verify and extend the claude-token-audit repo (scanner, session routing, HTML report, prompt, plugin, README graphics). Use when changing how tokens are measured, adding a finding or trim, changing the routing replay, updating the repo advice or README, or releasing a new version.
---

# Working on claude-token-audit

## Run
1. `python -m unittest discover -s tests -t .` — all tests must pass before any commit.
2. `python audit.py --out token-audit-out --no-ccusage` runs it on your own Claude folder (`$CLAUDE_CONFIG_DIR`,
   or `~/.claude` when that is unset); add
   `--claude-dir` for another folder. Open `token-audit-out/REPORT.html`.
3. After visual changes, `python docs/make_screenshot.py` (needs `pip install playwright pillow` and
   `playwright install chromium`) and look at the eight PNGs it writes: `docs/report-demo`, `report-trims`,
   `report-routing` and `report-prompt`, each with a `-dark` twin. Each one is a framed crop of part of the report;
   change `PARTS` in the script when a section's markup changes.
4. After changing README words or numbers that a panel shows, edit `.github/readme/build.py` and run
   `python .github/readme/build.py` (needs `pip install fonttools brotli uharfbuzz pillow`, and a network
   connection the first time: it downloads the fonts into the gitignored `.github/readme/.cache/`). Never edit
   `.github/readme/readme_kit.py`: it is the premium-readme kit, copied unchanged. Each panel is built four
   times (light and dark, at 1280 and at 640 for phones), and `README.md` picks one with `<picture>`.

## Extend
- New measurement: add it in `scan.py` `_summarize` (totals only), cover it in `tests/fixture.py`
  `build_small` with a hand-checkable expected value, and assert it in `tests/test_audit.py`.
- New trim: add a row in `report.py` `trims()` with a threshold, a size string and `measured`/`estimate`.
  Only call something "measured" if it comes straight from the logs.
- Routing: `routing.py` mirrors the route-trim plugin's decision order (`decide`). Change both together,
  add a case to `tests/fixture.py` `build_routing`, and keep prompt text in memory only
  (`test_prompt_text_never_leaves`).
- New placeholder: add `{{NAME}}` to `template.html` and the replacement in `render()`;
  `test_report_without_money` fails if any `{{` is left.
- Version bump: `token_audit/__init__.py`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, and the
  version lines under ## Verify in `skills/token-audit/SKILL.md` and in this file.

## Verify
- `python -m unittest discover -s tests -t .` prints `Ran 19 tests` and `OK`.
- `python audit.py --version` prints `claude-token-audit 0.2.0`.
- The demo run writes `scan.json`, `REPORT.html` and `PROMPT.md`. From the repo root,
  `python -c "import tempfile; from pathlib import Path; from tests.fixture import build_demo; print(*build_demo(Path(tempfile.mkdtemp())), sep=chr(10))"`
  prints the demo's `.claude` folder and ccusage file on two lines; then run
  `python audit.py --claude-dir <that folder> --days <N> --ccusage-json <that file> --out <a temp folder>`,
  where N is the number of days since 2026-11-06 (the fixture covers the 30 days to 2026-12-07). Delete the
  temp folders afterwards.
- That demo `REPORT.html` contains no `{{`, and opened headless in Playwright with `color_scheme` set to
  light and then dark, it logs no console errors.
- `git grep -n -i "secret-value-never-print" -- . ":!.claude/skills"` matches only files under `tests/`.
- On the machine that made the committed PNGs, `python docs/make_screenshot.py` leaves `git status --short docs/`
  empty: the eight PNGs are rebuilt byte for byte from `tests/fixture.py` data with its dates pinned, never from
  real usage. (Another machine's fonts can change pixels; then run it twice and compare the two runs.)
- `python .github/readme/build.py` lists 16 SVGs (hero, pileup, flow and footer, each light and dark at two
  widths), each under 300 KB, and does not print `check failed`.
- When `<Claude folder>/hooks/session-routes.json` exists, the routing section of a real run's `REPORT.html`
  shows it as `<Claude folder>/hooks/session-routes.json` (in the HTML source:
  `&lt;Claude folder&gt;/hooks/session-routes.json`), never as an absolute path.
