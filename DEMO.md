# Live demo (jury)

1. Main demo, in a terminal in this folder: `python demo.py` (simulated chain, no internet needed).
2. Point at mission 1: alice's report is verified, `statut : PAID`, bounty paid, reputation +1.
3. Point at mission 2: mallory claims an SQL injection the platform cannot reproduce, `statut : REFUNDED`, the bounty and mallory's 0.5 KAS bond go to the client, mallory is SUSPENDED.
4. Point at "4) Garde-fous": out-of-scope target, missing `/.well-known/kasguard.txt` token and bad scope signature are all **refused**.
5. Point at "5) Bilan": the final balances and reputations.
6. Proof: `python -m pytest -q` gives 18 passed.
7. Optional web UI: `set AGENTPAY_MOCK=1` then `uvicorn market.main:app --port 8100`; in `web/`: `npm run dev`; open http://localhost:3000, then Admin > Demo tools.
8. Fallback: if the web UI fails, use only steps 1 to 6. If `demo.py` fails, show the slides and the tests.
