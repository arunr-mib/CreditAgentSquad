"""Plain-word labels for fact keys and the summary shape every figure travels in. Shared by the read views
(`routes_ui`) and Squad's read models, so no one imports a private name of a route module."""
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.api.serialize import plain
from app.calc import template
from app.domain.facts import Fact
from app.squad.words import FIGURE_UNNAMED, METRIC_WORDS

SYSTEM_LABELS = {
    "sys.revolver_outstanding": "Line of credit, outstanding",
    "sys.commitment": "Line of credit, commitment",
    "sys.term_loan_outstanding": "Term loan, outstanding",
    "sys.past_due_days": "Days past due",
    "bb.availability": "Availability",
}
NAMED = METRIC_WORDS  # a named step in a calculation, and a `metric.*` fact, by the served metric words
_SUFFIX = {
    ("cov", "value"): "", ("cov", "threshold"): ", threshold in force", ("cov", "headroom_pct"): ", headroom",
    ("cert", "value"): ", reported on the certificate", ("cert", "threshold"): ", requirement on the certificate",
    ("cert", "in_compliance"): ", compliance as certified",
}


def _pretty(name: str) -> str:
    """A name with no line, system or metric behind it, in words from the served tables only: never the code with its
    separators replaced (final fix round, I2). A name no table lists reads as "A stored figure"."""
    return METRIC_WORDS.get(name, FIGURE_UNNAMED)


class FactLabels:
    """Plain-word labels for fact keys. Covenant names are read once per borrower (or across the book)."""

    def __init__(self, db: Session) -> None:
        from app.squad.names import SubjectNames

        self.db = db
        self._subjects = SubjectNames(db)

    def covenant_name(self, borrower_id: uuid.UUID | None, covenant_id: str) -> str:
        """The name the client's terms and tests give the covenant, or its kind in words, or "A covenant"."""
        return self._subjects.name(borrower_id, covenant_id) or "A covenant"

    def label(self, fact: Fact) -> str:
        return self.label_key(fact.key, fact.borrower_id)

    def label_key(self, key: str, borrower_id: uuid.UUID | None) -> str:
        """A fact key's label for a borrower, without the fact itself (the client file's history reads ledger keys).
        With no borrower (Oversight's ledger), a covenant is named from the whole book's terms."""
        if key in SYSTEM_LABELS:
            return SYSTEM_LABELS[key]
        stated = key.startswith(template.STATED_PREFIX)
        line = template.ALL_LINE_BY_KEY.get(key[len(template.STATED_PREFIX):] if stated else key)
        if line is not None:
            return f"{line.label}, as stated" if stated else line.label
        parts = key.split(".")
        if parts[0] in ("cov", "cert") and len(parts) >= 3:
            return self.covenant_name(borrower_id, ".".join(parts[1:-1])) + _SUFFIX.get((parts[0], parts[-1]), "")
        if parts[0] == "metric":
            return _pretty(".".join(parts[1:]))
        return _pretty(key)


def fact_summary(fact: Fact, labels: FactLabels) -> dict[str, Any]:
    return {"id": str(fact.id), "key": fact.key, "label": labels.label(fact), "value": plain(fact.value),
            "unit": fact.unit, "kind": fact.kind, "status": fact.status, "period_end": fact.period_end.isoformat(),
            "months": fact.months, "borrower_id": str(fact.borrower_id), "document_id": plain(fact.document_id),
            "page": fact.page, "calc_run_id": plain(fact.calc_run_id)}
