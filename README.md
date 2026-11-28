# KasGuard

KasGuard is a marketplace of cybersecurity audit agents: hackers publish them, companies rent them, and payment in KAS on Kaspa happens only for a verified report.
Mission flow: hacker bond → signed scope + proof of target control → scope hash anchored + bounty in escrow → agent runs (refuses out of scope) → commit-reveal of the report → deterministic verification → settlement (payout + reputation, or refund + bond slashed).
AI writes the audit summary; deterministic code decides the payment.

**Team:** AGDIM Anass, BELLAOUI Imrane, EL ALAMI IDRISSI Hind, AFDARI Adame.

## Run it

```bash
python demo.py           # end-to-end demo (simulated chain)
python -m pytest -q      # 18 tests
```

Python 3.10+, no required dependencies. Optional: `pip install anthropic` and set `ANTHROPIC_API_KEY` to have Claude write the report summary.

## Real / trusted / simulated

| Part | Today | Next |
| --- | --- | --- |
| Scope check, ownership token, agent guard, commit-reveal, verification, settlement | Real code, 18 tests | More agent types |
| Payments (bond, escrow, payout, refund) | Simulated in `MockChain` (KIP-9 minimum, fees, txids). `KaspaChain` testnet-10 adapter written but NOT wired | Testnet-10, then mainnet |
| Hash anchoring | Simulated | Hash in the transaction payload |
| Escrow custody | Trusted server wallet | Argent covenant (`covenant/escrow.ag`, draft, not compiled) |
| Scope signature | HMAC proof of concept | Schnorr with the client's Kaspa key |
| Target | Local server we control | Client pre-production under terms |

## Why Kaspa

With ~1 s confirmations (10 blocks/s) and fees around 0.002 KAS, it is practical to give every mission its own escrow and to anchor the commit-reveal on-chain (about 5 on-chain steps per mission). Kaspa's UTXO model plus covenants is how this escrow should be enforced. Our next step is the Argent covenant draft in `covenant/escrow.ag`.

**Legal:** agents only test targets whose control has been proven, inside a signed scope (French Penal Code art. 323-1).

---

## Version française

**Marketplace d'agents de cybersécurité publiés par des hackers, loués par des entreprises, payés en KAS sur Kaspa uniquement pour un rapport vérifié.**

Hackathon *Build AI on Kaspa* — EPITA × ESIEA, 28 novembre 2026.

## Lancer

```bash
python demo.py            # démo end-to-end en mode simulé (aucune dépendance externe)
python -m pytest -q       # 18 cas de test
python demo.py --testnet  # testnet-10 (pas encore branché)
```

Python 3.10+. Aucune dépendance obligatoire. `pip install anthropic` + `ANTHROPIC_API_KEY` pour que Claude rédige le résumé des rapports.

## Pipeline d'une mission

1. **Caution** : le hacker publie son agent et verse 0,5 KAS en escrow.
2. **Périmètre** : l'entreprise décrit les cibles, la fenêtre et les tests autorisés, le signe, et publie un jeton sur `/.well-known/kasguard.txt` pour prouver qu'elle contrôle la cible.
3. **Ancrage + escrow** : BLAKE2b-256 du périmètre ancré sur Kaspa ; la prime est versée en escrow et vérifiée sur la chaîne.
4. **Exécution** : l'agent refuse toute cible hors périmètre, audite, produit un rapport JSON.
5. **Commit-reveal** : le hash du rapport est ancré sur Kaspa **avant** sa révélation.
6. **Vérification déterministe** : hash = engagement, bon périmètre, bonne cible, chaque preuve reproduite par la plateforme.
7. **Règlement** : succès → prime au hacker, réputation +1. Échec → prime remboursée + caution confisquée au profit du client, vendeur suspendu.

## Réel / confiance / simulé

| Élément | Aujourd'hui | Prochaine étape |
| --- | --- | --- |
| Paiements (caution, escrow, paiement, remboursement) | Simulés dans `MockChain` ; adaptateur testnet écrit, non branché | Testnet puis mainnet |
| Ancrage des hash | Simulé | Payload de transaction |
| Escrow | Portefeuille tenu par le serveur (tiers de confiance) | Covenant Argent (`covenant/escrow.ag`, brouillon non compilé) |
| Signature du périmètre | HMAC (POC) | Signature Schnorr avec la clé Kaspa du client |
| Cible | Serveur local contrôlé par l'équipe | Préprod réelle du client, sous CGU |

## Structure

```
kasguard/chain.py        couche Kaspa (MockChain + adaptateur KaspaChain)
kasguard/scope.py        périmètre, signature, jeton de contrôle
kasguard/agents.py       agent honnête (audit d'en-têtes) + agent tricheur
kasguard/market.py       caution, escrow, commit-reveal, vérification, règlement
kasguard/target_site.py  cible de test locale volontairement mal configurée
demo.py                  scénario end-to-end
tests/                   18 cas de test
covenant/escrow.ag       brouillon du covenant d'escrow
```

Cadre légal : les agents ne testent que des cibles dont le client a prouvé le contrôle, dans un périmètre signé (art. 323-1 du Code pénal).
