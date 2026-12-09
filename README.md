<div align="center">

# claude-token-audit

**See exactly where your Claude Code tokens go — and what to cut first.**

A local, read-only audit of your own Claude Code transcripts. One command produces a plain-English
HTML report, a ranked list of fixes, and a ready-to-paste prompt that makes Claude apply them with you.

![License: MIT](https://img.shields.io/badge/license-MIT-2a78d6)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-2a78d6)
![Dependencies: none](https://img.shields.io/badge/dependencies-none-2a78d6)
![Runs locally](https://img.shields.io/badge/data-stays%20on%20your%20machine-2a78d6)

<img src="docs/report-demo.png" alt="The audit report: headline numbers, a short summary, and cost by token type" width="820">

<sub>Demo report built from made-up data. Dark mode follows your system setting.</sub>

</div>

---

## Why this exists

Most “save tokens” advice targets Claude’s replies. In real Claude Code use, replies are a small slice.
The big costs are quieter:

- **Claude re-reads the whole conversation on every step.** Each tool call or answer re-sends everything so
  far. On a heavy setup that re-reading is well over 90% of all tokens.
- **The start-up load rides along every time.** Tools, skills, plugins, MCP servers, `CLAUDE.md` and memory
  load before you type anything — often 100k–200k tokens — and are re-sent on every call.
- **Subagents multiply it.** Each helper carries its own start-up load, often on the most expensive model,
  just because nobody picked one.

This tool measures all three on *your* machine, then tells you which change is worth the most.

## What you get

| File | What it is |
|---|---|
| `REPORT.html` | A single offline page: what used the tokens, a ranked trim list, unused plugins/skills/MCP servers, repo advice, and the prompt. Light and dark mode, hover tooltips, every chart also available as a table. |
| `PROMPT.md` | A prompt filled with your own numbers. Paste it into Claude Code and it walks you through each trim, one yes at a time, backing up every file first. |
| `scan.json` | The raw totals, if you want to chart them yourself. |

<img src="docs/report-trims.png" alt="The ranked list of trims, with the size of each and whether it is measured or estimated" width="820">

## Quick start

### Option A — as a Claude Code plugin

```text
/plugin marketplace add Chosen-3/claude-token-audit
/plugin install token-audit@claude-token-audit
```

Then ask Claude: **“Run a token audit.”** It runs the scan, summarises the report, and offers to apply the trims.

### Option B — from the command line

```bash
git clone https://github.com/Chosen-3/claude-token-audit
cd claude-token-audit
python audit.py
```

Open `token-audit-out/REPORT.html`. That’s it — no `pip install`, no dependencies.

| Option | Default | What it does |
|---|---|---|
| `--claude-dir PATH` | `$CLAUDE_CONFIG_DIR` or `~/.claude` | Which Claude Code folder to read |
| `--days N` | `30` | How far back to look |
| `--out DIR` | `./token-audit-out` | Where to write the report |
| `--no-ccusage` | off | Skip money figures (no Node.js needed) |
| `--ccusage-json FILE` | — | Reuse an existing `ccusage claude daily --json` file |
| `--claude-json PATH` | next to the Claude folder | Where your `.claude.json` (MCP servers) lives |
| `--routes FILE` | `<claude-dir>/hooks/session-routes.json` if present | Which routes file to replay first prompts against |

Money figures come from [ccusage](https://github.com/ryoppippi/ccusage), run through `npx` at a pinned version.
Without Node.js, use `--no-ccusage`: you still get every token figure.

## What it measures

| Measure | How |
|---|---|
| **Cost by token type** | Cache reads, cache writes (5-minute and 1-hour), replies and input, weighted by Claude’s standard price ratios. |
| **Start-up load** | The first call of each session, and how much of all traffic is that load being re-sent. |
| **Subagents** | Their share of calls and tokens, which models they ran on, and how many were started without naming a model. |
| **Models** | Spend by model (with ccusage) and how much of the main conversation ran on Opus or Fable. |
| **Context size** | Every call bucketed by size, and the 10 sessions that used the most. |
| **Cache rebuilds** | Mid-session calls that rewrote most of the cache — usually a model switch or an expired cache. |
| **Loaded but unused** | Skills, agents, plugins and MCP servers with no recorded use in the window, and tool sets that load twice. |
| **Session routing** | Each session’s first prompt replayed against `~/.claude/hooks/session-routes.json` with the route-trim rules: which route it matched, and what each route’s sessions used that its keep list leaves out. The prompt text stays in memory. |

A model call is an `assistant` record with usage, counted once per message and request ID. Context = input +
cache read + cache write. Text sizes are estimated at four characters per token.

## What usually helps most

From a real month of heavy, multi-agent use (about 78,000 calls), the numbers looked like this:

| Finding | Share |
|---|---|
| Cost spent on the cache (reading + writing) | ~86% |
| Cost spent on Claude’s replies | ~14% |
| Tokens that were the start-up load, re-sent | ~57% |
| Tokens used by subagents | ~58% |
| Subagent calls that ran on Opus or Fable | ~70% |

So the biggest wins were **settings, not add-ons**:

1. **Make Sonnet the default for helpers** — `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` in the `env` block of
   `settings.json`. Agents that name a model keep it.
2. **Shrink the start-up load** — turn off plugins, MCP servers and skills you don’t use. Every 10k tokens cut
   is roughly 4% of all traffic for a setup like the one above.
3. **Pick the model at the start of a session** and don’t switch mid-session; each switch rebuilds the cache.
4. **Give narrow agents a short `tools:` list and a cheaper `model:`.**
5. **`/clear` between unrelated tasks.**

Your report ranks these for your own numbers.

## How the popular “token saver” repos compare

Independent tests found most of them save far less than their READMEs claim, and tools that shorten replies
help least when replies are a small part of the cost. The report repeats this table with links.

| Repo | What it does | Verdict |
|---|---|---|
| [ccusage](https://github.com/ryoppippi/ccusage) | Spend by day and model | **Use** — this project builds on it |
| [codeburn](https://github.com/getagentseal/codeburn) | Points out waste | **Try** the CLI (its desktop app sends usage data by default) |
| [claude-token-efficient](https://github.com/drona23/claude-token-efficient) | “Be brief” rules for `CLAUDE.md` | **Try** if replies are a big share |
| [serena](https://github.com/oraios/serena), [token-savior](https://github.com/Mibayy/token-savior) | Read one function, not a whole file | **Maybe** — trial in one repo and measure |
| [caveman](https://github.com/JuliusBrussee/caveman) | Very short replies | **Optional** — turn its usage data off |
| [context-mode](https://github.com/mksglu/context-mode) | Keeps big tool output out of context | **Unproven** by independent tests; adds hooks |
| [rtk](https://github.com/rtk-ai/rtk), [pxpipe](https://github.com/teamchong/pxpipe), [headroom](https://github.com/headroomlabs-ai/headroom) | Compress command output or all traffic | **Skip** in most setups |

Sources: [computingforgeeks](https://computingforgeeks.com/reduce-claude-code-token-usage-tools/),
[shippingskool](https://www.shippingskool.com/blog/reduce-claude-code-token-usage-github-repos) (checked December 2026).

## Privacy and safety

- **Everything runs on your machine.** The only network call is the optional `npx ccusage`, at a pinned version.
- **Read-only.** The audit never edits your Claude folder. The follow-up prompt changes nothing without your
  explicit yes, one change at a time, and backs up every file first.
- **Totals only.** Transcript text is never copied into the outputs — only counts, token totals, model names,
  and file and project folder names.
- **No secrets.** From `settings.json` it keeps `env` **key names** only, never values. A test enforces this.
- **Check before you share.** The report lists your project folder names and session IDs.

## FAQ

<details><summary><strong>Does it work on Windows, macOS and Linux?</strong></summary>

Yes. It is plain Python 3.9+ with no dependencies, and it reads the same files Claude Code writes everywhere.
</details>

<details><summary><strong>How long does it take?</strong></summary>

Seconds for light use. A month of heavy multi-agent use (several GB of transcripts) takes a few minutes.
</details>

<details><summary><strong>Why doesn’t the dollar figure match my bill?</strong></summary>

It is the API list price for the same tokens — a fair way to compare models and machines. On a subscription you
pay a flat rate, but the same tokens count against your usage limits, so the ranking still applies.
</details>

<details><summary><strong>A plugin I use shows 0 uses. Why?</strong></summary>

Use is counted from skill, agent, command and MCP-tool calls in transcripts. Hooks and status-line mods leave no
trace there. Check those by hand before turning anything off.
</details>

<details><summary><strong>Can I see the exact start-up breakdown?</strong></summary>

Run `/context` in Claude Code. The report gives the measured total; `/context` gives the per-item split, and the
prompt uses both.
</details>

## Limitations

- Start-up contents are inferred from your config; the exact split needs `/context`.
- Hook output and status-line mods are not attributed.
- Savings are estimates from measured numbers. Re-run the audit after a week to confirm them.
- Claude Code’s transcript format is not a public API; if a field changes, a count may drop to zero. Please open an issue.

## Development

```bash
python -m unittest discover -s tests -t .   # 10 tests on made-up data
python docs/make_screenshot.py              # regenerate the README images (needs playwright)
python docs/make_icon.py                    # regenerate the plugin icon (needs playwright)
```

```text
token_audit/scan.py      reads transcripts and config, returns totals
token_audit/report.py    turns totals into findings, REPORT.html and PROMPT.md
token_audit/template.html
skills/token-audit/      the Claude Code skill behind the plugin
tests/                   fixtures with made-up data, and the test suite
```

Issues and pull requests are welcome — especially new findings worth ranking, and fixes when Claude Code’s log
format changes.

## License

[MIT](LICENSE). Built on [ccusage](https://github.com/ryoppippi/ccusage) for money figures. Not affiliated with Anthropic.
