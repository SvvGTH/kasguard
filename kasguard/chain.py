"""Couche Kaspa de KasGuard.

Deux backends avec la même interface :
- MockChain  : registre local simulé (démo hors ligne, tests).
- KaspaChain : adaptateur vers le vrai testnet-10, à brancher sur `kaspa_chain.py`
               (le module d'Agent Market qui parle déjà au réseau).

Unité interne : le sompi (1 KAS = 100 000 000 sompi), comme sur Kaspa.
"""
from __future__ import annotations

import hashlib
import itertools
from dataclasses import dataclass, field

SOMPI_PER_KAS = 100_000_000


def kas(amount: float) -> int:
    """Convertit des KAS en sompi (entier, pas de flottant dans les montants)."""
    return round(amount * SOMPI_PER_KAS)


def fmt(sompi: int) -> str:
    return f"{sompi / SOMPI_PER_KAS:.4f} KAS"


def blake2b256(data: bytes) -> str:
    """Même fonction de hachage que P2SH sur Kaspa (h = BLAKE2b-256(R))."""
    return hashlib.blake2b(data, digest_size=32).hexdigest()


class ChainError(Exception):
    pass


@dataclass
class Tx:
    txid: str
    sender: str
    receiver: str
    amount: int          # sompi
    memo: str = ""       # usage logique (bond, escrow, payout, refund, anchor)
    data: str = ""       # hash ancré, le cas échéant


@dataclass
class MockChain:
    """Registre simulé. Respecte les règles qui comptent pour la démo :
    solde insuffisant refusé, montant minimal (cf. KIP-9 storage mass), txid unique."""
    min_output: int = kas(0.2)
    fee: int = kas(0.002)
    balances: dict = field(default_factory=dict)
    txs: dict = field(default_factory=dict)
    _ids: itertools.count = field(default_factory=lambda: itertools.count(1))
    network: str = "mock"

    def fund(self, address: str, amount: int) -> None:          # équivalent du faucet
        self.balances[address] = self.balances.get(address, 0) + amount

    def balance(self, address: str) -> int:
        return self.balances.get(address, 0)

    def send(self, sender: str, receiver: str, amount: int, memo: str = "", data: str = "") -> str:
        if amount < self.min_output and memo != "anchor":
            raise ChainError(f"montant {fmt(amount)} sous le minimum {fmt(self.min_output)} (KIP-9)")
        cost = amount + self.fee
        if self.balance(sender) < cost:
            raise ChainError(f"solde insuffisant pour {sender}: {fmt(self.balance(sender))} < {fmt(cost)}")
        self.balances[sender] -= cost
        self.balances[receiver] = self.balance(receiver) + amount
        n = next(self._ids)
        txid = blake2b256(f"{n}|{sender}|{receiver}|{amount}|{memo}|{data}".encode())
        self.txs[txid] = Tx(txid, sender, receiver, amount, memo, data)
        return txid

    def anchor(self, sender: str, digest: str) -> str:
        """Ancre un hash : transaction vers soi-même qui porte le hash."""
        return self.send(sender, sender, 0, memo="anchor", data=digest)

    def find_payment(self, txid: str, receiver: str, min_amount: int) -> bool:
        tx = self.txs.get(txid)
        return bool(tx and tx.receiver == receiver and tx.amount >= min_amount)

    def get_anchor(self, txid: str) -> str | None:
        tx = self.txs.get(txid)
        return tx.data if tx and tx.memo == "anchor" else None

    def explorer(self, txid: str) -> str:
        return f"mock://tx/{txid[:16]}"


class KaspaChain(MockChain):
    """Adaptateur testnet-10. Rôle A : brancher les 4 appels sur kaspa_chain.py.

    Les montants, la vérification des paiements et l'explorateur suivent la même
    interface que MockChain, donc market.py et demo.py ne changent pas.
    """
    network = "testnet-10"

    def __init__(self, wallets: dict):
        super().__init__()
        import kaspa_chain  # module existant d'Agent Market
        self.kc = kaspa_chain
        self.wallets = wallets  # nom logique -> clé privée / objet wallet

    def balance(self, address):
        return self.kc.balance(address)

    def send(self, sender, receiver, amount, memo="", data=""):
        return self.kc.send(self.wallets[sender], receiver, amount)

    def anchor(self, sender, digest):
        # Si le SDK permet un payload de transaction : y mettre `digest`.
        # Sinon : auto-paiement au montant minimal + (txid -> digest) publié dans le README.
        return self.kc.send(self.wallets[sender], sender, self.min_output)

    def find_payment(self, txid, receiver, min_amount):
        return self.kc.find_payment(receiver, min_amount, txid)

    def explorer(self, txid):
        return f"https://explorer-tn10.kaspa.org/txs/{txid}"  # URL à vérifier avec #help-desk
