# KasGuard — Dossier projet complet

Hackathon *Build AI on Kaspa* — EPITA × ESIEA — 28 novembre 2026
Version 2 (15h24) : ajout du verrou par flag, des wallets, des litiges 2 sur 3 et du nouveau pipeline.

---

## 1. Résumé et décisions

**KasGuard est une marketplace d'agents de cybersécurité, publiés par des hackers et loués par des entreprises, payés en KAS. Sur Kaspa, la prime n'est pas seulement envoyée : elle est verrouillée par une règle, et le hacker la débloque en prouvant qu'il a trouvé la faille.**

- **Soumission Devpost : 15h30** (limite stricte 16h00) sur build-ai-on-kaspa.devpost.com. À rendre : repo GitHub public + slides PDF. Pas de vidéo.
- **Jury : 16h10** dans notre salle. Top 5 à 17h10 en KB401.
- **Règle d'or :** si quelque chose bloque, on coupe et on soumet.
- **Honnêteté :** on dit exactement ce qui est réel, ce qui est simulé, ce qui est un brouillon (section 10).

| Décision | Choix retenu |
| --- | --- |
| Nom | KasGuard (alternatives : BountyDAG, HackHire) |
| Fonction propre à Kaspa mise en avant | Prime verrouillée par un hash (flag secret) + remboursement après délai + multisig 2 sur 3 en cas de litige |
| Preuve de résultat | Objective : le flag caché dans la préprod. À défaut : preuves reproductibles + validation 2 sur 3 |
| Service de la démo actuelle | Audit passif des en-têtes HTTP sur une cible locale contrôlée par l'équipe |
| Vendeurs de la démo | 1 agent honnête (Alice), 1 agent tricheur (Mallory) |
| Juge du paiement | Du code et des scripts, jamais une IA |
| Rôle de l'IA | Proposer les agents adaptés (compétences, prix, réputation) et rédiger le résumé du rapport |
| Réseau | Kaspa testnet-10, mode simulé de secours |

---

## 2. Problème et solution

**Un audit de sécurité coûte cher et repose sur la confiance, et les jeunes hackers talentueux sans diplôme n'arrivent pas à prouver ce qu'ils valent.**

| Acteur | Son problème | Ce que KasGuard lui apporte |
| --- | --- | --- |
| Entreprise (banque, éditeur web) | Peur de payer un faux rapport, de confier son code | Ne paie que si la faille est prouvée. Ne donne qu'une cible autorisée, jamais son code |
| Hacker / ingénieur sécurité | Pas de diplôme, pas de visibilité, peur qu'on refuse de le payer | Débloque lui-même la prime avec le flag : personne ne peut refuser. Historique public sur Kaspa = CV infalsifiable |
| Plateforme | Doit arbitrer sans être crue sur parole | Ne détient jamais les fonds seule. Chaque étape a un txid public |

**Kaspa n'est pas un simple moyen de paiement ici.** Le retour reçu : payer des agents en KAS ne montre pas la spécificité de Kaspa. Notre réponse : la règle de paiement est inscrite dans la pièce elle-même, et ce sont les nœuds du réseau qui l'appliquent. Si KasGuard fermait demain, un hacker qui a trouvé le flag serait quand même payé.

**L'adoption de Kaspa est une conséquence, pas l'objectif.** Les utilisateurs découvrent sa rapidité (paiement inclus en environ 1 s) en s'en servant, pas par de la promotion.

**Différence avec Rightia.** Rightia est un orchestrateur unique qui route les tâches d'une entreprise vers ses propres modèles pour réduire le coût de l'IA. KasGuard est un marché ouvert entre inconnus, où la confiance vient de règles verrouillées sur Kaspa. On dit « agents indépendants », jamais « sous-agents ».

**Ce qui existe déjà.** YesWeHack et HackerOne prouvent le besoin, mais détiennent l'argent et tranchent seuls. KasGuard met ces règles sur la chaîne.

---

## 3. Qui détient quel wallet

