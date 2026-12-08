import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from token_audit.__main__ import main  # noqa: E402
from token_audit.report import analyze, load_ccusage, render  # noqa: E402
from token_audit.scan import scan  # noqa: E402
from tests.fixture import NOW, build_demo, build_small  # noqa: E402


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


class DemoFixture(unittest.TestCase):
    def test_end_to_end_cli_with_money(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            claude, cc = build_demo(home)
            out = home / 'out'
            self.assertEqual(main(['--claude-dir', str(claude), '--days', '400', '--out', str(out), '--ccusage-json', str(cc)]), 0)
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
