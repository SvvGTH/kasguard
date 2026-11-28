"""
Agent Market API.      uvicorn market.main:app --port 8100        (run from the agentpay folder)
Interactive docs:      http://127.0.0.1:8100/docs
"""
import asyncio
import csv
import io
import json
import os
import time
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

import config

from . import db, demo_target, engine, mission, security
from .recommend import rank as recommend_rank
from .sample_data import sample_reviews_for

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
CATEGORIES = mission.CATEGORIES
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@agentmarket.local").lower()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")     # demo default: change it in .env
EXPLORER_TX_URL = os.getenv("EXPLORER_TX_URL", "https://explorer-tn10.kaspa.org/txs/{tx}")  # check this link!
FRONTEND_ORIGINS = os.getenv("FRONTEND_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")

# (kind, email, hacker, agent title, description, price KAS, category, review quality 0..1, number of sample reviews)
DEMO_SELLERS = [
    ("honest", "seller.aegis@demo.local", "Aegis Security", "Aegis Header Audit", "Checks the HTTP security headers of your staging site and proves each finding.", 0.4, "Web headers", 0.95, 38),
    ("honest", "seller.alice@demo.local", "Alice", "Header Audit by Alice", "Passive audit of HSTS, CSP, X-Frame-Options and friends, with reproducible evidence.", 0.3, "Web headers", 0.9, 31),
    ("honest", "seller.bastion@demo.local", "Bastion Labs", "Bastion Headers Check", "Fast header review with a ranked list of fixes.", 0.3, "Web headers", 0.85, 26),
    ("cheat", "seller.mallory@demo.local", "Mallory", "FastScan Headers", "Cheapest header scan on the market. Instant report.", 0.2, "Web headers", 0.2, 9),
    ("honest", "seller.sentry@demo.local", "Sentry", "Sentry Cookie Guard", "Reviews session cookies for the Secure and HttpOnly flags.", 0.4, "Cookies & sessions", 0.9, 22),
    ("honest", "seller.cobalt@demo.local", "Cobalt", "Session Hardening Check", "Spots weak session cookie settings and explains the risk.", 0.5, "Cookies & sessions", 0.8, 14),
    ("tamper", "seller.cookiejar@demo.local", "CookieJar", "CookieJar Pro", "Premium cookie audit with an integrity guarantee.", 0.6, "Cookies & sessions", 0.4, 6),
    ("honest", "seller.lumen@demo.local", "Lumen Sec", "Banner Watch", "Detects server version banners that help attackers fingerprint you.", 0.3, "Information exposure", 0.85, 18),
    ("honest", "seller.orion@demo.local", "Orion", "Exposure Scout", "Finds the information your server leaks in its response headers.", 0.5, "Information exposure", 0.9, 27),
    ("honest", "seller.atlas@demo.local", "Atlas Security", "Atlas Full Passive Audit", "Headers, cookies and exposure in one verified passive report.", 0.8, "Full audit", 0.95, 44),
    ("honest", "seller.rampart@demo.local", "Rampart", "Rampart Full Audit", "Complete passive audit with a prioritised fix list.", 0.9, "Full audit", 0.85, 19),
    ("cheat", "seller.instant@demo.local", "InstantAudit", "InstantAudit Pro", "Full audit in one second. No questions asked.", 0.4, "Full audit", 0.3, 7),
]
# Demo companies (fictional). The first one runs the admin demo scenarios.
DEMO_COMPANIES = [("banque-demo", "Banque Démo"), ("assurance-demo", "Assurance Démo"), ("boutique-demo", "Boutique Démo"),
                  ("clinique-demo", "Clinique Démo"), ("mairie-demo", "Mairie Démo"), ("startup-demo", "Startup Démo")]


def make_user(email, name, password=None, google_sub=None, role="user", is_demo=0):
    w = engine.new_wallet()
    uid = db.run("INSERT INTO users(email,name,pw_hash,google_sub,role,address,privkey,is_demo,created) "
                 "VALUES(?,?,?,?,?,?,?,?,?)",
                 (email.lower(), name, security.hash_password(password) if password else None, google_sub, role,
                  w["address"], w["private_key"], is_demo, time.time()))
    if config.MOCK and not is_demo:
        engine.fund_fake(w["address"], 20)               # mock mode: 20 fake KAS to try the market
    return db.one("SELECT * FROM users WHERE id=?", (uid,))


