"""SQLite storage for Agent Market. One connection, used only from the asyncio thread."""
import json
import sqlite3
import time

import config

DB_FILE = config.DATA / "market.db"
conn = sqlite3.connect(DB_FILE, check_same_thread=False)
conn.row_factory = sqlite3.Row

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT, pw_hash TEXT, google_sub TEXT,
  role TEXT NOT NULL DEFAULT 'user', address TEXT, privkey TEXT, suspended INTEGER DEFAULT 0,
  is_demo INTEGER DEFAULT 0, created REAL);
CREATE TABLE IF NOT EXISTS listings(
  id INTEGER PRIMARY KEY, seller_id INTEGER NOT NULL, title TEXT, description TEXT, category TEXT,
  price_sompi INTEGER, bond_sompi INTEGER, bond_tx TEXT, status TEXT, accept_json TEXT,
  agent_kind TEXT, jobs_ok INTEGER DEFAULT 0, jobs_fail INTEGER DEFAULT 0, created REAL);
CREATE TABLE IF NOT EXISTS jobs(
  id INTEGER PRIMARY KEY, listing_id INTEGER, buyer_id INTEGER, status TEXT, brief_json TEXT,
  price_sompi INTEGER, pay_tx TEXT, result_text TEXT, claimed_hash TEXT, computed_hash TEXT,
  checks_json TEXT, payout_tx TEXT, refund_tx TEXT, bond_refund_tx TEXT, created REAL, updated REAL);
CREATE TABLE IF NOT EXISTS reviews(
  id INTEGER PRIMARY KEY, job_id INTEGER UNIQUE, listing_id INTEGER, buyer_id INTEGER,
  rating INTEGER, comment TEXT, reply TEXT, flagged INTEGER DEFAULT 0, deleted INTEGER DEFAULT 0, created REAL);
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY, time REAL, kind TEXT, job_id INTEGER, listing_id INTEGER, payload TEXT);
CREATE TABLE IF NOT EXISTS audit(
  id INTEGER PRIMARY KEY, time REAL, admin_id INTEGER, action TEXT, target TEXT);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS searches(id INTEGER PRIMARY KEY, q TEXT, time REAL);
CREATE TABLE IF NOT EXISTS prepared(token TEXT PRIMARY KEY, user_id INTEGER, listing_id INTEGER, target TEXT, hours REAL, created REAL);
CREATE TABLE IF NOT EXISTS anchors(txid TEXT PRIMARY KEY, digest TEXT, kind TEXT, created REAL);
"""
conn.executescript(SCHEMA)
if "deadline" not in [r["name"] for r in conn.execute("PRAGMA table_info(jobs)")]:
    conn.execute("ALTER TABLE jobs ADD COLUMN deadline REAL")   # delivery deadline (older databases)
_review_cols = [r["name"] for r in conn.execute("PRAGMA table_info(reviews)")]
if "is_sample" not in _review_cols:
    conn.execute("ALTER TABLE reviews ADD COLUMN is_sample INTEGER DEFAULT 0")   # demo reviews, never shown as verified
if "sample_name" not in _review_cols:
    conn.execute("ALTER TABLE reviews ADD COLUMN sample_name TEXT")
_job_cols = [r["name"] for r in conn.execute("PRAGMA table_info(jobs)")]
for _col in ("target", "scope_json", "scope_digest", "anchor_tx", "commit_tx", "signature"):
    if _col not in _job_cols:
        conn.execute(f"ALTER TABLE jobs ADD COLUMN {_col} TEXT")        # Agent Market mission fields (older databases)
if "tests_json" not in [r["name"] for r in conn.execute("PRAGMA table_info(listings)")]:
    conn.execute("ALTER TABLE listings ADD COLUMN tests_json TEXT")
if "agent_url" not in [r["name"] for r in conn.execute("PRAGMA table_info(listings)")]:
    conn.execute("ALTER TABLE listings ADD COLUMN agent_url TEXT")   # seller agent endpoint (older databases)
conn.commit()


def q(sql, args=()):
    return [dict(r) for r in conn.execute(sql, args).fetchall()]


def one(sql, args=()):
    r = conn.execute(sql, args).fetchone()
    return dict(r) if r else None


def run(sql, args=()):
    cur = conn.execute(sql, args)
    conn.commit()
    return cur.lastrowid


def add_event(kind, job_id=None, listing_id=None, **payload):
    run("INSERT INTO events(time,kind,job_id,listing_id,payload) VALUES(?,?,?,?,?)",
        (time.time(), kind, job_id, listing_id, json.dumps(payload)))


DEFAULT_SETTINGS = {"min_bond_kas": "0.5", "min_price_kas": "0.2", "delivery_timeout_min": "5", "demo_traffic": "0"}


def get_setting(key):
    r = one("SELECT value FROM settings WHERE key=?", (key,))
    return r["value"] if r else DEFAULT_SETTINGS[key]


def set_setting(key, value):
    run("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, str(value)))
