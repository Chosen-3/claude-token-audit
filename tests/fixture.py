"""Build fake Claude Code folders for tests and the demo screenshot. No real data."""
from __future__ import annotations

import json
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

NOW = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)
OPUS, SONNET, FABLE, HAIKU = 'claude-opus-5-5', 'claude-sonnet-5-5', 'claude-fable-5-2', 'claude-haiku-5-5'


def _w(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _call(mid, req, model, ts, inp=0, cr=0, cw=0, out=100, cw1h=0, content=None):
    return {'type': 'assistant', 'requestId': req, 'timestamp': ts.isoformat().replace('+00:00', 'Z'),
            'message': {'id': mid, 'model': model, 'content': content or [{'type': 'text', 'text': 'ok'}],
                        'usage': {'input_tokens': inp, 'output_tokens': out, 'cache_read_input_tokens': cr,
                                  'cache_creation_input_tokens': cw,
                                  'cache_creation': {'ephemeral_1h_input_tokens': cw1h, 'ephemeral_5m_input_tokens': cw - cw1h}}}}


def _config(claude: Path, home: Path, plugins: dict):
    _w(claude / 'settings.json', json.dumps({
        'model': SONNET, 'outputStyle': 'Concise',
        'env': {'SOME_TOKEN': 'secret-value-never-print'},
        'enabledPlugins': {pid: True for pid in plugins},
        'hooks': {'PreToolUse': [{'matcher': '*', 'hooks': [{'type': 'command', 'command': 'echo hi'}]}]}}))
    _w(claude / 'skills' / 'used-skill' / 'SKILL.md', '---\nname: used-skill\ndescription: A skill that gets used in the demo data.\n---\nBody\n')
    _w(claude / 'skills' / 'unused-skill' / 'SKILL.md', '---\nname: unused-skill\ndescription: >\n  A skill nobody calls, with a long\n  folded description.\n---\nBody\n')
    _w(claude / 'agents' / 'worker.md', '---\nname: worker\ndescription: Does narrow jobs.\nmodel: sonnet\ntools: Read, Grep\n---\nPrompt\n')
    _w(claude / 'agents' / 'checker.md', '---\nname: checker\ndescription: Checks things.\n---\nPrompt\n')
    _w(claude / 'commands' / 'review.md', 'Review the diff.\n')
    _w(claude / 'CLAUDE.md', '# Rules\n' + 'Be careful.\n' * 200)
    _w(claude / 'projects' / 'C--work-app' / 'memory' / 'MEMORY.md', '- a memory line\n' * 100)
    installed = {}
    for pid, parts in plugins.items():
        ip = claude / 'plugins' / 'cache' / pid.replace('@', '_')
        for i in range(parts.get('skills', 0)):
            _w(ip / 'skills' / f's{i}' / 'SKILL.md', '---\nname: s\ndescription: d\n---\n')
        if parts.get('mcp'):
            _w(ip / '.mcp.json', '{}')
        if parts.get('hooks'):
            _w(ip / 'hooks' / 'hooks.json', '{}')
        installed[pid] = [{'installPath': str(ip), 'version': '1.0.0'}]
    _w(claude / 'plugins' / 'installed_plugins.json', json.dumps({'version': 2, 'plugins': installed}))
    _w(home / '.claude.json', json.dumps({'mcpServers': {'Helper_Kit': {}, 'idle-server': {}, 'busy-server': {}},
                                          'projects': {'/x': {'mcpServers': {'proj-server': {}}}}}))


def build_small(home: Path) -> Path:
    """Tiny, hand-checkable data set used by the unit tests."""
    claude = home / '.claude'
    _config(claude, home, {'helper-kit@market': {'skills': 2, 'mcp': True, 'hooks': True}, 'unused-kit@market': {'skills': 1}})
    t = NOW - timedelta(days=2)
    proj = claude / 'projects' / 'C--work-app'
    a = _call('m1', 'r1', OPUS, t, inp=10, cw=150_000, out=500, content=[
        {'type': 'tool_use', 'name': 'Agent', 'input': {'subagent_type': 'worker'}},
        {'type': 'tool_use', 'name': 'Skill', 'input': {'skill': 'used-skill'}},
        {'type': 'tool_use', 'name': 'mcp__busy-server__do', 'input': {}}])
    lines = [
        {'type': 'user', 'timestamp': t.isoformat(), 'message': {'content': '<command-name>/review</command-name>'}},
        a, a,  # the duplicate must be counted once
        _call('m2', 'r2', OPUS, t + timedelta(minutes=1), cr=150_000, cw=2_000, out=300),
        _call('m3', 'r3', OPUS, t + timedelta(minutes=30), cr=10_000, cw=160_000, out=100),  # a cache rebuild
        _call('old', 'old', OPUS, NOW - timedelta(days=60), cw=999_999),  # outside the window
    ]
    # last line: an assistant record cut off mid-write, as a live session can leave it
    _w(proj / 's1.jsonl', '\n'.join(json.dumps(x) for x in lines) + '\n{"type": "assistant", "message": {"id": "cut\n')
    sub = proj / 's1' / 'subagents'
    _w(sub / 'agent-a1.jsonl', '\n'.join(json.dumps(x) for x in [
        _call('sa1', 'sr1', SONNET, t + timedelta(seconds=10), cw=90_000),
        _call('sa2', 'sr2', SONNET, t + timedelta(seconds=20), cr=90_000, cw=1_000)]) + '\n')
    _w(sub / 'agent-a1.meta.json', json.dumps({'agentType': 'worker', 'model': SONNET}))
    _w(claude / 'projects' / 'C--work-api' / 's2.jsonl', json.dumps(_call('m4', 'r4', SONNET, t, cw=120_000, content=[
        {'type': 'tool_use', 'name': 'mcp__plugin_helper-kit_srv__x', 'input': {}}])) + '\n')
    return claude


ROUTES = {
    'version': 1,
    'skipCwd': ['private-folder'],
    'maxPromptChars': 3000,
    'skipPromptPatterns': ['^Your deliverable is a FILE'],
    'routes': [
        {'id': 'ui-build', 'any': [r'\b(landing page|component|css)\b'], 'none': [r'\b(review|audit)\b'],
         'keep': {'skills': ['frontend-design', 'tailwindcss'], 'agents': [], 'servers': ['figma']}},
        {'id': 'research', 'any': [r'\b(research|compare)\b'], 'none': [],
         'keep': {'skills': [], 'agents': ['general-purpose'], 'servers': []}},
        {'id': 'code-review', 'any': [r'\breview (this|the|my) (code|change|pr|diff)\b'], 'none': [],
         'keep': {'skills': ['code-review*'], 'agents': [], 'servers': ['github']}},
        {'id': 'no-keep', 'any': [r'\bdeploy\b'], 'none': []},
    ],
    'trim': {'core': {'skills': [], 'agents': ['Explore', 'Plan'], 'servers': []}, 'serverAliases': {}},
}
MARKER = 'zebra-marker-prompt'  # appears in every fixture prompt; must never reach an output


def _prompt(ts, text, cwd='C:\\work\\app', origin=None, meta=False, blocks=False):
    rec = {'type': 'user', 'timestamp': ts.isoformat().replace('+00:00', 'Z'), 'cwd': cwd,
           'message': {'role': 'user', 'content': [{'type': 'text', 'text': text}] if blocks else text}}
    if origin:
        rec['origin'] = {'kind': origin}
    if meta:
        rec['isMeta'] = True
    return rec


def _use(name, **inp):
    return {'type': 'tool_use', 'id': f'tu-{name}-{sorted(inp.items())}', 'name': name, 'input': inp}


def build_routing(home: Path, with_routes: bool = True) -> Path:
    """One session per routing rule, each with a hand-checkable outcome, plus a routes file."""
    claude = home / '.claude'
    _config(claude, home, {})
    if with_routes:
        _w(claude / 'hooks' / 'session-routes.json', '\ufeff' + json.dumps(ROUTES))  # the BOM must be tolerated
    t = NOW - timedelta(days=1)
    sessions = {
        # name: (records before the call, tool uses in the call, context of the first call)
        'ui': ([_prompt(t, f'Build a Landing Page for the {MARKER}')],
               [_use('Skill', skill='frontend-design'), _use('Skill', skill='writing-guidelines'),
                _use('mcp__figma__get', id=1), _use('Agent', subagent_type='Explore')], 90_000),
        'ui-vetoed': ([_prompt(t, f'Audit the landing page css of {MARKER}', blocks=True)], [], 100_000),
        'research': ([_prompt(t, f'Research and compare {MARKER} tools')], [_use('Agent', subagent_type='general-purpose'),
                                                                            _use('mcp__exa__search', q=1)], 110_000),
        'review': ([_prompt(t, f'Please review my diff for {MARKER}')], [_use('Skill', skill='code-review:run'),
                                                                         _use('mcp__github__pr', n=1)], 80_000),
        'deploy': ([_prompt(t, f'Deploy the {MARKER} site now')], [], 70_000),
        'command': ([_prompt(t, '<command-name>/review</command-name>')], [], 60_000),
        'slash': ([_prompt(t, f'/handoff {MARKER}')], [], 60_000),
        'short': ([_prompt(t, 'Caveat: local command output', meta=True), _prompt(t, 'hi there')], [], 60_000),
        'long': ([_prompt(t, f'Build a landing page {MARKER} ' + 'x' * 3000)], [], 60_000),
        'brief': ([_prompt(t, f'Your deliverable is a FILE about the landing page {MARKER}')], [], 60_000),
        'cwd': ([_prompt(t, f'Build a landing page {MARKER}', cwd='C:\\Private-Folder\\x')], [], 60_000),
        'task': ([_prompt(t, f'<task-notification>landing page {MARKER}</task-notification>', origin='task-notification')], [], 60_000),
        'human-origin': ([_prompt(t, f'Fix the flaky login test in {MARKER}', origin='human')],
                         [_use('mcp__github__issue', n=2), _use('Skill', skill='debugging')], 120_000),
        'no-prompt': ([], [], 60_000),
    }
    for i, (name, (pre, uses, ctx)) in enumerate(sessions.items()):
        for j, u in enumerate(uses):
            u['id'] = f'{name}-{j}'  # tool ids are de-duplicated across all transcripts
        call = _call(f'rm{i}', f'rr{i}', SONNET, t + timedelta(seconds=5), cw=ctx, content=uses or None)
        _w(claude / 'projects' / 'C--work-app' / f'{name}.jsonl', '\n'.join(json.dumps(x) for x in pre + [call]) + '\n')
    return claude


DEMO_KINDS = [  # (weight, prompt, origin, tool uses added to the first call, routed) for the demo's routing section
    (30, 'Build a landing page for the spring sale with a pricing component', None,
     [('Skill', {'skill': 'frontend-design'}), ('mcp__figma__get_design', {}), ('Skill', {'skill': 'writing-guidelines'})], True),
    (14, 'Research and compare three ways to cache our API responses', None, [('Agent', {'subagent_type': 'general-purpose'})], True),
    (10, 'Review my diff before I merge the billing change', None, [('Skill', {'skill': 'code-review'}), ('mcp__github__get_pr', {})], True),
    (20, 'Fix the failing date test in the reports module', None, [('mcp__github__get_issue', {}), ('Skill', {'skill': 'debugging'})], False),
    (8, '<command-name>/clear</command-name>', None, [], False),
    (8, '<task-notification>nightly check</task-notification>', 'task-notification', [], False),
    (10, 'Your deliverable is a FILE: summarise the week', None, [], False),
]


RATES = {OPUS: 0.48e-6, FABLE: 0.82e-6, SONNET: 0.28e-6, HAIKU: 0.10e-6}  # made-up demo rates per token


def build_demo(home: Path, seed: int = 7, now: datetime = NOW) -> tuple[Path, Path]:
    """A month of believable fake usage ending at `now`, for the README screenshot."""
    NOW = now  # noqa: N806 (shadows the module default on purpose)
    rnd = random.Random(seed)
    claude = home / '.claude'
    _config(claude, home, {'helper-kit@market': {'skills': 4, 'mcp': True, 'hooks': True},
                           'unused-kit@market': {'skills': 6, 'mcp': True}, 'docs-kit@market': {'skills': 2}})
    routes = json.loads(json.dumps(ROUTES))
    routes['routes'][0]['keep']['skills'].append('animating-with-gsap')  # kept, never used: shows in the report
    del routes['routes'][3]  # the demo has no deploy sessions
    _w(claude / 'hooks' / 'session-routes.json', json.dumps(routes))
    prnd = random.Random(seed + 101)  # its own generator, so routing leaves the rest of the demo's random draws alone
    totals = {}
    n = 0
    for d in range(30):
        for s in range(rnd.randint(2, 5)):
            n += 1
            proj = rnd.choice(['C--work-app', 'C--work-api', 'C--side-project'])
            model = rnd.choices([OPUS, SONNET, FABLE], [5, 4, 1])[0]
            ts = NOW - timedelta(days=d, hours=rnd.randint(0, 10))
            _, text, origin, uses, routed = prnd.choices(DEMO_KINDS, [k[0] for k in DEMO_KINDS])[0]
            base = int(rnd.gauss(150_000 + (30 - d) * 600, 12_000))
            if routed:
                base = int(base * 0.9)  # a trimming router drops the listings a route does not keep
            ctx, lines = base, []
            for i in range(rnd.randint(3, 60)):
                cw = base if i == 0 else (int(ctx * 0.95) if rnd.random() < 0.02 else rnd.randint(500, 6_000))
                cr = 0 if i == 0 else ctx - (cw if cw > 50_000 else 0)
                content = None
                if rnd.random() < 0.08:
                    content = [{'type': 'tool_use', 'name': 'Agent', 'input': {'subagent_type': rnd.choice(['worker', 'general-purpose'])}}]
                lines.append(_call(f'm{n}-{i}', f'r{n}-{i}', model, ts + timedelta(minutes=i), cr=max(cr, 0), cw=cw,
                                   out=rnd.randint(80, 1500), content=content))
                ctx += rnd.randint(500, 5_000)
            sid = f'{n:04d}aaaa-0000-0000-0000-000000000000'
            first = lines[0]['message']
            first['content'] = first['content'] + [{'type': 'tool_use', 'id': f'u{n}-{j}', 'name': nm, 'input': inp}
                                                   for j, (nm, inp) in enumerate(uses) if prnd.random() < 0.8]
            prompt = _prompt(ts - timedelta(seconds=5), text, cwd='C:\\work\\' + proj, origin=origin)
            _w(claude / 'projects' / proj / f'{sid}.jsonl', '\n'.join(json.dumps(x) for x in [prompt] + lines) + '\n')
            for k in range(rnd.choice([0, 0, 1, 2, 6])):
                smodel = rnd.choices([OPUS, SONNET, HAIKU], [5, 4, 1])[0]
                sctx, sl = int(rnd.gauss(110_000, 9_000)), []
                for j in range(rnd.randint(5, 30)):
                    cw = sctx if j == 0 else rnd.randint(500, 4_000)
                    sl.append(_call(f's{n}-{k}-{j}', f'sr{n}-{k}-{j}', smodel, ts + timedelta(minutes=j), cr=0 if j == 0 else sctx, cw=cw,
                                    out=rnd.randint(50, 900)))
                    sctx += rnd.randint(1_000, 6_000)
                sub = claude / 'projects' / proj / sid / 'subagents'
                _w(sub / f'agent-{k}.jsonl', '\n'.join(json.dumps(x) for x in sl) + '\n')
                _w(sub / f'agent-{k}.meta.json', json.dumps({'agentType': rnd.choice(['worker', 'general-purpose'])}))
                lines += sl
            for c in lines:
                u, mdl = c['message']['usage'], c['message']['model']
                tok = u['input_tokens'] + u['output_tokens'] + u['cache_read_input_tokens'] + u['cache_creation_input_tokens']
                totals[mdl] = totals.get(mdl, 0) + tok
    cc = home / 'ccusage-demo.json'
    _w(cc, json.dumps({'daily': [{'period': 'demo', 'modelBreakdowns': [
        {'modelName': m, 'cost': tok * RATES[m], 'inputTokens': tok} for m, tok in totals.items()]}]}))
    return claude, cc


if __name__ == '__main__':
    out = Path(sys.argv[1] if len(sys.argv) > 1 else 'demo-home')
    c, cc = build_demo(out)
    print(c, cc)