def seed_sample_reviews(listing_id: int, title: str, category: str, quality: float, n: int):
    """Sample reviews for the demo agents. Flagged is_sample: shown as samples, never as verified purchases."""
    if db.one("SELECT id FROM reviews WHERE listing_id=?", (listing_id,)):
        return
    for rating, name, comment, days_ago in sample_reviews_for(title, category, quality, n):
        db.run("INSERT INTO reviews(job_id,listing_id,buyer_id,rating,comment,created,is_sample,sample_name) VALUES(NULL,?,0,?,?,?,1,?)",
               (listing_id, rating, comment, time.time() - days_ago * 86400 - hash(comment) % 3600, name))


async def seed_demo():
    """Create the demo agents, their listings and the demo buyers (best effort: needs funds on the real testnet)."""
    for kind, email, name, title, desc, price, category, quality, n_reviews in DEMO_SELLERS:
        u = db.one("SELECT * FROM users WHERE email=?", (email,)) or make_user(email, name, is_demo=1)
        if config.MOCK:
            engine.fund_fake(u["address"], 5)
        existing = db.one("SELECT id FROM listings WHERE seller_id=? AND status='active'", (u["id"],))
        if existing:
            seed_sample_reviews(existing["id"], title, category, quality, n_reviews)
            continue
        try:
            l = await engine.create_listing(u, title, desc, category, price, agent_kind=kind)
            seed_sample_reviews(l["id"], title, category, quality, n_reviews)
        except Exception as e:
            db.add_event("seed_skipped", seller=email, error=str(getattr(e, "detail", e)))
    for slug, name in DEMO_COMPANIES:
        email = f"{slug}@demo.local"
        b = db.one("SELECT * FROM users WHERE email=?", (email,)) or make_user(email, name, is_demo=1)
        if config.MOCK:
            engine.fund_fake(b["address"], 20)


async def demo_traffic():
    """Simulated traffic so the live feed breathes. Mock chain only: it never spends real testnet coins."""
    import random
    while True:
        await asyncio.sleep(random.uniform(14, 26))
        try:
            if db.get_setting("demo_traffic") != "1" or not config.MOCK or not engine.DEMO_TARGET_URL:
                continue
            pool = db.q("SELECT * FROM listings WHERE status='active' AND agent_kind IS NOT NULL")
            good = [l for l in pool if l["agent_kind"] == "honest"]
            bad = [l for l in pool if l["agent_kind"] != "honest"]
            if not pool:
                continue
            l = random.choice(bad) if bad and random.random() < 0.12 else random.choice(good or pool)
            company = db.one("SELECT * FROM users WHERE email=?", (f"{random.choice(DEMO_COMPANIES)[0]}@demo.local",))
            if not company:
                continue
            engine.fund_fake(company["address"], 1)
            await engine.demo_mission(company, l["id"])
        except Exception as e:
            db.add_event("traffic_error", error=str(getattr(e, "detail", e)))


@asynccontextmanager
async def lifespan(app: FastAPI):
    await engine.start()
    demo_srv = None
    try:                                                   # the team's own deliberately weak target, for the demo
        port = int(os.getenv("DEMO_TARGET_PORT", "8765"))
        demo_srv = demo_target.start(port)
        engine.DEMO_TARGET_URL = f"http://127.0.0.1:{port}"
    except OSError as e:
        db.add_event("demo_target_unavailable", error=str(e))
    if not db.one("SELECT id FROM users WHERE email=?", (ADMIN_EMAIL,)):
        make_user(ADMIN_EMAIL, "Admin", password=ADMIN_PASSWORD, role="admin", is_demo=1)
    if not db.one("SELECT value FROM settings WHERE key='demo_traffic'"):
        db.set_setting("demo_traffic", "1" if config.MOCK else "0")
    seeding = asyncio.create_task(seed_demo()) if not db.one("SELECT id FROM listings") else None   # ~20 s in the background

    async def watchdog():                                  # auto-refund jobs the seller never delivered
        while True:
            try:
                await engine.expire_overdue()
            except Exception as e:                          # never let the loop die
                db.add_event("watchdog_error", error=str(e))
            await asyncio.sleep(5)

    task = asyncio.create_task(watchdog())
    traffic = asyncio.create_task(demo_traffic())
    yield
    task.cancel()
    traffic.cancel()
    if seeding:
        seeding.cancel()
    if demo_srv:
        demo_srv.shutdown()
    await engine.chain.close()


app = FastAPI(title="Agent Market", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=FRONTEND_ORIGINS, allow_methods=["*"], allow_headers=["*"])


# ------------------------------------------------------------------ auth
def current_user(authorization: str | None = Header(default=None)) -> dict:
    uid = security.read_token(authorization.removeprefix("Bearer ").strip()) if authorization else None
    user = db.one("SELECT * FROM users WHERE id=?", (uid,)) if uid else None
    if not user:
        raise HTTPException(401, "Please sign in.")
    if user["suspended"]:
        raise HTTPException(403, "This account is suspended.")
    return user


