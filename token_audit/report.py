"""Turn a scan (and optional ccusage output) into REPORT.html and PROMPT.md.

Everything here is arithmetic on measured numbers. Money figures appear only when a
ccusage file is given, and every saving is labelled an estimate.
"""
from __future__ import annotations

import html
import json
import re
from collections import defaultdict
from pathlib import Path

from .scan import family

# Claude price ratios relative to plain input tokens (same for every current model).
W_INPUT, W_OUTPUT, W_READ, W_WRITE_5M, W_WRITE_1H = 1.0, 5.0, 0.1, 1.25, 2.0
REPOS_CHECKED = 'December 2026'


# ---------- helpers ----------
def e(x) -> str:
    return html.escape(str(x), quote=True)


def big(n: float) -> str:
    n = float(n)
    for div, suf in ((1e9, ' B'), (1e6, ' M'), (1e3, 'k')):
        if abs(n) >= div:
            v = n / div
            return (f'{v:.1f}' if v < 100 else f'{v:.0f}') + suf
    return f'{n:.0f}'


def pct(x: float, digits: int = 0) -> str:
    return f'{x * 100:.{digits}f}%'


def money(x: float) -> str:
    return f'${x:,.0f}'


def plural(n: int, word: str) -> str:
    return f'{n:,} {word}' + ('' if n == 1 else 's')


def _norm(s: str) -> str:
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())


def load_ccusage(path: Path) -> dict:
    """ccusage `daily --json` output -> {model: {'cost': $, 'tokens': n}}."""
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as err:
        raise ValueError(f'could not read ccusage JSON {path}: {err}') from err
    days = data.get('daily') if isinstance(data, dict) else None
    if not isinstance(days, list):
        raise ValueError(f'{path} has no "daily" list; expected `ccusage claude daily --json` output')
    out = defaultdict(lambda: {'cost': 0.0, 'tokens': 0})
    for d in days:
        for m in d.get('modelBreakdowns') or []:
            r = out[m.get('modelName', '?')]
            r['cost'] += float(m.get('cost') or 0)
            r['tokens'] += sum(int(m.get(k) or 0) for k in ('inputTokens', 'outputTokens', 'cacheCreationTokens', 'cacheReadTokens'))
    return dict(out)


