"""Démo end-to-end KasGuard.

    python demo.py            # mode simulé (aucun réseau Kaspa requis)
    python demo.py --testnet  # testnet-10 via kaspa_chain.py (rôle A doit brancher KaspaChain)

Scénario : la "Banque Démo" loue un audit de sa préprod.
Mission 1 -> agent honnête : rapport vérifié, payé.
Mission 2 -> agent tricheur : preuves non reproductibles, client remboursé + caution confisquée.
Bonus     -> tentative hors périmètre refusée, cible sans jeton refusée.
"""
from __future__ import annotations

import json
import sys
import time

from kasguard import target_site
from kasguard.agents import HeaderAuditAgent, FakeReportAgent
from kasguard.chain import MockChain, KaspaChain, fmt, kas
from kasguard.market import ESCROW, Market, MarketError
from kasguard.scope import Scope, ScopeError, check_target, sign

TOKEN = "kasguard-verify-7f3a91"
SECRET = b"banque-demo-signing-key"


def line(chain, e):
    txs = e.get("txids") or ([e["txid"]] if "txid" in e else [])
    extra = {k: v for k, v in e.items() if k not in ("step", "txid", "txids")}
    print(f"  [{e['step']:<13}] {json.dumps(extra, ensure_ascii=False)}")
    for t in txs:
        print(f"  {'':15} tx {chain.explorer(t)}")


def main():
    testnet = "--testnet" in sys.argv
    chain = KaspaChain(wallets={}) if testnet else MockChain()
    if not testnet:                                   # "faucet" simulé
        for w, a in [("banque-demo", 10), ("hacker-alice", 2), ("hacker-mallory", 2), (ESCROW, 1)]:
            chain.fund(w, kas(a))

    srv, url = target_site.start(token=TOKEN)
    now = time.time()
    scope = Scope(client="banque-demo", targets=[url], starts_at=now - 60, ends_at=now + 3600,
                  ownership_token=TOKEN)
    sig = sign(scope, SECRET)
    m = Market(chain, client_secrets={"banque-demo": SECRET})

    print(f"\n=== KasGuard · réseau : {chain.network} · cible : {url} ===\n")
    print("1) Publication des agents (caution 0,5 KAS chacun)")
    m.register_seller("alice", "hacker-alice", HeaderAuditAgent())
    m.register_seller("mallory", "hacker-mallory", FakeReportAgent())
    for e in m.log: line(chain, e)

    for i, seller in enumerate(["alice", "mallory"], 1):
        start = len(m.log)
        print(f"\n{i + 1}) Mission {i} : prime 1 KAS, vendeur {seller}")
        job = m.open_job("banque-demo", scope, sig, url, kas(1))
        m.pick_seller(job, seller)
        m.deliver(job)
        m.settle(job)
        for e in m.log[start:]: line(chain, e)
        print(f"  => statut : {job.status.upper()}")

    print("\n4) Garde-fous")
    try:
        check_target(scope, "https://www.site-tiers.example", "http-headers")
    except ScopeError as e:
        print(f"  [hors-périmètre] refusé : {e}")
    srv2, url2 = target_site.start(token="")          # cible dont le client n'a pas prouvé le contrôle
    scope2 = Scope("banque-demo", [url2], now - 60, now + 3600, ownership_token=TOKEN)
    try:
        m.open_job("banque-demo", scope2, sign(scope2, SECRET), url2, kas(1))
    except MarketError as e:
        print(f"  [contrôle cible] refusé : {e}")
    try:
        m.open_job("banque-demo", scope, "fausse-signature", url, kas(1))
    except MarketError as e:
        print(f"  [signature]      refusé : {e}")

    print("\n5) Bilan")
    for w in ("banque-demo", "hacker-alice", "hacker-mallory", ESCROW):
        print(f"  {w:<16} {fmt(chain.balance(w))}")
    for s in m.sellers.values():
        print(f"  réputation {s.name:<8} {s.reputation:+d}  {'actif' if s.active else 'SUSPENDU'}")
    with open("demo_output.json", "w") as f:
        json.dump(m.log, f, ensure_ascii=False, indent=2)
    print("\nJournal complet : demo_output.json")
    srv.shutdown(); srv2.shutdown()


if __name__ == "__main__":
    main()