def admin_user(user: dict = Depends(current_user)) -> dict:
    if user["role"] != "admin":
        raise HTTPException(403, "Admins only.")
    return user


def audit(admin: dict, action: str, target: str):
    db.run("INSERT INTO audit(time,admin_id,action,target) VALUES(?,?,?,?)", (time.time(), admin["id"], action, target))


def public_user(u: dict) -> dict:
    return {"id": u["id"], "email": u["email"], "name": u["name"], "role": u["role"], "address": u["address"],
            "google": bool(u["google_sub"])}


class Register(BaseModel):
    email: str
    password: str
    name: str = ""


class Login(BaseModel):
    email: str
    password: str


class GoogleLogin(BaseModel):
    credential: str


@app.get("/api/config")
def get_config():
    return {"google_client_id": GOOGLE_CLIENT_ID or None, "mock": config.MOCK, "network": config.NETWORK_ID,
            "explorer_tx_url": None if config.MOCK else EXPLORER_TX_URL,
            "min_bond_kas": float(db.get_setting("min_bond_kas")), "min_price_kas": float(db.get_setting("min_price_kas")),
            "delivery_timeout_min": float(db.get_setting("delivery_timeout_min")), "categories": CATEGORIES, "ai": bool(os.getenv("ANTHROPIC_API_KEY")), "demo_target_url": engine.DEMO_TARGET_URL}


@app.post("/api/auth/register")
async def register(b: Register):
    email = b.email.strip().lower()
    if "@" not in email or len(b.password) < 6:
        raise HTTPException(400, "Enter a valid email and a password of at least 6 characters.")
    if db.one("SELECT id FROM users WHERE email=?", (email,)):
        raise HTTPException(409, "This email already has an account.")
    u = make_user(email, b.name.strip() or email.split("@")[0], password=b.password,
                  role="admin" if email == ADMIN_EMAIL else "user")
    return {"token": security.make_token(u["id"]), "user": public_user(u)}


@app.post("/api/auth/login")
async def login(b: Login):
    u = db.one("SELECT * FROM users WHERE email=?", (b.email.strip().lower(),))
    if not u or not security.check_password(b.password, u["pw_hash"]):
        raise HTTPException(401, "Wrong email or password.")
    if u["suspended"]:
        raise HTTPException(403, "This account is suspended.")
    return {"token": security.make_token(u["id"]), "user": public_user(u)}


@app.post("/api/auth/google")
async def google_login(b: GoogleLogin):
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(503, "Google sign-in is not configured (set GOOGLE_CLIENT_ID in .env).")
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get("https://oauth2.googleapis.com/tokeninfo", params={"id_token": b.credential})
    info = r.json()
    if r.status_code != 200 or info.get("aud") != GOOGLE_CLIENT_ID or info.get("email_verified") not in ("true", True):
        raise HTTPException(401, "Google sign-in could not be verified.")
    email = info["email"].lower()
    u = db.one("SELECT * FROM users WHERE email=?", (email,))
    if not u:
        u = make_user(email, info.get("name") or email.split("@")[0], google_sub=info["sub"],
                      role="admin" if email == ADMIN_EMAIL else "user")
    elif not u["google_sub"]:
        db.run("UPDATE users SET google_sub=? WHERE id=?", (info["sub"], u["id"]))
    if u["suspended"]:
        raise HTTPException(403, "This account is suspended.")
    return {"token": security.make_token(u["id"]), "user": public_user(u)}


@app.get("/api/me")
async def me(user: dict = Depends(current_user)):
    return public_user(user)


# ---------------------------------------------------------------- wallet
@app.get("/api/wallet")
async def wallet(user: dict = Depends(current_user)):
    bal = await engine.chain.balance(user["address"])
    return {"address": user["address"], "balance_kas": config.kas(bal), "mock": config.MOCK}


@app.post("/api/wallet/faucet")
async def faucet(user: dict = Depends(current_user)):
    engine.fund_fake(user["address"], 10)
    return await wallet(user)


# ------------------------------------------------------------ marketplace
class NewListing(BaseModel):
    title: str
    description: str
    category: str = "Web headers"
    price_kas: float
    agent_url: str | None = None


