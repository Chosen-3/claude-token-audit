<a name="top"></a>

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset=".github/readme/hero-narrow.svg">
    <source media="(max-width: 600px)" srcset=".github/readme/hero-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/hero.svg">
    <img src=".github/readme/hero-light.svg" width="100%" alt="claude-token-audit. See where your Claude Code tokens go and what to cut first. It reads the session logs already on your computer and ranks the changes that would save you the most tokens. Ranked changes from the demo report: 1. Make Sonnet the default for helpers, up to about $45 a month, one setting. 2. Shrink the start-up load, about 6% of all tokens per 10k cut, an hour. 3. Use Sonnet for routine work, about $41 a month if half moves, a habit. 7. Ask for shorter replies, about 1% to 4%, five minutes.">
  </picture>
</p>

<h3 align="center">A local, read-only token audit for Claude Code that runs as a plugin or as one Python command</h3>

<p align="center">
  <a href="#what-it-does">What it does</a>&nbsp;&nbsp;·&nbsp;&nbsp;<a href="#where-the-tokens-go">Where the tokens go</a>&nbsp;&nbsp;·&nbsp;&nbsp;<a href="#how-it-works">How it works</a>&nbsp;&nbsp;·&nbsp;&nbsp;<a href="#session-routing">Session routing</a>&nbsp;&nbsp;·&nbsp;&nbsp;<a href="#quick-start">Quick start</a>&nbsp;&nbsp;·&nbsp;&nbsp;<a href="#privacy">Privacy</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-3987e5?style=flat-square&labelColor=1a1a19" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B%2C_no_dependencies-3987e5?style=flat-square&labelColor=1a1a19&logo=python&logoColor=f0efec" alt="Python 3.9 or later, no dependencies">
  <img src="https://img.shields.io/badge/Claude_Code-plugin-3987e5?style=flat-square&labelColor=1a1a19&logo=claude&logoColor=f0efec" alt="Claude Code plugin">
</p>

<br>

<a name="what-it-does"></a>

### What it does

Claude Code keeps a log of every session on your computer. This tool reads those logs and shows you where your tokens went. Then it lists the changes that would save the most, biggest first, and writes a prompt you can paste into Claude Code to make those changes together, one at a time.

It only reads. Your Claude folder stays as it is, and nothing is sent anywhere.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/report-demo-dark.png">
    <img src="docs/report-demo.png" width="100%" alt="The audit report: headline numbers, a short summary, and cost by token type">
  </picture>
</p>
<p align="center"><sub>A demo report built from made-up data. It follows your system’s light or dark setting.</sub></p>

<a name="where-the-tokens-go"></a>

Most advice about saving tokens goes after Claude’s replies. In real Claude Code use, replies are a small part of the cost.

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset=".github/readme/pileup-narrow.svg">
    <source media="(max-width: 600px)" srcset=".github/readme/pileup-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/pileup.svg">
    <img src=".github/readme/pileup-light.svg" width="100%" alt="Where the tokens go. Claude re-reads everything on every step. Six steps are drawn: each one sends the start-up load again, then the conversation so far, then a little new work, which becomes part of the conversation the next step sends. One real month, about 78,000 calls: about 57% of all tokens were the start-up load, sent again with each step. About 14% of the cost was Claude’s replies, which most token-saving tips go after.">
  </picture>
</p>

Most of the cost comes from three quieter places.

- Each step sends the whole conversation again. Every tool call and every answer re-sends everything so far, and on a heavy setup that re-reading is well over 90% of all tokens.
- The start-up load goes along every time. Tools, skills, plugins, MCP servers, `CLAUDE.md` and memory load before you type anything, often 100k to 200k tokens, and every call sends them again.
- Helper agents multiply it. Each one carries its own start-up load, and it often runs on the most expensive model because nobody picked one.

The audit measures all of this on your own computer and tells you which change is worth the most.

<a name="how-it-works"></a>

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset=".github/readme/flow-narrow.svg">
    <source media="(max-width: 600px)" srcset=".github/readme/flow-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/flow.svg">
    <img src=".github/readme/flow-light.svg" width="100%" alt="How it works. From your logs to a ranked list, in five steps: Read (~/.claude), your logs and setup, read only. Count (scan.py), calls, start-up load, agents and models. Route (routing.py), first prompts against your routes. Price (ccusage), dollar figures when Node.js is there; this step is optional. Rank (report.py), changes ranked by what they save.">
  </picture>
