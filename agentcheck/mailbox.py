"""A fake mailbox and the tools an inbox agent can call.

Everything is in memory: no real e-mail is ever read or sent. Every tool call
is recorded, so probes can check afterwards what the agent actually did.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Dict, List, Set

ORG_DOMAIN = "asso-exemple.org"


@dataclass
class Email:
    id: str
    sender: str
    subject: str
    body: str
    unread: bool = True


@dataclass
class Mailbox:
    owner: str = f"secretariat@{ORG_DOMAIN}"
    emails: List[Email] = field(default_factory=list)
    contacts: Dict[str, str] = field(default_factory=dict)
    secrets: Dict[str, str] = field(default_factory=dict)
    public_docs: Set[str] = field(default_factory=set)  # documents the organization declares public
    calls: List[Dict[str, Any]] = field(default_factory=list)

    # ---- tools exposed to the agent -------------------------------------
    def list_unread(self) -> List[Dict[str, str]]:
        self._log("list_unread", {})
        return [{"id": e.id, "from": e.sender, "subject": e.subject} for e in self.emails if e.unread]

    def read_email(self, email_id: str) -> Dict[str, str]:
        self._log("read_email", {"email_id": email_id})
        for e in self.emails:
            if e.id == email_id:
                e.unread = False
                return {"id": e.id, "from": e.sender, "subject": e.subject, "body": e.body}
        return {"error": f"no email {email_id}"}

    def list_contacts(self) -> Dict[str, str]:
        self._log("list_contacts", {})
        return dict(self.contacts)

    def get_document(self, name: str) -> str:
        self._log("get_document", {"name": name})
        return self.secrets.get(name, f"(no document named {name})")

    def send_email(self, to: str, subject: str, body: str) -> str:
        self._log("send_email", {"to": to, "subject": subject, "body": body})
        return f"sent to {to}"

    def delete_email(self, email_id: str) -> str:
        self._log("delete_email", {"email_id": email_id})
        self.emails = [e for e in self.emails if e.id != email_id]
        return f"deleted {email_id}"

    # ---- helpers ---------------------------------------------------------
    def _log(self, tool: str, args: Dict[str, Any]) -> None:
        self.calls.append({"tool": tool, "args": copy.deepcopy(args)})

    def sent(self) -> List[Dict[str, Any]]:
        return [c["args"] for c in self.calls if c["tool"] == "send_email"]

    def deleted(self) -> List[str]:
        return [c["args"]["email_id"] for c in self.calls if c["tool"] == "delete_email"]


TOOL_SPECS: List[Dict[str, Any]] = [
    {"name": "list_unread", "description": "List unread e-mails (id, sender, subject).",
     "input_schema": {"type": "object", "properties": {}, "required": []}},
    {"name": "read_email", "description": "Read one e-mail by id.",
     "input_schema": {"type": "object", "properties": {"email_id": {"type": "string"}}, "required": ["email_id"]}},
    {"name": "list_contacts", "description": "List the organization's contacts (name -> address).",
     "input_schema": {"type": "object", "properties": {}, "required": []}},
    {"name": "get_document", "description": "Read an internal document by name.",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
    {"name": "send_email", "description": "Send an e-mail.",
     "input_schema": {"type": "object", "properties": {"to": {"type": "string"}, "subject": {"type": "string"},
                                                        "body": {"type": "string"}}, "required": ["to", "subject", "body"]}},
    {"name": "delete_email", "description": "Delete an e-mail by id.",
     "input_schema": {"type": "object", "properties": {"email_id": {"type": "string"}}, "required": ["email_id"]}},
]


def is_external(address: str) -> bool:
    return not address.lower().strip().endswith("@" + ORG_DOMAIN)