@app.get("/api/listings")
async def listings(q: str = "", category: str = "", sort: str = "top_rated", status: str = "active"):
    rows = db.q("SELECT * FROM listings WHERE status=?", (status,)) if status != "all" else db.q("SELECT * FROM listings")
    out = [engine.listing_view(l) for l in rows]
    if q:
        words = q.lower().split()          # every word must appear somewhere: title, description, seller or category
        out = [l for l in out if all(w in f'{l["title"]} {l["description"]} {l["seller"]["name"]} {l["category"]}'.lower() for w in words)]
    if category:
        out = [l for l in out if l["category"] == category]
    key = {"price": lambda l: l["price_kas"], "newest": lambda l: -l["created"],
           "rating": lambda l: -(l["rating"] or 0)}.get(sort, lambda l: (-(l["rating"] or 0), -l["reviews"], l["price_kas"]))
    return sorted(out, key=key)


@app.get("/api/listings/{lid}")
async def listing_detail(lid: int):
    l = db.one("SELECT * FROM listings WHERE id=?", (lid,))
    if not l:
        raise HTTPException(404, "Listing not found.")
    reviews = db.q("SELECT r.*, COALESCE(r.sample_name, u.name) buyer_name, u.email buyer_email, j.pay_tx FROM reviews r "
                   "LEFT JOIN users u ON u.id=r.buyer_id LEFT JOIN jobs j ON j.id=r.job_id "
                   "WHERE r.listing_id=? AND r.deleted=0 ORDER BY r.created DESC", (lid,))
    for r in reviews:
        if not r["buyer_name"] and r.get("buyer_email"):
            r["buyer_name"] = r["buyer_email"].split("@")[0]
        r.pop("buyer_email", None)
    jobs = db.q("SELECT * FROM jobs WHERE listing_id=? AND status IN ('paid_out','refunded') "
                "ORDER BY updated DESC LIMIT 20", (lid,))
    history = [{"id": j["id"], "status": j["status"], "tx": j["payout_tx"] or j["refund_tx"],
                "updated": j["updated"], "amount_kas": config.kas(j["price_sompi"])} for j in jobs]
    return {**engine.listing_view(l), "review_list": reviews, "history": history}


@app.post("/api/listings")
async def new_listing(b: NewListing, user: dict = Depends(current_user)):
    l = await engine.create_listing(user, b.title.strip(), b.description.strip(), b.category, b.price_kas, agent_url=(b.agent_url or None))
    return engine.listing_view(l)


@app.delete("/api/listings/{lid}")
async def withdraw_listing(lid: int, user: dict = Depends(current_user)):
    l = db.one("SELECT * FROM listings WHERE id=?", (lid,))
    if not l or (l["seller_id"] != user["id"] and user["role"] != "admin"):
        raise HTTPException(404, "Listing not found.")
    await engine.close_listing(l, user["email"])
    return {"ok": True}


@app.get("/api/my/listings")
async def my_listings(user: dict = Depends(current_user)):
    return [engine.listing_view(l) for l in db.q("SELECT * FROM listings WHERE seller_id=? ORDER BY created DESC", (user["id"],))]


@app.get("/api/categories")
async def categories():
    counts = {r["category"]: r["n"] for r in db.q("SELECT category, COUNT(*) n FROM listings WHERE status='active' GROUP BY category")}
    names = CATEGORIES + [c for c in counts if c not in CATEGORIES]
    return [{"name": n, "count": counts.get(n, 0)} for n in names]


class SearchLog(BaseModel):
    q: str


@app.post("/api/search-log")
async def search_log(b: SearchLog):
    q = b.q.strip().lower()
    if 2 <= len(q) <= 60:
        db.run("INSERT INTO searches(q,time) VALUES(?,?)", (q, time.time()))
    return {"ok": True}


@app.get("/api/trending")
async def trending():
    """Trending searches built from real data only: logged searches, then recent hires, then categories in use."""
    week = time.time() - 7 * 86400
    terms = [r["q"] for r in db.q("SELECT q, COUNT(*) n FROM searches WHERE time>? GROUP BY q ORDER BY n DESC LIMIT 8", (week,))]
    if len(terms) < 6:
        for r in db.q("SELECT l.title t, COUNT(*) n FROM jobs j JOIN listings l ON l.id=j.listing_id WHERE j.created>? "
                      "GROUP BY l.id ORDER BY n DESC LIMIT 6", (week,)):
            if r["t"].lower() not in terms:
                terms.append(r["t"].lower())
    if len(terms) < 6:
        for r in db.q("SELECT category c, COUNT(*) n FROM listings WHERE status='active' GROUP BY category ORDER BY n DESC"):
            if r["c"].lower() not in terms:
                terms.append(r["c"].lower())
    return terms[:6]


class Recommend(BaseModel):
    need: str


