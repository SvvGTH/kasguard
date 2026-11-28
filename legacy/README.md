# Legacy: the first AgentPay prototype

A single AI agent that pays a data API per call through a spending guard. Kept for reference; the product is Agent Market (`../market`, `../web`).

Run from the `agentpay` folder: `uvicorn legacy.paid_api:app --port 8000` then `python legacy/agent.py`.
