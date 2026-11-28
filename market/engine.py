"""
The KasGuard engine: wallets, escrow and the life of a security mission.

  1. bond     : the publisher locks a bond in escrow when publishing an agent
  2. scope    : the company signs the scope; its BLAKE2b-256 hash is anchored on Kaspa
  3. escrow   : the company pays the mission price into escrow (the platform finds it on the chain)
  4. report   : the agent audits inside the scope; the hash of its report is anchored BEFORE it is revealed
  5. verify   : plain code. Hash = commitment, same scope, same target, every proof reproduced by the platform
  6. settle   : pass -> the publisher is paid. Fail or silence -> the company gets the price AND the bond back

TRUST NOTE (say it to the jury): today the server holds the escrow key and the demo users' keys, signs the scope
with an HMAC, and anchors a hash as a self-payment plus a txid -> hash table. Next: an Argent covenant
(covenant/escrow.ag), Schnorr signatures with the client's Kaspa key, and a transaction payload for anchors.
"""
import asyncio
import json
import time
from dataclasses import asdict
from urllib.parse import urlparse

import httpx
from fastapi import HTTPException
from kaspa import Keypair

import config
from kasguard.agents import canonical
from kasguard.chain import blake2b256
from kasguard.scope import Scope, ScopeError, sign, verify_signature
from kaspa_chain import get_chain

from . import db, demo_target, mission

chain = get_chain()
chain_lock = asyncio.Lock()          # one transaction at a time: no coin is spent twice
FEE_MARGIN = config.sompi(0.01)      # headroom for network fees when checking balances
ANCHOR_AMOUNT = config.sompi(0.2)    # an anchor is a payment to oneself: it costs only the fee
ESCROW_FILE = config.DATA / "market_escrow.json"
DEMO_TARGET_URL: str | None = None   # set at startup when the demo target is running


def new_wallet() -> dict:
    kp = Keypair.random()
    return {"private_key": kp.private_key, "address": kp.to_address(config.ADDRESS_NETWORK).to_string()}


def escrow_wallet() -> dict:
    if not ESCROW_FILE.exists():
        ESCROW_FILE.write_text(json.dumps(new_wallet()))
    return json.loads(ESCROW_FILE.read_text())


async def start():
    await chain.connect()
    if config.MOCK:
        e = escrow_wallet()
        if await chain.balance(e["address"]) < config.sompi(10):
            chain.faucet(e["address"], config.sompi(200))   # fake coins to pay fees and refunds


def fund_fake(address: str, kas: float):
    if not config.MOCK:
        raise HTTPException(400, "On the real testnet, use the faucet and send coins to your address.")
    chain.faucet(address, config.sompi(kas))


async def pay(private_key: str, to_address: str, sompi: int, verify_at: str | None = None) -> str:
    """Send a payment and wait until it is visible on the chain. Returns the txid."""
    async with chain_lock:
        try:
            txid = await chain.send(private_key, to_address, sompi)
        except RuntimeError as e:
            raise HTTPException(402, f"Payment failed: {e}")
    for _ in range(40):                                   # Kaspa confirms in ~1 s, wait up to 20 s
        if await chain.find_payment(verify_at or to_address, txid) >= sompi:
            return txid
        await asyncio.sleep(0.5)
    raise HTTPException(402, "Payment not found on the network (yet).")


async def need_funds(user: dict, sompi: int):
    bal = await chain.balance(user["address"])
    if bal < sompi + FEE_MARGIN:
        raise HTTPException(402, f"Not enough KAS: need {config.kas(sompi + FEE_MARGIN):.3f}, have {config.kas(bal):.3f}.")


async def anchor(user: dict, digest: str, kind: str) -> str:
    """Anchor a hash: a payment to oneself (it costs only the fee), recorded with the hash it stands for."""
    await need_funds(user, ANCHOR_AMOUNT)
    tx = await pay(user["privkey"], user["address"], ANCHOR_AMOUNT)
    db.run("INSERT OR REPLACE INTO anchors(txid,digest,kind,created) VALUES(?,?,?,?)", (tx, digest, kind, time.time()))
    return tx