| Wallet | Détenu par | Peut signer | Rôle |
| --- | --- | --- | --- |
| Client | L'entreprise | Le dépôt de la prime, l'accord de paiement | Seul à engager son argent |
| Agent LLM | Le client, via la plateforme | Uniquement dans un budget plafonné | Propose les agents et paie dans sa limite, jamais au-delà |
| Hacker | Le créateur de l'agent | La réclamation de la prime | Reçoit le paiement, dépose sa caution |
| Plateforme | KasGuard | Une seule clé d'arbitrage, jamais seule | Tranche un litige, ne détient jamais les fonds seule |

**Le LLM n'a pas accès libre aux fonds du client.** Il recherche et propose ; le client valide, ou le LLM dépense dans un budget plafonné. Une IA peut être manipulée par du texte, donc la limite est imposée par la chaîne, pas par l'IA.

---

## 4. Conditions de paiement vérifiables

### 4.1 Le flag secret (cas principal, objectif)

1. Le client cache une valeur secrète (le *flag*) dans sa préprod, à un endroit qu'on n'atteint qu'en exploitant le type de faille recherché.
2. Il publie seulement `H = hash(flag)`.
3. La prime est bloquée dans une sortie P2SH dont le script dit :
   - **chemin 1** : payer le hacker s'il fournit `x` tel que `hash(x) = H`, avec sa signature ;
   - **chemin 2** : rembourser le client après un délai.
4. Le hacker qui trouve le flag débloque lui-même la prime. Personne ne juge.

C'est le principe d'un CTF appliqué à un paiement.

**À confirmer avec Romain / #help-desk avant de l'affirmer au jury :** les opcodes Kaspa exacts pour le hash, la vérification de signature et le verrou temporel.

### 4.2 Preuves reproductibles (déjà dans le POC)

Pour les tests passifs, la plateforme ré-observe la cible et vérifie chaque preuve du rapport. Le rapport est engagé par hash sur Kaspa avant d'être révélé (commit-reveal).

### 4.3 Litiges : multisig 2 sur 3

Pour les failles qui ne se prouvent pas avec un flag, la prime est verrouillée en 2 sur 3 entre client, hacker et arbitre :

| Situation | Qui signe | Résultat |
| --- | --- | --- |
| Accord | Client + hacker | Paiement, sans arbitre |
| Le client refuse à tort | Hacker + arbitre | Paiement |
| Rapport sans valeur | Client + arbitre | Remboursement |

Personne ne peut agir seul, la plateforme non plus.

### 4.4 Réputation

Elle se calcule à partir des transactions publiques : missions payées, cautions confisquées. Pas de notes déclaratives, faciles à truquer.

---

## 5. Pipeline end-to-end (cible à présenter)

1. **Périmètre.** Le client décrit le projet, le type de faille et le périmètre autorisé, sans code source. Il signe le périmètre, publie un jeton de contrôle sur sa cible, cache un flag et publie `H`.
2. **Sélection.** Le LLM propose des agents selon les compétences, le prix et la réputation lue sur Kaspa. Le client valide.
3. **Verrouillage sur Kaspa.** La prime est verrouillée : réclamable avec le flag, remboursable après délai, 2 sur 3 en cas de litige. Le hacker dépose sa caution.
4. **Tests.** L'agent teste dans le périmètre (refus de toute cible hors périmètre) et ancre le hash de son rapport.
5. **Déblocage.**
   - flag trouvé → le hacker réclame la prime directement ;
   - sinon → validation 2 sur 3 ;
   - rien livré avant le délai → remboursement du client ;
   - rapport faux → remboursement + caution confisquée au profit du client.

---

## 6. Pipeline implémenté dans le POC (aujourd'hui)

Le POC réalise la version avec escrow tenu par le serveur. Chaque mouvement laisse un txid.