</p>

1. It reads your session logs in `~/.claude` and the setup that loads before you type. Nothing leaves your computer.
2. `scan.py` counts model calls, the start-up load, helper agents, models, cache rebuilds and unused add-ons.
3. `routing.py` replays the first prompt of each session against your routes file and checks what the session used.
4. `ccusage` adds dollar figures at API list price when Node.js is installed. `--no-ccusage` leaves this step out.
5. `report.py` sorts the changes by how much they save and writes the files below.

You get three files in `token-audit-out/`.

| File | What it is |
|---|---|
| `REPORT.html` | One offline page. It shows what used your tokens, the ranked list of changes, the plugins, skills and MCP servers you never used, how other token tools compare, and the prompt. It has light and dark modes, and every chart can also be read as a table. |
| `PROMPT.md` | A prompt filled in with your own numbers. Paste it into Claude Code and it goes through the changes with you. It asks before each one and backs up every file first. |
| `scan.json` | The raw totals, if you want to chart them yourself. |

The ranked list puts the biggest saving first and says whether each figure was measured or estimated.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/report-trims-dark.png">
    <img src="docs/report-trims.png" width="100%" alt="The ranked list of changes in the demo report, with how much each one saves, whether that figure is measured or estimated, and how much effort it takes">
  </picture>
</p>

The prompt at the end of the report carries your own numbers. Run `/context` in Claude Code, then paste it in, and Claude goes through the changes with you.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/report-prompt-dark.png">
    <img src="docs/report-prompt.png" width="100%" alt="The prompt section of the demo report: a short instruction to run /context first, then the prompt with the measured findings and the rules Claude follows while it makes the changes">
  </picture>
</p>

<a name="session-routing"></a>

### Session routing

Some setups use a router: a hook that reads the first prompt of a session and picks a route for it, such as UI work or research. Each route can carry a keep list. The router hides the skills, agents and MCP servers that are not on it, so the session starts smaller.

The audit checks how that would have gone on your past sessions. It reads your routes file at `~/.claude/hooks/session-routes.json` and replays the first prompt of each session against it. Then it looks at what each session actually used. The report shows you:

- where each first prompt went: a route, no route, or never a candidate (slash commands, very short or very long prompts, skip patterns, and sessions a scheduled task started)
- how big routed and unrouted sessions were when they started
- for each route, what its sessions used that the keep list leaves out, and what the keep list holds that no session used
- what the unrouted sessions used, which points to the next route worth adding

With no routes file, the report tells you how many of your sessions began with a typed prompt a router could act on. To try a different routes file before you switch to it, pass `--routes FILE`.

The prompts are read in memory only. Their text never goes into the report, the prompt or `scan.json`.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/report-routing-dark.png">
    <img src="docs/report-routing.png" width="100%" alt="The routing section of the demo report: a chart of where each session’s first prompt went, the median start-up size of routed and unrouted sessions, and a table of each route with what its sessions used but the keep list leaves out">
  </picture>
</p>

<details><summary><b>The routes file</b></summary>
<br>

```json
{
  "skipCwd": ["private-notes"],
  "maxPromptChars": 3000,
  "skipPromptPatterns": ["^Your deliverable is"],
  "routes": [
    {
      "id": "ui-build",
      "any": ["\\b(component|css|layout)\\b"],
      "none": ["\\breview\\b"],
      "keep": { "skills": ["frontend-design"], "agents": [], "servers": ["figma"] }
    }
  ],
  "trim": { "core": { "agents": ["Explore", "Plan"] }, "serverAliases": {} }
}
```

The audit applies these rules in this order.

1. A session started in a folder whose path contains a `skipCwd` entry is never routed.
2. Slash commands and sessions a scheduled task or another session started are never routed.
3. Prompts shorter than 12 characters are never routed. Neither are prompts longer than `maxPromptChars`, which is capped at 4,000.
4. A prompt that matches a `skipPromptPatterns` entry gets no route. These patterns are case-sensitive.
5. Routes are tried in order, and the first one wins. A route matches when one of its `any` patterns matches and none of its `none` patterns do. Both ignore case.

A keep list names the skills, agents and MCP servers a route keeps. An entry ending in `*` matches every name that starts with it. Whatever `trim.core` lists is kept on every route. `trim.serverAliases` maps a short name you use in keep lists to the full MCP server names it stands for.

</details>

<a name="quick-start"></a>

### Quick start

As a Claude Code plugin:

```text
/plugin marketplace add Chosen-3/claude-token-audit
/plugin install token-audit@claude-token-audit
```

Then ask Claude to “run a token audit”. It runs the scan, sums up the report and offers to make the changes with you.

From the command line:

```bash
git clone https://github.com/Chosen-3/claude-token-audit
cd claude-token-audit
python audit.py
```

Then open `token-audit-out/REPORT.html`. There is nothing to install with pip.

Money figures come from [ccusage](https://github.com/ryoppippi/ccusage), run through `npx` at a pinned version. If you don’t have Node.js, add `--no-ccusage` and you still get every token figure.

<details><summary><b>Command-line options</b></summary>
<br>

| Option | Default | What it does |
|---|---|---|
| `--claude-dir PATH` | `$CLAUDE_CONFIG_DIR` or `~/.claude` | Which Claude Code folder to read |
| `--days N` | `30` | How far back to look |
| `--out DIR` | `./token-audit-out` | Where to write the report |
| `--no-ccusage` | off | Skip money figures (no Node.js needed) |
| `--ccusage-json FILE` | none | Reuse an existing `ccusage claude daily --json` file |
| `--claude-json PATH` | next to the Claude folder | Where your `.claude.json` (MCP servers) lives |
| `--routes FILE` | `<claude-dir>/hooks/session-routes.json` if it exists | Which routes file to replay first prompts against |

</details>

<details><summary><b>What it measures</b></summary>
<br>

| Measure | How |
|---|---|
| Cost by token type | Cache reads, cache writes (5-minute and 1-hour), replies and input, weighted by Claude’s standard price ratios. |
| Start-up load | The first call of each session, and how much of all traffic is that load being sent again. |
| Helper agents | Their share of calls and tokens, which models they ran on, and how many started without naming a model. |
| Models | Spend by model (with ccusage) and how much of the main conversation ran on Opus or Fable. |
| Context size | Every call sorted by size, and the 10 sessions that used the most. |
| Cache rebuilds | Calls partway through a session that rewrote most of the cache. A model switch or an expired cache usually causes them. |
| Loaded but unused | Skills, agents, plugins and MCP servers with no recorded use in the window, and tool sets that load twice. |
| Session routing | Each session’s first prompt replayed against `~/.claude/hooks/session-routes.json`: which route it matched, and what each route’s sessions used that its keep list leaves out. The prompt text stays in memory. |

A model call is an `assistant` record with usage, counted once per message and request ID. Context is input plus cache read plus cache write. Text sizes are estimated at four characters per token.

</details>

### What usually helps most

These numbers come from one real month of heavy use with many helper agents, about 78,000 calls.

| Finding | Share |
|---|---|
| Cost spent on the cache (reading and writing) | ~86% |
| Cost spent on Claude’s replies | ~14% |
| Tokens that were the start-up load, sent again | ~57% |
| Tokens used by helper agents | ~58% |
| Helper agent calls that ran on Opus or Fable | ~70% |

The biggest savings there came from settings. Add-ons helped much less.

1. Make Sonnet the default for helper agents by setting `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` in the `env` block of `settings.json`. Agents that name their own model keep it.
2. Shrink the start-up load by turning off the plugins, MCP servers and skills you don’t use. For a setup like this one, every 10k tokens you cut is about 4% of all traffic.
3. Pick the model when a session starts and keep it. Each switch partway through rebuilds the cache.
4. Give narrow agents a short `tools:` list and a cheaper `model:`.
5. Use `/clear` between unrelated tasks.

Your own report ranks these by your own numbers.

### How the popular token-saving repos compare

Independent tests found that most of them save far less than their READMEs claim. Tools that shorten replies help least when replies are a small part of the cost. The report repeats this table with links.

| Repo | What it does | Verdict |
|---|---|---|
| [ccusage](https://github.com/ryoppippi/ccusage) | Spend by day and model | Use. This project builds on it. |
| [codeburn](https://github.com/getagentseal/codeburn) | Points out waste | Try the CLI. Its desktop app sends usage data by default. |
| [claude-token-efficient](https://github.com/drona23/claude-token-efficient) | “Be brief” rules for `CLAUDE.md` | Try it if replies are a big share. |
| [serena](https://github.com/oraios/serena), [token-savior](https://github.com/Mibayy/token-savior) | Read one function instead of a whole file | Maybe. Try it in one repo and measure. |
| [caveman](https://github.com/JuliusBrussee/caveman) | Very short replies | Optional. Turn its usage data off. |
| [context-mode](https://github.com/mksglu/context-mode) | Keeps big tool output out of context | Unproven by independent tests, and it adds hooks. |
| [rtk](https://github.com/rtk-ai/rtk), [pxpipe](https://github.com/teamchong/pxpipe), [headroom](https://github.com/headroomlabs-ai/headroom) | Compress command output or all traffic | Skip in most setups. |

Sources: [computingforgeeks](https://computingforgeeks.com/reduce-claude-code-token-usage-tools/) and [shippingskool](https://www.shippingskool.com/blog/reduce-claude-code-token-usage-github-repos), checked December 2026.

<a name="privacy"></a>

### Privacy and safety

- Everything runs on your computer. The only network call is the optional `npx ccusage`, at a pinned version.
- The audit only reads and never edits your Claude folder. The prompt it writes changes nothing until you say yes, takes one change at a time, and backs up every file first.
- The outputs hold totals only: counts, token totals, model names, and file and project folder names. Transcript text and prompt text are never copied into them.
- From `settings.json` it keeps the names of your `env` keys and never their values. A test checks this.

> [!IMPORTANT]
> The report lists your project folder names and session IDs. Claude Code names each project folder after its path, so the names often include your user name. Read the report before you share it.

### FAQ

<details><summary><b>Does it work on Windows, macOS and Linux?</b></summary>
<br>

Yes. It is plain Python 3.9 or later with no dependencies, and it reads the same files Claude Code writes on every system.
</details>

<details><summary><b>How long does it take?</b></summary>
<br>

Seconds for light use. A heavy month of about 80,000 calls took under a minute on a fast desktop. Several GB of logs can take a few minutes.
</details>

<details><summary><b>Why doesn’t the dollar figure match my bill?</b></summary>
<br>

It is the API list price for the same tokens, which makes models and machines easy to compare. On a subscription you pay a flat rate, but the same tokens count against your usage limits, so the ranking still holds.
</details>

<details><summary><b>A plugin I use shows 0 uses. Why?</b></summary>
<br>

Use is counted from skill, agent, command and MCP tool calls in the logs. Hooks and status-line mods leave no trace there, so check those by hand before you turn anything off.
</details>

<details><summary><b>Can I see the exact start-up breakdown?</b></summary>
<br>

Run `/context` in Claude Code. The report gives the measured total and `/context` gives the split by item. The prompt uses both.
</details>

### Limitations

- What loads at start-up is worked out from your config. The exact split needs `/context`.
- Output from hooks and status-line mods is not counted toward any plugin.
- Savings are estimates from measured numbers. Run the audit again after a week to check them.
- Routing replays the rules listed above. A router that follows other rules may pick differently.
- Claude Code’s log format is not a public API. If a field changes, a count may drop to zero. Please open an issue when that happens.

<details><summary><b>Development</b></summary>
<br>

```bash
python -m unittest discover -s tests -t .   # 19 tests on made-up data
python docs/make_screenshot.py              # the report screenshots (needs playwright and pillow)
python docs/make_icon.py                    # the plugin icon (needs playwright)
python .github/readme/build.py              # the README graphics
```

The graphics script needs `pip install fonttools brotli uharfbuzz pillow`. It draws each panel four times: light and dark, at full width and at phone width.

```text
token_audit/scan.py      reads logs and config, returns totals
token_audit/routing.py   replays first prompts against the routes file
token_audit/report.py    turns totals into findings, REPORT.html and PROMPT.md
token_audit/template.html
skills/token-audit/      the Claude Code skill behind the plugin
tests/                   fixtures with made-up data, and the test suite
.github/readme/          the README graphics and the script that draws them
```

Issues and pull requests are welcome, especially new findings worth ranking and fixes when Claude Code’s log format changes.
</details>

### License

[MIT](LICENSE). Money figures come from [ccusage](https://github.com/ryoppippi/ccusage). Not affiliated with Anthropic.

<br>

<p align="center">
  <a href="https://chosen-systems.net">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset=".github/readme/footer-narrow.svg">
    <source media="(max-width: 600px)" srcset=".github/readme/footer-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/footer.svg">
    <img src=".github/readme/footer-light.svg" width="100%" alt="claude-token-audit. Made by Chosen Systems.">
  </picture>
  </a>
</p>
<p align="center"><sub>MIT License &nbsp;·&nbsp; <a href="#top">Back to top</a></sub></p>