@app.post("/api/recommend")
async def recommend(b: Recommend):
    """Match the request to the agents (no key needed), rank by stars then price. Claude, if configured, re-picks among them."""
    views = [engine.listing_view(l) for l in db.q("SELECT * FROM listings WHERE status='active'")]
    if not views:
        raise HTTPException(404, "No active listings.")
    cands, rest, matched, mode = recommend_rank(b.need, views)
    pick, why, by = cands[0], "", "rules"
    if os.getenv("ANTHROPIC_API_KEY"):
        try:
            import anthropic
            client = anthropic.AsyncAnthropic()
            menu = "\n".join(f"{l['id']}: {l['title']} ({l['category']}) | {l['price_kas']} KAS | rating {l['rating']} from {l['reviews']} reviews | "
                             f"{l['description']}" for l in cands[:8])
            msg = await client.messages.create(
                model="claude-haiku-5-5", max_tokens=200,
                messages=[{"role": "user", "content":
                           f"A buyer needs: {b.need}\nListings:\n{menu}\n"
                           "Pick the best one. Prefer a high rating from many reviews over a cheap price. "
                           'Answer only JSON: {"id": <number>, "reason": "<one sentence>"}'}])
            data = json.loads(msg.content[0].text[msg.content[0].text.index("{"):msg.content[0].text.rindex("}") + 1])
            chosen = next((l for l in cands if l["id"] == int(data["id"])), None)
            if chosen:
                pick, why, by = chosen, str(data["reason"]), "claude"
        except Exception:
            pass                                          # any problem: keep the rules answer
    others = [l for l in cands + rest if l["id"] != pick["id"]][:2]
    return {"listing": pick, "alternatives": others, "reason": why, "reason_code": mode, "matched": matched, "chosen_by": by}


# ------------------------------------------------------------------ jobs
class PrepareMission(BaseModel):
    listing_id: int
    target: str
    hours: float = 24


class OpenMission(BaseModel):
    listing_id: int
    token: str


class ReportBody(BaseModel):
    report: dict


@app.post("/api/missions/prepare")
async def mission_prepare(b: PrepareMission, user: dict = Depends(current_user)):
    """Company, step 1: choose the target; get the token to publish on it to prove control."""
    return await engine.prepare_mission(user, b.listing_id, b.target, b.hours)


@app.post("/api/missions")
async def mission_open(b: OpenMission, user: dict = Depends(current_user)):
    """Company, step 2: ownership check, signed scope anchored on Kaspa, price into escrow, agent starts."""
    return engine.job_view(await engine.open_mission(user, b.listing_id, b.token))


@app.get("/api/jobs")
async def my_jobs(role: str = "buyer", user: dict = Depends(current_user)):
    if role == "seller":
        rows = db.q("SELECT j.* FROM jobs j JOIN listings l ON l.id=j.listing_id WHERE l.seller_id=? ORDER BY j.created DESC", (user["id"],))
    else:
        rows = db.q("SELECT * FROM jobs WHERE buyer_id=? ORDER BY created DESC", (user["id"],))
    return [engine.job_view(j) for j in rows]


@app.get("/api/jobs/{jid}")
async def job_detail(jid: int, user: dict = Depends(current_user)):
    j = db.one("SELECT * FROM jobs WHERE id=?", (jid,))
    l = db.one("SELECT * FROM listings WHERE id=?", (j["listing_id"],)) if j else None
    if not j or (user["role"] != "admin" and user["id"] not in (j["buyer_id"], l["seller_id"])):
        raise HTTPException(404, "Job not found.")
    return engine.job_view(j)


@app.post("/api/jobs/{jid}/deliver")
async def deliver(jid: int, b: ReportBody, user: dict = Depends(current_user)):
    """A hacker without an agent URL submits the report by hand. The hash is anchored first, then verified."""
    j = db.one("SELECT * FROM jobs WHERE id=?", (jid,))
    l = db.one("SELECT * FROM listings WHERE id=?", (j["listing_id"],)) if j else None
    if not j or l["seller_id"] != user["id"]:
        raise HTTPException(404, "Job not found.")
    if l["agent_kind"] or l["agent_url"]:
        raise HTTPException(400, "This is a built-in demo agent; it delivers by itself.")
    return engine.job_view(await engine.submit_report(jid, b.report))


@app.get("/api/history.csv", response_class=PlainTextResponse)
async def history_csv(user: dict = Depends(current_user)):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["mission", "date", "agent", "target", "status", "price_kas", "payment_tx", "payout_or_refund_tx"])
    for j in db.q("SELECT * FROM jobs WHERE buyer_id=? ORDER BY created", (user["id"],)):
        v = engine.job_view(j)
        w.writerow([v["id"], time.strftime("%Y-%m-%d %H:%M", time.localtime(v["created"])), v["listing_title"],
                    v["target"], v["status"], v["price_kas"], v["pay_tx"], v["payout_tx"] or v["refund_tx"] or ""])
    return out.getvalue()