1. **Caution du vendeur** : 0,5 KAS en escrow (`register_seller`), vérifiée sur la chaîne.
2. **Périmètre signé** (`scope.py`).
3. **Preuve de contrôle de la cible** : jeton sur `/.well-known/kasguard.txt` (`verify_ownership`).
4. **Ancrage + escrow** : hash BLAKE2b-256 du périmètre ancré, prime de 1 KAS en escrow (`open_job`).
5. **Exécution** : l'agent revérifie le périmètre avant toute requête (`agents.py`).
6. **Commit-reveal** : hash du rapport ancré avant révélation (`deliver`).
7. **Vérification et règlement** (`verify`, `settle`) :
   - hash révélé = engagement ancré ;
   - bon périmètre, bonne cible ;
   - chaque preuve reproduite par la plateforme ;
   - succès : prime au hacker, réputation +1 ;
   - échec : prime remboursée + caution confisquée, vendeur suspendu ;
   - délai dépassé : remboursement (`expire`).

L'IA rédige le résumé (Claude si `ANTHROPIC_API_KEY`, sinon un gabarit). Elle ne décide jamais du paiement.

---

## 7. Intégration de Kaspa

### 7.1 Par quel biais

Tout passe par `kasguard/chain.py`, avec deux implémentations interchangeables :

| Backend | Usage | Comment |
| --- | --- | --- |
| `MockChain` | Démo hors ligne, tests | Registre local : solde insuffisant refusé, minimum 0,2 KAS (KIP-9), frais 0,002 KAS, txid unique |
| `KaspaChain` | Testnet-10 | Adaptateur vers `kaspa_chain.py` d'Agent Market (SDK Kaspa). `python demo.py --testnet` |

Les quatre appels à brancher dans `KaspaChain` (noms à vérifier dans `kaspa_chain.py`) :

| Méthode KasGuard | Appel dans kaspa_chain.py | Sert à |
| --- | --- | --- |
| `balance(addr)` | `balance(addr)` | Bilan |
| `send(from, to, sompi)` | `send(wallet, to, sompi)` | Caution, escrow, paiement, remboursement |
| `find_payment(txid, to, min)` | `find_payment(to, min, txid)` | Vérifier une caution ou une prime |
| `anchor(from, hash)` | `send` vers soi-même | Ancrer le hash du périmètre et du rapport |

### 7.2 Mouvements d'une mission (POC)

| Étape | Transaction | De → vers | Montant démo |
| --- | --- | --- | --- |
| Caution | `bond` | hacker → escrow | 0,5 KAS |
| Ancrage périmètre | `anchor` | client → client, porte le hash | minimum réseau |
| Prime | `escrow` | client → escrow | 1 KAS |
| Engagement du rapport | `anchor` | hacker → hacker, porte le hash | minimum réseau |
| Succès | `payout` | escrow → hacker | 1 KAS |
| Échec | `refund` + `slashed-bond` | escrow → client | 1 KAS + 0,5 KAS |

### 7.3 Notions Kaspa à savoir expliquer

- **UTXO** : chaque caution et chaque prime est une pièce distincte, comme un billet.
- **BlockDAG + GHOSTDAG, 10 blocs/s** : paiement inclus en environ 1 s ; une double dépense de la même prime ne passe qu'une fois.
- **P2SH** : une pièce verrouillée par le hash d'un script ; le script fixe les conditions de dépense. C'est ce qui porte le verrou par flag.
- **Covenants (KCC-1) et Argent** : des scripts qui contraignent aussi les sorties suivantes. Langage : Argent.
- **BLAKE2b-256** : fonction de hachage de P2SH sur Kaspa, utilisée pour le périmètre et le rapport.
- **KIP-9 (storage mass)** : Kaspa refuse les sorties minuscules, d'où le minimum de 0,2 KAS.
- **Composition atomique** : deux contrats validés dans une même transaction ; à terme, paiement et livraison liés.

### 7.4 Brouillon de covenant

`covenant/escrow.ag` (non compilé, primitives marquées « À VÉRIFIER ») :

- `commit_report` : le vendeur engage son hash, les fonds restent bloqués ;
- `release` : paiement si hash révélé = engagement et attestation signée ;
- `refund` : remboursement du client + caution après délai ou sur rejet.

