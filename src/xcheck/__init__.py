"""xcheck — reconcile independent measurements; never trust a single source."""

from .core import (
    Comparison,
    Reading,
    Report,
    Rule,
    Source,
    Verdict,
    constant_sources,
    reconcile,
)

__all__ = [
    "Comparison",
    "Reading",
    "Report",
    "Rule",
    "Source",
    "Verdict",
    "constant_sources",
    "reconcile",
]

__version__ = "0.1.0"
