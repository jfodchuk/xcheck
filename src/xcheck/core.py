"""xcheck core — reconcile independent measurements, refuse to trust one source.

Born from a real incident: an internal counter reported a balance that was off
from the real (settled) value by thousands, silently, for days. The fix was not a
better counter — it was to *stop trusting a single number*. xcheck reads N
independent sources, compares them pairwise against explicit thresholds, and
returns one of three verdicts:

    CONSISTENT  — every comparison is within threshold
    DIVERGED    — at least one comparison exceeds its threshold (the loud, actionable case)
    INCOMPLETE  — a source needed by a comparison was silent or missing

The rule that matters most: "A and B agree, C is silent" is **INCOMPLETE, not
CONSISTENT**. You have not verified anything until every source you decided to
trust has actually answered. Fix the silent source before you act.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable, Mapping, Optional, Sequence


class Verdict(str, Enum):
    CONSISTENT = "CONSISTENT"
    DIVERGED = "DIVERGED"
    INCOMPLETE = "INCOMPLETE"


@dataclass
class Reading:
    """The result of reading one source. `value is None` means the source was silent."""

    name: str
    value: Optional[float]
    error: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.value is not None


@dataclass
class Source:
    """A named, independent measurement.

    ``fetch`` returns a float. If it raises or returns ``None`` the source is
    treated as *silent* — captured, never re-raised — and any comparison that
    needs it becomes INCOMPLETE.
    """

    name: str
    fetch: Callable[[], Optional[float]]

    def read(self) -> Reading:
        try:
            value = self.fetch()
        except Exception as exc:  # a silent source is data, not a crash
            return Reading(self.name, None, error=repr(exc))
        if value is None:
            return Reading(self.name, None, error="returned None")
        return Reading(self.name, float(value))


@dataclass
class Rule:
    """Compare two sources; flag DIVERGED when ``|a - b| > threshold``."""

    a: str
    b: str
    threshold: float = 0.0
    label: str = ""

    def describe(self) -> str:
        return self.label or f"{self.a} vs {self.b}"


@dataclass
class Comparison:
    rule: Rule
    drift: Optional[float]
    verdict: Verdict
    detail: str


@dataclass
class Report:
    readings: Mapping[str, Reading]
    comparisons: Sequence[Comparison]
    verdict: Verdict

    def exit_code(self) -> int:
        """Process exit code: 0 consistent, 1 diverged, 2 incomplete."""
        return {Verdict.CONSISTENT: 0, Verdict.DIVERGED: 1, Verdict.INCOMPLETE: 2}[self.verdict]

    def render(self) -> str:
        lines = ["Readings:"]
        for r in self.readings.values():
            shown = f"{r.value:g}" if r.ok else f"SILENT ({r.error})"
            lines.append(f"  {r.name:<24} {shown}")
        lines.append("")
        lines.append("Comparisons:")
        for c in self.comparisons:
            mark = {Verdict.CONSISTENT: "ok", Verdict.DIVERGED: "!!", Verdict.INCOMPLETE: "??"}[c.verdict]
            lines.append(f"  [{mark}] {c.rule.describe():<28} {c.verdict.value:<11} {c.detail}")
        lines.append("")
        lines.append(f"VERDICT: {self.verdict.value}")
        return "\n".join(lines)


def _overall(verdicts: Sequence[Verdict]) -> Verdict:
    if not verdicts:
        return Verdict.INCOMPLETE
    if Verdict.DIVERGED in verdicts:
        return Verdict.DIVERGED
    if Verdict.INCOMPLETE in verdicts:
        return Verdict.INCOMPLETE
    return Verdict.CONSISTENT


def reconcile(sources: Sequence[Source], rules: Sequence[Rule]) -> Report:
    """Read every source once, evaluate every rule, return a :class:`Report`.

    A divergence outranks an incomplete (a measurable disagreement is the most
    actionable signal). An incomplete outranks a clean pass (never report
    CONSISTENT while a source you chose to trust stayed silent).
    """
    readings = {s.name: s.read() for s in sources}
    comparisons: list[Comparison] = []
    for rule in rules:
        ra, rb = readings.get(rule.a), readings.get(rule.b)
        missing = [n for n, r in ((rule.a, ra), (rule.b, rb)) if r is None]
        if missing:
            comparisons.append(
                Comparison(rule, None, Verdict.INCOMPLETE, f"unknown source(s): {', '.join(missing)}")
            )
            continue
        assert ra is not None and rb is not None  # for type-checkers
        if not ra.ok or not rb.ok:
            silent = ra if not ra.ok else rb
            comparisons.append(
                Comparison(rule, None, Verdict.INCOMPLETE, f"{silent.name} silent ({silent.error})")
            )
            continue
        drift = abs(ra.value - rb.value)  # type: ignore[arg-type]
        if drift > rule.threshold:
            comparisons.append(
                Comparison(rule, drift, Verdict.DIVERGED,
                           f"|{ra.value:g} - {rb.value:g}| = {drift:g} > {rule.threshold:g}")
            )
        else:
            comparisons.append(
                Comparison(rule, drift, Verdict.CONSISTENT, f"drift {drift:g} <= {rule.threshold:g}")
            )
    return Report(readings, comparisons, _overall([c.verdict for c in comparisons]))


def constant_sources(values: Mapping[str, Optional[float]]) -> list[Source]:
    """Build sources from already-fetched values — handy for tests and the CLI.

    A value of ``None`` models a silent source.
    """
    return [Source(name, (lambda v=v: v)) for name, v in values.items()]