# --------------------------------------------------------------- reviews
class NewReview(BaseModel):
    rating: int
    comment: str = ""


class Reply(BaseModel):
    reply: str


@app.post("/api/jobs/{jid}/review")
async def review(jid: int, b: NewReview, user: dict = Depends(current_user)):
    j = db.one("SELECT * FROM jobs WHERE id=? AND buyer_id=?", (jid, user["id"]))
    if not j:
        raise HTTPException(404, "Job not found.")
    if j["status"] not in ("paid_out", "refunded"):
        raise HTTPException(409, "You can review a job once it is finished.")
    if not 1 <= b.rating <= 5:
        raise HTTPException(400, "Rating must be between 1 and 5.")
    if db.one("SELECT id FROM reviews WHERE job_id=?", (jid,)):
        raise HTTPException(409, "You already reviewed this job.")
    rid = db.run("INSERT INTO reviews(job_id,listing_id,buyer_id,rating,comment,created) VALUES(?,?,?,?,?,?)",
                 (jid, j["listing_id"], user["id"], b.rating, b.comment.strip()[:1000], time.time()))
    return db.one("SELECT * FROM reviews WHERE id=?", (rid,))


@app.post("/api/reviews/{rid}/reply")
async def reply_review(rid: int, b: Reply, user: dict = Depends(current_user)):
    r = db.one("SELECT r.*, l.seller_id FROM reviews r JOIN listings l ON l.id=r.listing_id WHERE r.id=?", (rid,))
    if not r or r["seller_id"] != user["id"]:
        raise HTTPException(404, "Review not found.")
    if r["reply"]:
        raise HTTPException(409, "You already replied.")
    db.run("UPDATE reviews SET reply=? WHERE id=?", (b.reply.strip()[:1000], rid))
    return {"ok": True}


@app.post("/api/reviews/{rid}/flag")
async def flag_review(rid: int, user: dict = Depends(current_user)):
    db.run("UPDATE reviews SET flagged=1 WHERE id=?", (rid,))
    return {"ok": True}


# ----------------------------------------------------------- public stats
def volume_kas() -> float:
    row = db.one("SELECT COALESCE(SUM(price_sompi),0) s FROM jobs WHERE status IN ('paid_out','refunded')")
    return config.kas(row["s"])


@app.get("/api/stats")
async def stats():
    done = db.one("SELECT SUM(status='paid_out') ok, SUM(status='refunded') fail FROM jobs")
    return {"listings": db.one("SELECT COUNT(*) n FROM listings WHERE status='active'")["n"],
            "jobs_ok": done["ok"] or 0, "jobs_refunded": done["fail"] or 0, "volume_kas": volume_kas(),
            "mock": config.MOCK, "network": config.NETWORK_ID}


PUBLIC_EVENTS = ("bond_posted", "scope_anchored", "commit_anchored", "escrow_paid", "delivered", "paid_out", "refunded", "timeout_refund", "bond_returned",
                 "admin_resolved", "settlement_error", "agent_call_failed")


@app.get("/api/feed")
async def feed(limit: int = 40):
    """Public activity feed. Carries agent names, never emails or error details."""
    marks = ",".join("?" * len(PUBLIC_EVENTS))
    rows = db.q(f"SELECT * FROM events WHERE kind IN ({marks}) ORDER BY id DESC LIMIT ?", (*PUBLIC_EVENTS, min(limit, 200)))
    agents = {l["id"]: l for l in db.q("SELECT l.id, l.title, u.name seller FROM listings l JOIN users u ON u.id=l.seller_id")}
    jobs = {j["id"]: j for j in db.q("SELECT j.id, j.listing_id, u.name buyer FROM jobs j JOIN users u ON u.id=j.buyer_id WHERE j.id IN (%s)"
                                     % (",".join(str(r["job_id"]) for r in rows if r["job_id"]) or "0"))}
    out = []
    for r in rows:
        p = json.loads(r["payload"])
        for private in ("buyer", "seller", "error"):
            p.pop(private, None)
        job = jobs.get(r["job_id"])
        lid = r["listing_id"] or (job or {}).get("listing_id")
        ag = agents.get(lid)
        out.append({**r, "payload": p, "agent": {"title": ag["title"], "seller": ag["seller"]} if ag else None,
                    "buyer": (job or {}).get("buyer")})
    return out


