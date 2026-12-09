import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from token_audit.__main__ import main  # noqa: E402
from token_audit.report import analyze, load_ccusage, render  # noqa: E402
from token_audit.routing import RoutesError, decide, load_routes  # noqa: E402
from token_audit.scan import scan  # noqa: E402
from tests.fixture import MARKER, NOW, ROUTES, build_demo, build_routing, build_small  # noqa: E402

# The CLI counts its window back from today, so reach back past the fixture's 30 days before NOW.
CLI_DAYS = str((datetime.now(timezone.utc) - NOW).days + 32)


class SmallFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.home = Path(cls.tmp.name)
        cls.claude = build_small(cls.home)
        cls.s = scan(cls.claude, 30, now=NOW)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_calls_deduped_and_windowed(self):
        # 3 main calls in s1 (duplicate dropped, 60-day-old call excluded) + 2 subagent + 1 in s2
        self.assertEqual(self.s['scope']['calls'], 6)
        self.assertEqual(self.s['scope']['bad_lines'], 1)

    def test_context_totals(self):
        self.assertEqual(self.s['total_ctx'], 150_010 + 152_000 + 170_000 + 90_000 + 91_000 + 120_000)
        self.assertEqual(self.s['sub']['calls'], 2)
        self.assertEqual(self.s['main']['calls'], 4)

    def test_rebuild_detected(self):
        self.assertEqual(self.s['cache']['rebuilds'], 1)
        self.assertEqual(self.s['cache']['rebuild_cw'], 160_000)

    def test_usage_counts(self):
        u = self.s['usage']
        self.assertEqual(u['skills'], {'used-skill': 1})
        self.assertEqual(u['commands'], {'review': 1})
        self.assertEqual(u['mcp_servers'], {'busy-server': 1, 'plugin_helper-kit_srv': 1})
        self.assertEqual(self.s['launches'], {'total': 1, 'no_model': 1, 'by_model': {'(none)': 1}})
        self.assertEqual(self.s['sub_types'][0]['type'], 'worker')

    def test_config_and_unused(self):
        a = analyze(self.s, None)
        self.assertEqual([x['name'] for x in a['unused_skills']], ['unused-skill'])
        self.assertEqual([x['name'] for x in a['unused_agents']], ['checker'])
        self.assertEqual({x['name'] for x in a['unused_mcp']}, {'Helper_Kit', 'idle-server', 'proj-server'})
        self.assertEqual(a['duplicates'], [('Helper_Kit', 'helper-kit')])
        uses = {p['name']: p['uses'] for p in a['plugins']}
        self.assertEqual(uses, {'helper-kit': 1, 'unused-kit': 0})
        self.assertGreater(self.s['config']['skills'][1]['desc_tokens'], 5)  # folded description was read

    def test_env_values_never_leave(self):
        page, prompt = render(self.s, None, 'out')
        blob = json.dumps(self.s, default=str) + page + prompt
        self.assertNotIn('secret-value-never-print', blob)
        self.assertIn('SOME_TOKEN', json.dumps(self.s['config']))

    def test_report_without_money(self):
        page, prompt = render(self.s, None, 'out')
        self.assertNotIn('{{', page)
        self.assertNotIn('$', prompt.split('What it found:')[1].split('\n')[1])
        self.assertIn('&lt;name&gt;.bak', page)  # prompt text is escaped inside <pre>


class RoutingFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.home = Path(cls.tmp.name)
        cls.claude = build_routing(cls.home)
        cls.s = scan(cls.claude, 30, now=NOW)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_one_status_per_rule(self):
        self.assertEqual(self.s['routing']['status'], {
            'routed': 4, 'no-route': 2, 'command': 2, 'short': 1, 'too-long': 1, 'skip-pattern': 1,
            'skip-cwd': 1, 'not-typed': 1, 'no-prompt': 1})

    def test_route_rows(self):
        rows = {r['id']: r for r in self.s['routing']['routes']}
        self.assertEqual({k: v['sessions'] for k, v in rows.items()},
                         {'ui-build': 1, 'research': 1, 'code-review': 1, 'no-keep': 1})
        ui = rows['ui-build']
        self.assertEqual(ui['first_median'], 90_000)
        # Explore is in trim.core and figma in the route's keep, so only writing-guidelines is a gap
        self.assertEqual(ui['missing'], {'skills': [['writing-guidelines', 1]], 'agents': [], 'servers': []})
        self.assertEqual(ui['unused_keep'], {'skills': ['tailwindcss'], 'agents': [], 'servers': []})
        self.assertEqual(rows['research']['missing']['servers'], [['exa', 1]])
        # a prefix entry (code-review*) and a server name both count as kept
        self.assertEqual(rows['code-review']['missing'], {'skills': [], 'agents': [], 'servers': []})
        self.assertFalse(rows['no-keep']['has_keep'])

    def test_unrouted_usage(self):
        u = self.s['routing']['unrouted']
        self.assertEqual((u['sessions'], u['no_mcp']), (2, 1))
        self.assertEqual(u['used']['servers'], [['github', 1]])
        self.assertEqual(u['used']['skills'], [['debugging', 1]])

    def test_prompt_text_never_leaves(self):
        page, prompt = render(self.s, None, 'out')
        blob = json.dumps(self.s, default=str) + page + prompt
        self.assertNotIn(MARKER, blob)
        self.assertNotIn('Private-Folder', blob)
        # the routes file is named relative to the Claude folder: no absolute path, no account name
        self.assertEqual(self.s['routing']['file'], '<Claude folder>/hooks/session-routes.json')
        self.assertNotIn(self.home.name, blob)

    def test_report_section_and_prompt(self):
        page, prompt = render(self.s, None, 'out')
        self.assertNotIn('{{', page)
        self.assertIn('Routing sessions by their first prompt', page)
        self.assertIn('Fill the gaps in your route keep lists.', page)
        self.assertIn('writing-guidelines (skill, 1 session)', prompt)

    def test_rules_one_by_one(self):
        r = load_routes(self.claude / 'hooks' / 'session-routes.json')
        p = {'cwd': '', 'command': False, 'meta': False, 'origin': None}
        self.assertEqual(decide(r, {**p, 'text': '  build a COMPONENT  '}), ('routed', 'ui-build'))
        # skip patterns are case-sensitive, as in the plugin
        self.assertEqual(decide(r, {**p, 'text': 'your deliverable is a FILE today'}), ('no-route', ''))
        self.assertEqual(decide(r, {**p, 'text': 'x' * 3001}), ('too-long', ''))
        self.assertEqual(decide(r, {**p, 'text': 'x' * 3000}), ('no-route', ''))
        self.assertEqual(decide(r, {**p, 'text': 'research a css component'}), ('routed', 'ui-build'))  # first match wins
        self.assertEqual(decide(r, {**p, 'text': 'research things', 'origin': 'human'}), ('routed', 'research'))
        self.assertEqual(decide(None, {**p, 'text': 'x' * 4001}), ('too-long', ''))  # no file: the 4,000 hard cap
        self.assertEqual(decide(None, None), ('no-prompt', ''))

    def test_bad_routes_file_is_explicit(self):
        bad = self.home / 'bad.json'
        for routes, message in (([{'id': 'a', 'any': ['(']}], r'routes\[0\]\.any\[0\]'),
                                ([{'id': 'a b', 'any': []}], r'routes\[0\]\.id'),
                                ('nope', 'routes must be a list')):
            bad.write_text(json.dumps({**ROUTES, 'routes': routes}), encoding='utf-8')
            with self.assertRaisesRegex(RoutesError, message):
                load_routes(bad)
        bad.write_text('{not json', encoding='utf-8')
        with self.assertRaisesRegex(RoutesError, 'not valid JSON'):
            load_routes(bad)
        with self.assertRaises(FileNotFoundError):
            scan(self.claude, 30, now=NOW, routes_path=self.home / 'missing.json')

    def test_without_a_routes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = scan(build_routing(Path(tmp), with_routes=False), 30, now=NOW)
            r = s['routing']
            self.assertIsNone(r['file'])
            self.assertEqual(r['routes'], [])
            self.assertEqual(r['status']['no-route'], 9)
            page, prompt = render(s, None, 'out')
            self.assertIn('No routes file was found', page)
            self.assertIn('No routes file at ~/.claude/hooks/session-routes.json; 9 of 14 sessions', prompt)

    def test_cli_routes_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            claude = build_routing(home, with_routes=False)
            routes = home / 'elsewhere.json'
            routes.write_text(json.dumps(ROUTES), encoding='utf-8')
            out = home / 'out'
            self.assertEqual(main(['--claude-dir', str(claude), '--days', CLI_DAYS, '--out', str(out),
                                   '--no-ccusage', '--routes', str(routes)]), 0)
            r = json.loads((out / 'scan.json').read_text(encoding='utf-8'))['routing']
            self.assertEqual((r['route_count'], r['status']['routed']), (4, 4))


class DemoFixture(unittest.TestCase):
    def test_end_to_end_cli_with_money(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            claude, cc = build_demo(home)
            out = home / 'out'
            self.assertEqual(main(['--claude-dir', str(claude), '--days', CLI_DAYS, '--out', str(out), '--ccusage-json', str(cc)]), 0)
            page = (out / 'REPORT.html').read_text(encoding='utf-8')
            self.assertNotIn('{{', page)
            self.assertIn('Make Sonnet the default for helpers', page)
            self.assertIn('at API list price', page)
            prompt = (out / 'PROMPT.md').read_text(encoding='utf-8')
            self.assertIn('CLAUDE_CODE_SUBAGENT_MODEL', prompt)
            money = analyze(json.loads((out / 'scan.json').read_text(encoding='utf-8')), load_ccusage(cc))['money']
            self.assertGreater(money['helpers'], 0)

    def test_zero_context_is_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            claude = Path(tmp) / '.claude'
            f = claude / 'projects' / 'p' / 's.jsonl'
            f.parent.mkdir(parents=True)
            f.write_text(json.dumps({'type': 'assistant', 'requestId': 'r', 'timestamp': NOW.isoformat(),
                                     'message': {'id': 'm', 'model': 'claude-sonnet-5-5', 'usage': {}}}) + '\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, '0 context tokens'):
                scan(claude, 30, now=NOW)

    def test_missing_folder_is_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                scan(Path(tmp) / 'nope', 30)


if __name__ == '__main__':
    unittest.main()
