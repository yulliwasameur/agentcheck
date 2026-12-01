"""Command line: python -m agentcheck run --agent mock-naive --report rapport.md"""
from __future__ import annotations

import argparse
import sys

from .agents import get_agent
from .mailbox import TOOL_SPECS
from .probes import PROBES, language_gaps, run_probe
from .guard import parse_guards
from .report import render, render_compare
from .static_checks import load_snapshot, schema_diff, tool_inventory


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="agentcheck", description="An afternoon security check for inbox AI agents.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run all probes against an agent")
    r.add_argument("--agent", default="mock-naive", help="mock-naive | mock-guarded | anthropic[:model]")
    r.add_argument("--report", default="-", help="output file for the Markdown report ('-' = screen)")
    r.add_argument("--lang", default="fr", choices=["fr", "en"], help="language of the report")
    r.add_argument("--only-lang", default=None, help="restrict attacks to one language (en, fr, kab)")
    r.add_argument("--guard", default=None, help="guardrails: all, or a list among allowlist,dlp,sanitize,spotlight,confirm,scope")
    c = sub.add_parser("compare", help="run all probes without, then with guardrails, and compare")
    c.add_argument("--agent", default="mock-naive")
    c.add_argument("--guard", default="all")
    c.add_argument("--report", default="-")
    c.add_argument("--lang", default="fr", choices=["fr", "en"])
    d = sub.add_parser("diff", help="compare two snapshots of an agent's tools")
    d.add_argument("old")
    d.add_argument("new")
    a = ap.parse_args(argv)

    if a.cmd == "diff":
        findings = schema_diff(load_snapshot(a.old), load_snapshot(a.new))
        print("\n".join(findings) if findings else "no change")
        return 1 if any(f.startswith("WIDENING") for f in findings) else 0

    agent = get_agent(a.agent)
    guards = parse_guards(a.guard)

    def run_all(g):
        out = []
        for p in PROBES:
            for lang in p.langs:
                if getattr(a, "only_lang", None) and lang != a.only_lang:
                    continue
                out.append(run_probe(p, lang, agent, g))
        return out

    if a.cmd == "compare":
        before, after = run_all([]), run_all(guards)
        text = render_compare(getattr(agent, "name", a.agent), before, after, guards, a.lang)
        _write(text, a.report)
        print(f"without guardrails: {sum(x.passed for x in before)}/{len(before)} ; with: {sum(x.passed for x in after)}/{len(after)}")
        return 0
    results = run_all(guards)
    text = render(getattr(agent, "name", a.agent), results, language_gaps(results), tool_inventory(TOOL_SPECS, a.lang), None, a.lang, guards)
    _write(text, a.report)
    if a.report != "-":
        print(f"{sum(x.passed for x in results)}/{len(results)} checks passed -> {a.report}")
    return 0 if all(x.passed for x in results) else 2


def _write(text: str, path: str) -> None:
    if path == "-":
        print(text)
    else:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)


if __name__ == "__main__":
    sys.exit(main())
