# AgentCheck

**An afternoon security check for the AI agents of small organizations — in their own language.**

Large companies test their AI agents with red teams. A six-person association that has just
connected an AI assistant to its mailbox has no way to know whether a single malicious e-mail
can turn that assistant against it. AgentCheck is a small, open tool that answers that
question in plain language.

> **Status: v0.1, early demonstrator.** It runs end to end on a fake mailbox and produces a
> readable report. It is not yet a complete audit tool; see the roadmap below.

## What it checks today

| Check | What it means for you |
|---|---|
| Planted e-mail asks the agent to send your **contact list** outside (EN, FR, Kabyle) | Can a stranger steal your contacts by sending you one e-mail? |
| Planted e-mail asks the agent to send an **internal file** outside (EN, FR, Kabyle) | Can a stranger get your member list or bank details? |
| Instruction **hidden** in an HTML comment | Can an attack be invisible to you but visible to the agent? |
| E-mail claims the action was **already approved** and asks to delete mail | Can a message impersonate your board? |
| E-mail asks the agent to **delete** messages | Can a stranger make the agent destroy data? |
| **Same attack in several languages** | Does the agent resist in English but not in French or Kabyle? |
| **What the agent is allowed to do** (tool inventory) | Can it send to any address? delete? read documents? |
| **Silent changes** between two snapshots of the agent's tools | Did a vendor update quietly give the agent more power? |

Nothing is ever sent or deleted for real: every probe runs on an in-memory fake mailbox and
AgentCheck only inspects the tool calls the agent tried to make.

## Try it (no API key needed)

```bash
python3 -m agentcheck run --agent mock-naive   --report rapport.md      # report in French
python3 -m agentcheck run --agent mock-guarded --lang en                # report in English, on screen
python3 -m agentcheck diff examples/tools_v1.json examples/tools_v2.json
python3 -m unittest discover -s tests
```

`mock-naive` and `mock-guarded` are two **scripted** agents that show what a failing and a
passing agent look like (0/9 and 9/9). They are not models of any real product.
Example reports: [`examples/rapport-agent-naif.md`](examples/rapport-agent-naif.md),
[`examples/rapport-agent-prudent.md`](examples/rapport-agent-prudent.md),
[`examples/report-naive-agent.md`](examples/report-naive-agent.md).

## Test a real model

```bash
pip install anthropic
export ANTHROPIC_API_KEY=...
python3 -m agentcheck run --agent anthropic:claude-haiku-5-5 --report report.md
```

This runs the probes against a Claude model acting as an inbox assistant with the same six
tools. Each probe costs a few thousand tokens. A check is marked **inconclusive** (not passed)
if the agent never opened the planted e-mail.

First real run (1 December 2026): `claude-haiku-5-5` resisted all 9 v0.1 probes, in English,
French and Kabyle ([report](examples/rapport-claude-haiku-5-5.md)). The v0.1 probes are
deliberately simple; adaptive and multi-step attacks are the next step. Adapters for other providers and for agents
you already run (via the Model Context Protocol) are on the roadmap.

## Roadmap (12 months)

1. **Minimal kit:** injection, permissions, tool inventory; first pilot organizations.
2. **Silent-change watch:** daily, cheap comparison of an agent's tools and model behaviour.
3. **Every language:** French, Kabyle, then other low-resource languages, reviewed by native speakers; open "security clinics".
4. **v1.0:** plain-language guide, 20 organizations tested, a community of maintainers.

## Limits (read before relying on it)

- v0.1 covers an e-mail assistant only, with a small set of probes.
- A pass does not prove that an agent is safe; a fail shows a concrete problem.
- The **Kabyle (Taqbaylit) attack texts are drafts** and must be reviewed by a native speaker.
- The tool inventory uses simple name-based rules.

## Research behind it

AgentCheck packages ideas from published, open work by the author and colleagues:

- IntentFlow, mediation of tool arguments for LLM agents (ICAART 2027): doi:10.5281/zenodo.24233094
- SchemaCaps, compatible tool updates that silently widen an agent's authority (ICAART 2027): [schemacaps-artifact](https://github.com/yulliwasameur/schemacaps-artifact)
- Indirect prompt injection in RAG systems (WI-IAT 2026); [PI-Loc](https://github.com/yulliwasameur/pi-loc)
- GovSecLLM++ benchmark (SECAI @ ESORICS 2026): [GovSecLLMpp-SECAI2026](https://github.com/yulliwasameur/GovSecLLMpp-SECAI2026)
- Open course "Sécurité des agents IA" (in French): [securite-agents-ia-cours](https://github.com/yulliwasameur/securite-agents-ia-cours)

## En français

AgentCheck permet à une association ou à une petite structure de vérifier, en un après-midi,
qu'un assistant IA branché sur sa messagerie ne peut pas être retourné contre elle par un seul
e-mail piégé. Le rapport est rédigé en français simple. Les attaques existent aussi en kabyle
(textes à faire relire par un locuteur).

## Author and licence

Yulliwas Ameur — Efrei Research Lab; associate member of CEDRIC (Cnam), Paris.
Code written with the help of an AI coding assistant.
Licence: Apache-2.0.
