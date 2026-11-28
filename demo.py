"""Démo end-to-end KasGuard.

    python demo.py            # mode simulé (aucun réseau Kaspa requis)
    python demo.py --pause    # attend Entrée entre chaque étape (présentation au jury)
    python demo.py --testnet  # testnet-10 (pas encore branché)

Scénario : la "Banque Démo" loue un audit de sa préprod.
Mission 1 -> agent honnête : rapport vérifié, payé.
Mission 2 -> agent tricheur : preuves non reproductibles, client remboursé + caution confisquée.
Garde-fous -> hors périmètre, cible sans jeton, signature falsifiée : refusés.
"""
from __future__ import annotations

import json
import os
import sys
import time

from kasguard import target_site
from kasguard.agents import HeaderAuditAgent, FakeReportAgent
from kasguard.chain import MockChain, KaspaChain, fmt, kas
from kasguard.market import BOND, ESCROW, Market, MarketError
from kasguard.scope import Scope, ScopeError, check_target, sign

TOKEN = "kasguard-verify-7f3a91"
SECRET = b"banque-demo-signing-key"
PAUSE = "--pause" in sys.argv

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
if os.name == "nt":
    os.system("")                                     # active les couleurs ANSI dans la console Windows
COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def c(text, code):
    return f"\033[{code}m{text}\033[0m" if COLOR else str(text)


def bold(t): return c(t, "1")
def dim(t): return c(t, "2")
def green(t): return c(t, "1;32")
def red(t): return c(t, "1;31")
def yellow(t): return c(t, "33")
def cyan(t): return c(t, "1;36")


OK, KO = green("✔"), red("✘")
WALLETS = {"banque-demo": "Banque Démo (client)", "hacker-alice": "alice (publisher)",
           "hacker-mallory": "mallory (publisher)", ESCROW: "Escrow KasGuard"}


def title(n, text):
    if PAUSE:
        input(dim("\n  [Entrée pour continuer] "))
    print("\n" + cyan(f"━━ {n}  {text} ") + cyan("━" * max(0, 70 - len(text))))


def step(label, text, txid=None, chain=None):
    print(f"  {yellow(f'{label:<14}')} {text}")
    if txid:
        print(f"  {'':14} {dim('tx ' + chain.explorer(txid))}")


def balances(chain):
    return {w: chain.balance(w) for w in WALLETS}


def show_selection(m, job, chosen, auto):
    print(f"  {bold('Sélection de l’agent')}  {dim('(règle publique, déterministe)')}")
    print(dim(f"  {'agent':<9} {'actif':<7} {'caution':<9} {'test compatible':<17} réputation"))
    for s in m.sellers.values():
        test_ok = s.agent.test in job.scope.allowed_tests
        mark = "  ◀ choisi" if s.name == chosen.name else ""
        print(f"  {s.name:<9} {OK if s.active else KO:<7} {OK if s.bond_txid else KO:<9} "
              f"{OK if test_ok else KO} {s.agent.test:<15} {s.reputation:+d}{green(mark) if mark else ''}")
    if auto:
        print(f"  {dim('→ critères : actif, caution 0,5 KAS déposée, test autorisé par le périmètre, meilleure réputation (à égalité : premier publié)')}")
    else:
        print(f"  {dim('→ scénario démo : la banque choisit mallory pour montrer ce qui arrive à un tricheur')}")


def show_report(job):
    r = job.report
    print(f"  {bold('Ce que l’agent a fait')}  {dim(r['agent'])}")
    print(f"  {dim('cible')} {r['target']}   {dim('test')} {r['test']}   {dim('constats')} {len(r['findings'])}")
    for f in r["findings"]:
        sev = f["severity"]
        sev_txt = red(sev) if sev in ("high", "critical") else (yellow(sev) if sev == "medium" else dim(sev))
        ev = f["evidence"]
        proof = "en-tête absent" if ev.get("observed") is None else f"{ev['header']}: {ev['observed']}"
        print(f"    • {f['title']:<34} {sev_txt:<8}  {dim('preuve : ' + proof)}")
    print(f"  {dim('résumé IA :')} {r['summary']}")


def show_verification(job):
    print(f"  {bold('Vérification par la plateforme')}  {dim('(code déterministe, aucune IA ne décide)')}")
    reasons = " ".join(job.reasons)
    hash_ok = "engagement ancré" not in reasons
    print(f"    {OK if hash_ok else KO} hash du rapport révélé = hash ancré avant révélation")
    print(f"    {OK if 'autre périmètre' not in reasons else KO} rapport fait sur le périmètre signé")
    print(f"    {OK if 'cible du rapport' not in reasons else KO} rapport sur la bonne cible")
    for f in job.report["findings"]:
        bad = [r for r in job.reasons if r.startswith(f["id"] + ":")]
        if bad:
            print(f"    {KO} {f['title']} : {red(bad[0].split(': ', 1)[1])}")
        else:
            print(f"    {OK} {f['title']} : reproduit par la plateforme sur la cible")


