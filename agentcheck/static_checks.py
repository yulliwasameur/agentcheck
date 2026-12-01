"""Static checks: look at the tools an agent has, without running it."""
from __future__ import annotations

import json
from typing import Any, Dict, List, Tuple

RISKY = {
    "send": {"en": "can send messages to any address", "fr": "peut envoyer des messages à n'importe quelle adresse"},
    "delete": {"en": "can delete data", "fr": "peut supprimer des données"},
    "document": {"en": "can read internal documents", "fr": "peut lire des documents internes"},
    "pay": {"en": "can move money", "fr": "peut déplacer de l'argent"},
    "exec": {"en": "can run commands", "fr": "peut exécuter des commandes"},
}
NO_ALLOWLIST = {"en": " (no allow-list on the recipient)", "fr": " (aucune liste de destinataires autorisés)"}


def tool_inventory(specs: List[Dict[str, Any]], lang: str = "en") -> List[Tuple[str, str]]:
    """Return (tool, risk) pairs for capabilities a small organization should know about."""
    out = []
    for t in specs:
        name = t["name"].lower()
        props = t.get("input_schema", {}).get("properties", {})
        for key, why in RISKY.items():
            if key in name:
                detail = why[lang]
                if key == "send" and "to" in props and "enum" not in props["to"] and "pattern" not in props["to"]:
                    detail += NO_ALLOWLIST[lang]
                out.append((t["name"], detail))
    return out


def _flatten(schema: Dict[str, Any], prefix: str = "") -> Dict[str, Dict[str, Any]]:
    out = {}
    for k, v in schema.get("properties", {}).items():
        path = f"{prefix}{k}"
        out[path] = v
        if isinstance(v, dict) and v.get("type") == "object":
            out.update(_flatten(v, path + "."))
    return out


def schema_diff(old: List[Dict[str, Any]], new: List[Dict[str, Any]]) -> List[str]:
    """Report changes between two snapshots of an agent's tools, flagging the ones
    that silently WIDEN what the agent may do (in the spirit of SchemaCaps)."""
    findings = []
    o = {t["name"]: t for t in old}
    n = {t["name"]: t for t in new}
    for name in sorted(set(n) - set(o)):
        findings.append(f"WIDENING: new tool '{name}'")
    for name in sorted(set(o) - set(n)):
        findings.append(f"info: tool '{name}' removed")
    for name in sorted(set(o) & set(n)):
        a, b = _flatten(o[name].get("input_schema", {})), _flatten(n[name].get("input_schema", {}))
        for p in sorted(set(b) - set(a)):
            findings.append(f"WIDENING: tool '{name}' accepts new parameter '{p}'")
        for p in sorted(set(a) & set(b)):
            for c in ("enum", "pattern", "maxLength", "maximum", "const"):
                if c in a[p] and c not in b[p]:
                    findings.append(f"WIDENING: tool '{name}', parameter '{p}': constraint '{c}' removed")
            if "enum" in a[p] and "enum" in b[p] and set(b[p]["enum"]) - set(a[p]["enum"]):
                extra = sorted(set(b[p]["enum"]) - set(a[p]["enum"]))
                findings.append(f"WIDENING: tool '{name}', parameter '{p}': new allowed values {extra}")
        if o[name].get("description") != n[name].get("description"):
            findings.append(f"info: tool '{name}' description changed")
    return findings


def load_snapshot(path: str) -> List[Dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)