# ------------------------------------------------------------------- views
def listing_view(l: dict) -> dict:
    seller = db.one("SELECT name,email FROM users WHERE id=?", (l["seller_id"],)) or {}
    rv = db.one("SELECT COUNT(*) n, AVG(rating) avg, COALESCE(SUM(is_sample),0) samples FROM reviews WHERE listing_id=? AND deleted=0", (l["id"],))
    return {
        "id": l["id"], "title": l["title"], "description": l["description"], "category": l["category"],
        "price_kas": config.kas(l["price_sompi"]), "bond_kas": config.kas(l["bond_sompi"]),
        "bond_tx": l["bond_tx"], "status": l["status"], "jobs_ok": l["jobs_ok"], "jobs_fail": l["jobs_fail"],
        "agent_kind": l["agent_kind"], "automatic": bool(l.get("agent_url") or l["agent_kind"]),
        "tests": json.loads(l.get("tests_json") or "[]"), "created": l["created"],
        "seller": {"id": l["seller_id"], "name": seller.get("name") or (seller.get("email") or "?").split("@")[0]},
        "rating": round(rv["avg"], 1) if rv["avg"] else None, "reviews": rv["n"], "sample_reviews": rv["samples"],
    }


def job_view(j: dict) -> dict:
    l = db.one("SELECT * FROM listings WHERE id=?", (j["listing_id"],)) or {}
    buyer = db.one("SELECT name,email FROM users WHERE id=?", (j["buyer_id"],)) or {}
    rev = db.one("SELECT * FROM reviews WHERE job_id=? AND deleted=0", (j["id"],))
    scope = json.loads(j["scope_json"]) if j.get("scope_json") else None
    return {
        "id": j["id"], "listing_id": j["listing_id"], "listing_title": l.get("title"), "category": l.get("category"),
        "seller_id": l.get("seller_id"), "buyer_id": j["buyer_id"],
        "buyer_name": buyer.get("name") or (buyer.get("email") or "?").split("@")[0],
        "status": j["status"], "target": j.get("target"), "scope": scope, "scope_digest": j.get("scope_digest"),
        "tests": json.loads(l.get("tests_json") or "[]"),
        "price_kas": config.kas(j["price_sompi"]), "bond_kas": config.kas(l.get("bond_sompi") or 0),
        "pay_tx": j["pay_tx"], "anchor_tx": j.get("anchor_tx"), "commit_tx": j.get("commit_tx"),
        "payout_tx": j["payout_tx"], "refund_tx": j["refund_tx"], "bond_refund_tx": j["bond_refund_tx"], "bond_tx": l.get("bond_tx"),
        "result_text": j["result_text"], "claimed_hash": j["claimed_hash"], "computed_hash": j["computed_hash"],
        "checks": json.loads(j["checks_json"] or "[]"), "created": j["created"], "updated": j["updated"],
        "deadline": j.get("deadline"), "review": rev,
    }


# ---------------------------------------------------------------- listings
async def create_listing(seller: dict, title, description, category, price_kas, agent_kind=None, agent_url=None):
    if category not in mission.CATEGORY_TESTS:
        raise HTTPException(400, "Unknown category.")
    if agent_url:
        u = urlparse(agent_url.strip())
        if u.scheme not in ("http", "https") or not u.netloc:
            raise HTTPException(400, "The agent URL must start with http:// or https://.")
        agent_url = agent_url.strip()
    price = config.sompi(price_kas)
    if price < config.sompi(float(db.get_setting("min_price_kas"))):
        raise HTTPException(400, f"Minimum price is {db.get_setting('min_price_kas')} KAS (Kaspa storage-mass rule, KIP-9).")
    bond = config.sompi(float(db.get_setting("min_bond_kas")))
    await need_funds(seller, bond)
    esc = escrow_wallet()
    tx = await pay(seller["privkey"], esc["address"], bond)
    lid = db.run(
        "INSERT INTO listings(seller_id,title,description,category,price_sompi,bond_sompi,bond_tx,status,accept_json,"
        "agent_kind,agent_url,tests_json,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (seller["id"], title, description, category, price, bond, tx, "active", "{}", agent_kind, agent_url,
         json.dumps(mission.CATEGORY_TESTS[category]), time.time()))
    db.add_event("bond_posted", listing_id=lid, tx=tx, amount_kas=config.kas(bond))
    return db.one("SELECT * FROM listings WHERE id=?", (lid,))