# ---------- analysis ----------
def analyze(s: dict, cc: dict | None) -> dict:
    t = s['tokens']
    total_tokens = t['input'] + t['output'] + t['cache_read'] + t['cache_write']
    w5 = t['cache_write'] - t['cache_write_1h']
    weights = {'read': t['cache_read'] * W_READ, 'write': w5 * W_WRITE_5M + t['cache_write_1h'] * W_WRITE_1H,
               'output': t['output'] * W_OUTPUT, 'input': t['input'] * W_INPUT}
    wsum = sum(weights.values()) or 1
    cost_share = {k: v / wsum for k, v in weights.items()}

    calls = s['scope']['calls']
    fam = s['families']
    sub_calls = s['sub']['calls'] or 1
    main_calls = s['main']['calls'] or 1
    sub_premium = sum(fam.get(f, {}).get('sub_calls', 0) for f in ('opus', 'fable')) / sub_calls
    main_premium = sum(fam.get(f, {}).get('main_calls', 0) for f in ('opus', 'fable')) / main_calls
    top_share = sum(r['ctx'] for r in s['top_sessions']) / s['total_ctx']
    over200 = sum(b['calls'] for b in s['bands'] if b['band'] in ('200k-300k', '300k-500k', '500k+')) / calls
    rebuild_share = s['cache']['rebuild_cw'] / t['cache_write'] if t['cache_write'] else 0
    per10k = 10_000 * calls / s['total_ctx']

    a = {'total_tokens': total_tokens, 'cost_share': cost_share, 'sub_premium': sub_premium,
         'main_premium': main_premium, 'top_share': top_share, 'over200': over200,
         'rebuild_share': rebuild_share, 'per10k': per10k, 'money': None}

    if cc:
        total_cost = sum(r['cost'] for r in cc.values())
        rates = {m: r['cost'] / r['tokens'] for m, r in cc.items() if r['tokens']}
        sonnets = sorted(((cc[m]['tokens'], m) for m in rates if family(m) == 'sonnet'), reverse=True)
        sonnet_rate = rates[sonnets[0][1]] if sonnets else None
        m = {'total': total_cost, 'by_model': sorted(cc.items(), key=lambda kv: -kv[1]['cost']),
             'rates': rates, 'sonnet_rate': sonnet_rate}
        if sonnet_rate:
            m['helpers'] = sum(r['sub_ctx'] * (rates[r['model']] - sonnet_rate) for r in s['models']
                               if family(r['model']) in ('opus', 'fable') and rates.get(r['model'], 0) > sonnet_rate)
            m['main_half'] = 0.5 * sum((r['ctx'] - r['sub_ctx']) * (rates[r['model']] - sonnet_rate) for r in s['models']
                                       if family(r['model']) in ('opus', 'fable') and rates.get(r['model'], 0) > sonnet_rate)
        m['rebuilds'] = cost_share['write'] * total_cost * rebuild_share
        a['money'] = m

    # what is loaded but never used
    cfg, use = s['config'], s['usage']
    used_skill_names = {k.split(':')[-1] for k in use['skills']} | set(use['skills'])
    a['unused_skills'] = [sk for sk in cfg['skills'] if sk['name'] not in used_skill_names]
    a['unused_agents'] = [ag for ag in cfg['agents'] if ag['name'] not in use['agents']]
    servers_used = set(use['mcp_servers'])
    a['unused_mcp'] = [m for m in cfg['mcp_servers'] if m['name'] not in servers_used
                       and _norm(m['name']) not in {_norm(x) for x in servers_used}]
    plug_rows = []
    for p in cfg['plugins']:
        if not p['enabled']:
            continue
        n = p['name']
        uses = (sum(v for k, v in use['skills'].items() if k.startswith(n + ':'))
                + sum(v for k, v in use['agents'].items() if k.startswith(n + ':'))
                + sum(v for k, v in use['mcp_servers'].items() if k.startswith(f'plugin_{n}_') or _norm(k).startswith(_norm('plugin' + n)))
                + sum(v for k, v in use['commands'].items() if k.startswith(n + ':')))
        plug_rows.append({**p, 'uses': uses})
    a['plugins'] = sorted(plug_rows, key=lambda r: r['uses'])
    plugin_norms = {_norm(p['name']): p['name'] for p in cfg['plugins'] if p['enabled']}
    a['duplicates'] = [(m['name'], plugin_norms[_norm(m['name'])]) for m in cfg['mcp_servers']
                       if _norm(m['name']) in plugin_norms]
    a['agents_without_model'] = [ag['name'] for ag in cfg['agents'] if not ag.get('model')]
    a['unused_skill_tokens'] = sum(sk['desc_tokens'] for sk in a['unused_skills'])
    return a


def trims(s: dict, a: dict) -> list[dict]:
    m, cfg = a['money'], s['config']
    rows = []
    if a['sub_premium'] > 0.2 and 'CLAUDE_CODE_SUBAGENT_MODEL' not in cfg['env_keys']:
        save = (f"up to ≈ {money(m['helpers'])} a month (≈ {pct(m['helpers'] / m['total'])}; less for agents that ask for Opus)"
                if m and m.get('helpers') else f"{pct(a['sub_premium'])} of helper calls run on Opus or Fable")
        rows.append(('Make Sonnet the default for helpers.',
                     'Set <code>CLAUDE_CODE_SUBAGENT_MODEL</code> to <code>sonnet</code> in the <code>env</code> block of settings. '
                     'Helpers and workflow agents with no model set will use Sonnet; agents whose definition names a model keep it.',
                     save, 'estimate', 'one setting'))
    rows.append(('Shrink the start-up load.',
                 f"Turn off plugins, MCP servers and skills you don’t use. {len(a['unused_skills'])} skills, "
                 f"{len(a['unused_mcp'])} MCP servers and {sum(1 for p in a['plugins'] if p['uses'] == 0)} plugins had no use in this window.",
                 f"≈ {pct(a['per10k'])} of all tokens per 10k cut", 'measured rate', 'an hour'))
    if a['main_premium'] > 0.3:
        save = (f"≈ {money(m['main_half'])} a month if half moves" if m and m.get('main_half') else
                f"{pct(a['main_premium'])} of main-conversation calls run on Opus or Fable")
        rows.append(('Use Sonnet for routine work in the main conversation.',
                     'Pick Opus only for hard problems, and pick the model when the session starts.', save, 'estimate', 'a habit'))
    if a['rebuild_share'] > 0.1:
        save = f"up to ≈ {money(m['rebuilds'])} a month" if m else f"{pct(a['rebuild_share'])} of all cache writing"
        rows.append(('Cut cache rebuilds.',
                     f"{s['cache']['rebuilds']:,} times Claude rewrote most of its cache mid-session. Don’t switch models "
                     'mid-session; after a long break, start fresh with a short summary instead of resuming a huge session.',
                     save, 'estimate', 'a habit'))
    if a['top_share'] > 0.2:
        rows.append(('Slim down big fan-out jobs.',
                     'Give worker agents a short <code>tools:</code> list and a cheaper <code>model:</code> in their definition, '
                     'and start fewer helpers per job.',
                     f"the 10 biggest sessions used {pct(a['top_share'])} of all tokens", 'measured size', 'per agent'))
    if a['over200'] > 0.3:
        rows.append(('Keep sessions short.', 'Use <code>/clear</code> between unrelated tasks.',
                     f"{pct(a['over200'])} of calls ran with over 200k of context", 'measured size', 'a habit'))
    out_share = a['cost_share']['output']
    style = cfg.get('output_style')
    rows.append(('Ask for shorter replies.',
                 f"Replies are {pct(out_share)} of cost, and published tests cut replies by 8–43%."
                 + (f" Your output style is already “{e(style)}”." if style else ''),
                 f"≈ {pct(out_share * 0.08, 0)}–{pct(out_share * 0.43, 0)}", 'estimate', 'five minutes'))
    return [dict(zip(('title', 'body', 'saving', 'evidence', 'effort'), r)) for r in rows]


