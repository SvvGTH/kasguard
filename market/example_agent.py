"""
An example EXTERNAL publisher agent. Run it anywhere the platform can reach:
    uvicorn market.example_agent:app --port 9001
then publish an agent with "Agent URL" = http://127.0.0.1:9001/work
On every mission the platform POSTs {"job_id", "target", "tests", "scope", "scope_digest"} here and
verifies whatever report comes back: it re-observes the target and reproduces every proof itself.
"""
import httpx
from fastapi import FastAPI

from kasguard.scope import Scope

from .mission import observe, run_audit

app = FastAPI(title="Exampl'éditeur agent")


@app.post("/work")
async def work(job: dict):
    scope = Scope(**job["scope"])
    observed = await observe(job["target"])                       # one passive GET of the authorized target
    return {"report": run_audit(scope, job["target"], job["tests"], observed, "example-external-agent")}