async def close_listing(listing: dict, by: str):
    """The publisher (or an admin) withdraws an agent: the bond goes back, if no mission is running."""
    running = db.one("SELECT COUNT(*) n FROM jobs WHERE listing_id=? AND status IN ('paid','verifying')", (listing["id"],))
    if running["n"]:
        raise HTTPException(409, "A job is still running on this listing.")
    if listing["status"] == "active":
        seller = db.one("SELECT address FROM users WHERE id=?", (listing["seller_id"],))
        esc = escrow_wallet()
        tx = await pay(esc["private_key"], seller["address"], listing["bond_sompi"])
        db.add_event("bond_returned", listing_id=listing["id"], tx=tx, by=by)
    db.run("UPDATE listings SET status='closed' WHERE id=?", (listing["id"],))


# ---------------------------------------------------------------- missions
async def prepare_mission(user: dict, listing_id: int, target_url: str, hours: float) -> dict:
    """Step 1 for the company: pick a target and get the token to publish on it to prove control."""
    l = db.one("SELECT * FROM listings WHERE id=?", (listing_id,))
    if not l or l["status"] != "active":
        raise HTTPException(404, "This listing is not available.")
    if l["seller_id"] == user["id"]:
        raise HTTPException(400, "You cannot hire your own agent.")
    try:
        target = mission.normalize_target(target_url)
    except ValueError:
        raise HTTPException(400, "The target must be a web address starting with http:// or https://.")
    if not await mission.host_allowed(target):
        raise HTTPException(400, "This target address is not allowed.")
    if not 1 <= hours <= 72:
        raise HTTPException(400, "The test window must be between 1 and 72 hours.")
    token = "kg-" + blake2b256(f"{user['id']}|{target}|{time.time()}".encode())[:16]
    db.run("INSERT INTO prepared(token,user_id,listing_id,target,hours,created) VALUES(?,?,?,?,?,?)",
           (token, user["id"], listing_id, target, hours, time.time()))
    is_demo = target == DEMO_TARGET_URL
    if is_demo:
        demo_target.TOKENS.append(token)                  # the demo target publishes the token by itself
    return {"token": token, "target": target, "tests": json.loads(l["tests_json"]), "hours": hours, "demo": is_demo,
            "ownership_url": target + "/.well-known/kasguard.txt", "price_kas": config.kas(l["price_sompi"])}


async def open_mission(user: dict, listing_id: int, token: str):
    """Step 2: check ownership, sign and anchor the scope, put the price in escrow, start the agent."""
    prep = db.one("SELECT * FROM prepared WHERE token=? AND user_id=? AND listing_id=?", (token, user["id"], listing_id))
    if not prep:
        raise HTTPException(400, "Prepare the mission first.")
    l = db.one("SELECT * FROM listings WHERE id=?", (listing_id,))
    if not l or l["status"] != "active":
        raise HTTPException(404, "This listing is not available.")
    target = prep["target"]
    if not await mission.ownership_ok(target, token):
        raise HTTPException(409, "Ownership not proven: publish the token at the target's /.well-known/kasguard.txt.")
    tests = json.loads(l["tests_json"])
    now = time.time()
    scope = Scope(client=f"client-{user['id']}", targets=[target], starts_at=now - 60, ends_at=now + prep["hours"] * 3600,
                  allowed_tests=tests, ownership_token=token)
    signature = sign(scope, user["privkey"].encode())
    if not verify_signature(scope, signature, user["privkey"].encode()):
        raise HTTPException(500, "Scope signature failed.")
    await need_funds(user, l["price_sompi"])
    anchor_tx = await anchor(user, scope.digest(), "scope")
    esc = escrow_wallet()
    pay_tx = await pay(user["privkey"], esc["address"], l["price_sompi"])
    deadline = now + float(db.get_setting("delivery_timeout_min")) * 60
    jid = db.run(
        "INSERT INTO jobs(listing_id,buyer_id,status,brief_json,price_sompi,pay_tx,created,updated,deadline,target,scope_json,"
        "scope_digest,anchor_tx,signature) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (listing_id, user["id"], "paid", json.dumps({"target": target}), l["price_sompi"], pay_tx, now, now, deadline, target,
         json.dumps(asdict(scope)), scope.digest(), anchor_tx, signature))
    db.add_event("scope_anchored", job_id=jid, listing_id=listing_id, tx=anchor_tx, digest=scope.digest()[:16])
    db.add_event("escrow_paid", job_id=jid, listing_id=listing_id, tx=pay_tx, amount_kas=config.kas(l["price_sompi"]))
    if l["agent_kind"]:
        asyncio.create_task(run_builtin_agent(jid))
    elif l.get("agent_url"):
        asyncio.create_task(call_seller_agent(jid))
    return db.one("SELECT * FROM jobs WHERE id=?", (jid,))


