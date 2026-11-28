"""Périmètre d'autorisation (ce que le client autorise à tester) et preuve de contrôle de la cible.

1. Le client décrit le périmètre en JSON (cibles, fenêtre, tests autorisés).
2. Il le signe ; on ancre BLAKE2b-256(périmètre canonique) sur Kaspa.
3. Avant tout test, l'agent vérifie : cible dans le périmètre, dans la fenêtre,
   et jeton de contrôle présent sur /.well-known/kasguard.txt de la cible.
"""
from __future__ import annotations

import hmac
import json
import time
import urllib.request
from dataclasses import dataclass, field, asdict
from urllib.parse import urlparse

from .chain import blake2b256


class ScopeError(Exception):
    pass


@dataclass
class Scope:
    client: str
    targets: list                 # URLs de base autorisées, ex. "http://127.0.0.1:8765"
    starts_at: float
    ends_at: float
    allowed_tests: list = field(default_factory=lambda: ["http-headers"])
    forbidden: list = field(default_factory=lambda: ["dos", "bruteforce", "real-personal-data"])
    ownership_token: str = ""

    def canonical(self) -> bytes:
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":")).encode()

    def digest(self) -> str:
        return blake2b256(self.canonical())


def sign(scope: Scope, client_secret: bytes) -> str:
    """POC : HMAC-SHA256. Version réelle : signature Schnorr avec la clé Kaspa du client."""
    return hmac.new(client_secret, scope.canonical(), "sha256").hexdigest()


def verify_signature(scope: Scope, signature: str, client_secret: bytes) -> bool:
    return hmac.compare_digest(sign(scope, client_secret), signature)


def _origin(url: str) -> str:
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}"


def check_target(scope: Scope, url: str, test: str, now: float | None = None) -> None:
    """Lève ScopeError si le test n'est pas autorisé. Appelé par l'agent AVANT toute requête."""
    now = time.time() if now is None else now
    if _origin(url) not in {_origin(t) for t in scope.targets}:
        raise ScopeError(f"cible hors périmètre : {url}")
    if not (scope.starts_at <= now <= scope.ends_at):
        raise ScopeError("hors de la fenêtre de test autorisée")
    if test not in scope.allowed_tests:
        raise ScopeError(f"type de test non autorisé : {test}")


def verify_ownership(scope: Scope, url: str, timeout: float = 3.0) -> bool:
    """Le client prouve qu'il contrôle la cible en y publiant le jeton fourni par la plateforme."""
    try:
        with urllib.request.urlopen(_origin(url) + "/.well-known/kasguard.txt", timeout=timeout) as r:
            return r.read().decode().strip() == scope.ownership_token
    except Exception:
        return False