Présenté comme prochaine étape, jamais comme un acquis.

---

## 8. POC

**Le POC tourne de bout en bout en mode simulé et passe ses 18 tests.** Python 3.10+, sans dépendance obligatoire.

```bash
python demo.py            # démo end-to-end, mode simulé
python -m pytest -q       # 18 cas de test
python demo.py --testnet  # testnet-10, une fois KaspaChain branché
```

| Fichier | Rôle |
| --- | --- |
| `kasguard/chain.py` | Couche Kaspa : MockChain + KaspaChain, KAS/sompi, BLAKE2b-256 |
| `kasguard/scope.py` | Périmètre, signature, hash, jeton de contrôle, refus hors périmètre |
| `kasguard/agents.py` | Agent honnête (audit d'en-têtes HTTP) et agent tricheur |
| `kasguard/market.py` | Caution, escrow, réputation, commit-reveal, vérification, règlement, expiration |
| `kasguard/target_site.py` | Cible locale volontairement mal configurée |
| `demo.py` | Scénario complet |
| `tests/test_kasguard.py` | 18 cas de test |
| `covenant/escrow.ag` | Brouillon du covenant |

**Pourquoi un audit d'en-têtes HTTP :** test passif (un GET), constats réels et reproductibles. Jamais d'outil offensif en démo.

Sortie réelle de `python demo.py` (txid raccourcis) :

```text
1) Publication des agents (caution 0,5 KAS chacun)
  [bond         ] alice 0.5000 KAS            tx 96eb920d949dbc77
  [bond         ] mallory 0.5000 KAS          tx c524ce9d7f00f3a3
2) Mission 1 : prime 1 KAS, vendeur alice
  [scope-anchor ] digest 763cd047aeb470f9     tx 0b9bd432375a1132
  [escrow       ] 1.0000 KAS                  tx 7159c2f13451f30e
  [commit       ] digest 20e0d7af6e1f1791     tx 43b6f432a853ed9b
  [payout       ] alice 1.0000 KAS            tx 368aa4e29962feb4
  => statut : PAID
3) Mission 2 : prime 1 KAS, vendeur mallory
  [refund+slash ] sql-injection-login: preuve non reproductible (x-powered-by)
  => statut : REFUNDED
4) Garde-fous
  [hors-périmètre] refusé : cible hors périmètre
  [contrôle cible] refusé : jeton de contrôle absent
  [signature]      refusé : signature du périmètre invalide
5) Bilan
  réputation alice +1 actif · mallory -1 SUSPENDU
```

À montrer au jury : PAID d'Alice, REFUNDED de Mallory avec la raison, les trois refus, puis la slide du verrou par flag.

---

## 9. Cas de test

**18 tests sur 18 passent.**

| # | Cas | Attendu | Résultat |
| --- | --- | --- | --- |
| T01 | Paiement de 0,01 KAS | Refusé (KIP-9) | OK |
| T02 | Paiement supérieur au solde | Refusé | OK |
| T03 | Paiement retrouvé par txid | Seulement s'il correspond | OK |
| T04 | Cible hors périmètre | Refus avant toute requête | OK |
| T05 | Test après la fenêtre | Refusé | OK |
| T06 | Test non autorisé (bruteforce) | Refusé | OK |
| T07 | Jeton de contrôle présent / faux | Accepté / refusé | OK |
| T08 | Signature falsifiée | Mission refusée | OK |
| T09 | Périmètre modifié | Le hash change | OK |
| T10 | Analyse répétée | Mêmes constats | OK |
| T11 | Cible bien configurée | Un seul constat | OK |
| T12 | Agent honnête | Payé, réputation +1 | OK |
| T13 | Agent tricheur | Remboursement + caution, suspension | OK |
| T14 | Rapport modifié après engagement | Rejeté | OK |
| T15 | Vendeur suspendu choisi | Refusé | OK |
| T16 | Aucun livrable avant délai | Remboursement | OK |
| T17 | Choix automatique | Le mieux réputé | OK |
| T18 | Hash ancré au commit | Égal au rapport révélé | OK |

**Tests à ajouter avec le mode flag :**

| # | Cas | Attendu |
| --- | --- | --- |
| T19 | Réclamation avec le bon flag | Prime versée au hacker |
| T20 | Réclamation avec un mauvais flag | Refusée |
| T21 | Réclamation après le délai | Refusée, remboursement possible |
| T22 | Remboursement avant le délai | Refusé |
| T23 | 2 sur 3 : hacker + arbitre | Paiement |
| T24 | 2 sur 3 : une seule signature | Refusé |

**Non testé :** `KaspaChain` sur le vrai testnet, le résumé par Claude. Replis : mode simulé et gabarit.

---

## 10. Réel, simulé, brouillon

| Élément | Aujourd'hui | Prochaine étape |
| --- | --- | --- |
| Code, tests, démo | Réels, 18/18 | Tests flag et 2 sur 3 |
| Paiements | Simulés ; testnet via `KaspaChain` | Testnet puis mainnet |
| Ancrage des hash | Simulé ; testnet = auto-paiement + table txid→hash | Payload de transaction |
| Escrow | Portefeuille du serveur (tiers de confiance) | Verrou P2SH : flag + délai + 2 sur 3 |
| Verrou par flag | Conception, pas encore codé | Script Kaspa, opcodes à confirmer |
| Signature du périmètre | HMAC (POC) | Signature Schnorr avec la clé Kaspa du client |
| Covenant Argent | Brouillon non compilé | Compilation avec argent-template |

---

## 11. Problèmes et solutions

| Problème | Solution | Où |
| --- | --- | --- |
| Faux rapport | Preuves reproduites ; sinon remboursement + caution confisquée | `market.verify`, T13 |
| Rapport modifié après coup | Commit-reveal | `market.deliver`, T14 |
| Résultat jugé subjectivement | Flag secret : preuve objective, débloquée par le script | Section 4.1 |
| Client qui refuse de payer à tort | Flag : il ne peut pas bloquer. Sinon 2 sur 3 : hacker + arbitre | Sections 4.1, 4.3 |
| Client qui nie avoir autorisé | Périmètre signé, hash ancré et daté | `scope.py`, T08–T09 |
| Site de quelqu'un d'autre | Jeton de contrôle | `verify_ownership`, T07 |
| Agent qui déborde du périmètre | Vérification avant toute requête | `check_target`, T04–T06 |
| La banque ne donne pas son code | Tests en boîte noire sur une préprod autorisée | Conception |
| IA manipulée | Paiement décidé par code et scripts ; LLM plafonné | Sections 3, 6 |
| La plateforme vole l'escrow | Aujourd'hui possible (assumé) ; demain la plateforme n'a qu'une clé sur trois | Section 4.3 |
| Vendeur qui ne livre pas | Expiration et remboursement | `market.expire`, T16 |
| Micro-paiements refusés | Montants ≥ 0,2 KAS (KIP-9) | `MockChain.min_output`, T01 |
| Testnet en panne en démo | Mode simulé + captures | `demo.py` |
| Faux positif qui coûte la caution | Recours 2 sur 3 | Section 4.3 |
| Faille critique non prouvable par un GET | Flag ou validation 2 sur 3 | Section 4 |

---

## 12. Cadre légal et CGU

**Tester un système sans l'accord de son propriétaire est un délit en France (article 323-1 du Code pénal).** Clause contractuelle + vérification technique. À faire relire par un juriste avant tout vrai lancement.

**Article X – Autorisation de test et périmètre**

1. Le Client déclare être propriétaire des systèmes désignés comme cibles, ou disposer d'une autorisation écrite de leur propriétaire pour y faire réaliser des tests de sécurité.
2. Avant toute mission, le Client définit un périmètre précis : domaines, adresses IP ou API, dates et heures de début et de fin, types de tests autorisés et interdits (notamment : pas de déni de service, pas d'accès à des données personnelles réelles).
3. Les agents ne peuvent agir que dans ce périmètre et pendant cette période. Tout test en dehors entraîne la suspension du compte de l'agent concerné et la confiscation de sa caution.
4. Le Client garantit la plateforme contre toute réclamation d'un tiers résultant d'une déclaration inexacte sur sa qualité de propriétaire ou sur son autorisation.
5. Les vulnérabilités découvertes sont confidentielles. Elles ne sont communiquées qu'au Client et ne peuvent être divulguées sans son accord.
6. Le flag éventuellement placé par le Client ne donne accès à aucune donnée réelle et se trouve dans un environnement de test isolé.

**Application technique (dans le POC) :** jeton sur `/.well-known/kasguard.txt` ; périmètre signé, hash ancré sur Kaspa ; vérification par l'agent avant toute requête.

---

## 13. Pitch (3 min, anglais)

| Temps | Slide | Ce qu'on dit |
| --- | --- | --- |
| 0:00–0:25 | 1. Problem | "Security audits are expensive and built on trust. Talented young hackers without a degree can't prove what they're worth." |
| 0:25–0:50 | 2. KasGuard | "A marketplace where companies rent security agents built by hackers, paid in KAS only for a proven result." |
| 0:50–1:25 | 3. How a job works | Signed scope, flag hash, locked bounty, test, claim with the flag or 2-of-3 |
| 1:25–2:00 | 4. Why Kaspa | "Payment isn't just sent on Kaspa, it's locked by a rule: the hacker unlocks it by proving he found the flag. No one, not even us, can block or steal it." + 1-second payments |
| 2:00–2:35 | 5. Demo | Alice PAID, Mallory REFUNDED, the three guardrails |
| 2:35–2:50 | 6. Legal + next | Signed scope + ownership token; flag lock as a Kaspa script |
| 2:50–3:00 | 7. Team + repo | "KasGuard: hackers get paid for proof, companies pay only for results." |

### Questions probables

| Question | Réponse courte |
| --- | --- |
| What does Kaspa do beyond payment? | It locks the bounty with a rule: claimable with the flag, refundable after a timeout, 2-of-3 for disputes. Nodes enforce it. |
| Why not Stripe and a database? | We could rewrite our database and Stripe holds the money. Here the rule lives in the coin: even we can't block or steal it. |
| Who decides if a report is good? | The flag proves it objectively. Otherwise reproducible evidence and 2-of-3. AI never decides payment. |
| Who holds which wallet? | Client funds, hacker claims, platform holds one arbitration key only, the LLM has a capped budget. |
| What if the client refuses to pay? | With the flag he can't. Without it, hacker + arbiter sign. |
| Can you steal the escrow? | In today's POC yes, the server holds it. In the target design we hold one key out of three. |
| Is it legal? | Only targets the client proves it controls, inside a signed scope (art. 323-1). |
| Different from Rightia? | Rightia routes one company's tasks to its own models. We're an open market between strangers. |
| What is commit-reveal? | Publish the report's hash first, reveal later: proves priority and that it wasn't changed. |
| UTXO / blockDAG? | UTXO: coins like banknotes. BlockDAG: parallel blocks kept and ordered by GHOSTDAG, 10 blocks/s. |
| What is real today? | Code and 18 tests. Payments simulated, testnet via adapter. Escrow trusted. Flag lock designed, not coded. Covenant draft. |

---

## 14. Checklist Devpost (avant 15h30)

- [ ] Repo GitHub **public**, ouvert une fois en navigation privée
- [ ] Aucun `.env`, aucun `data/`, aucune clé privée dans le repo
- [ ] Ce fichier ajouté au repo (`docs/KASGUARD.md`) et README à jour
- [ ] Slides exportées en PDF, avec la slide « Why Kaspa » sur le verrou par flag
- [ ] Devpost : équipe complète, slides déposées, lien du repo collé
- [ ] **Submit** cliqué, confirmation vue
- [ ] Pitch répété deux fois, chacun sait répondre « What does Kaspa do beyond payment? »
