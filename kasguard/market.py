"""La marketplace KasGuard : cautions, escrow, commit-reveal, vérification, règlement.

Aujourd'hui l'escrow est un portefeuille tenu par le serveur (tiers de confiance).
Prochaine étape : covenant Argent (covenant/escrow.ag) appliqué par tous les nœuds Kaspa.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from .agents import canonical, fetch_headers
from .chain import MockChain, blake2b256, fmt, kas
from .scope import Scope, ScopeError, check_target, verify_ownership, verify_signature

ESCROW = "kasguard-escrow"
BOND = kas(0.5)
SEVERITIES = {"low", "medium", "high", "critical"}


class MarketError(Exception):
    pass


@dataclass
class Seller:
    name: str
    wallet: str
    agent: object
    bond_txid: str = ""
    reputation: int = 0
    active: bool = True


@dataclass
class Job:
    id: str
    client: str
    scope: Scope
    target: str
    bounty: int
    deadline: float
    scope_anchor_txid: str = ""
    escrow_txid: str = ""
    seller: str = ""
    commit_txid: str = ""
    report: dict | None = None
    status: str = "open"          # open -> assigned -> committed -> paid | refunded | expired
    reasons: list = field(default_factory=list)
    settle_txids: list = field(default_factory=list)


class Market:
    def __init__(self, chain: MockChain, client_secrets: dict):
        self.chain = chain
        self.client_secrets = client_secrets    # POC : secrets de signature des clients
        self.sellers: dict[str, Seller] = {}
        self.jobs: dict[str, Job] = {}
        self.log: list[dict] = []

    def _event(self, step, **kw):
        e = {"step": step, **kw}
        self.log.append(e)
        return e

    # 1. Un hacker publie son agent et dépose une caution
    def register_seller(self, name, wallet, agent) -> Seller:
        txid = self.chain.send(wallet, ESCROW, BOND, memo="bond")
        if not self.chain.find_payment(txid, ESCROW, BOND):
            raise MarketError("caution introuvable sur la chaîne")
        s = Seller(name, wallet, agent, bond_txid=txid)
        self.sellers[name] = s
        self._event("bond", seller=name, amount=fmt(BOND), txid=txid)
        return s

    # 2. Le client ouvre une mission : périmètre signé + ancré, prime en escrow
    def open_job(self, client, scope: Scope, signature, target, bounty, ttl=600) -> Job:
        if not verify_signature(scope, signature, self.client_secrets[client]):
            raise MarketError("signature du périmètre invalide")
        if not verify_ownership(scope, target):
            raise MarketError("jeton de contrôle absent : le client ne prouve pas qu'il contrôle la cible")
        try:
            check_target(scope, target, "http-headers")
        except ScopeError as e:
            raise MarketError(str(e))
        anchor = self.chain.anchor(client, scope.digest())
        escrow_txid = self.chain.send(client, ESCROW, bounty, memo="escrow")
        if not self.chain.find_payment(escrow_txid, ESCROW, bounty):
            raise MarketError("prime non trouvée en escrow")
        job = Job(f"job-{len(self.jobs) + 1}", client, scope, target, bounty, time.time() + ttl,
                  scope_anchor_txid=anchor, escrow_txid=escrow_txid)
        self.jobs[job.id] = job
        self._event("scope-anchor", job=job.id, digest=scope.digest()[:16], txid=anchor)
        self._event("escrow", job=job.id, amount=fmt(bounty), txid=escrow_txid)
        return job

    # 3. Choix du vendeur : réputation d'abord (règle simple, explicable)
    def pick_seller(self, job: Job, name: str | None = None) -> Seller:
        actives = [s for s in self.sellers.values() if s.active]
        if not actives:
            raise MarketError("aucun vendeur actif")
        s = self.sellers[name] if name else max(actives, key=lambda s: s.reputation)
        if not s.active:
            raise MarketError(f"{s.name} est suspendu")
        job.seller, job.status = s.name, "assigned"
        self._event("assign", job=job.id, seller=s.name)
        return s

    # 4. Le vendeur exécute, engage le hash (commit) PUIS révèle le rapport (reveal)
    def deliver(self, job: Job) -> dict:
        s = self.sellers[job.seller]
        report = s.agent.run(job.scope, job.target)
        digest = blake2b256(canonical(report))
        job.commit_txid = self.chain.anchor(s.wallet, digest)
        job.status = "committed"
        self._event("commit", job=job.id, seller=s.name, digest=digest[:16], txid=job.commit_txid)
        job.report = report                       # révélation après l'ancrage
        return report

    # 5. Vérification déterministe : aucune IA ne décide du paiement
    def verify(self, job: Job) -> list:
        r, reasons = job.report, []
        if r is None:
            return ["aucun rapport livré"]
        if self.chain.get_anchor(job.commit_txid) != blake2b256(canonical(r)):
            reasons.append("le hash du rapport ne correspond pas à l'engagement ancré")
        if r.get("scope_digest") != job.scope.digest():
            reasons.append("rapport fait sur un autre périmètre")
        if r.get("target") != job.target:
            reasons.append("cible du rapport différente de la mission")
        findings = r.get("findings")
        if not isinstance(findings, list):
            return reasons + ["champ findings absent"]
        observed = fetch_headers(job.target)     # contre-observation par la plateforme
        for f in findings:
            ev = f.get("evidence") or {}
            if f.get("severity") not in SEVERITIES:
                reasons.append(f"{f.get('id')}: sévérité invalide")
            h = (ev.get("header") or "").lower()
            if ev.get("observed") is None:
                if h in observed:
                    reasons.append(f"{f.get('id')}: l'en-tête {h} est pourtant présent")
            elif observed.get(h) != ev.get("observed"):
                reasons.append(f"{f.get('id')}: preuve non reproductible ({h})")
        return reasons

    # 6. Règlement : paiement + caution rendue, ou remboursement + caution confisquée
    def settle(self, job: Job) -> Job:
        s = self.sellers[job.seller]
        job.reasons = self.verify(job)
        if not job.reasons:
            job.settle_txids = [self.chain.send(ESCROW, s.wallet, job.bounty, memo="payout")]
            s.reputation += 1
            job.status = "paid"
            self._event("payout", job=job.id, seller=s.name, amount=fmt(job.bounty), txid=job.settle_txids[0])
        else:
            job.settle_txids = [self.chain.send(ESCROW, job.client, job.bounty, memo="refund"),
                                self.chain.send(ESCROW, job.client, BOND, memo="slashed-bond")]
            s.reputation -= 1
            s.active = False
            job.status = "refunded"
            self._event("refund+slash", job=job.id, seller=s.name, reasons=job.reasons,
                        txids=job.settle_txids)
        return job

    # Délai dépassé sans livraison : remboursement (ce que le covenant fera avec un timeout)
    def expire(self, job: Job, now: float | None = None) -> Job:
        now = time.time() if now is None else now
        if job.status in ("open", "assigned") and now > job.deadline:
            job.settle_txids = [self.chain.send(ESCROW, job.client, job.bounty, memo="refund")]
            job.status = "expired"
            self._event("expire", job=job.id, txid=job.settle_txids[0])
        return job
