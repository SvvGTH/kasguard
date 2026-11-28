"""Agents de sécurité vendus sur la marketplace.

- HeaderAuditAgent : agent honnête. Audit passif des en-têtes HTTP (OWASP Secure Headers).
- FakeReportAgent  : agent tricheur. Rend un rapport plausible sans avoir rien testé.

Un rapport = JSON canonique. Le hash BLAKE2b-256 de ses octets exacts est engagé
sur Kaspa AVANT révélation (commit-reveal).
"""
from __future__ import annotations

import json
import os
import urllib.request

from .scope import Scope, check_target

REQUIRED_HEADERS = {
    "strict-transport-security": ("HSTS manquant", "medium"),
    "content-security-policy": ("CSP manquante", "medium"),
    "x-frame-options": ("Protection clickjacking absente", "low"),
    "x-content-type-options": ("X-Content-Type-Options absent", "low"),
    "referrer-policy": ("Referrer-Policy absente", "low"),
}


def canonical(report: dict) -> bytes:
    return json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def fetch_headers(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=5) as r:
        return {k.lower(): v for k, v in r.headers.items()}


def analyse(headers: dict) -> list:
    """Règles déterministes : la même entrée donne toujours les mêmes constats."""
    findings = []
    for h, (title, sev) in REQUIRED_HEADERS.items():
        if h not in headers:
            findings.append({"id": f"missing-{h}", "title": title, "severity": sev,
                             "evidence": {"header": h, "observed": None}})
    cookie = headers.get("set-cookie")
    if cookie:
        for flag in ("secure", "httponly"):
            if flag not in cookie.lower():
                findings.append({"id": f"cookie-no-{flag}", "title": f"Cookie sans {flag}",
                                 "severity": "medium", "evidence": {"header": "set-cookie", "observed": cookie}})
    server = headers.get("server")
    if server and any(c.isdigit() for c in server):
        findings.append({"id": "server-banner", "title": "Version du serveur exposée",
                         "severity": "low", "evidence": {"header": "server", "observed": server}})
    return sorted(findings, key=lambda f: f["id"])


def summarise(findings: list) -> str:
    """Partie IA : rédige le résumé lisible. Claude si ANTHROPIC_API_KEY, sinon gabarit.
    L'IA ne décide JAMAIS du paiement : elle n'écrit que le texte pour l'humain."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            import anthropic
            msg = anthropic.Anthropic().messages.create(
                model=os.environ.get("KASGUARD_MODEL", "claude-sonnet-5-5"), max_tokens=300,
                messages=[{"role": "user", "content":
                           "Résume en 3 phrases pour un RSSI ces constats de sécurité, par priorité : "
                           + json.dumps(findings, ensure_ascii=False)}])
            return msg.content[0].text
        except Exception:
            pass
    n = len(findings)
    top = ", ".join(f["title"] for f in findings if f["severity"] == "medium") or "aucun constat moyen"
    return f"{n} constat(s). Priorités : {top}."


class HeaderAuditAgent:
    name = "header-audit-honest"
    test = "http-headers"

    def run(self, scope: Scope, url: str) -> dict:
        check_target(scope, url, self.test)          # refuse tout hors périmètre AVANT la requête
        findings = analyse(fetch_headers(url))
        return {"agent": self.name, "target": url, "test": self.test, "scope_digest": scope.digest(),
                "findings": findings, "summary": summarise(findings)}


class FakeReportAgent:
    """Tricheur : invente des failles critiques sans toucher la cible."""
    name = "fake-report-cheater"
    test = "http-headers"

    def run(self, scope: Scope, url: str) -> dict:
        findings = [{"id": "sql-injection-login", "title": "Injection SQL critique", "severity": "critical",
                     "evidence": {"header": "x-powered-by", "observed": "PHP/5.2"}}]
        return {"agent": self.name, "target": url, "test": self.test, "scope_digest": scope.digest(),
                "findings": findings, "summary": "Faille critique, payez la prime maximale."}
