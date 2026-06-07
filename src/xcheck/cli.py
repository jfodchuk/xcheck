"""Command-line entry point.

Usage:
    xcheck path/to/config.json

The JSON config describes already-measured values and the comparisons to run:

    {
      "sources": { "onchain": 309.47, "venue_api": 309.47, "internal": 250.10 },
      "rules": [
        ["onchain", "venue_api", 1.0, "chain vs venue"],
        ["onchain", "internal", 5.0, "chain vs internal counter"]
      ]
    }

A source value of null models a silent source. Exit code: 0 CONSISTENT,
1 DIVERGED, 2 INCOMPLETE — so it drops straight into a CI step or a cron guard.

For *live* sources (hit an RPC, an API, a database), import the library instead
and pass callables to :func:`xcheck.reconcile` — see examples/wallet_reconcile.py.
"""
from __future__ import annotations

import json
import sys
from typing import Sequence

from .core import Rule, constant_sources, reconcile


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1 or args[0] in {"-h", "--help"}:
        print(__doc__)
        return 0 if args[:1] == ["--help"] or args[:1] == ["-h"] else 64
    try:
        cfg = json.loads(open(args[0], encoding="utf-8").read())
    except (OSError, json.JSONDecodeError) as exc:
        print(f"xcheck: cannot read config: {exc}", file=sys.stderr)
        return 64

    sources = constant_sources(cfg.get("sources", {}))
    rules = [Rule(a, b, float(t), label) for a, b, t, label in cfg.get("rules", [])]
    report = reconcile(sources, rules)
    print(report.render())
    return report.exit_code()


if __name__ == "__main__":
    raise SystemExit(main())
