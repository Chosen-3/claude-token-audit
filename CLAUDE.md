# claude-token-audit

Local, read-only audit of Claude Code token use. Public repo: `Chosen-3/claude-token-audit` (MIT).
Also installable as a Claude Code plugin (`.claude-plugin/`, skill in `skills/token-audit/`).

## Layout
- `token_audit/scan.py` reads `<claude_dir>/projects/**/*.jsonl` and the start-up config; returns totals only.
- `token_audit/routing.py` replays each session's first prompt against `hooks/session-routes.json` with the
  route-trim plugin's rules (`decide` mirrors its decision order) and compares keep lists with what was used.
- `token_audit/report.py` turns a scan (+ optional ccusage JSON) into findings, `REPORT.html` and `PROMPT.md`.
- `token_audit/template.html` is the report page; placeholders are `{{NAME}}` and every one must be replaced.
- `token_audit/__main__.py` is the CLI; `audit.py` runs it from any folder (the plugin skill uses this).
- `tests/fixture.py` builds fake Claude folders (`build_small` for exact counts, `build_routing` for the
  routing rules, `build_demo` for screenshots).
- `.github/readme/` holds the README panels: `build.py` (this repo's words, palette and fonts) draws the SVGs
  with `readme_kit.py`, the premium-readme kit copied unchanged. Every panel comes in four files (light and
  dark, full and phone width); `README.md` picks one with `<picture>`. Panels use the report's own palette.

## Rules
- Python 3.9+, standard library only. No new runtime dependencies (playwright and pillow are only for `docs/make_screenshot.py`).
- Outputs keep totals, model names and folder names only — never transcript text, never `env` values
  (`test_env_values_never_leave` enforces the second). First prompts are read in memory for routing and
  never written (`test_prompt_text_never_leaves`); the routes file is shown relative to the Claude folder.
- Every dynamic string in the HTML goes through `html.escape` (`e()`); the prompt sits inside `<pre>`.
- Definitions are fixed and documented in `scan.py`'s docstring; changing one changes every number, so update
  the README "What it measures" table in the same commit.
- ccusage is pinned (`CCUSAGE` in `__main__.py`); bump it deliberately and re-check the `claude daily --json` shape.
- Repo advice in `template.html` and `README.md` is dated (`REPOS_CHECKED` in `report.py`); update both together.
- No real usage data in the repo: screenshots and tests use `tests/fixture.py` only.
- README prose is plain and humanized: say what the repo does first, no em dashes, no bold-lead bullets.
  The panel numbers (`STATS`, `TRIMS`, `STAGES` in `.github/readme/build.py`) mirror the README and
  `report.py`; change them together and rebuild with `python .github/readme/build.py`.

## Commands
- Tests: `python -m unittest discover -s tests -t .`
- Screenshots: `python docs/make_screenshot.py`
- README graphics: `python .github/readme/build.py`
- Run: `python audit.py --out token-audit-out [--no-ccusage]`
