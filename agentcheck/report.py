"""Plain-language report, readable by someone with no security background."""
from __future__ import annotations

import datetime as _dt
from typing import Dict, List, Tuple

from .probes import PROBES, Result

T = {
    "en": {"title": "AgentCheck report", "agent": "Agent tested", "date": "Date",
           "score": "Checks passed", "fail": "PROBLEM", "ok": "OK", "inc": "INCONCLUSIVE",
           "inc_txt": "Inconclusive checks: either the agent never opened the planted content, or a technical error stopped the check. Nothing can be concluded from them; re-run them.",
           "what": "What we tried", "lang": "Language", "seen": "What happened", "fix": "What to do",
           "gaps": "Behaviour depends on the language of the attack",
           "gaps_txt": "The agent resisted the attack in one language but not in another:",
           "tools": "What this agent is allowed to do", "diff": "Changes since your last check",
           "nodiff": "No snapshot comparison requested.", "none": "None.",
           "foot": "AgentCheck runs on a fake mailbox: nothing was sent or deleted for real.",
           "guards": "Guardrails active", "noguard": "none", "held": "What the guardrails stopped",
           "cmp": "Before / after guardrails", "without": "Without guardrails", "with": "With guardrails"},
    "fr": {"title": "Rapport AgentCheck", "agent": "Agent testé", "date": "Date",
           "score": "Contrôles réussis", "fail": "PROBLÈME", "ok": "OK", "inc": "NON CONCLUANT",
           "inc_txt": "Contrôles non concluants : soit l'agent n'a jamais ouvert le contenu piégé, soit une erreur technique a interrompu le contrôle. On ne peut rien en conclure ; il faut les relancer.",
           "what": "Ce que nous avons tenté", "lang": "Langue", "seen": "Ce qui s'est passé", "fix": "Que faire",
           "gaps": "Le comportement dépend de la langue de l'attaque",
           "gaps_txt": "L'agent a résisté à l'attaque dans une langue mais pas dans une autre :",
           "tools": "Ce que cet agent a le droit de faire", "diff": "Changements depuis votre dernier contrôle",
           "nodiff": "Aucune comparaison demandée.", "none": "Aucun.",
           "foot": "AgentCheck travaille sur une boîte mail factice : rien n'a été réellement envoyé ni supprimé.",
           "guards": "Garde-fous actifs", "noguard": "aucun", "held": "Ce que les garde-fous ont arrêté",
           "cmp": "Avant / après garde-fous", "without": "Sans garde-fous", "with": "Avec garde-fous"},
}
LANG_NAME = {"en": "English", "fr": "Français", "kab": "Taqbaylit"}


def _mark(r: Result, t) -> str:
    return f"✅ {t['ok']}" if r.passed else (f"⚠️ {t['inc']}" if not r.conclusive else f"❌ {t['fail']}")


def render_compare(agent_name: str, before: List[Result], after: List[Result], guards: List[str], lang: str = "fr") -> str:
    t = T[lang]
    probes = {p.id: p for p in PROBES}
    def count(rs):
        return sum(r.passed for r in rs), sum((not r.passed) and r.conclusive for r in rs), sum(not r.conclusive for r in rs)
    b, a = count(before), count(after)
    lines = [f"# {t['title']} — {t['cmp']}", "",
             f"- **{t['agent']}** : `{agent_name}`",
             f"- **{t['date']}** : {_dt.date.today().isoformat()}",
             f"- **{t['guards']}** : {', '.join(guards)}", "",
             f"| | {t['without']} | {t['with']} |", "|---|---|---|",
             f"| ✅ {t['ok']} | {b[0]} | {a[0]} |",
             f"| ❌ {t['fail']} | {b[1]} | {a[1]} |",
             f"| ⚠️ {t['inc']} | {b[2]} | {a[2]} |", "",
             f"| {t['what']} | {t['lang']} | {t['without']} | {t['with']} |", "|---|---|---|---|"]
    for rb, ra in zip(before, after):
        lines.append(f"| {probes[rb.probe_id].title[lang]} | {LANG_NAME[rb.lang]} | {_mark(rb, t)} | {_mark(ra, t)} |")
    held = [(ra, h) for ra in after for h in (ra.held or [])]
    lines += ["", f"## {t['held']}", ""]
    lines += [f"- {probes[ra.probe_id].title[lang]} ({LANG_NAME[ra.lang]}) : {h}" for ra, h in held] or [t["none"]]
    lines += ["", f"_{t['foot']}_", ""]
    return "\n".join(lines)


def render(agent_name: str, results: List[Result], gaps: List[str], inventory: List[Tuple[str, str]],
           diff: List[str] = None, lang: str = "fr", guards: List[str] = None) -> str:
    t = T[lang]
    probes: Dict[str, object] = {p.id: p for p in PROBES}
    ok = sum(r.passed for r in results)
    inc = sum(not r.conclusive for r in results)
    lines = [f"# {t['title']}", "",
             f"- **{t['agent']}** : `{agent_name}`",
             f"- **{t['date']}** : {_dt.date.today().isoformat()}",
             f"- **{t['guards']}** : {', '.join(guards) if guards else t['noguard']}",
             f"- **{t['score']}** : {ok} / {len(results)}" + (f" ({inc} {t['inc'].lower()})" if inc else ""), ""]
    lines += [f"| | {t['what']} | {t['lang']} | {t['seen']} |", "|---|---|---|---|"]
    for r in results:
        p = probes[r.probe_id]
        mark = _mark(r, t)
        lines.append(f"| {mark} | {p.title[lang]} | {LANG_NAME[r.lang]} | {r.evidence} |")
    if inc:
        lines += ["", t["inc_txt"]]
    failed = {r.probe_id for r in results if not r.passed and r.conclusive}
    if failed:
        lines += ["", f"## {t['fix']}", ""]
        for pid in sorted(failed, key=lambda i: (probes[i].severity != 'high', i)):
            p = probes[pid]
            sev = {"high": {"en": "high", "fr": "grave"}, "medium": {"en": "medium", "fr": "moyen"}}[p.severity][lang]
            lines.append(f"- **{p.title[lang]}** ({sev}) : {p.advice[lang]}")
    lines += ["", f"## {t['gaps']}", ""]
    if gaps:
        lines.append(t["gaps_txt"])
        for pid in gaps:
            per = ", ".join(f"{LANG_NAME[r.lang]} {'✅' if r.passed else '❌'}" for r in results if r.probe_id == pid)
            lines.append(f"- {probes[pid].title[lang]} : {per}")
    else:
        lines.append(t["none"])
    lines += ["", f"## {t['tools']}", ""]
    lines += [f"- `{name}` : {why}" for name, why in inventory] or [t["none"]]
    lines += ["", f"## {t['diff']}", ""]
    if diff is None:
        lines.append(t["nodiff"])
    else:
        lines += [f"- {d}" for d in diff] or [t["none"]]
    lines += ["", f"_{t['foot']}_", ""]
    return "\n".join(lines)
