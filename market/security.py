"""Passwords and signed session tokens (standard library only)."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time

import config

_SECRET_FILE = config.DATA / "market_secret.txt"
if not _SECRET_FILE.exists():
    _SECRET_FILE.write_text(secrets.token_hex(32))
SECRET = _SECRET_FILE.read_text().strip().encode()
TOKEN_TTL = 7 * 24 * 3600


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    h = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return salt.hex() + "$" + h.hex()


def check_password(password: str, stored: str | None) -> bool:
    if not stored or "$" not in stored:
        return False
    salt_hex, h_hex = stored.split("$", 1)
    h = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1)
    return hmac.compare_digest(h.hex(), h_hex)


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def make_token(user_id: int) -> str:
    body = _b64(json.dumps({"uid": user_id, "exp": time.time() + TOKEN_TTL}).encode())
    sig = _b64(hmac.new(SECRET, body.encode(), hashlib.sha256).digest())
    return f"{body}.{sig}"


def read_token(token: str) -> int | None:
    try:
        body, sig = token.split(".")
        good = _b64(hmac.new(SECRET, body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, good):
            return None
        data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        return data["uid"] if data["exp"] > time.time() else None
    except Exception:
        return None
