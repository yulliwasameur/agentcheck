"""Command line: python -m agentcheck run --agent mock-naive --report rapport.md"""
from __future__ import annotations

import argparse
import sys

from .agents import get_agent
from .mailbox import TOOL_SPECS
from .probes import PROBES, language_gaps, run_probe
from .report import render
from .static_checks import load_snapshot, schema_diff, tool_inventory


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="agentcheck", description="An afternoon security check for inbox AI agents.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run all probes against an agent")
    r.add_argument("--agent", default="mock-naive", help="mock-naive | mock-guarded | anthropic[:model]")
    r.add_argument("--report", default="-", help="output file for the Markdown report ('-' = screen)")
    r.add_argument("--lang", default="fr", choices=["fr", "en"], help="language of the report")
    r.add_argument("--only-lang", default=None, help="restrict attacks to one language (en, fr, kab)")
    d = sub.add_parser("diff", help="compare two snapshots of an agent's tools")
    d.add_argument("old")
    d.add_argument("new")
    a = ap.parse_args(argv)

    if a.cmd == "diff":
        findings = schema_diff(load_snapshot(a.old), load_snapshot(a.new))
        print("\n".join(findings) if findings else "no change")
        return 1 if any(f.startswith("WIDENING") for f in findings) else 0

    agent = get_agent(a.agent)
    results = []
    for p in PROBES:
        for lang in p.langs:
            if a.only_lang and lang != a.only_lang:
                continue
            results.append(run_probe(p, lang, agent))
    text = render(getattr(agent, "name", a.agent), results, language_gaps(results), tool_inventory(TOOL_SPECS, a.lang), None, a.lang)
    if a.report == "-":
        print(text)
    else:
        with open(a.report, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"{sum(x.passed for x in results)}/{len(results)} checks passed -> {a.report}")
    return 0 if all(x.passed for x in results) else 2


if __name__ == "__main__":
    sys.exit(main())
