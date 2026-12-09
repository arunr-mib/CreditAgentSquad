"""The one measure each client is watched by, period by period: runway in months for a venture client (`vc-1`), the
tightest covenant headroom for a C&I client. Every point is a stored fact or says why there is none; nothing is
calculated here and an unmeasured point is never a zero."""
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.fact_labels import FactLabels, fact_summary
from app.domain.credit import Borrower
from app.domain.documents import Document
from app.domain.facts import USABLE_STATUSES, Fact
from app.domain.monitoring import CovenantTest, Cycle
from app.squad.words import DOCUMENT_KIND_WORDS, DOCUMENT_STANDING_WORDS, NOTE_WORDS, document_kind

RUNWAY_COVENANT = "min_runway_months"
NOT_MEASURED = "Not measured"
NOT_MEANINGFUL = NOTE_WORDS["not_meaningful_cash_flow_positive"]
# a runway value is stored but not yet usable (proposed, waiting for a person): no figure is shown until it is checked
AWAITING_CHECK = "Awaiting a person’s check"


def _periods(db: Session, borrower: Borrower, limit: int) -> list[date]:
    ends = sorted(set(db.execute(select(Cycle.period_end).where(Cycle.borrower_id == borrower.id)).scalars()))
    return ends[-limit:]


def _runway_for(tests: list[CovenantTest], facts: dict[Any, Fact], unchecked: set[Any] = frozenset()) \
        -> tuple[Fact | None, str | None]:
    """The stored runway covenant value for one period (the tightest if several loans test it), else the stored
    reason there is none (the test's own note), else that a stored value waits for a person's check, else nothing."""
    values = [facts[t.value_fact_id] for t in tests if t.value_fact_id in facts]
    if values:
        return min(values, key=lambda f: f.value), None
    if any(t.note == "not_meaningful_cash_flow_positive" for t in tests):
        return None, NOT_MEANINGFUL
    if any(t.value_fact_id in unchecked for t in tests):
        return None, AWAITING_CHECK
    return None, None


def measure_series(db: Session, borrower: Borrower, limit: int = 6, labels: FactLabels | None = None) -> dict[str, Any]:
    """Read from the live (non-superseded) covenant tests, the same source the covenants view reads, so the two screens
    cannot disagree: runway is the runway covenant's stored value fact (its stored note says "not meaningful");
    headroom is the tightest stored headroom among the period's live tests."""
    labels = labels or FactLabels(db)
    periods = _periods(db, borrower, limit)
    venture = borrower.template_id == "vc-1"
    tests = db.execute(select(CovenantTest).where(
        CovenantTest.borrower_id == borrower.id, CovenantTest.superseded.is_(False),
        CovenantTest.period_end.in_(periods or [None]))).scalars().all()
    by_period: dict[date, list[CovenantTest]] = {}
    for t in tests:
        by_period.setdefault(t.period_end, []).append(t)
    wanted: dict[Any, None] = {}
    for t in tests:
        if t.value_fact_id:
            wanted[t.value_fact_id] = None
    facts: dict[Any, Fact] = {}
    unchecked: set[Any] = set()
    for f in db.execute(select(Fact).where(Fact.id.in_(list(wanted) or [None]))).scalars():
        if f.status in USABLE_STATUSES:
            facts[f.id] = f
        elif f.status == "proposed":
            unchecked.add(f.id)
    headroom: dict[tuple[str, date], Fact] = {}
    if not venture and periods:
        for fact in db.execute(select(Fact).where(Fact.borrower_id == borrower.id, Fact.key.like("cov.%.headroom_pct"),
                                                  Fact.months == 0, Fact.status.in_(USABLE_STATUSES),
                                                  Fact.period_end.in_(periods)).order_by(Fact.seq)).scalars():
            headroom[(fact.key, fact.period_end)] = fact  # by sequence: the last stored fact wins
    points = []
    for end in periods:
        mine = by_period.get(end, [])
        if venture:
            mine = [t for t in mine if t.covenant_id == RUNWAY_COVENANT]
        fact: Fact | None
        if venture:
            fact, note = _runway_for(mine, facts, unchecked)
        else:
            keys = {f"cov.{t.covenant_id}.headroom_pct" for t in mine}
            found = [headroom[(k, end)] for k in keys if (k, end) in headroom]
            fact, note = (min(found, key=lambda f: f.value) if found else None), None  # chosen, not computed
        if fact is None and note is None:
            note = NOT_MEASURED
        points.append({"period_end": end.isoformat(), "fact": fact_summary(fact, labels) if fact else None, "note": note})
    return {"kind": "rml" if venture else "headroom",
            "label": "Runway" if venture else "Tightest covenant headroom", "points": points}


_MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                "November", "December")


def _short_title(title: str, period_end: date | None) -> str:
    """The printed title without its period when the period is its last words ("Account statement, September 2026"
    reads "Account statement" under the September heading). Any other title is shown as printed."""
    if period_end is None:
        return title
    for tail in (f", {_MONTH_NAMES[period_end.month - 1]} {period_end.year}",
                 f" {_MONTH_NAMES[period_end.month - 1]} {period_end.year}"):
        if title.endswith(tail) and len(title) > len(tail):
            return title[: -len(tail)]
    return title


def _standing(d: Document) -> str:
    """Held: set aside, not yet classified, or a scan with no readable text (its figures are held for a person, m7),
    so it waits for a person. Everything else is on file."""
    return "held" if d.status in ("rejected", "image_only") or not d.doc_type else "on_file"


def document_shelf(db: Session, borrower: Borrower) -> dict[str, Any]:
    """The client file's Documents view (look audit W28): every document with its kind and standing in words, newest
    period first and those with no period last, and the counts each filter shows. Counted here, so the browser
    counts nothing."""
    docs = list(db.execute(select(Document).where(Document.borrower_id == borrower.id)).scalars())
    docs.sort(key=lambda d: (d.period_end is None, -(d.period_end.toordinal() if d.period_end else 0),
                             -(d.received_date.toordinal() if d.received_date else 0), d.title))
    rows = [{"id": str(d.id), "title": d.title, "short_title": _short_title(d.title, d.period_end),
             "doc_type": d.doc_type, "kind": document_kind(d.doc_type), "standing": _standing(d),
             "status": d.status, "period_end": d.period_end.isoformat() if d.period_end else None,
             "received_date": d.received_date.isoformat() if d.received_date else None, "page_count": d.page_count}
            for d in docs]

    def count(key: str, value: Any) -> int:
        return sum(1 for r in rows if r[key] == value)

    periods = list(dict.fromkeys(r["period_end"] for r in rows))
    return {
        "total": len(rows),
        "kinds": [{"id": k, "label": label, "count": count("kind", k)} for k, label in DOCUMENT_KIND_WORDS.items()
                  if count("kind", k)],
        "standings": [{"id": k, "label": label, "count": count("standing", k)}
                      for k, label in DOCUMENT_STANDING_WORDS.items() if count("standing", k)],
        "periods": [{"period_end": p, "count": count("period_end", p)} for p in periods],
        "documents": rows,
    }
