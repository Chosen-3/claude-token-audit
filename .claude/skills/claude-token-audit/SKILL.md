---
name: claude-token-audit
description: Run, verify and extend the claude-token-audit repo (scanner, session routing, HTML report, prompt, plugin, README graphics). Use when changing how tokens are measured, adding a finding or trim, changing the routing replay, updating the repo advice or README, or releasing a new version.
---

# Working on claude-token-audit

## Run
1. `python -m unittest discover -s tests -t .` — all tests must pass before any commit.
2. `python audit.py --out token-audit-out --no-ccusage` runs it on your own `~/.claude`; add
   `--claude-dir` for another folder. Open `token-audit-out/REPORT.html`.
3. After visual changes, `python docs/make_screenshot.py` (needs `pip install playwright`) and look at
   the six PNGs it writes: `docs/report-demo`, `report-trims` and `report-routing`, each with a `-dark` twin.
4. After changing README words or numbers that a panel shows, edit `.github/readme/build.py` and run
   `python .github/readme/build.py` (needs `pip install fonttools brotli uharfbuzz pillow`). Never edit
   `.github/readme/readme_kit.py`: it is the premium-readme kit, copied unchanged.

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
- Version bump: `__init__.py`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, and the
  version line in `skills/token-audit/SKILL.md` ## Verify.

## Verify
- `python -m unittest discover -s tests -t .` ends with `OK` (19 tests).
- `python audit.py --version` prints `claude-token-audit 0.2.0`.
- Running the audit on the demo fixture writes `scan.json`, `REPORT.html` and `PROMPT.md`.
- `REPORT.html` contains no `{{` and renders with no console errors in light and dark mode.
- `git grep -n -i "secret-value-never-print"` matches only `tests/`.
- The six PNGs in `docs/` were rebuilt from `tests/fixture.py` data, not real usage.
- `python .github/readme/build.py` lists four SVGs, each under 300 KB, and does not print `check failed`.
- The routing section of a real run's `REPORT.html` names the routes file as `<Claude folder>/...`, never
  an absolute path.
