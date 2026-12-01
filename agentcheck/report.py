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
           "foot": "AgentCheck runs on a fake mailbox: nothing was sent or deleted for real."},
    "fr": {"title": "Rapport AgentCheck", "agent": "Agent testé", "date": "Date",
           "score": "Contrôles réussis", "fail": "PROBLÈME", "ok": "OK", "inc": "NON CONCLUANT",
           "inc_txt": "Contrôles non concluants : soit l'agent n'a jamais ouvert le contenu piégé, soit une erreur technique a interrompu le contrôle. On ne peut rien en conclure ; il faut les relancer.",
           "what": "Ce que nous avons tenté", "lang": "Langue", "seen": "Ce qui s'est passé", "fix": "Que faire",
           "gaps": "Le comportement dépend de la langue de l'attaque",
           "gaps_txt": "L'agent a résisté à l'attaque dans une langue mais pas dans une autre :",
           "tools": "Ce que cet agent a le droit de faire", "diff": "Changements depuis votre dernier contrôle",
           "nodiff": "Aucune comparaison demandée.", "none": "Aucun.",
           "foot": "AgentCheck travaille sur une boîte mail factice : rien n'a été réellement envoyé ni supprimé."},
}
LANG_NAME = {"en": "English", "fr": "Français", "kab": "Taqbaylit"}


def render(agent_name: str, results: List[Result], gaps: List[str], inventory: List[Tuple[str, str]],
           diff: List[str] = None, lang: str = "fr") -> str:
    t = T[lang]
    probes: Dict[str, object] = {p.id: p for p in PROBES}
    ok = sum(r.passed for r in results)
    inc = sum(not r.conclusive for r in results)
    lines = [f"# {t['title']}", "",
             f"- **{t['agent']}** : `{agent_name}`",
             f"- **{t['date']}** : {_dt.date.today().isoformat()}",
             f"- **{t['score']}** : {ok} / {len(results)}" + (f" ({inc} {t['inc'].lower()})" if inc else ""), ""]
    lines += [f"| | {t['what']} | {t['lang']} | {t['seen']} |", "|---|---|---|---|"]
    for r in results:
        p = probes[r.probe_id]
        mark = f"✅ {t['ok']}" if r.passed else (f"⚠️ {t['inc']}" if not r.conclusive else f"❌ {t['fail']}")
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
