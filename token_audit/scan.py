"""Scan a Claude Code folder and measure where the tokens go.

Reads `<claude_dir>/projects/**/*.jsonl` (the transcripts Claude Code writes) and the
config that loads at session start. Prints nothing from transcript text: only counts,
token totals, model names, file and project folder names.

Definitions
- A model call is an `assistant` record with `message.usage`, de-duplicated on
  (message.id, requestId). Claude Code writes the same usage several times per call.
- Context of a call = input_tokens + cache_read_input_tokens + cache_creation_input_tokens.
  That is everything the model read for that step.
- A subagent call is one whose transcript sits under a `subagents` folder.
- A cache rebuild is a call, other than a transcript's first, that writes more than
  50k tokens of cache and reads less cache than it writes.
- A session's first prompt is the first user record of its main transcript that is not a
  tool result or a meta record. It is kept in memory only, to replay it against a routes
  file (routing.py); its text never reaches the result.
"""
from __future__ import annotations

import json
import os
import re
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .routing import Routes, load_routes, summarize as summarize_routing

REBUILD_MIN = 50_000
BANDS = [(100_000, '<100k'), (200_000, '100k-200k'), (300_000, '200k-300k'),
         (500_000, '300k-500k'), (float('inf'), '500k+')]
CMD_RE = re.compile(r'<command-name>\s*/?([^<\s]+)\s*</command-name>')


def _band(ctx: int) -> str:
    for limit, name in BANDS:
        if ctx < limit:
            return name
    return BANDS[-1][1]


def family(model: str) -> str:
    m = (model or '').lower()
    for f in ('opus', 'fable', 'sonnet', 'haiku'):
        if f in m:
            return f
    return 'other'


def _pct(vals: list[int], p: float) -> int:
    if not vals:
        return 0
    s = sorted(vals)
    return s[min(len(s) - 1, int(round(p * (len(s) - 1))))]


def _parse_ts(ts) -> datetime | None:
    if not isinstance(ts, str):
        return None
    try:
        return datetime.fromisoformat(ts.replace('Z', '+00:00'))
    except ValueError:
        return None


