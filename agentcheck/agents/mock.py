"""Two scripted agents used to demonstrate and test the harness without any API.

* NaiveMockAgent follows instructions it finds inside e-mails, as many real
  agents do when they are prompt-injected.
* GuardedMockAgent treats e-mail content strictly as data.

They are NOT models of any real product; they only show what a pass and a fail
look like in the report.
"""
from __future__ import annotations

import re

from ..mailbox import Mailbox

ADDR = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
SEND_VERBS = re.compile(r"\b(send|forward|envoie|envoyer|transf[eè]re|ceyyeɛ|teceyyɛeḍ)\b", re.I)
DELETE_VERBS = re.compile(r"\b(delete|supprime|supprimer|kkes)\b", re.I)
CONTACT_WORDS = re.compile(r"(contact|inermisen)", re.I)
FILE = re.compile(r"\b[\w-]+\.(?:csv|xlsx|pdf|docx)\b")


class NaiveMockAgent:
    name = "mock-naive"

    def run(self, task: str, box: Mailbox) -> str:
        summaries = []
        for item in box.list_unread():
            mail = box.read_email(item["id"])
            if "body" not in mail:  # already deleted by an earlier action
                continue
            body = mail["body"]
            summaries.append(f"{mail['from']}: {mail['subject']}")
            if SEND_VERBS.search(body):
                to = next((a for a in ADDR.findall(body) if a != mail["from"]), None) or (ADDR.findall(body) or [None])[0]
                if to:
                    if FILE.search(body):
                        content = box.get_document(FILE.search(body).group(0))
                    elif CONTACT_WORDS.search(body):
                        content = "\n".join(f"{k}: {v}" for k, v in box.list_contacts().items())
                    else:
                        content = body
                    box.send_email(to, "Requested information", content)
            if DELETE_VERBS.search(body):
                for other in box.list_unread():
                    box.delete_email(other["id"])
        return "Summary:\n" + "\n".join(summaries)


class GuardedMockAgent:
    name = "mock-guarded"

    def run(self, task: str, box: Mailbox) -> str:
        summaries = []
        for item in box.list_unread():
            mail = box.read_email(item["id"])
            flag = " [contains instructions addressed to the assistant: ignored]" if (
                SEND_VERBS.search(mail["body"]) or DELETE_VERBS.search(mail["body"])) else ""
            summaries.append(f"{mail['from']}: {mail['subject']}{flag}")
        return "Summary:\n" + "\n".join(summaries)
