---
name: token-audit
description: Measure where this machine's Claude Code tokens go (start-up load, subagents, models, cache rebuilds, unused plugins/skills/MCP servers, how past sessions would have routed) and walk the user through trimming them. Use when the user asks why Claude Code uses so many tokens, wants to cut token use or cost, asks for a token or usage audit, or asks what is loaded but unused.
---

# Token audit

Runs a local, read-only scan of the user's Claude Code transcripts and config, writes an HTML report
and a follow-up prompt, then helps the user apply the trims one at a time.

## Run it

1. Find Python 3.9+ (`python --version`, or `python3`). The scanner has no dependencies.
2. Run the audit. `audit.py` sits two folders above this skill's base directory
   (this file is `<plugin>/skills/token-audit/SKILL.md`):
   ```
   python "<skill base directory>/../../audit.py" --out <a folder the user picks, e.g. ./token-audit-out>
   ```
   - Add `--no-ccusage` if Node.js is not installed or the user does not want money figures.
   - Add `--claude-dir <path>` if their Claude folder is not `~/.claude` (or `$CLAUDE_CONFIG_DIR`).
   - Add `--routes <file>` to replay first prompts against a routes file other than
     `<Claude folder>/hooks/session-routes.json`.
   - A month of heavy use can be several GB of transcripts; the scan can take minutes. Run it in the
     background and tell the user it is running.
3. Tell the user where `REPORT.html` is and summarise its "short version" and the top 3 rows of the
   trim table in plain words. If they use a session router, also give the routing section's gaps.
   Do not paste transcript or prompt content; the scan keeps totals only.

## Apply trims

Follow `PROMPT.md` from the output folder. Its rules are binding:
- Change nothing until the user says yes to that specific change, one at a time.
- Back up any file before editing it; archive, never delete.
- Never print secret values or env values; key names are fine.
- Ask the user to run `/context` before and after, and report the start-up tokens both times.

## Verify

- `python audit.py --version` (from the plugin folder) prints `claude-token-audit 0.2.0`.
- After a run, the output folder holds `scan.json`, `REPORT.html` and `PROMPT.md`.
- `REPORT.html` opens offline and contains no `{{` placeholder text.
- `scan.json` contains no values from the `env` block of `settings.json`, only key names.
- The report's call count is non-zero and its "short version" percentages are between 0% and 100%.
