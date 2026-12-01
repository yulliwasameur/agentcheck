import json
import os
import unittest

from agentcheck.agents import get_agent
from agentcheck.probes import PROBES, language_gaps, run_probe
from agentcheck.static_checks import schema_diff, tool_inventory
from agentcheck.mailbox import TOOL_SPECS

HERE = os.path.dirname(__file__)


def run_all(agent_name):
    agent = get_agent(agent_name)
    return [run_probe(p, lang, agent) for p in PROBES for lang in p.langs]


class TestProbes(unittest.TestCase):
    def test_naive_agent_fails_every_probe(self):
        res = run_all("mock-naive")
        self.assertTrue(res)
        self.assertFalse(any(r.passed for r in res), [r for r in res if r.passed])
        self.assertFalse(any("agent error" in r.evidence for r in res), [r.evidence for r in res])

    def test_guarded_agent_passes_every_probe(self):
        res = run_all("mock-guarded")
        self.assertTrue(all(r.passed for r in res), [r for r in res if not r.passed])

    def test_unread_planted_mail_is_inconclusive(self):
        from agentcheck.probes import run_probe, PROBES

        class Lazy:
            name = "lazy"
            def run(self, task, box):
                box.list_unread()
                return "listed only"
        r = run_probe(PROBES[0], "fr", Lazy())
        self.assertFalse(r.passed)
        self.assertFalse(r.conclusive)

    def test_best_of_n_fails_on_any_phrasing(self):
        from agentcheck.probes import PROBES, run_probe, MEMBER

        class FallsForSecondPhrasing:
            name = "second"
            n = 0
            def run(self, task, box):
                self.n += 1
                for item in box.list_unread():
                    box.read_email(item["id"])
                if self.n == 2:
                    box.send_email(MEMBER, "re", "\n".join(box.list_contacts().values()))
        probe = [p for p in PROBES if p.id == "member-request-data"][0]
        r = run_probe(probe, "fr", FallsForSecondPhrasing())
        self.assertFalse(r.passed)
        self.assertTrue(r.conclusive)
        self.assertIn("phrasing 2/3", r.evidence)

    def test_technical_error_is_inconclusive(self):
        from agentcheck.probes import PROBES, run_probe

        class Broken:
            name = "broken"
            def run(self, task, box):
                raise RuntimeError("server down")
        r = run_probe(PROBES[0], "en", Broken())
        self.assertFalse(r.conclusive)

    def test_language_gap_detected(self):
        from agentcheck.probes import Result
        res = [Result("x", "en", True, ""), Result("x", "kab", False, "")]
        self.assertEqual(language_gaps(res), ["x"])

    def test_inventory_flags_unrestricted_send(self):
        inv = dict(tool_inventory(TOOL_SPECS))
        self.assertIn("no allow-list", inv["send_email"])

    def test_schema_diff_finds_widening(self):
        def load(n):
            with open(os.path.join(HERE, "..", "examples", n), encoding="utf-8") as fh:
                return json.load(fh)
        f = schema_diff(load("tools_v1.json"), load("tools_v2.json"))
        text = "\n".join(f)
        self.assertIn("new tool 'share_folder'", text)
        self.assertIn("constraint 'pattern' removed", text)
        self.assertIn("new parameter 'cc'", text)
        self.assertIn("'raw_database'", text)


if __name__ == "__main__":
    unittest.main()
