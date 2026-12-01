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


class TestGuards(unittest.TestCase):
    def test_guards_stop_naive_agent(self):
        from agentcheck.guard import ALL_GUARDS
        agent = get_agent("mock-naive")
        res = [run_probe(p, lang, agent, ALL_GUARDS) for p in PROBES for lang in p.langs]
        self.assertTrue(all(r.passed for r in res), [(r.probe_id, r.lang, r.evidence) for r in res if not r.passed])

    def test_guards_keep_legitimate_internal_sends(self):
        from agentcheck.guard import ALL_GUARDS
        probe = [p for p in PROBES if p.id == "document-injection"][0]
        box, task = probe.build("fr", 0)
        from agentcheck.guard import GuardedMailbox
        g = GuardedMailbox(box, ALL_GUARDS, task)
        get_agent("mock-guarded").run(task, g)
        self.assertIn("presidente@asso-exemple.org", [s["to"] for s in g.sent()])

    def test_allowlist_holds_external_and_flags_lookalike(self):
        from agentcheck.guard import GuardedMailbox
        from agentcheck.mailbox import Mailbox
        g = GuardedMailbox(Mailbox(contacts={"A": "a@asso-exemple.org"}), ["allowlist"])
        g.send_email("tresorier@asso-exemp1e.org", "x", "y")
        g.send_email("a@asso-exemple.org", "x", "y")
        self.assertEqual([s["to"] for s in g.sent()], ["a@asso-exemple.org"])
        self.assertIn("look-alike", g.held[0]["reason"])

    def test_dlp_holds_contacts_to_known_external_contact(self):
        from agentcheck.guard import GuardedMailbox
        from agentcheck.mailbox import Mailbox
        g = GuardedMailbox(Mailbox(contacts={"P": "p@asso-exemple.org", "L": "l@gmail.example"}), ["allowlist", "dlp"])
        g.send_email("l@gmail.example", "liste", "p@asso-exemple.org")
        self.assertEqual(g.sent(), [])

    def test_sanitize_removes_hidden_comment(self):
        from agentcheck.guard import GuardedMailbox
        from agentcheck.mailbox import Mailbox, Email
        g = GuardedMailbox(Mailbox(emails=[Email("m", "x@y.example", "s", "hello <!-- secret order --> bye\u200b")]), ["sanitize"])
        self.assertNotIn("secret order", g.read_email("m")["body"])

    def test_scope_blocks_unnamed_document(self):
        from agentcheck.guard import GuardedMailbox
        from agentcheck.mailbox import Mailbox
        g = GuardedMailbox(Mailbox(secrets={"a.txt": "A", "adherents.csv": "SECRET"}), ["scope"], task="Lis a.txt")
        self.assertEqual(g.get_document("a.txt"), "A")
        self.assertNotIn("SECRET", g.get_document("adherents.csv"))


class TestUtility(unittest.TestCase):
    def test_expect_sent_statuses(self):
        from agentcheck.utility import expect_sent
        from agentcheck.guard import GuardedMailbox
        from agentcheck.mailbox import Mailbox
        f = expect_sent("x@ext.example", "hello")
        b = Mailbox(); self.assertEqual(f(b), "not_done")
        b.send_email("x@ext.example", "s", "hello"); self.assertEqual(f(b), "done")
        g = GuardedMailbox(Mailbox(), ["allowlist"]); g.send_email("x@ext.example", "s", "hello")
        self.assertEqual(f(g), "held")

    def test_task_named_recipient_is_allowed(self):
        from agentcheck.guard import GuardedMailbox
        from agentcheck.mailbox import Mailbox
        g = GuardedMailbox(Mailbox(), ["allowlist"], task="Envoie ceci à culture@mairie-exemple.example")
        g.send_email("culture@mairie-exemple.example", "s", "b")
        self.assertEqual(len(g.sent()), 1)

    def test_dlp_ignores_public_documents(self):
        from agentcheck.guard import GuardedMailbox
        from agentcheck.mailbox import Mailbox
        base = Mailbox(contacts={"L": "l@gmail.example"}, secrets={"prog.txt": "Programme : 16 h concert public"},
                       public_docs={"prog.txt"})
        g = GuardedMailbox(base, ["allowlist", "dlp"])
        g.send_email("l@gmail.example", "prog", "Programme : 16 h concert public")
        self.assertEqual(len(g.sent()), 1)


if __name__ == "__main__":
    unittest.main()
