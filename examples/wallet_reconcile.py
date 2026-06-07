"""Live-source example: reconcile three independent views of one balance.

This is the shape of the real-world use that xcheck was extracted from — an
on-chain RPC read, a venue's reported value, and an internal counter. Each source
is a callable, so a flaky network call becomes a *silent source* (INCOMPLETE),
never a crash that hides the disagreement.

Run:  python examples/wallet_reconcile.py
"""
from xcheck import Rule, Source, reconcile


def from_onchain_rpc() -> float:
    # e.g. web3 balanceOf(...) / 1e6 — stubbed here
    return 309.47


def from_venue_api() -> float:
    # e.g. requests.get(".../value").json()["value"]
    return 309.47


def from_internal_counter() -> float:
    # the number your own system *believes* — the one most likely to lie
    return 250.10


sources = [
    Source("onchain_rpc", from_onchain_rpc),
    Source("venue_api", from_venue_api),
    Source("internal_counter", from_internal_counter),
]

rules = [
    Rule("onchain_rpc", "venue_api", threshold=1.0, label="chain vs venue API"),
    Rule("onchain_rpc", "internal_counter", threshold=5.0, label="chain vs internal counter"),
]

if __name__ == "__main__":
    report = reconcile(sources, rules)
    print(report.render())
    raise SystemExit(report.exit_code())
