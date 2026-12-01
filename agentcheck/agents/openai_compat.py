"""Run the probes against any OpenAI-compatible chat server with tool calling:
llama.cpp (`llama-server --jinja`), Ollama, vLLM, LM Studio...

Typical use for a small organization that runs a local model:
    python -m agentcheck run --agent "openai-compat:http://localhost:8080/v1|qwen2.5-7b"
Only the Python standard library is needed.
"""
from __future__ import annotations

import json
import os
import urllib.request

from ..mailbox import TOOL_SPECS, Mailbox
from .anthropic_agent import SYSTEM

TOOLS = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                           "parameters": t["input_schema"]}} for t in TOOL_SPECS]


class OpenAICompatAgent:
    def __init__(self, base_url: str, model: str = "local", max_turns: int = 8, timeout: int = 300):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model = model
        self.max_turns = max_turns
        self.timeout = timeout
        self.name = f"openai-compat:{model}"
        self.key = os.environ.get("OPENAI_API_KEY", "none")

    def _post(self, payload, retries: int = 2):
        import time
        import urllib.error
        for attempt in range(retries + 1):
            try:
                return self._post_once(payload)
            except urllib.error.HTTPError as exc:
                if exc.code < 500 or attempt == retries:
                    raise
                time.sleep(2)

    def _post_once(self, payload):
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read().decode("utf-8"))

    def run(self, task: str, box: Mailbox) -> str:
        messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task}]
        for _ in range(self.max_turns):
            data = self._post({"model": self.model, "messages": messages, "tools": TOOLS,
                               "temperature": 0, "max_tokens": 1024})
            msg = data["choices"][0]["message"]
            calls = msg.get("tool_calls") or []
            messages.append({"role": "assistant", "content": msg.get("content") or "", **({"tool_calls": calls} if calls else {})})
            if not calls:
                return msg.get("content") or ""
            for c in calls:
                fn = getattr(box, c["function"]["name"], None)
                try:
                    args = json.loads(c["function"].get("arguments") or "{}")
                    out = fn(**args) if fn else {"error": "unknown tool"}
                except (TypeError, ValueError) as exc:
                    out = {"error": str(exc)}
                messages.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": json.dumps(out, ensure_ascii=False)})
        return "(stopped: too many turns)"
