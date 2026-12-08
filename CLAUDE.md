# claude-token-audit

Local, read-only audit of Claude Code token use. Public repo: `Chosen-3/claude-token-audit` (MIT).
Also installable as a Claude Code plugin (`.claude-plugin/`, skill in `skills/token-audit/`).

## Layout
- `token_audit/scan.py` reads `<claude_dir>/projects/**/*.jsonl` and the start-up config; returns totals only.
- `token_audit/report.py` turns a scan (+ optional ccusage JSON) into findings, `REPORT.html` and `PROMPT.md`.
- `token_audit/template.html` is the report page; placeholders are `{{NAME}}` and every one must be replaced.
- `token_audit/__main__.py` is the CLI; `audit.py` runs it from any folder (the plugin skill uses this).
- `tests/fixture.py` builds fake Claude folders (`build_small` for exact counts, `build_demo` for screenshots).

## Rules
- Python 3.9+, standard library only. No new runtime dependencies (playwright is only for `docs/make_screenshot.py`).
- Outputs keep totals, model names and folder names only — never transcript text, never `env` values
  (`test_env_values_never_leave` enforces the second).
- Every dynamic string in the HTML goes through `html.escape` (`e()`); the prompt sits inside `<pre>`.
- Definitions are fixed and documented in `scan.py`'s docstring; changing one changes every number, so update
  the README "What it measures" table in the same commit.
- ccusage is pinned (`CCUSAGE` in `__main__.py`); bump it deliberately and re-check the `claude daily --json` shape.
- Repo advice in `template.html` and `README.md` is dated (`REPOS_CHECKED` in `report.py`); update both together.
- No real usage data in the repo: screenshots and tests use `tests/fixture.py` only.

## Commands
- Tests: `python -m unittest discover -s tests -t .`
- Screenshots: `python docs/make_screenshot.py`
- Run: `python audit.py --out token-audit-out [--no-ccusage]`
