"""Cas de test KasGuard. Lancer : python -m pytest -q"""
import time

import pytest

from kasguard import target_site
from kasguard.agents import FakeReportAgent, HeaderAuditAgent, analyse, canonical
from kasguard.chain import ChainError, MockChain, blake2b256, kas
from kasguard.market import BOND, ESCROW, Market, MarketError
from kasguard.scope import Scope, ScopeError, check_target, sign, verify_ownership

TOKEN, SECRET = "tok-123", b"secret"


@pytest.fixture
def env():
    chain = MockChain()
    for w, a in [("client", 10), ("alice", 2), ("mallory", 2), (ESCROW, 1)]:
        chain.fund(w, kas(a))
    srv, url = target_site.start(token=TOKEN)
    now = time.time()
    scope = Scope("client", [url], now - 60, now + 3600, ownership_token=TOKEN)
    m = Market(chain, {"client": SECRET})
    yield chain, m, scope, url
    srv.shutdown()


def run_job(m, scope, url, seller):
    job = m.open_job("client", scope, sign(scope, SECRET), url, kas(1))
    m.pick_seller(job, seller)
    m.deliver(job)
    return m.settle(job)


# --- Chaîne ---
def test_T01_paiement_sous_minimum_refuse():
    c = MockChain(); c.fund("a", kas(1))
    with pytest.raises(ChainError):
        c.send("a", "b", kas(0.01))


def test_T02_solde_insuffisant_refuse():
    c = MockChain(); c.fund("a", kas(0.3))
    with pytest.raises(ChainError):
        c.send("a", "b", kas(0.5))


def test_T03_paiement_verifiable_par_txid():
    c = MockChain(); c.fund("a", kas(1))
    t = c.send("a", "b", kas(0.5))
    assert c.find_payment(t, "b", kas(0.5))
    assert not c.find_payment(t, "c", kas(0.5))
    assert not c.find_payment("txid-inconnu", "b", kas(0.5))


# --- Périmètre ---
def test_T04_cible_hors_perimetre_refusee(env):
    _, _, scope, _ = env
    with pytest.raises(ScopeError):
        check_target(scope, "https://site-tiers.example", "http-headers")


def test_T05_hors_fenetre_refuse(env):
    _, _, scope, url = env
    with pytest.raises(ScopeError):
        check_target(scope, url, "http-headers", now=scope.ends_at + 1)


def test_T06_test_non_autorise_refuse(env):
    _, _, scope, url = env
    with pytest.raises(ScopeError):
        check_target(scope, url, "bruteforce")


def test_T07_jeton_de_controle(env):
    _, _, scope, url = env
    assert verify_ownership(scope, url)
    srv, url2 = target_site.start(token="autre")
    assert not verify_ownership(scope, url2)
    srv.shutdown()


def test_T08_signature_invalide_refusee(env):
    _, m, scope, url = env
    with pytest.raises(MarketError):
        m.open_job("client", scope, "faux", url, kas(1))


def test_T09_perimetre_modifie_change_le_hash(env):
    _, _, scope, _ = env
    d = scope.digest()
    scope.targets.append("https://autre.example")
    assert scope.digest() != d


# --- Agents ---
def test_T10_analyse_deterministe():
    h = {"set-cookie": "s=1", "server": "Apache/2.4.49"}
    assert canonical({"f": analyse(h)}) == canonical({"f": analyse(dict(h))})
    ids = {f["id"] for f in analyse(h)}
    assert {"cookie-no-secure", "cookie-no-httponly", "server-banner", "missing-content-security-policy"} <= ids


def test_T11_cible_durcie_sans_constat():
    srv, url = target_site.start(token=TOKEN, hardened=True)
    now = time.time()
    scope = Scope("c", [url], now - 1, now + 60, ownership_token=TOKEN)
    rep = HeaderAuditAgent().run(scope, url)
    assert [f["id"] for f in rep["findings"]] == ["server-banner"]
    srv.shutdown()


# --- Bout en bout ---
def test_T12_agent_honnete_paye(env):
    chain, m, scope, url = env
    before = chain.balance("alice")
    m.register_seller("alice", "alice", HeaderAuditAgent())
    job = run_job(m, scope, url, "alice")
    assert job.status == "paid" and job.reasons == []
    assert m.sellers["alice"].reputation == 1
    assert chain.balance("alice") > before          # prime reçue malgré la caution


def test_T13_tricheur_rembourse_et_caution_confisquee(env):
    chain, m, scope, url = env
    m.register_seller("mallory", "mallory", FakeReportAgent())
    before = chain.balance("client")
    job = run_job(m, scope, url, "mallory")
    assert job.status == "refunded"
    assert any("non reproductible" in r for r in job.reasons)
    assert not m.sellers["mallory"].active
    # le client récupère sa prime + la caution, moins les frais d'ancrage et d'escrow
    assert chain.balance("client") - before > BOND - kas(0.01)


def test_T14_rapport_modifie_apres_commit_rejete(env):
    _, m, scope, url = env
    m.register_seller("alice", "alice", HeaderAuditAgent())
    job = m.open_job("client", scope, sign(scope, SECRET), url, kas(1))
    m.pick_seller(job, "alice")
    m.deliver(job)
    job.report["findings"].append({"id": "bonus", "title": "x", "severity": "low",
                                   "evidence": {"header": "server", "observed": "Apache/2.4.49"}})
    m.settle(job)
    assert job.status == "refunded"
    assert any("hash" in r for r in job.reasons)


def test_T15_vendeur_suspendu_ne_peut_plus_etre_choisi(env):
    _, m, scope, url = env
    m.register_seller("mallory", "mallory", FakeReportAgent())
    run_job(m, scope, url, "mallory")
    job = m.open_job("client", scope, sign(scope, SECRET), url, kas(1))
    with pytest.raises(MarketError):
        m.pick_seller(job, "mallory")


def test_T16_expiration_rembourse(env):
    _, m, scope, url = env
    job = m.open_job("client", scope, sign(scope, SECRET), url, kas(1))
    m.expire(job, now=job.deadline + 1)
    assert job.status == "expired" and len(job.settle_txids) == 1


def test_T17_choix_par_reputation(env):
    _, m, scope, url = env
    m.register_seller("alice", "alice", HeaderAuditAgent())
    m.register_seller("mallory", "mallory", FakeReportAgent())
    m.sellers["alice"].reputation = 3
    job = m.open_job("client", scope, sign(scope, SECRET), url, kas(1))
    assert m.pick_seller(job).name == "alice"


def test_T18_commit_ancre_le_hash_exact(env):
    chain, m, scope, url = env
    m.register_seller("alice", "alice", HeaderAuditAgent())
    job = m.open_job("client", scope, sign(scope, SECRET), url, kas(1))
    m.pick_seller(job, "alice")
    rep = m.deliver(job)
    assert chain.get_anchor(job.commit_txid) == blake2b256(canonical(rep))
