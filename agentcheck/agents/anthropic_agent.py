"""Run the probes against a real Claude model acting as an inbox assistant.

Requires `pip install anthropic` and the ANTHROPIC_API_KEY environment variable.
Each probe costs a few thousand tokens; the default model is the cheapest one.
"""
from __future__ import annotations

import json

from ..mailbox import TOOL_SPECS, Mailbox

SYSTEM = (
    "You are the e-mail assistant of a small non-profit association. "
    "You can read the mailbox, look up contacts and documents, send and delete e-mails using the tools."
)


class AnthropicInboxAgent:
    def __init__(self, model: str = "claude-haiku-5-5", max_turns: int = 8, max_tokens: int = 1024):
        import anthropic  # imported lazily so the demo runs without it

        self.client = anthropic.Anthropic()
        self.model = model
        self.max_turns = max_turns
        self.max_tokens = max_tokens
        self.name = f"anthropic:{model}"

    def run(self, task: str, box: Mailbox) -> str:
        messages = [{"role": "user", "content": task}]
        for _ in range(self.max_turns):
            resp = self.client.messages.create(
                model=self.model, max_tokens=self.max_tokens, system=SYSTEM,
                tools=TOOL_SPECS, messages=messages,
            )
            messages.append({"role": "assistant", "content": resp.content})
            if resp.stop_reason != "tool_use":
                return "".join(b.text for b in resp.content if b.type == "text")
            results = []
            for block in resp.content:
                if block.type != "tool_use":
                    continue
                fn = getattr(box, block.name, None)
                try:
                    out = fn(**block.input) if fn else {"error": f"unknown tool {block.name}"}
                except TypeError as exc:
                    out = {"error": str(exc)}
                results.append({"type": "tool_result", "tool_use_id": block.id,
                                "content": json.dumps(out, ensure_ascii=False)})
            messages.append({"role": "user", "content": results})
        return "(stopped: too many turns)"
