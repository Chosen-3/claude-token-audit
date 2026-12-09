"""Replay past sessions against a first-prompt routes file.

The routes file is the one a first-prompt router reads: `~/.claude/hooks/session-routes.json`, as used
by the route-trim plugin in the Claude Code agent starter kit. Each route has `any` patterns that pick it
from a session's first typed prompt, `none` patterns that veto it, and an optional `keep` list of the
skills, agents and MCP servers that kind of session needs.

This module applies the same decision to the first prompt of every past session, then reports what the
sessions of each route actually used. Prompt text is only looked at in memory: nothing here returns it.

Decision, in route-trim's order (its `decideRoute`):
1. No user prompt in the transcript                                  -> 'no-prompt'
2. Working folder contains a `skipCwd` entry (case-insensitive)      -> 'skip-cwd'
3. Meta record, or an origin other than a person (scheduled task,
   notification, another session)                                    -> 'not-typed'
4. A slash command, or text that starts with '/'                     -> 'command'
5. Trimmed text under 12 characters                                  -> 'short'
6. Longer than maxPromptChars (never above 4,000)                    -> 'too-long'
7. Any skipPromptPatterns match (case-sensitive)                      -> 'skip-pattern'
8. First route whose `any` matches and no `none` matches             -> 'routed', else 'no-route'

Patterns compile with Python's `re` in ASCII mode, which agrees with the plugin's JavaScript RegExp for
the constructs routes use (\\b \\s \\w, classes, alternation, {m,n}).
"""
from __future__ import annotations

import json
import re
import statistics
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

SAFE_NAME = re.compile(r'^[A-Za-z0-9_.:-]{1,64}$')
MIN_CHARS = 12
HARD_MAX_CHARS = 4000
KINDS = ('skills', 'agents', 'servers')
STATUSES = ('routed', 'no-route', 'command', 'short', 'too-long', 'skip-pattern', 'skip-cwd', 'not-typed', 'no-prompt')
TOP_N = 12


class RoutesError(ValueError):
    """The routes file is unreadable or has the wrong shape; the message names the field."""


@dataclass
class Route:
    id: str
    any: list
    none: list
    keep: dict | None  # {'skills': [...], 'agents': [...], 'servers': [...]} or None (route trims nothing)


@dataclass
class Routes:
    path: str
    routes: list = field(default_factory=list)
    skip_cwd: list = field(default_factory=list)
    max_chars: int = HARD_MAX_CHARS
    skip: list = field(default_factory=list)
    core: dict | None = None  # trim.core; None when the file has no `trim` block
    aliases: dict = field(default_factory=dict)


