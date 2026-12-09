"""What a covenant or reporting requirement is called, by its id: the name the client's approved terms and covenant
tests give it. Screens show these names, never the id (look batch 3, fix round 1, I1). Read once per request."""
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.credit import Facility
from app.domain.monitoring import CovenantTest
from app.domain.terms import TermsVersion
from app.squad.words import (
    FORMULA_WORDS,
    METRIC_WORDS,
    covenant_kind_words,
    document_type_words,
    signal_words,
)


class SubjectNames:
    """Names by id, per borrower (or across the book when no borrower is given, as on Oversight's ledger)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self._by: dict[uuid.UUID | None, dict[str, str]] = {}

    def _load(self, borrower_id: uuid.UUID | None) -> dict[str, str]:
        if borrower_id in self._by:
            return self._by[borrower_id]
        names: dict[str, str] = {}
        terms = select(TermsVersion.terms).join(Facility, Facility.id == TermsVersion.facility_id) \
            .order_by(TermsVersion.version)
        tests = select(CovenantTest.covenant_id, CovenantTest.covenant_name).distinct()
        if borrower_id is not None:
            terms = terms.where(Facility.borrower_id == borrower_id)
            tests = tests.where(CovenantTest.borrower_id == borrower_id)
        for (body,) in self.db.execute(terms).all():  # oldest first, so the latest version's name wins
            for c in (body or {}).get("covenants") or []:
                if c.get("id") and c.get("name"):
                    names[str(c["id"])] = str(c["name"])
            for r in (body or {}).get("reporting_requirements") or []:
                if r.get("id") and r.get("document_type"):
                    names.setdefault(str(r["id"]), document_type_words(str(r["document_type"])))
        for covenant_id, name in self.db.execute(tests).all():  # the name the test was run under
            if covenant_id and name:
                names[covenant_id] = name
        self._by[borrower_id] = names
        return names

    def name(self, borrower_id: uuid.UUID | None, code: str | None) -> str | None:
        """The name for this id, or its kind in words for a standard covenant, or None: never the id."""
        if not code:
            return None
        names = self._load(borrower_id)
        return names.get(code) or names.get(code.replace("-", "_")) or covenant_kind_words(code)

    def formula(self, borrower_id: uuid.UUID | None, formula_key: str | None) -> str | None:
        """What a calculation works out, by name: "Minimum Unrestricted Cash, as the terms define it", "Runway", "The
        borrowing base". None for a formula no table names: the key itself is never shown (final fix round, I1)."""
        if not formula_key:
            return None
        family, _, rest = formula_key.partition(".")
        if family == "covenant" and rest:
            name = self.name(borrower_id, rest)
            return f"{name}, as the terms define it" if name else None
        if family in ("metric", "signal_input") and rest:
            return METRIC_WORDS.get(rest)
        if family == "signal" and rest:
            return signal_words(rest)
        return FORMULA_WORDS.get(formula_key)
