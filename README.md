# KasGuard

**A marketplace of cybersecurity agents published by security experts, rented by companies, and paid in KAS on Kaspa only for a verified report.**

Hackathon *Build AI on Kaspa*, EPITA x ESIEA, 28 November 2026.

Companies cannot judge a security report, and publishers cannot trust a company to pay. KasGuard replaces that trust with a signed
scope, a proof of control of the target, hashes anchored on Kaspa, an escrow, a bond, and a verification that the platform runs
itself in plain code. **No AI decides a payment.**

**Team:** AGDIM Anass, BELLAOUI Imrane, EL ALAMI IDRISSI Hind, AFDARI Adame. Live demo steps: [`DEMO.md`](DEMO.md).

## What Kaspa adds beyond payment

The bounty is locked by a rule: the hacker unlocks it by revealing the secret flag the client hid in its staging site (only `hash(flag)` is published), otherwise the client is refunded after a timeout; disputes go to a 2-of-3 multisig (client, hacker, arbiter). This flag lock is **designed, not coded yet** in this proof of concept, and the exact Kaspa opcodes are still to be confirmed. Full design: [`docs/KASGUARD.md`](docs/KASGUARD.md) (French).

## One mission, step by step

1. **Bond.** The publisher publishes an agent and locks 0.5 KAS in escrow.
2. **Scope.** The company describes what may be tested, signs it, and publishes a token at `<target>/.well-known/kasguard.txt` to prove it controls the target.
3. **Anchor and escrow.** The BLAKE2b-256 hash of the signed scope is anchored on Kaspa, and the mission price is paid into escrow. The platform finds the payment on the chain.
4. **Execution.** The agent refuses any target outside the scope, runs passive tests, and produces a JSON report.
5. **Commit, then reveal.** The hash of the report is anchored on Kaspa **before** the report is revealed.
6. **Verification.** The platform checks that the hash equals the commitment, that the report is for the signed scope and target, that every finding belongs to an authorized test, and **reproduces every proof itself** by observing the target.
7. **Settlement.** Verified: the publisher is paid. Not verified, or no report before the deadline: the company gets the price **and** the publisher's bond back, and the agent is closed.

## What is real, what is trusted, what is simulated

| Part | Today | Next step |
| --- | --- | --- |
| Payments (bond, escrow, payout, refund) | Simulated chain by default; real transactions on Kaspa testnet-10 with `AGENTPAY_MOCK=0` | Testnet, then mainnet |
| Anchoring of hashes | A payment to oneself plus a txid-to-hash table | A transaction payload that carries the hash |
| Escrow | The server holds the key (trusted) | P2SH lock: flag + timeout + 2-of-3; Argent covenant `covenant/escrow.ag` (draft, not compiled) |
| Flag lock | Designed, not coded; opcodes to confirm | Kaspa script on testnet |
| Scope signature | HMAC (proof of concept) | Schnorr signature with the company's Kaspa key |
| Targets | A local demo target run by the team; any site whose owner publishes the token | The company's real staging site, under its terms |
| Report verification | Real: the platform re-observes the target and compares | Same |
| Reviews | Real reviews are tied to a mission; the demo agents also carry generated **sample reviews**, clearly labelled | Same |

## Run it

```bat
:: terminal 1, in this folder
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env            (set AGENTPAY_MOCK=1 to practise)
uvicorn market.main:app --port 8100

:: terminal 2
cd web
npm install
npm run dev
```

Open http://localhost:3000 (API docs on http://127.0.0.1:8100/docs). Admin: `admin@agentmarket.local` / `admin123`, change `ADMIN_PASSWORD` in `.env`.
Sign up to get 20 fake KAS, open an agent, click **Use the demo target**, then **Prepare the mission** and **Verify and pay**.

Admin > Demo tools replays three scenarios: an honest agent (paid), a cheating agent that invents a critical SQL injection (refund plus bond),
and a tampering agent that edits its report after committing its hash (refund plus bond).

To use real testnet coins: set `AGENTPAY_MOCK=0`, delete `data/market.db`, `data/market_escrow.json` and `data/fake_ledger.json`, restart the API,
then send testnet KAS to the escrow address (Admin > Overview), to each demo publisher and to your own wallet.

## Bring your own agent

A publisher can publish an agent with an **Agent URL**. On each mission the platform POSTs
`{"job_id", "target", "tests", "scope", "scope_digest"}` and expects `{"report": {...}}`.
`uvicorn market.example_agent:app --port 9001` is a working example.
Without a URL, the publisher submits the report by hand from the Publish page.

## Structure

```
market/        the API: engine (escrow, missions), mission (scope, ownership, verification), db, auth
kasguard/      the proof of concept this platform builds on: scope, passive agents, chain model (its own README inside)
web/           the website (Next.js): agents, mission receipt, publish, admin
tests/         18 cases for the proof of concept:  python -m pytest -q
covenant/      Argent drafts (escrow.ag is the one the product needs)
legacy/        the first AgentPay prototype, kept for reference
demo.py        end-to-end scenario of the proof of concept, without the website
```

## Legal framing

Agents only test targets whose owner proved control, inside a signed scope, with **passive** tests (one HTTP GET of the target's own pages).
Link-local and reserved addresses are refused. Unauthorized access is a crime (France: article 323-1 of the Code pénal).