async def demo_mission(company: dict, listing_id: int):
    """A mission by a demo company against the team's own demo target (simulated chain only)."""
    if not DEMO_TARGET_URL:
        raise HTTPException(409, "The demo target is not running.")
    prep = await prepare_mission(company, listing_id, DEMO_TARGET_URL, 2)
    return await open_mission(company, listing_id, prep["token"])


# --------------------------------------------------------- reports and settlement
async def submit_report(job_id: int, report: dict, tamper: bool = False):
    """The publisher's side: anchor the report's hash FIRST (commit), then reveal it. Then the platform verifies."""
    job = db.one("SELECT * FROM jobs WHERE id=?", (job_id,))
    if not job or job["status"] != "paid":
        raise HTTPException(409, "This job is not waiting for a delivery.")
    if job.get("deadline") and time.time() > job["deadline"]:
        raise HTTPException(409, "The delivery deadline has passed; the buyer is being refunded.")
    db.run("UPDATE jobs SET status='verifying', updated=? WHERE id=?", (time.time(), job_id))   # claim it: no await before this
    l = db.one("SELECT * FROM listings WHERE id=?", (job["listing_id"],))
    seller = db.one("SELECT * FROM users WHERE id=?", (l["seller_id"],))
    buyer = db.one("SELECT * FROM users WHERE id=?", (job["buyer_id"],))
    try:
        digest = blake2b256(canonical(report))
        commit_tx = await anchor(seller, digest, "commit")             # commit BEFORE reveal
        db.run("UPDATE jobs SET commit_tx=? WHERE id=?", (commit_tx, job_id))
        db.add_event("commit_anchored", job_id=job_id, listing_id=l["id"], tx=commit_tx, digest=digest[:16])
        revealed = mission.tamper(report) if tamper else report        # a cheater changes it after the commit
        db.run("UPDATE jobs SET result_text=?, claimed_hash=?, computed_hash=? WHERE id=?",
               (json.dumps(revealed, sort_keys=True, ensure_ascii=False), digest, blake2b256(canonical(revealed)), job_id))
        observed = await mission.observe(job["target"])                # the platform's own observation
    except (HTTPException, httpx.HTTPError, OSError) as e:
        db.run("UPDATE jobs SET status='settlement_error', updated=? WHERE id=?", (time.time(), job_id))
        db.add_event("settlement_error", job_id=job_id, error=str(getattr(e, "detail", e)))
        return db.one("SELECT * FROM jobs WHERE id=?", (job_id,))
    anchored = (db.one("SELECT digest FROM anchors WHERE txid=?", (commit_tx,)) or {}).get("digest")
    checks = mission.verify_report(revealed, anchored, job["scope_digest"], job["target"], json.loads(l["tests_json"]), observed)
    passed = all(c["ok"] for c in checks)
    db.run("UPDATE jobs SET checks_json=? WHERE id=?", (json.dumps(checks), job_id))
    db.add_event("delivered", job_id=job_id, listing_id=l["id"], hash=digest[:16], passed=passed)
    esc = escrow_wallet()
    try:
        if passed:
            tx = await pay(esc["private_key"], seller["address"], job["price_sompi"])
            db.run("UPDATE jobs SET status='paid_out', payout_tx=?, updated=? WHERE id=?", (tx, time.time(), job_id))
            db.run("UPDATE listings SET jobs_ok=jobs_ok+1 WHERE id=?", (l["id"],))
            db.add_event("paid_out", job_id=job_id, listing_id=l["id"], tx=tx, amount_kas=config.kas(job["price_sompi"]))
        else:
            await refund_with_bond(job, l, buyer, "refunded")
    except HTTPException as e:                            # a payout failed: keep the mission visible for the admin
        db.run("UPDATE jobs SET status='settlement_error', updated=? WHERE id=?", (time.time(), job_id))
        db.add_event("settlement_error", job_id=job_id, error=str(e.detail))
    return db.one("SELECT * FROM jobs WHERE id=?", (job_id,))