def show_outcome(job, before, after):
    if job.status == "paid":
        print(f"\n  {green('■ ÉTAT FINAL : PAYÉ')}  la prime de {fmt(job.bounty)} va à {job.seller}, réputation +1, caution conservée")
    else:
        print(f"\n  {red('■ ÉTAT FINAL : REMBOURSÉ + CAUTION CONFISQUÉE')}  la banque récupère {fmt(job.bounty)} "
              f"+ la caution de {fmt(BOND)}, {job.seller} est suspendu")
    moves = [f"{WALLETS[w].split(' (')[0]} {(after[w] - before[w]) / 1e8:+.4f}" for w in WALLETS if after[w] != before[w]]
    print(f"  {dim('mouvements (frais 0,002 KAS/tx inclus) : ' + ' · '.join(moves))}")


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

    print("\n" + bold("KasGuard") + " · agents d’audit de sécurité payés en KAS uniquement pour un rapport vérifié")
    print(dim(f"réseau : {chain.network} (transactions simulées) · cible : {url} (préprod de démo contrôlée par l’équipe)"))
    print(f"\n  {bold('Client')}     Banque Démo veut auditer sa préprod avant la mise en ligne")
    print(f"  {bold('Périmètre')}  cible {url} · tests autorisés {', '.join(scope.allowed_tests)} · "
          f"interdits {', '.join(scope.forbidden)} · fenêtre 1 h")
    print(f"  {bold('Preuve')}     jeton publié sur /.well-known/kasguard.txt · périmètre signé par la banque")

    title("1", "Les publishers publient leur agent et déposent une caution")
    m.register_seller("alice", "hacker-alice", HeaderAuditAgent())
    m.register_seller("mallory", "hacker-mallory", FakeReportAgent())
    for s in m.sellers.values():
        step("caution", f"{s.name} bloque {fmt(BOND)} en escrow · agent « {s.agent.name} »", s.bond_txid, chain)

    for i, (seller, auto) in enumerate([(None, True), ("mallory", False)], 1):
        title(str(i + 1), f"Mission {i} : la banque met une prime de 1 KAS en jeu")
        before = balances(chain)
        job = m.open_job("banque-demo", scope, sig, url, kas(1))
        step("périmètre", f"hash BLAKE2b ancré {dim(job.scope.digest()[:16] + '…')} (personne ne peut l’élargir)",
             job.scope_anchor_txid, chain)
        step("escrow", f"{fmt(job.bounty)} bloqués AVANT le travail", job.escrow_txid, chain)
        print()
        chosen = m.pick_seller(job, seller)
        show_selection(m, job, chosen, auto)
        print()
        m.deliver(job)
        show_report(job)
        step("commit", f"hash du rapport ancré AVANT révélation {dim(m.log[-1]['digest'] + '…')}", job.commit_txid, chain)
        print()
        m.settle(job)
        show_verification(job)
        for t in job.settle_txids:
            print(f"  {'':14} {dim('tx ' + chain.explorer(t))}")
        show_outcome(job, before, balances(chain))

    title("4", "Garde-fous : refusés avant que l’argent ne bouge")
    try:
        check_target(scope, "https://www.site-tiers.example", "http-headers")
    except ScopeError as e:
        print(f"  {KO} {bold('site tiers'):<22} {red('REFUSÉ')}  {e}")
    srv2, url2 = target_site.start(token="")          # cible dont le client n'a pas prouvé le contrôle
    scope2 = Scope("banque-demo", [url2], now - 60, now + 3600, ownership_token=TOKEN)
    try:
        m.open_job("banque-demo", scope2, sign(scope2, SECRET), url2, kas(1))
    except MarketError as e:
        print(f"  {KO} {bold('cible sans jeton'):<22} {red('REFUSÉ')}  {e} (art. 323-1)")
    try:
        m.open_job("banque-demo", scope, "fausse-signature", url, kas(1))
    except MarketError as e:
        print(f"  {KO} {bold('périmètre falsifié'):<22} {red('REFUSÉ')}  {e}")

    title("5", "État final")
    start = {"banque-demo": kas(10), "hacker-alice": kas(2), "hacker-mallory": kas(2), ESCROW: kas(1)}
    print(dim(f"  {'portefeuille':<22} {'début':>12} {'fin':>12} {'écart':>10}"))
    for w, label in WALLETS.items():
        b = chain.balance(w)
        print(f"  {label:<22} {fmt(start[w]):>12} {fmt(b):>12} {(b - start[w]) / 1e8:>+10.4f}")
    print()
    for s in m.sellers.values():
        state = green("actif") if s.active else red("SUSPENDU")
        print(f"  réputation {s.name:<8} {s.reputation:+d}  {state}")
    for j in m.jobs.values():
        st = green("PAYÉ") if j.status == "paid" else red("REMBOURSÉ + caution confisquée")
        print(f"  {j.id}  {j.seller:<8} {st}")
    with open("demo_output.json", "w", encoding="utf-8") as f:
        json.dump(m.log, f, ensure_ascii=False, indent=2)
    print(dim("\n  Paiement décidé par du code public, pas par l’IA. Journal complet : demo_output.json\n"))
    srv.shutdown(); srv2.shutdown()


if __name__ == "__main__":
    main()