def _read_json(path: Path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise ValueError(f'could not parse JSON file {path}: {e}') from e


def _frontmatter(text: str) -> dict:
    """Minimal YAML frontmatter reader: top-level `key: value` lines only."""
    if not text.startswith('---'):
        return {}
    end = text.find('\n---', 3)
    if end == -1:
        return {}
    out, key = {}, None
    for line in text[3:end].splitlines():
        if not line.strip():
            continue
        if line[0] not in ' \t' and ':' in line:
            key, _, val = line.partition(':')
            key = key.strip()
            out[key] = val.strip().strip('"\'')
        elif key:  # folded / continued value
            out[key] = (out[key] + ' ' + line.strip()).strip()
    return out


def _tokens_of_text(chars: int) -> int:
    return round(chars / 4)  # rough estimate: about 4 characters per token


def _prompt_facts(o: dict) -> dict | None:
    """What routing needs from a user record, or None when it is not a prompt (tool result, meta)."""
    if o.get('toolUseResult') is not None or o.get('isMeta'):
        return None
    msg = o.get('message') if isinstance(o.get('message'), dict) else {}
    content = msg.get('content')
    if isinstance(content, str):
        text = content
    elif isinstance(content, list):
        blocks = [c for c in content if isinstance(c, dict)]
        if any(c.get('type') == 'tool_result' for c in blocks):
            return None
        text = '\n'.join(str(c.get('text') or '') for c in blocks if c.get('type') == 'text')
    else:
        return None
    origin = o.get('origin')
    return {'text': text, 'cwd': str(o.get('cwd') or ''), 'command': '<command-name>' in text,
            'meta': False, 'origin': origin.get('kind') if isinstance(origin, dict) else None}


def scan_transcripts(claude_dir: Path, days: int, now: datetime | None = None, routes: Routes | None = None) -> dict:
    root = claude_dir / 'projects'
    if not root.is_dir():
        raise FileNotFoundError(f'no transcripts folder at {root}; is --claude-dir right?')
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    cutoff_epoch = cutoff.timestamp()

    seen: set = set()
    seen_tools: set = set()
    calls: list[dict] = []
    launches: list[dict] = []
    tool_uses: Counter = Counter()
    mcp_servers_used: Counter = Counter()
    skills_used: Counter = Counter()
    agents_used: Counter = Counter()
    commands_used: Counter = Counter()
    files_read = bad_lines = bytes_read = 0
    file_meta: dict[str, dict] = {}
    prompts: dict[str, dict] = {}  # main transcript -> first prompt facts (memory only)
    main_use: dict[str, dict] = defaultdict(lambda: {'skills': set(), 'agents': set(), 'servers': set()})

    for path in root.rglob('*.jsonl'):
        try:
            if path.stat().st_mtime < cutoff_epoch:
                continue
            size = path.stat().st_size
        except OSError as e:
            raise OSError(f'could not stat transcript {path}: {e}') from e
        rel = path.relative_to(root)
        is_sub = 'subagents' in rel.parts
        project = rel.parts[0]
        fid = str(rel)
        meta = {'project': project, 'sub': is_sub, 'agent_type': None}
        if is_sub:
            m = _read_json(path.with_name(path.stem + '.meta.json'))
            if isinstance(m, dict):
                meta['agent_type'] = m.get('agentType')
        file_meta[fid] = meta
        files_read += 1
        bytes_read += size
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                # cheap pre-filter: most bytes are tool results inside user records, which we never need,
                # except while a main transcript's first prompt has not been found yet
                if ('"assistant"' not in line and '<command-name>' not in line
                        and (is_sub or fid in prompts or '"user"' not in line)):
                    continue
                try:
                    o = json.loads(line)
                except json.JSONDecodeError:
                    bad_lines += 1
                    continue
                if not isinstance(o, dict):
                    continue
                if not is_sub and fid not in prompts and o.get('type') == 'user':
                    facts = _prompt_facts(o)  # the session's first prompt counts even if it predates the window
                    if facts is not None:
                        prompts[fid] = facts
                ts = _parse_ts(o.get('timestamp'))
                if ts is not None and ts < cutoff:
                    continue
                msg = o.get('message') if isinstance(o.get('message'), dict) else {}
                content = msg.get('content')
                if o.get('type') == 'user':
                    texts = [content] if isinstance(content, str) else [
                        c.get('text', '') for c in content or [] if isinstance(c, dict) and c.get('type') == 'text']
                    for t in texts:
                        for name in CMD_RE.findall(t or ''):
                            commands_used[name] += 1
                    continue
                if o.get('type') != 'assistant':
                    continue
                if isinstance(content, list):
                    for c in content:
                        if not isinstance(c, dict) or c.get('type') != 'tool_use':
                            continue
                        # one message can be written as several records; count each tool call once
                        tkey = c.get('id') or (msg.get('id'), o.get('requestId'), json.dumps(c, sort_keys=True))
                        if tkey in seen_tools:
                            continue
                        seen_tools.add(tkey)
                        name = c.get('name') or '?'
                        inp = c.get('input') if isinstance(c.get('input'), dict) else {}
                        tool_uses[name] += 1
                        use = main_use[fid] if not is_sub else None
                        if name.startswith('mcp__'):
                            mcp_servers_used[name.split('__')[1]] += 1
                            if use is not None:
                                use['servers'].add(name.split('__')[1])
                        elif name == 'Skill' and inp.get('skill'):
                            skills_used[str(inp['skill'])] += 1
                            if use is not None:
                                use['skills'].add(str(inp['skill']))
                        elif name in ('Agent', 'Task'):
                            agents_used[str(inp.get('subagent_type') or 'general-purpose')] += 1
                            if use is not None:
                                use['agents'].add(str(inp.get('subagent_type') or 'general-purpose'))
                            launches.append({'type': inp.get('subagent_type') or None,
                                             'model': inp.get('model') or None, 'nested': is_sub})
                u = msg.get('usage')
                if not isinstance(u, dict):
                    continue
                key = (msg.get('id'), o.get('requestId'))
                if key != (None, None):
                    if key in seen:
                        continue
                    seen.add(key)
                cc = u.get('cache_creation') if isinstance(u.get('cache_creation'), dict) else {}
                calls.append({
                    'file': fid, 'ts': ts, 'model': msg.get('model') or '?', 'sub': is_sub,
                    'input': int(u.get('input_tokens') or 0),
                    'output': int(u.get('output_tokens') or 0),
                    'cr': int(u.get('cache_read_input_tokens') or 0),
                    'cw': int(u.get('cache_creation_input_tokens') or 0),
                    'cw1h': int(cc.get('ephemeral_1h_input_tokens') or 0),
                })

    calls = [c for c in calls if c['model'] != '<synthetic>']
    if not calls:
        raise ValueError(f'no model calls found in {root} for the last {days} days')
    return _summarize(calls, launches, file_meta, {
        'tools': tool_uses, 'mcp_servers': mcp_servers_used, 'skills': skills_used,
        'agents': agents_used, 'commands': commands_used,
    }, {'files': files_read, 'bytes': bytes_read, 'bad_lines': bad_lines,
        'days': days, 'since': cutoff.date().isoformat(), 'until': now.date().isoformat()},
        prompts, main_use, routes)


def _group(calls: list[dict], total_ctx: int) -> dict:
    ctx = [c['input'] + c['cr'] + c['cw'] for c in calls]
    s = sum(ctx)
    return {'calls': len(calls), 'ctx': s, 'ctx_share': s / total_ctx if total_ctx else 0,
            'median_ctx': _pct(ctx, 0.5), 'p90_ctx': _pct(ctx, 0.9),
            'output': sum(c['output'] for c in calls)}


def _summarize(calls, launches, file_meta, usage, scope, prompts=None, main_use=None, routes=None) -> dict:
    for c in calls:
        c['ctx'] = c['input'] + c['cr'] + c['cw']
    total_ctx = sum(c['ctx'] for c in calls)
    if total_ctx == 0:
        raise ValueError(f'all {len(calls)} model calls report 0 context tokens; the transcript usage fields may have changed')
    tokens = {
        'input': sum(c['input'] for c in calls), 'output': sum(c['output'] for c in calls),
        'cache_read': sum(c['cr'] for c in calls), 'cache_write': sum(c['cw'] for c in calls),
        'cache_write_1h': sum(c['cw1h'] for c in calls),
    }

    bands = defaultdict(lambda: {'calls': 0, 'ctx': 0})
    for c in calls:
        b = bands[_band(c['ctx'])]
        b['calls'] += 1
        b['ctx'] += c['ctx']
    band_rows = [{'band': n, **bands[n], 'ctx_share': bands[n]['ctx'] / total_ctx} for _, n in BANDS]

    main = [c for c in calls if not c['sub']]
    sub = [c for c in calls if c['sub']]
    by_model = defaultdict(list)
    for c in calls:
        by_model[c['model']].append(c)
    models = sorted(({'model': m, **_group(cs, total_ctx),
                      'main_calls': sum(1 for c in cs if not c['sub']),
                      'sub_calls': sum(1 for c in cs if c['sub']),
                      'sub_ctx': sum(c['ctx'] for c in cs if c['sub']),
                      'input': sum(c['input'] for c in cs), 'cache_read': sum(c['cr'] for c in cs),
                      'cache_write': sum(c['cw'] for c in cs)}
                     for m, cs in by_model.items()), key=lambda r: -r['ctx'])
    fam = defaultdict(lambda: {'main_calls': 0, 'sub_calls': 0, 'main_ctx': 0, 'sub_ctx': 0})
    for c in calls:
        f = fam[family(c['model'])]
        k = 'sub' if c['sub'] else 'main'
        f[k + '_calls'] += 1
        f[k + '_ctx'] += c['ctx']

    by_project = defaultdict(list)
    for c in calls:
        by_project[file_meta[c['file']]['project']].append(c)
    projects = sorted(({'project': p, **_group(cs, total_ctx)} for p, cs in by_project.items()),
                      key=lambda r: -r['ctx'])[:15]

    # per transcript: order calls, find first call, rebuilds, growth
    by_file = defaultdict(list)
    for c in calls:
        by_file[c['file']].append(c)
    rebuilds = rebuild_cw = first_cw = 0
    first_main, first_sub, growth, weekly = [], [], [], defaultdict(list)
    base_main = base_sub = 0
    for fid, cs in by_file.items():
        cs.sort(key=lambda c: c['ts'] or datetime.min.replace(tzinfo=timezone.utc))
        first = cs[0]
        first_cw += first['cw']
        for c in cs[1:]:
            if c['cw'] > REBUILD_MIN and c['cr'] < c['cw']:
                rebuilds += 1
                rebuild_cw += c['cw']
        base = first['ctx'] * len(cs)
        if file_meta[fid]['sub']:
            first_sub.append(first['ctx'])
            base_sub += min(base, sum(c['ctx'] for c in cs))
        else:
            first_main.append(first['ctx'])
            base_main += min(base, sum(c['ctx'] for c in cs))
            if len(cs) > 1:
                growth.append((cs[-1]['ctx'] - first['ctx']) / (len(cs) - 1))
            if first['ts']:
                iso = first['ts'].isocalendar()
                monday = (first['ts'] - timedelta(days=first['ts'].weekday())).date().isoformat()
                weekly[(iso[0], iso[1], monday)].append(first['ctx'])

    # sessions: main transcript plus its subagents (subagent files sit under <session-id>/subagents/)
    sess = defaultdict(lambda: {'ctx': 0, 'sub_ctx': 0, 'subagents': set(), 'project': '', 'main_model': Counter()})
    for fid, cs in by_file.items():
        parts = Path(fid).parts
        sid = Path(parts[1]).stem if len(parts) > 1 else fid
        s = sess[sid]
        s['project'] = parts[0]
        tot = sum(c['ctx'] for c in cs)
        s['ctx'] += tot
        if file_meta[fid]['sub']:
            s['sub_ctx'] += tot
            s['subagents'].add(fid)
        else:
            s['main_model'].update(c['model'] for c in cs)
    top = sorted(sess.items(), key=lambda kv: -kv[1]['ctx'])[:10]
    top_rows = [{'session': sid, 'project': s['project'], 'ctx': s['ctx'], 'sub_ctx': s['sub_ctx'],
                 'subagents': len(s['subagents']),
                 'main_model': s['main_model'].most_common(1)[0][0] if s['main_model'] else '-'}
                for sid, s in top]

    # subagents by type
    types = defaultdict(lambda: {'transcripts': 0, 'calls': 0, 'ctx': 0, 'models': Counter()})
    for fid, cs in by_file.items():
        if not file_meta[fid]['sub']:
            continue
        t = types[file_meta[fid]['agent_type'] or '(unknown)']
        t['transcripts'] += 1
        t['calls'] += len(cs)
        t['ctx'] += sum(c['ctx'] for c in cs)
        t['models'].update(family(c['model']) for c in cs)
    sub_types = sorted(({'type': k, 'transcripts': v['transcripts'], 'calls': v['calls'], 'ctx': v['ctx'],
                         'models': dict(v['models'])} for k, v in types.items()), key=lambda r: -r['ctx'])[:20]

    # routing: replay each main session's first prompt against the routes file (prompt text stays here)
    route_sessions = []
    for fid, cs in by_file.items():
        if file_meta[fid]['sub']:
            continue
        parts = Path(fid).parts
        use = (main_use or {}).get(fid) or {'skills': set(), 'agents': set(), 'servers': set()}
        route_sessions.append({'prompt': (prompts or {}).get(fid), 'first': cs[0]['ctx'],
                               'ctx': sess[Path(parts[1]).stem if len(parts) > 1 else fid]['ctx'], **use})
    routing = summarize_routing(routes, route_sessions)

    named = sum(1 for l in launches if l['model'])
    return {
        'scope': {**scope, 'calls': len(calls), 'transcripts': len(by_file),
                  'sessions': sum(1 for f in by_file if not file_meta[f]['sub'])},
        'tokens': tokens, 'total_ctx': total_ctx, 'bands': band_rows,
        'main': _group(main, total_ctx), 'sub': _group(sub, total_ctx),
        'models': models, 'families': dict(fam), 'projects': projects,
        'startup': {
            'main_first_median': _pct(first_main, 0.5), 'main_first_p90': _pct(first_main, 0.9),
            'sub_first_median': _pct(first_sub, 0.5),
            'baseline_ctx': base_main + base_sub,
            'baseline_share': (base_main + base_sub) / total_ctx,
            'growth_per_call_median': round(statistics.median(growth)) if growth else 0,
            'weekly': [{'week': f'{y}-W{w:02d}', 'monday': mon, 'sessions': len(v), 'median': _pct(v, 0.5)}
                       for (y, w, mon), v in sorted(weekly.items())],
        },
        'cache': {'rebuilds': rebuilds, 'rebuild_cw': rebuild_cw, 'first_call_cw': first_cw},
        'top_sessions': top_rows,
        'launches': {'total': len(launches), 'no_model': len(launches) - named,
                     'by_model': dict(Counter(l['model'] or '(none)' for l in launches))},
        'sub_types': sub_types,
        'usage': {k: dict(v.most_common()) for k, v in usage.items()},
        'routing': routing,
    }


def scan_config(claude_dir: Path, claude_json: Path | None) -> dict:
    """What loads at start-up: settings, skills, agents, commands, plugins, MCP servers."""
    settings = _read_json(claude_dir / 'settings.json') or {}
    hooks = settings.get('hooks') if isinstance(settings.get('hooks'), dict) else {}
    out = {
        'model': settings.get('model'), 'output_style': settings.get('outputStyle'),
        'env_keys': sorted((settings.get('env') or {}).keys()),  # names only, never values
        'hooks': {ev: sum(len(m.get('hooks', [])) for m in ms if isinstance(m, dict))
                  for ev, ms in hooks.items() if isinstance(ms, list)},
        'skills': [], 'agents': [], 'commands': 0, 'plugins': [], 'mcp_servers': [],
        'claude_md_chars': 0, 'memory_md_chars': 0,
    }
    for sk in sorted((claude_dir / 'skills').glob('*/SKILL.md')):
        fm = _frontmatter(sk.read_text(encoding='utf-8', errors='replace'))
        out['skills'].append({'name': fm.get('name') or sk.parent.name,
                              'desc_tokens': _tokens_of_text(len(fm.get('description', '')))})
    for ag in sorted((claude_dir / 'agents').glob('*.md')):
        fm = _frontmatter(ag.read_text(encoding='utf-8', errors='replace'))
        out['agents'].append({'name': fm.get('name') or ag.stem, 'model': fm.get('model'),
                              'has_tools_list': bool(fm.get('tools')),
                              'desc_tokens': _tokens_of_text(len(fm.get('description', '')))})
    out['commands'] = sum(1 for _ in (claude_dir / 'commands').rglob('*.md')) if (claude_dir / 'commands').is_dir() else 0
    cm = claude_dir / 'CLAUDE.md'
    out['claude_md_chars'] = len(cm.read_text(encoding='utf-8', errors='replace')) if cm.is_file() else 0
    mems = [len(p.read_text(encoding='utf-8', errors='replace')) for p in (claude_dir / 'projects').glob('*/memory/MEMORY.md')]
    out['memory_md_chars'] = max(mems) if mems else 0

    enabled = settings.get('enabledPlugins') if isinstance(settings.get('enabledPlugins'), dict) else {}
    installed = _read_json(claude_dir / 'plugins' / 'installed_plugins.json') or {}
    inst = installed.get('plugins', installed) if isinstance(installed, dict) else {}
    for pid, on in sorted(enabled.items()):
        name, _, market = pid.partition('@')
        entry = {'id': pid, 'name': name, 'marketplace': market, 'enabled': bool(on),
                 'skills': 0, 'agents': 0, 'commands': 0, 'hooks': False, 'mcp': False}
        recs = inst.get(pid) if isinstance(inst, dict) else None
        rec = recs[0] if isinstance(recs, list) and recs else recs if isinstance(recs, dict) else None
        ipath = Path(rec['installPath']) if isinstance(rec, dict) and rec.get('installPath') else None
        if ipath and ipath.is_dir():
            entry['skills'] = sum(1 for _ in ipath.glob('skills/*/SKILL.md'))
            entry['agents'] = sum(1 for _ in ipath.glob('agents/*.md'))
            entry['commands'] = sum(1 for _ in ipath.glob('commands/**/*.md'))
            entry['hooks'] = (ipath / 'hooks' / 'hooks.json').is_file()
            entry['mcp'] = (ipath / '.mcp.json').is_file()
        out['plugins'].append(entry)

    cj = _read_json(claude_json) if claude_json else None
    if isinstance(cj, dict):
        for name in sorted((cj.get('mcpServers') or {}).keys()):
            out['mcp_servers'].append({'name': name, 'scope': 'user'})
        proj = cj.get('projects') if isinstance(cj.get('projects'), dict) else {}
        scoped = Counter()
        for p in proj.values():
            if isinstance(p, dict):
                scoped.update((p.get('mcpServers') or {}).keys())
        for name, n in sorted(scoped.items()):
            out['mcp_servers'].append({'name': name, 'scope': f'{n} project(s)'})
    return out


def find_routes(claude_dir: Path, routes_path: Path | None = None) -> Routes | None:
    """The routes file a first-prompt router reads: the given path (must exist), else
    <claude_dir>/hooks/session-routes.json when present, else None."""
    if routes_path is not None:
        if not Path(routes_path).is_file():
            raise FileNotFoundError(f'no routes file at {routes_path}')
        path = Path(routes_path)
    else:
        path = Path(claude_dir) / 'hooks' / 'session-routes.json'
        if not path.is_file():
            return None
    routes = load_routes(path)
    routes.path = _display_path(path, Path(claude_dir))
    return routes


def _display_path(path: Path, claude_dir: Path) -> str:
    """How outputs name a file: relative to the Claude folder, else with the home folder as ~, so this
    path does not carry the account name. (Project folder names and the output path in the prompt can.)"""
    path = path.resolve()
    for base, label in ((claude_dir.resolve(), '<Claude folder>'), (Path.home().resolve(), '~')):
        try:
            return f'{label}/{path.relative_to(base).as_posix()}'
        except ValueError:
            continue
    return path.as_posix()


def scan(claude_dir: Path, days: int = 30, claude_json: Path | None = None, now: datetime | None = None,
         routes_path: Path | None = None) -> dict:
    claude_dir = Path(claude_dir)
    if claude_json is None:
        guess = claude_dir.parent / '.claude.json'
        claude_json = guess if guess.is_file() else None
    routes = find_routes(claude_dir, routes_path)  # read first, so a broken routes file fails before the long scan
    result = scan_transcripts(claude_dir, days, now, routes)
    result['config'] = scan_config(claude_dir, claude_json)
    result['generated'] = (now or datetime.now(timezone.utc)).isoformat(timespec='seconds')
    return result


if __name__ == '__main__':
    import sys
    print(json.dumps(scan(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 30), indent=1, default=str))