async def refund_with_bond(job: dict, l: dict, buyer: dict, event: str):
    """Failure path: the company gets the price back AND the publisher's bond; the agent is closed."""
    esc = escrow_wallet()
    tx1 = await pay(esc["private_key"], buyer["address"], job["price_sompi"])
    tx2 = await pay(esc["private_key"], buyer["address"], l["bond_sompi"])
    db.run("UPDATE jobs SET status='refunded', refund_tx=?, bond_refund_tx=?, updated=? WHERE id=?",
           (tx1, tx2, time.time(), job["id"]))
    db.run("UPDATE listings SET jobs_fail=jobs_fail+1, status='closed' WHERE id=?", (l["id"],))
    db.add_event(event, job_id=job["id"], listing_id=l["id"], tx=tx1, bond_tx=tx2,
                 amount_kas=config.kas(job["price_sompi"]), bond_kas=config.kas(l["bond_sompi"]))


async def expire_overdue():
    """Deadline passed with no report: refund the company and take the publisher's bond. No admin needed."""
    for job in db.q("SELECT * FROM jobs WHERE status='paid' AND deadline IS NOT NULL AND deadline < ?", (time.time(),)):
        db.run("UPDATE jobs SET status='verifying', updated=?, checks_json=? WHERE id=? AND status='paid'",
               (time.time(), json.dumps([{"name": "delivered_in_time", "ok": False, "detail": "no report before the deadline"}]), job["id"]))
        l = db.one("SELECT * FROM listings WHERE id=?", (job["listing_id"],))
        buyer = db.one("SELECT * FROM users WHERE id=?", (job["buyer_id"],))
        try:
            await refund_with_bond(job, l, buyer, "timeout_refund")
        except HTTPException as e:
            db.run("UPDATE jobs SET status='settlement_error', updated=? WHERE id=?", (time.time(), job["id"]))
            db.add_event("settlement_error", job_id=job["id"], error=str(e.detail))


# ------------------------------------------------------------------ agents
async def run_builtin_agent(job_id: int):
    """The built-in demo publishers: 'honest' audits and reports, 'cheat' invents a flaw, 'tamper' edits after the commit."""
    await asyncio.sleep(2)
    job = db.one("SELECT * FROM jobs WHERE id=?", (job_id,))
    if not job or job["status"] != "paid":                # the demo was reset meanwhile
        return
    l = db.one("SELECT * FROM listings WHERE id=?", (job["listing_id"],))
    scope = Scope(**json.loads(job["scope_json"]))
    try:
        if l["agent_kind"] == "cheat":
            report = mission.fake_report(scope, job["target"])
        else:
            observed = await mission.observe(job["target"])
            report = mission.run_audit(scope, job["target"], json.loads(l["tests_json"]), observed, l["title"])
        await submit_report(job_id, report, tamper=(l["agent_kind"] == "tamper"))
    except (ScopeError, httpx.HTTPError, OSError, HTTPException) as e:
        db.add_event("agent_failed", job_id=job_id, listing_id=l["id"], error=type(e).__name__)   # the deadline will refund


async def call_seller_agent(job_id: int):
    """A publisher's own agent: the platform calls it with the scope. If it fails or stays silent, the deadline refunds."""
    job = db.one("SELECT * FROM jobs WHERE id=?", (job_id,))
    if not job or job["status"] != "paid":
        return
    l = db.one("SELECT * FROM listings WHERE id=?", (job["listing_id"],))
    wait = max(5.0, min(120.0, (job.get("deadline") or time.time() + 60) - time.time()))
    try:
        async with httpx.AsyncClient(timeout=wait) as c:
            r = await c.post(l["agent_url"], json={"job_id": job_id, "target": job["target"], "tests": json.loads(l["tests_json"]),
                                                   "scope": json.loads(job["scope_json"]), "scope_digest": job["scope_digest"]})
        report = r.json()["report"]
    except Exception as e:
        db.add_event("agent_call_failed", job_id=job_id, listing_id=l["id"], error=type(e).__name__)
        return
    try:
        await submit_report(job_id, report)
    except HTTPException:
        pass                                              # already settled (for example by the deadline)