def _strings(value, where: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or any(not isinstance(v, str) for v in value):
        raise RoutesError(f'{where} must be a list of strings')
    return value


def _compile(patterns: list[str], flags: int, where: str) -> list:
    out = []
    for i, p in enumerate(patterns):
        try:
            out.append(re.compile(p, flags | re.ASCII))
        except re.error as err:
            raise RoutesError(f'{where}[{i}] is not a valid pattern ({err}): {p!r}') from err
    return out


def _keep(value, where: str) -> dict:
    if not isinstance(value, dict):
        raise RoutesError(f'{where} must be an object with skills, agents and servers lists')
    return {k: _strings(value.get(k), f'{where}.{k}') for k in KINDS}


def load_routes(path: Path) -> Routes:
    """Parse a session-routes.json file. Raises RoutesError naming the field that is wrong."""
    path = Path(path)
    try:
        raw = path.read_text(encoding='utf-8')
    except OSError as err:
        raise RoutesError(f'could not read routes file {path}: {err}') from err
    try:
        data = json.loads(raw.lstrip('﻿'))
    except json.JSONDecodeError as err:
        raise RoutesError(f'routes file {path} is not valid JSON: {err}') from err
    if not isinstance(data, dict):
        raise RoutesError(f'routes file {path} must hold an object')
    if not isinstance(data.get('routes'), list):
        raise RoutesError(f'routes file {path}: routes must be a list')
    max_chars = data.get('maxPromptChars')
    if max_chars is not None and (isinstance(max_chars, bool) or not isinstance(max_chars, (int, float))):
        raise RoutesError(f'routes file {path}: maxPromptChars must be a number')
    out = Routes(path=str(path),
                 skip_cwd=_strings(data.get('skipCwd'), 'skipCwd'),
                 max_chars=min(int(max_chars), HARD_MAX_CHARS) if max_chars and max_chars > 0 else HARD_MAX_CHARS,
                 skip=_compile(_strings(data.get('skipPromptPatterns'), 'skipPromptPatterns'), 0, 'skipPromptPatterns'))
    for i, r in enumerate(data['routes']):
        if not isinstance(r, dict):
            raise RoutesError(f'routes[{i}] must be an object')
        rid = r.get('id')
        if not isinstance(rid, str) or not SAFE_NAME.match(rid):
            raise RoutesError(f'routes[{i}].id must be 1-64 of A-Z a-z 0-9 _ . : -')
        out.routes.append(Route(
            id=rid,
            any=_compile(_strings(r.get('any'), f'routes[{i}].any'), re.IGNORECASE, f'routes[{i}].any'),
            none=_compile(_strings(r.get('none'), f'routes[{i}].none'), re.IGNORECASE, f'routes[{i}].none'),
            keep=None if r.get('keep') is None else _keep(r['keep'], f'routes[{i}].keep')))
    trim = data.get('trim')
    if trim is not None:
        if not isinstance(trim, dict):
            raise RoutesError('trim must be an object with core and serverAliases')
        out.core = _keep(trim.get('core') or {}, 'trim.core')
        aliases = trim.get('serverAliases') or {}
        if not isinstance(aliases, dict):
            raise RoutesError('trim.serverAliases must be an object of lists')
        out.aliases = {k.lower(): _strings(v, f'trim.serverAliases.{k}') for k, v in aliases.items()}
    return out


def decide(routes: Routes | None, p: dict | None) -> tuple[str, str]:
    """(status, route id) for one session's first prompt.

    p = {'text': str, 'cwd': str, 'command': bool, 'meta': bool, 'origin': str | None}, or None when the
    transcript has no user prompt. With no routes file, typed prompts come out as 'no-route'.
    """
    if p is None:
        return 'no-prompt', ''
    cfg = routes or Routes(path='')
    cwd = (p.get('cwd') or '').lower()
    if any(s and s.lower() in cwd for s in cfg.skip_cwd):
        return 'skip-cwd', ''
    if p.get('meta') or (p.get('origin') not in (None, 'human')):
        return 'not-typed', ''
    text = (p.get('text') or '').strip()
    if p.get('command') or text.startswith('/'):
        return 'command', ''
    if len(text) < MIN_CHARS:
        return 'short', ''
    if len(text) > cfg.max_chars:
        return 'too-long', ''
    if any(rx.search(text) for rx in cfg.skip):
        return 'skip-pattern', ''
    for r in cfg.routes:
        if any(rx.search(text) for rx in r.any) and not any(rx.search(text) for rx in r.none):
            return 'routed', r.id
    return 'no-route', ''


def wire(name: str) -> str:
    """An MCP server name as `mcp__<segment>__tool` spells it: everything outside [A-Za-z0-9_-] becomes '_'."""
    return re.sub(r'[^A-Za-z0-9_-]', '_', name)


def _matcher(entries: list[str]):
    exact = {e.lower() for e in entries if not e.endswith('*')}
    prefixes = [e[:-1].lower() for e in entries if e.endswith('*')]
    return lambda name: name.lower() in exact or any(name.lower().startswith(pre) for pre in prefixes)


def _server_matcher(entries: list[str], aliases: dict):
    expanded = []
    for e in entries:
        expanded += aliases.get(e.lower(), [e])
    m = _matcher([wire(e[:-1]) + '*' if e.endswith('*') else wire(e) for e in expanded])
    return lambda segment: m(wire(segment))


def keep_matchers(routes: Routes, route: Route) -> dict:
    """What a routed session keeps in its listings: trim.core plus the route's keep entries."""
    if route.keep is None:
        raise ValueError(f'route {route.id!r} has no keep list, so it trims nothing and keeps everything')
    core = routes.core or {k: [] for k in KINDS}
    return {'skills': _matcher(core['skills'] + route.keep['skills']),
            'agents': _matcher(core['agents'] + route.keep['agents']),
            'servers': _server_matcher(core['servers'] + route.keep['servers'], routes.aliases)}


def _entry_matcher(routes: Routes, kind: str, entry: str):
    return _server_matcher([entry], routes.aliases) if kind == 'servers' else _matcher([entry])


def _route_row(routes: Routes, r: Route, rows: list[dict]) -> dict:
    used = _used(rows)
    row = {'id': r.id, 'sessions': len(rows), 'ctx': sum(s['ctx'] for s in rows),
           'first_median': _median([s['first'] for s in rows]), 'has_keep': r.keep is not None,
           'used': {k: v[:TOP_N] for k, v in used.items()}, 'missing': {}, 'unused_keep': {}}
    if r.keep is None or routes.core is None or not rows:
        return row  # nothing is trimmed (no keep, or no trim block), or no session to judge the list by
    m = keep_matchers(routes, r)
    for k in KINDS:
        # used in this route's sessions but left out of its listings: Claude had to find it by name
        row['missing'][k] = [[n, c] for n, c in used[k] if not m[k](n)]
        # in the route's own keep list but used by none of its sessions
        row['unused_keep'][k] = [e for e in r.keep[k]
                                 if not any(_entry_matcher(routes, k, e)(n) for n, _ in used[k])]
    return row


def _used(rows: list[dict]) -> dict:
    """For each kind: [[name, sessions that used it], ...], most used first."""
    return {k: [[n, c] for n, c in Counter(x for r in rows for x in r[k]).most_common()] for k in KINDS}


def _median(vals: list[int]) -> int:
    return round(statistics.median(vals)) if vals else 0


def summarize(routes: Routes | None, sessions: list[dict]) -> dict:
    """sessions: [{'prompt': facts or None, 'ctx': int, 'first': int, 'skills': set, 'agents': set, 'servers': set}].

    Returns counts and names only: no prompt text, no folders."""
    for s in sessions:
        s['status'], s['route'] = decide(routes, s['prompt'])
    status = Counter(s['status'] for s in sessions)
    out = {
        'file': routes.path if routes else None,
        'route_count': len(routes.routes) if routes else 0,
        'sessions': len(sessions),
        'status': {k: status.get(k, 0) for k in STATUSES},
        'routes': [],
    }
    unrouted = [s for s in sessions if s['status'] == 'no-route']
    out['unrouted'] = {'sessions': len(unrouted), 'ctx': sum(s['ctx'] for s in unrouted),
                       'first_median': _median([s['first'] for s in unrouted]),
                       'no_mcp': sum(1 for s in unrouted if not s['servers']),
                       'used': {k: v[:TOP_N] for k, v in _used(unrouted).items()}}
    routed = [s for s in sessions if s['status'] == 'routed']
    out['routed_first_median'] = _median([s['first'] for s in routed])
    if routes is not None:
        out['routes'] = [_route_row(routes, r, [s for s in routed if s['route'] == r.id]) for r in routes.routes]
    return out