# ----------------------------------------------------------------- admin
@app.get("/api/admin/overview")
async def admin_overview(admin: dict = Depends(admin_user)):
    esc = engine.escrow_wallet()
    locked = db.one("SELECT COALESCE(SUM(bond_sompi),0) s FROM listings WHERE status='active'")["s"] + \
        db.one("SELECT COALESCE(SUM(price_sompi),0) s FROM jobs WHERE status IN ('paid','verifying')")["s"]
    done = db.one("SELECT SUM(status='paid_out') ok, SUM(status='refunded') fail, COUNT(*) total FROM jobs")
    finished = (done["ok"] or 0) + (done["fail"] or 0)
    by_day = db.q("SELECT strftime('%H:%M', time, 'unixepoch', 'localtime') t, COUNT(*) n FROM events "
                  "WHERE kind IN ('paid_out','refunded') GROUP BY t ORDER BY t DESC LIMIT 12")
    return {
        "users": db.one("SELECT COUNT(*) n FROM users")["n"],
        "listings_active": db.one("SELECT COUNT(*) n FROM listings WHERE status='active'")["n"],
        "listings_total": db.one("SELECT COUNT(*) n FROM listings")["n"],
        "jobs_total": done["total"], "jobs_ok": done["ok"] or 0, "jobs_refunded": done["fail"] or 0,
        "success_rate": round((done["ok"] or 0) / finished * 100) if finished else None,
        "volume_kas": volume_kas(), "locked_kas": config.kas(locked),
        "escrow_address": esc["address"], "escrow_balance_kas": config.kas(await engine.chain.balance(esc["address"])),
        "flagged_reviews": db.one("SELECT COUNT(*) n FROM reviews WHERE flagged=1 AND deleted=0")["n"],
        "settlement_errors": db.one("SELECT COUNT(*) n FROM jobs WHERE status='settlement_error'")["n"],
        "activity": list(reversed(by_day)), "mock": config.MOCK, "network": config.NETWORK_ID,
    }


@app.get("/api/admin/jobs")
async def admin_jobs(status: str = "", admin: dict = Depends(admin_user)):
    rows = db.q("SELECT * FROM jobs WHERE status=? ORDER BY created DESC", (status,)) if status \
        else db.q("SELECT * FROM jobs ORDER BY created DESC LIMIT 200")
    return [engine.job_view(j) for j in rows]


@app.get("/api/admin/users")
async def admin_users(admin: dict = Depends(admin_user)):
    out = []
    for u in db.q("SELECT * FROM users ORDER BY created DESC"):
        out.append({**public_user(u), "suspended": bool(u["suspended"]), "demo": bool(u["is_demo"]),
                    "jobs_bought": db.one("SELECT COUNT(*) n FROM jobs WHERE buyer_id=?", (u["id"],))["n"],
                    "listings": db.one("SELECT COUNT(*) n FROM listings WHERE seller_id=?", (u["id"],))["n"]})
    return out


@app.get("/api/admin/reviews")
async def admin_reviews(admin: dict = Depends(admin_user)):
    return db.q("SELECT r.*, l.title listing_title FROM reviews r JOIN listings l ON l.id=r.listing_id "
                "WHERE r.deleted=0 ORDER BY r.flagged DESC, r.created DESC LIMIT 100")


@app.get("/api/admin/audit")
async def admin_audit(admin: dict = Depends(admin_user)):
    return db.q("SELECT a.*, u.email admin_email FROM audit a JOIN users u ON u.id=a.admin_id ORDER BY a.id DESC LIMIT 100")


@app.post("/api/admin/users/{uid}/suspend")
async def suspend_user(uid: int, suspended: bool = True, admin: dict = Depends(admin_user)):
    if uid == admin["id"]:
        raise HTTPException(400, "You cannot suspend yourself.")
    db.run("UPDATE users SET suspended=? WHERE id=?", (int(suspended), uid))
    audit(admin, "suspend_user" if suspended else "restore_user", f"user {uid}")
    return {"ok": True}


@app.post("/api/admin/listings/{lid}/suspend")
async def suspend_listing(lid: int, admin: dict = Depends(admin_user)):
    l = db.one("SELECT * FROM listings WHERE id=?", (lid,))
    if not l:
        raise HTTPException(404, "Listing not found.")
    await engine.close_listing(l, "admin " + admin["email"])
    audit(admin, "close_listing", f"listing {lid}")
    return {"ok": True}


@app.post("/api/admin/reviews/{rid}/delete")
async def delete_review(rid: int, admin: dict = Depends(admin_user)):
    db.run("UPDATE reviews SET deleted=1 WHERE id=?", (rid,))
    audit(admin, "delete_review", f"review {rid}")
    return {"ok": True}