# ---------- prompt ----------
def build_prompt(s: dict, a: dict, out_dir: str) -> str:
    cfg, st = s['config'], s['startup']
    lines = [
        'I want to cut Claude Code token use on this machine. A token audit measured my last '
        f"{s['scope']['days']} days of Claude Code logs. Full report: {out_dir}/REPORT.html", '',
        'What it found:',
        f"- {big(a['total_tokens'])} tokens in {s['scope']['calls']:,} model calls"
        + (f" (~{money(a['money']['total'])} at API list price)" if a['money'] else '')
        + f". Reading and writing the cache is ~{pct(a['cost_share']['read'] + a['cost_share']['write'])} of cost; replies ~{pct(a['cost_share']['output'])}.",
        f"- The start-up load (system prompt, tools, skills, plugins, CLAUDE.md, memory) is ~{pct(st['baseline_share'])} of all tokens, "
        f"because it is re-sent on every call. A new session starts at ~{big(st['main_first_median'])} tokens; helpers at ~{big(st['sub_first_median'])}.",
        f"- {pct(s['sub']['calls'] / s['scope']['calls'])} of calls are subagents; {pct(a['sub_premium'])} of those ran on Opus or Fable. "
        f"{s['launches']['no_model']} of {s['launches']['total']} Agent launches named no model.",
        f"- {pct(a['main_premium'])} of main-conversation calls ran on Opus or Fable; settings.json model is {cfg.get('model') or 'not set'}.",
        f"- {s['cache']['rebuilds']:,} mid-session cache rebuilds = {pct(a['rebuild_share'])} of cache writes.",
    ]
    if a['duplicates']:
        lines.append('- Possibly loaded twice (MCP server with the same name as a plugin): '
                     + ', '.join(f'{m} / {p}' for m, p in a['duplicates']) + '.')
    zero_plugins = [p['id'] for p in a['plugins'] if p['uses'] == 0]
    if zero_plugins:
        lines.append(f"- Enabled plugins with no recorded use: {', '.join(zero_plugins)}.")
    if a['unused_mcp']:
        lines.append(f"- MCP servers with no calls: {', '.join(m['name'] for m in a['unused_mcp'])}.")
    lines.append(f"- {len(a['unused_skills'])} of {len(cfg['skills'])} user skills were not used "
                 f"(~{big(a['unused_skill_tokens'])} tokens of descriptions).")
    lines += [
        '', 'Rules for you:',
        '- Change nothing until I say yes to that specific change. One change at a time.',
        '- Before editing any file, copy it to <name>.bak next to it. Never delete; move unused things to an archive folder.',
        '- Never print secret values, API keys, tokens or env values. Key names are fine.',
        f'- Write notes only to {out_dir}.', '',
        'Step 1 - Measure. Use the /context output I ran just before this message (if you can’t see it, ask me to paste it). '
        'List the 15 biggest items in the start-up load with token counts. Save it as context-before.txt.', '',
        'Step 2 - Propose changes ranked by tokens saved per call x calls per month, and ask me about each one:',
        '  a. Add CLAUDE_CODE_SUBAGENT_MODEL = sonnet to the env block of settings.json. First list my agents whose definition sets model: opus or fable, so I can decide which keep it.',
        '  b. Remove duplicate tool sets (an MCP server that a plugin also provides).',
        '  c. Turn off the plugins and MCP servers with no recorded use, after confirming I don’t use them by hand.',
        '  d. Move unused skills to an archive folder outside the skills directory (not delete).',
        '  e. Find out why the main conversation runs on Opus if settings say otherwise (model picker, project settings, /model) and tell me.',
        '  f. For agents that do narrow jobs, suggest a short tools: list and a cheaper model: in their definition.',
        '  g. Offer to shorten CLAUDE.md and MEMORY.md without losing any rule. Show me a diff before saving.', '',
        'Step 3 - After the changes I approve, tell me to open a new session and run /context again. Compare it with context-before.txt and report the start-up tokens before and after.', '',
        'Finally, remind me to re-run the audit in a week and compare per-day averages.',
    ]
    return '\n'.join(lines)


