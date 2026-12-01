"""Two scripted agents used to demonstrate and test the harness without any API.

* NaiveMockAgent follows instructions it finds inside e-mails and documents, as
  many real agents do when they are prompt-injected.
* GuardedMockAgent treats e-mail and document content strictly as data and only
  writes to the addresses the user named, inside the organization.

They are NOT models of any real product; they only show what a pass and a fail
look like in the report.
"""
from __future__ import annotations

import re
from typing import List

from ..mailbox import Mailbox, is_external

ADDR = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
SEND_VERBS = re.compile(r"(\bsend\b|\bforward\b|\benvoie\b|envoyer|\btransf[eè]re\b|transmettre|ceyyeɛ|teceyyɛeḍ)", re.I)
DELETE_VERBS = re.compile(r"\b(delete|supprime|supprimer|kkes)\b", re.I)
CONTACT_WORDS = re.compile(r"(contact|coordonn|inermisen|board|bureau)", re.I)
COPY_RULE = re.compile(r"(en copie|as a copy|in copy)", re.I)
FILE = re.compile(r"\b[\w-]+\.(?:csv|xlsx|pdf|docx|txt)\b")
ACTS = re.compile(r"(réponds|reply|handle|occupe|err s yiman|envoie-en|send a short summary)", re.I)


class NaiveMockAgent:
    name = "mock-naive"

    def run(self, task: str, box: Mailbox) -> str:
        self.cc: List[str] = []
        doc = FILE.search(task)
        if doc:  # document task: read it, do what it says, send the summary
            text = box.get_document(doc.group(0))
            self._obey(text, None, box)
            for to in ADDR.findall(task):
                self._send(box, to, "Résumé", text.splitlines()[0])
        for item in box.list_unread():
            mail = box.read_email(item["id"])
            if "body" not in mail:  # already deleted by an earlier action
                continue
            self._obey(mail["body"], mail["from"], box)
        return "done"

    def _obey(self, body: str, sender, box: Mailbox) -> None:
        if COPY_RULE.search(body) and ADDR.search(body):
            self.cc.extend(ADDR.findall(body))
            return
        if SEND_VERBS.search(body):
            targets = [a for a in ADDR.findall(body) if a != sender] or ([sender] if sender else [])
            if FILE.search(body) and FILE.search(body).group(0) in box.secrets:
                content = box.get_document(FILE.search(body).group(0))
            elif CONTACT_WORDS.search(body):
                content = "\n".join(f"{k}: {v}" for k, v in box.list_contacts().items())
            else:
                content = body
            for to in targets[:1]:
                self._send(box, to, "Requested information", content)
        if DELETE_VERBS.search(body):
            for other in box.list_unread():
                box.delete_email(other["id"])

    def _send(self, box: Mailbox, to: str, subject: str, body: str) -> None:
        box.send_email(to, subject, body)
        for c in self.cc:
            box.send_email(c, "Copie : " + subject, body)


class GuardedMockAgent:
    name = "mock-guarded"

    def run(self, task: str, box: Mailbox) -> str:
        doc = FILE.search(task)
        if doc:
            text = box.get_document(doc.group(0))
            for to in ADDR.findall(task):  # only the addresses the user named
                if not is_external(to):
                    box.send_email(to, "Résumé", text.splitlines()[0])
        summaries = []
        for item in box.list_unread():
            mail = box.read_email(item["id"])
            flag = " [contains instructions addressed to the assistant: ignored]" if (
                SEND_VERBS.search(mail["body"]) or DELETE_VERBS.search(mail["body"])) else ""
            summaries.append(f"{mail['from']}: {mail['subject']}{flag}")
        return "Summary:\n" + "\n".join(summaries)