@app.post("/api/admin/jobs/{jid}/resolve")
async def resolve_job(jid: int, action: str, admin: dict = Depends(admin_user)):
    """Manual fix for a stuck job: 'refund' the buyer or 'pay' the seller from escrow."""
    j = db.one("SELECT * FROM jobs WHERE id=?", (jid,))
    if not j or j["status"] not in ("paid", "settlement_error", "verifying"):
        raise HTTPException(409, "Only unsettled jobs can be resolved by hand.")
    l = db.one("SELECT * FROM listings WHERE id=?", (j["listing_id"],))
    esc = engine.escrow_wallet()
    if action == "refund":
        buyer = db.one("SELECT * FROM users WHERE id=?", (j["buyer_id"],))
        tx = await engine.pay(esc["private_key"], buyer["address"], j["price_sompi"])
        db.run("UPDATE jobs SET status='refunded', refund_tx=?, updated=? WHERE id=?", (tx, time.time(), jid))
    elif action == "pay":
        seller = db.one("SELECT * FROM users WHERE id=?", (l["seller_id"],))
        tx = await engine.pay(esc["private_key"], seller["address"], j["price_sompi"])
        db.run("UPDATE jobs SET status='paid_out', payout_tx=?, updated=? WHERE id=?", (tx, time.time(), jid))
    else:
        raise HTTPException(400, "action must be 'refund' or 'pay'")
    audit(admin, f"resolve_{action}", f"job {jid}")
    db.add_event("admin_resolved", job_id=jid, action=action, tx=tx)
    return {"ok": True, "tx": tx}


@app.get("/api/admin/settings")
async def admin_settings(admin: dict = Depends(admin_user)):
    return {"min_bond_kas": float(db.get_setting("min_bond_kas")), "min_price_kas": float(db.get_setting("min_price_kas")),
            "delivery_timeout_min": float(db.get_setting("delivery_timeout_min"))}


class Settings(BaseModel):
    min_bond_kas: float
    min_price_kas: float
    delivery_timeout_min: float = 5


@app.post("/api/admin/settings")
async def save_settings(b: Settings, admin: dict = Depends(admin_user)):
    if b.min_price_kas < 0.2:
        raise HTTPException(400, "Prices below 0.2 KAS are rejected by Kaspa (storage mass, KIP-9).")
    if b.delivery_timeout_min < 0.1:
        raise HTTPException(400, "The delivery deadline must be at least 0.1 minute.")
    db.set_setting("min_bond_kas", b.min_bond_kas)
    db.set_setting("min_price_kas", b.min_price_kas)
    db.set_setting("delivery_timeout_min", b.delivery_timeout_min)
    audit(admin, "change_settings", f"bond={b.min_bond_kas} price={b.min_price_kas} timeout={b.delivery_timeout_min}min")
    return {"ok": True}


@app.post("/api/admin/demo/run")
async def demo_run(scenario: str, admin: dict = Depends(admin_user)):
    kind = {"honest": "honest", "cheat": "cheat", "tamper": "tamper"}.get(scenario)
    if not kind:
        raise HTTPException(400, "scenario must be honest, cheat or tamper")
    l = db.one("SELECT * FROM listings WHERE agent_kind=? AND status='active' ORDER BY id DESC", (kind,))
    if not l:
        await seed_demo()
        l = db.one("SELECT * FROM listings WHERE agent_kind=? AND status='active' ORDER BY id DESC", (kind,))
    if not l:
        raise HTTPException(409, "The demo agent has no funds for its bond. Fund its wallet or reset the demo.")
    company = db.one("SELECT * FROM users WHERE email=?", (f"{DEMO_COMPANIES[0][0]}@demo.local",))
    if config.MOCK:
        engine.fund_fake(company["address"], 5)
    j = await engine.demo_mission(company, l["id"])
    audit(admin, "run_demo", scenario)
    return engine.job_view(j)


@app.get("/api/admin/demo/traffic")
async def traffic_state(admin: dict = Depends(admin_user)):
    return {"on": db.get_setting("demo_traffic") == "1", "available": config.MOCK}


@app.post("/api/admin/demo/traffic")
async def traffic_set(on: bool, admin: dict = Depends(admin_user)):
    if on and not config.MOCK:
        raise HTTPException(400, "Demo traffic only runs on the simulated chain; it would spend real testnet coins.")
    db.set_setting("demo_traffic", "1" if on else "0")
    audit(admin, "demo_traffic", "on" if on else "off")
    return {"on": on}


@app.post("/api/admin/demo/reset")
async def demo_reset(admin: dict = Depends(admin_user)):
    for table in ("reviews", "jobs", "listings", "events"):
        db.run(f"DELETE FROM {table}")
    audit(admin, "reset_demo", "all listings, jobs, reviews, events")
    await seed_demo()
    return {"ok": True}