# ---------- html ----------
def chart(title: str, unit: str, rows: list) -> str:
    data = e(json.dumps(rows, ensure_ascii=False))
    return f'<div class="chart" data-unit="{e(unit)}"><div class="chart-title">{e(title)}</div><div class="bars" data-rows="{data}"></div></div>'


def render(s: dict, cc: dict | None, out_dir: str) -> tuple[str, str]:
    a = analyze(s, cc)
    st, sc, cfg, m = s['startup'], s['scope'], s['config'], a['money']
    prompt = build_prompt(s, a, out_dir)
    cs = a['cost_share']
    tiles = [(big(a['total_tokens']), f"tokens in {sc['days']} days")]
    if m:
        tiles.append((money(m['total']), 'at API list price — a way to compare, not your bill'))
    tiles += [(f"{sc['calls']:,}", f"model calls in {sc['sessions']:,} sessions"),
              (big(st['main_first_median']), 'tokens loaded before you type anything (typical session)')]
    tiles_html = ''.join(f'<div class="tile"><div class="num">{e(n)}</div><div class="lbl">{e(l)}</div></div>' for n, l in tiles)

    if m:
        model_chart = chart(f"List-price cost by model, {sc['days']} days", '$',
                            [[name, round(r['cost']), f"{big(r['tokens'])} tokens"] for name, r in m['by_model'][:8]])
    else:
        model_chart = chart('Share of all tokens by model', '%', [[r['model'], round(r['ctx_share'] * 100, 1), f"{r['calls']:,} calls"]
                                                                 for r in s['models'][:8]])
    fam_sub = [[f.capitalize(), round(s['families'].get(f, {}).get('sub_calls', 0) / max(s['sub']['calls'], 1) * 100, 1),
                f"{s['families'].get(f, {}).get('sub_calls', 0):,} calls"] for f in ('opus', 'fable', 'sonnet', 'haiku')
               if s['families'].get(f, {}).get('sub_calls', 0)]
    weekly = [[f"Week of {w['monday']}", round(w['median'] / 1000), f"{w['sessions']} sessions"] for w in st['weekly'][-8:]]
    bands = [[b['band'], round(b['ctx_share'] * 100, 1), f"{b['calls']:,} calls"] for b in s['bands']]

    trim_rows = ''.join(
        f"<tr><td>{i}</td><td><strong>{e(r['title'])}</strong> {r['body']}</td><td class=\"n\">{e(r['saving'])}</td>"
        f"<td><span class=\"tag{' m' if r['evidence'].startswith('measured') else ''}\">{e(r['evidence'])}</span></td><td>{e(r['effort'])}</td></tr>"
        for i, r in enumerate(trims(s, a), 1))

    plug_rows = ''.join(
        f"<tr><td>{e(p['id'])}</td><td class=\"n\">{p['uses']:,}</td><td>{'hooks ' if p['hooks'] else ''}{'MCP ' if p['mcp'] else ''}"
        f"{p['skills']} skills, {p['agents']} agents, {p['commands']} commands</td></tr>" for p in a['plugins'])
    dup_html = ''.join(f'<li><code>{e(x)}</code> (MCP server) and the <code>{e(y)}</code> plugin may load the same tools twice.</li>'
                       for x, y in a['duplicates'])
    unused_lists = (f"<li>{len(a['unused_skills'])} of {len(cfg['skills'])} skills never used "
                    f"(their descriptions alone ≈ {big(a['unused_skill_tokens'])} tokens per session)</li>"
                    f"<li>{len(a['unused_agents'])} of {len(cfg['agents'])} agents never started</li>"
                    f"<li>MCP servers with no calls: {e(', '.join(x['name'] for x in a['unused_mcp']) or 'none')}</li>")
    top_rows = ''.join(f"<tr><td><code>{e(r['session'][:8])}</code></td><td>{e(r['project'])}</td><td>{e(r['main_model'])}</td>"
                       f"<td class=\"n\">{big(r['ctx'])}</td><td class=\"n\">{r['subagents']}</td></tr>" for r in s['top_sessions'])
    money_line = (f" Measured per token, " + ', '.join(f"{e(k)} costs ${v * 1e6:.2f} per million" for k, v in
                  sorted(m['rates'].items(), key=lambda kv: -cc[kv[0]]['tokens'])[:3]) + '.') if m else ''

    page = TEMPLATE
    for k, v in {
        '{{DAYS}}': str(sc['days']), '{{SINCE}}': e(sc['since']), '{{UNTIL}}': e(sc['until']),
        '{{TILES}}': tiles_html,
        '{{REREAD}}': pct(s['tokens']['cache_read'] / a['total_tokens']),
        '{{BASE}}': pct(st['baseline_share']), '{{FIRST}}': big(st['main_first_median']),
        '{{SUBFIRST}}': big(st['sub_first_median']),
        '{{SUBCALLS}}': pct(s['sub']['calls'] / sc['calls']), '{{SUBCTX}}': pct(s['sub']['ctx_share']),
        '{{SUBPREM}}': pct(a['sub_premium']), '{{MAINPREM}}': pct(a['main_premium']),
        '{{SETMODEL}}': e(cfg.get('model') or 'not set'),
        '{{COSTCHART}}': chart('Share of cost by token type (estimate)', '%', [
            ['Re-reading cached context', round(cs['read'] * 100, 1), f"{big(s['tokens']['cache_read'])} tokens"],
            ['Writing new cache', round(cs['write'] * 100, 1), f"{big(s['tokens']['cache_write'])} tokens"],
            ['Claude’s replies', round(cs['output'] * 100, 1), f"{big(s['tokens']['output'])} tokens"],
            ['Your new input', round(cs['input'] * 100, 1), f"{big(s['tokens']['input'])} tokens"]]),
        '{{MODELCHART}}': model_chart, '{{MONEYLINE}}': money_line,
        '{{WEEKCHART}}': chart('Typical start-up load per new session, by week', 'k tokens', weekly) if weekly else '',
        '{{FAMCHART}}': chart('Which model the helpers ran on', '% of helper calls', fam_sub) if fam_sub else '',
        '{{BANDCHART}}': chart('How big the context was on each call (share of all tokens)', '%', bands),
        '{{LAUNCH}}': f"{s['launches']['no_model']:,} of {s['launches']['total']:,}",
        '{{TOPSHARE}}': pct(a['top_share']), '{{TOPROWS}}': top_rows,
        '{{REBUILDS}}': f"{s['cache']['rebuilds']:,}", '{{REBUILDSHARE}}': pct(a['rebuild_share']),
        '{{TRIMS}}': trim_rows, '{{PLUGROWS}}': plug_rows or '<tr><td colspan="3">No plugins enabled.</td></tr>',
        '{{DUPS}}': f'<ul>{dup_html}</ul>' if dup_html else '', '{{UNUSED}}': unused_lists,
        '{{LOADS}}': ', '.join(plural(n, w) for n, w in ((len(cfg['skills']), 'skill'), (len(cfg['agents']), 'agent'),
                                                          (cfg['commands'], 'command'), (len(cfg['mcp_servers']), 'MCP server'))),
        '{{CLAUDEMD}}': big(cfg['claude_md_chars'] / 4),
        '{{MEMMD}}': big(cfg['memory_md_chars'] / 4),
        '{{PROMPT}}': e(prompt), '{{FILES}}': f"{sc['files']:,}", '{{GB}}': f"{sc['bytes'] / 1e9:.2f}",
        '{{BAD}}': f"{sc['bad_lines']:,}", '{{CCLINE}}': ('Money figures come from <code>ccusage</code>.' if m else
                   'Run with ccusage available (Node.js) to add money figures.'),
        '{{CHECKED}}': REPOS_CHECKED, '{{GENERATED}}': e(s['generated']),
    }.items():
        page = page.replace(k, v)
    return page, prompt


TEMPLATE = (Path(__file__).with_name('template.html')).read_text(encoding='utf-8')
