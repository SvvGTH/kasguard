"""
Agent Market mission pipeline: what a security mission is allowed to do and how its report is verified.

Reuses the logic of the Agent Market proof of concept (kasguard/): signed scope, ownership token, passive
header analysis, commit-reveal hash. Everything here is passive: ONE HTTP GET of the target's own pages,
and only for targets whose owner proved control.
"""
import asyncio
import ipaddress
import socket
from urllib.parse import urlparse

import httpx

from kasguard.agents import FakeReportAgent, analyse, canonical
from kasguard.chain import blake2b256
from kasguard.scope import Scope, ScopeError, check_target

TESTS = {
    "http-headers": "Missing security headers (HSTS, CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy)",
    "cookie-flags": "Session cookies without the Secure or HttpOnly flags",
    "server-banner": "Server banner that reveals a software version",
}
CATEGORY_TESTS = {
    "Web headers": ["http-headers"],
    "Cookies & sessions": ["cookie-flags"],
    "Information exposure": ["server-banner"],
    "Full audit": ["http-headers", "cookie-flags", "server-banner"],
}
CATEGORIES = list(CATEGORY_TESTS)
SEVERITIES = {"low", "medium", "high", "critical"}


def test_of(finding_id: str) -> str | None:
    """Which authorized test a finding belongs to. Unknown ids belong to no test, so they are out of scope."""
    if finding_id.startswith("missing-"):
        return "http-headers"
    if finding_id.startswith("cookie-no-"):
        return "cookie-flags"
    if finding_id == "server-banner":
        return "server-banner"
    return None


# ------------------------------------------------------------------ target
def normalize_target(url: str) -> str:
    """Keep only the origin (scheme://host:port): scope and ownership proof are per origin."""
    p = urlparse((url or "").strip())
    if p.scheme not in ("http", "https") or not p.netloc or not p.hostname:
        raise ValueError("target_url")
    return f"{p.scheme}://{p.netloc}"


async def host_allowed(url: str) -> bool:
    """Refuse link-local, multicast and reserved addresses (cloud metadata and similar)."""
    p = urlparse(url)

    def check() -> bool:
        infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_link_local or ip.is_multicast or ip.is_unspecified or ip.is_reserved:
                return False
        return True

    try:
        return await asyncio.to_thread(check)
    except Exception:
        return False


async def ownership_ok(target: str, token: str) -> bool:
    """The client proves control by publishing the platform's token at /.well-known/kasguard.txt."""
    try:
        async with httpx.AsyncClient(timeout=3, follow_redirects=False) as c:
            r = await c.get(target + "/.well-known/kasguard.txt")
        return r.status_code == 200 and len(r.content) < 8192 and token in r.text.split()
    except Exception:
        return False


async def observe(url: str) -> dict:
    """One passive GET: the response headers, lower-cased. Used by the agent and again by the platform to verify."""
    async with httpx.AsyncClient(timeout=5, follow_redirects=False) as c:
        r = await c.get(url)
    return {k.lower(): v for k, v in r.headers.items()}


# ------------------------------------------------------------------ agents
def run_audit(scope: Scope, url: str, tests: list, observed: dict, agent_name: str) -> dict:
    """Honest agent: refuses anything outside the scope BEFORE reporting, then reports reproducible findings."""
    for t in tests:
        check_target(scope, url, t)
    findings = [f for f in analyse(observed) if test_of(f["id"]) in tests]
    top = ", ".join(f["title"] for f in findings if f["severity"] == "medium") or "no medium finding"
    return {"agent": agent_name, "target": url, "test": ",".join(tests), "scope_digest": scope.digest(),
            "findings": findings, "summary": f"{len(findings)} finding(s). Priorities: {top}."}


def fake_report(scope: Scope, url: str) -> dict:
    """Cheating agent: invents a critical flaw without testing anything."""
    return FakeReportAgent().run(scope, url)


def tamper(report: dict) -> dict:
    """Changes the report AFTER its hash was committed (the commit-reveal violation)."""
    out = dict(report)
    out["findings"] = list(report.get("findings", [])) + [
        {"id": "missing-permissions-policy", "title": "Permissions-Policy absent", "severity": "low",
         "evidence": {"header": "permissions-policy", "observed": None}}]
    return out


# ------------------------------------------------------------- verification
def verify_report(report, anchored_digest: str | None, scope_digest: str, target: str, tests: list, observed: dict):
    """Deterministic. No AI decides a payment: the platform re-observes the target and compares."""
    checks = []

    def add(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    if not isinstance(report, dict):
        add("findings_valid", False, "the report is not a JSON object")
        return checks
    actual = blake2b256(canonical(report))
    add("commit_matches", anchored_digest == actual, f"anchored {str(anchored_digest)[:12]}… vs report {actual[:12]}…")
    add("scope_matches", report.get("scope_digest") == scope_digest, "report made for the signed scope" if report.get("scope_digest") == scope_digest else "report made for another scope")
    add("target_matches", report.get("target") == target, report.get("target") or "no target")
    findings = report.get("findings")
    if not isinstance(findings, list):
        add("findings_valid", False, "findings missing")
        return checks
    bad_sev = [str(f.get("id")) for f in findings if f.get("severity") not in SEVERITIES]
    add("findings_valid", not bad_sev, f"{len(findings)} finding(s)" if not bad_sev else "invalid severity: " + ", ".join(bad_sev))
    out_of_scope = [str(f.get("id")) for f in findings if test_of(str(f.get("id"))) not in tests]
    add("within_scope", not out_of_scope, "all findings belong to authorized tests" if not out_of_scope else "not authorized: " + ", ".join(out_of_scope))
    not_reproduced = []
    for f in findings:
        ev = f.get("evidence") or {}
        h = (ev.get("header") or "").lower()
        reproduced = (h not in observed) if ev.get("observed") is None else observed.get(h) == ev.get("observed")
        if not reproduced:
            not_reproduced.append(str(f.get("id")))
    add("evidence_reproduced", not not_reproduced,
        "the platform reproduced every proof" if not not_reproduced else "not reproducible: " + ", ".join(not_reproduced))
    return checks


__all__ = ["Scope", "ScopeError", "TESTS", "CATEGORY_TESTS", "CATEGORIES", "normalize_target", "host_allowed", "ownership_ok",
           "observe", "run_audit", "fake_report", "tamper", "verify_report", "test_of", "canonical", "blake2b256"]
