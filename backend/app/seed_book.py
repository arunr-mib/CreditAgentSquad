"""Load the synthetic loan book into the database and replay its history through the real
services, so every seeded covenant test, borrowing base review and signal is produced by the
same code that runs live. Seeded facts are marked `seeded`: loaded from ground truth, not extracted.

Run: PYTHONPATH=backend python -m app.seed_book [--book innovation|legacy] [--current seeded|live|none]
  seeded  the current period is also loaded from ground truth (a full demo without model calls)
  live    current-period documents arrive unclassified and the agents process them
  none    history only
"""
import argparse
import json
import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.intake import chase_missing
from app.calc import template
from app.calc.periods import ytd_months
from app.calc.terms import Terms
from app.core import clock, ledger
from app.core.roles import Role
from app.core.security import hash_password
from app.domain import calendar, workflow
from app.domain.collateral_service import review_borrowing_base, store_line_availability
from app.domain.covenant_service import run_covenant_tests
from app.domain.credit import Borrower, Facility
from app.domain.documents import Document
from app.domain.documents_service import ingest_document
from app.domain.facts_service import add_fact
from app.domain.funding import FundingEvent, check_funding_events
from app.domain.monitoring import STAGES, Cycle
from app.domain.org import User
from app.domain.periods_service import period_ends_for, reporting_frequency
from app.domain.signals_service import run_signals
from app.domain.terms import TermsVersion
from app.domain.terms_service import check_provenance, raise_unapproved_amendments
from app.domain.work_items import raise_item
from app.seed_users import DEMO_USERS

REPO_ROOT = Path(__file__).resolve().parents[2]
# two books: v2's default is innovation banking; legacy is the frozen 21-borrower C&I book the engine tests run on
BOOKS = {"innovation": REPO_ROOT / "synthetic" / "books" / "innovation" / "out",
         "legacy": REPO_ROOT / "synthetic" / "out"}
SYNTHETIC_ROOT = BOOKS["innovation"]
SEED_ACTOR = ("system", "seed")
DOC_TYPES = {"annual_financial_statements": "annual_statements",
             "interim_financial_statements": "interim_statements"}
# borrowing base lines: the book's names -> the calculation's names
BB_LINES = {
    "gross_ar": "ar_total", "ineligible_excluded": "ar_ineligible_excluded",
    "ineligible_over_age": "ar_ineligible_age", "ineligible_cross_aging": "ar_ineligible_cross_aging",
    "ineligible_contra": "ar_ineligible_contra", "ineligible_concentration": "ar_ineligible_concentration",
    "total_ineligible_ar": "ar_ineligible_total", "eligible_ar": "ar_eligible",
    "gross_inventory": "inventory_total", "ineligible_inventory": "inventory_ineligible",
    "eligible_inventory": "inventory_eligible", "lesser_of_base_and_commitment": "borrowing_limit",
}
AR_BUCKETS = {"0_30": "current", "31_60": "days_31_60", "61_90": "days_61_90", "over_90": "over_90"}
# Problems that stop a live cycle before covenant testing. In seeded mode the current period's
# figures are therefore not loaded for these borrowers, and a stand-in item is raised.
HALTING = ("intake.missing_document", "spread.image_only", "spread.does_not_foot")
SEEDED_ITEMS = {
    "spread.image_only": ("The current statements are a scanned image and cannot be read. Request a text PDF, or key the figures by hand?",
                          ["request_new_document", "key_by_hand"], True),
    "spread.does_not_foot": ("The current statements do not foot: a section appears to be missing. Which figure is wrong, or is a page missing?",
                             ["values_corrected", "accept_as_reported", "request_new_document"], True),
    "spread.restatement": ("The comparative column differs from what was confirmed last year. Has the borrower restated, and should the prior spread be updated?",
                           ["restated_update_prior", "keep_prior", "ask_borrower"], False),
    "intake.unclassified": ("Which client is this, and which month?",
                            ["classified_by_hand", "not_needed", "request_new_document"], False),
    "spread.value_unverified": ("The statements print a line, 'Contract liabilities', that is not in the template, and a "
                                "capitalised software figure that may be the balance rather than the month's spending. "
                                "Which template line does each belong to?",
                                ["values_confirmed", "values_corrected", "request_new_document"], False),
}
# where a stand-in item sits and who may decide it; anything not listed is a spreading item
SEEDED_WHERE = {"intake.unclassified": ("intake", "upload_document")}



# A stand-in item's title is the answer key's summary, unless the summary states a figure (a year, a count): a title
# is shown unsourced on home, Approvals and the thread, so it then reads in words (final review I3).
_SEEDED_TITLE_WORDS = {"intake.unclassified": "a file names no company or month: which client and month?"}


# Why a stand-in is there, in words, where the answer key's summary cannot be shown (it names years). Keyed by the
# reason the truth's scenario records for the held file, so a different reason gets no borrowed sentence.
_HELD_FILE_WORDS = {
    "no company name; rows are 2025, not 2026":
        "The file names no company, and its rows are dated a year earlier than this package. Open it to see the rows.",
}
# What a seeded item's note says: why the work is held and what releases it, in words a person reads on the case.
# Keyed by item type; a type not listed gets the general sentence (W28: no "stand-in" text reaches a screen).
_SEEDED_NOTE_WORDS = {
    "intake.unclassified": "It is set aside until someone says which client and month it belongs to.",
    "spread.value_unverified": "The lines are left out of the spread until someone says which template line each belongs to.",
    "spread.image_only": "The figures are not loaded until a readable copy arrives or someone keys them by hand.",
    "spread.does_not_foot": "The figures are not loaded until the wrong figure or the missing page is found.",
    "spread.restatement": "The prior spread stands until someone decides whether to update it.",
}
_SEEDED_NOTE_DEFAULT = "It is held until a person decides it."


def _seeded_note(truth: dict[str, Any], expected: dict, stage: str) -> str:
    held_words = _SEEDED_NOTE_WORDS.get(expected["type"], _SEEDED_NOTE_DEFAULT)
    held = ((truth.get("scenario") or {}).get("details") or {}).get("held_file") or {}
    why = _HELD_FILE_WORDS.get(str(held.get("reason"))) if expected["type"] == "intake.unclassified" else None
    return f"{why} {held_words}" if why else held_words


def _seeded_title(expected: dict) -> str:
    from app.squad.words import figure_free

    summary = str(expected["summary"])
    return summary if figure_free(summary) else _SEEDED_TITLE_WORDS.get(expected["type"], "needs a person")

def halted(truth: dict[str, Any]) -> bool:
    return any(x["type"] in HALTING for x in truth["expected"]["exceptions"])


def _d(value: Any) -> Decimal:
    return Decimal(str(value))


def _day(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def doc_type(name: str) -> str:
    return DOC_TYPES.get(name, name)


def normalise_terms(terms: dict[str, Any], clause_index: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """The book's document type names -> the product's; the book's clause index supplies the
    further clauses that state the borrowing base block's numbers."""
    out = json.loads(json.dumps(terms))
    for req in out.get("reporting_requirements", []):
        req["document_type"] = doc_type(req["document_type"])
    if out.get("borrowing_base") is not None:
        out["borrowing_base"]["citations"] = [
            c for c in clause_index or []
            if c["field"].startswith("borrowing_base") or c["field"] == "facilities.revolver.commitment"]
    return out


def ar_rows(aging: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for row in aging:
        out = {"customer": row["customer"], "days_1_30": "0", "contra": str(row.get("contra", "0"))}
        for theirs, ours in AR_BUCKETS.items():
            out[ours] = str(row["buckets"][theirs])
        if row.get("category") and row["category"] != "trade":
            out["flags"] = [row["category"]]
        rows.append(out)
    return rows


def bb_certificate(lines: dict[str, Any]) -> dict[str, Decimal]:
    return {BB_LINES.get(name, name): _d(value) for name, value in lines.items()}


@dataclass
class SeedReport:
    borrowers: int = 0
    documents: int = 0
    facts: int = 0
    cycles: int = 0
    covenant_tests: int = 0
    borrowing_base_reviews: int = 0
    signals: int = 0
    work_items: int = 0
    funding_events: int = 0
    slipped_funding: int = 0
    skipped_documents: int = 0
    funding_evidence_skipped: int = 0  # evidence documents a funding event names that were not ingested (e.g. --current none)
    provenance_warnings: dict[str, list[str]] = field(default_factory=dict)


def _slug(name: str) -> str:
    return re.sub(r"[^a-z]+", ".", name.lower()).strip(".")


def ensure_user(db: Session, name: str, role: Role, title: str, password_hash: str, *, active: bool = True) -> User:
    """The person of that name, created if missing. `active=False` is for someone the book's documents name (a
    relationship manager, an approving officer) who is not a workspace user: on the record, but with no sign-in and
    never offered as someone to send a case to. A person who already exists is left as they are."""
    user = db.execute(select(User).where(User.name == name)).scalar_one_or_none()
    if user is None:
        user = User(email=f"{_slug(name)}@bankofstoic.example", name=name, title=title, role=role.value,
                    password_hash=password_hash, is_active=active)
        db.add(user)
        db.flush()
        ledger.record(db, actor_type="system", actor_id="seed", action="user.created", entity_type="user",
                      entity_id=user.id, payload={"email": user.email, "role": role.value})
    return user


_DEMO_NAMES = frozenset(name for _, name, _, _ in DEMO_USERS)


def _named_on_record(db: Session, name: str, role: Role, title: str, password_hash: str) -> User:
    """Someone the book's documents name. A demo user of that name is a workspace user whichever seed ran first; anyone
    else is on the record only, inactive."""
    return ensure_user(db, name, role, title, password_hash, active=name in _DEMO_NAMES)


def _seed_facts(db: Session, borrower: Borrower, period: dict[str, Any]) -> int:
    end, months, count = _day(period["period_end"]), period["months"], 0
    for key, value in period["values"].items():
        line = template.ALL_LINE_BY_KEY.get(key) if template.in_template(key, borrower.template_id) else None
        if line is None:
            continue
        add_fact(db, borrower_id=borrower.id, key=key, period_end=end, months=months if line.flow else 0,
                 value=_d(value), kind="seeded", note="loaded from synthetic ground truth, not extracted",
                 actor=SEED_ACTOR)
        count += 1
    return count


def _seed_certificate(db: Session, borrower: Borrower, certificate: dict[str, Any]) -> int:
    end, count = _day(certificate["period_end"]), 0
    for covenant_id, entry in certificate["reported"].items():
        for name, value, unit in (("value", entry.get("value"), entry.get("unit", "ratio")),
                                  ("threshold", entry.get("threshold"), entry.get("unit", "ratio"))):
            if value is not None:
                add_fact(db, borrower_id=borrower.id, key=f"cert.{covenant_id}.{name}", period_end=end, months=0,
                         value=_d(value), unit=unit, kind="seeded", actor=SEED_ACTOR)
                count += 1
        if entry.get("in_compliance") is not None:
            add_fact(db, borrower_id=borrower.id, key=f"cert.{covenant_id}.in_compliance", period_end=end,
                     months=0, value=Decimal(1 if entry["in_compliance"] else 0), unit="count", kind="seeded",
                     actor=SEED_ACTOR)
            count += 1
    return count


def _settle(db: Session, cycle: Cycle, *, close: bool) -> None:
    """Set a seeded cycle's stages. History is closed; a seeded current period rests on the first
    stage that still has an open blocking item, or on review preparation when nothing is open."""
    resting = None
    for st in workflow.stages(db, cycle):
        if close:
            st.status = "done"
            continue
        if resting is not None:
            st.status = "pending"
        elif workflow.open_blocking_items(db, cycle, st.stage) > 0:
            st.status, resting = "needs_person", st.stage
        elif STAGES.index(st.stage) >= STAGES.index("review_prep"):
            st.status, resting = "pending", st.stage
        else:
            st.status = "done"
    if close:
        cycle.status, cycle.stage, cycle.closed_at = "closed", "closed", datetime.now(UTC)
    else:
        cycle.stage = resting or "review_prep"
    db.flush()


def seed_borrower(db: Session, truth: dict[str, Any], *, docs_root: Path, current: str, password_hash: str,
                  report: SeedReport) -> Borrower:
    info = truth["borrower"]
    as_of, current_period = _day(truth["as_of"]), _day(truth["current_period"])
    rm = _named_on_record(db, info["relationship_manager"], Role.PORTFOLIO_MANAGER, "Relationship Manager", password_hash)
    analyst = ensure_user(db, info["analyst"], Role.ANALYST, "Credit Analyst", password_hash)
    borrower = Borrower(
        code=info["id"], name=info["name"], industry=info["industry"], template_id=info.get("template_id", "ci-1"),
        fiscal_year_end_month=info["fiscal_year_end_month"], risk_rating=info["risk_rating"],
        relationship_manager_id=rm.id, analyst_id=analyst.id,
        profile={k: info[k] for k in ("legal_form", "city", "state", "chief_financial_officer", "auditor",
                                      "statement_scale") if k in info})
    db.add(borrower)
    db.flush()
    report.borrowers += 1

    facilities: dict[str, Facility] = {}
    for f in truth["facilities"]:
        facility = Facility(
            borrower_id=borrower.id, code=f["id"], name=f["name"], facility_type=f["type"],
            commitment=_d(f["commitment"]), has_borrowing_base=bool(f.get("borrowing_base")),
            origination_date=_day(f.get("closing_date")), maturity_date=_day(f.get("maturity_date")),
            profile={k: f[k] for k in ("interest_rate", "original_amount") if k in f})
        db.add(facility)
        facilities[f["id"]] = facility
    db.flush()

    # documents: history is filed by the seed; current-period documents depend on the mode
    documents: dict[str, Document] = {}
    for d in truth["documents"]:
        period_end = _day(d.get("period_end"))
        is_current = period_end == current_period
        if is_current and current == "none":
            continue
        path = docs_root / d["path"]
        if not path.exists():
            continue
        held = bool(d.get("held"))  # a file that cannot be placed arrives unclassified, in every mode
        # Ruling: the truth lists the PDF print of a held export and names the real workbook under "workbook".
        # The workbook is what arrives (intake ingests spreadsheets); the print is not loaded and is counted skipped.
        workbook = d.get("workbook")
        if workbook and held and (docs_root / workbook["path"]).exists():
            path = docs_root / workbook["path"]
            report.skipped_documents += 1
        elif path.suffix.lower() != ".pdf":
            report.skipped_documents += 1
            continue
        filed = not held and not (is_current and current == "live")
        doc = ingest_document(
            db, borrower_id=borrower.id, data=path.read_bytes(), file_name=path.name, title=d["title"],
            doc_type=doc_type(d["type"]) if filed else None, doc_type_source="system", period_end=period_end if filed else None,
            received_date=_day(d.get("received_date")),
            effective_date=_day(d.get("document_date")) if filed and period_end is None else None,
            source="seed", actor=SEED_ACTOR)
        doc.meta = {**doc.meta, "external_id": d["id"]}
        documents[d["id"]] = doc
        report.documents += 1
    db.flush()

    for e in truth.get("funding_events", []):
        event = FundingEvent(
            borrower_id=borrower.id, kind=e["kind"], amount=_d(e["amount"]), expected_close=_day(e["expected_close"]),
            status=e["status"],
            evidence_document_ids=[str(documents[i].id) for i in e.get("evidence_document_ids", []) if i in documents])
        report.funding_evidence_skipped += sum(1 for i in e.get("evidence_document_ids", []) if i not in documents)
        db.add(event)
        db.flush()
        ledger.record(db, actor_type=SEED_ACTOR[0], actor_id=SEED_ACTOR[1], action="funding_event.recorded",
                      entity_type="funding_event", entity_id=event.id,
                      payload={"borrower_id": borrower.id, "kind": event.kind, "amount": event.amount,
                               "expected_close": event.expected_close, "seeded": True})
        report.funding_events += 1

    # terms, exactly as the book states them: an approved version governs, a proposed one does not
    for tv in truth["terms_versions"]:
        facility = facilities[tv["facility_id"]]
        terms = normalise_terms(tv["terms"], tv.get("clause_index"))
        Terms.model_validate(terms)
        approved = tv["status"] in ("approved", "superseded")
        approver = _named_on_record(db, tv["approved_by"], Role.CREDIT_OFFICER, "Credit Officer",
                                    password_hash) if approved and tv.get("approved_by") else None
        row = TermsVersion(
            facility_id=facility.id, version=tv["version"], status=tv["status"],
            effective_from=_day(tv["effective_from"]), effective_to=_day(tv.get("effective_to")), terms=terms,
            source_document_ids=list(tv.get("source_documents") or []), prepared_by_type="seed",
            prepared_by_id=tv.get("prepared_by") or "seed", approved_by=approver.id if approver else None,
            approved_at=datetime.combine(_day(tv["approved_at"]), datetime.min.time(), UTC)
            if approved and tv.get("approved_at") else None)
        db.add(row)
        db.flush()
        row.warnings = check_provenance(db, borrower.id, Terms.model_validate(terms))
        if row.warnings:
            report.provenance_warnings[f"{info['id']} v{tv['version']}"] = row.warnings
        calendar.generate_obligations(db, facility, row, start=date(2025, 1, 1), through=as_of)
    for doc in documents.values():
        calendar.match_document(db, doc)
    calendar.refresh_statuses(db, as_of)
    # The book holds documents for some past periods only (for example three borrowing base
    # certificates). An obligation from a past period with no document was never tracked here;
    # showing it as overdue would be a false alarm.
    from app.domain.terms import ReportingObligation
    for ob in db.execute(select(ReportingObligation).where(
            ReportingObligation.borrower_id == borrower.id, ReportingObligation.period_end < current_period,
            ReportingObligation.status.in_(("due", "overdue")))).scalars():
        ob.status = "untracked"

    # facts
    load_current = current == "seeded" and not halted(truth)
    for period in truth.get("comparative_periods", []) + truth["periods"]:
        if _day(period["period_end"]) == current_period and not load_current:
            continue
        report.facts += _seed_facts(db, borrower, period)
    for row in truth["system_of_record"]:
        when = _day(row["date"])
        for key, value in (("sys.revolver_outstanding", row.get("revolver_outstanding")),
                           ("sys.commitment", row.get("commitment")),
                           ("sys.past_due_days", row.get("past_due_days")),
                           ("sys.term_loan_outstanding", row.get("term_loan_outstanding"))):
            if value is None:
                continue
            add_fact(db, borrower_id=borrower.id, key=key, period_end=when, months=0, value=_d(value),
                     unit="days" if key.endswith("days") else "usd", kind="system", connector="core_loan_accounting",
                     record_ref=info["id"], as_of=datetime.combine(when, datetime.min.time(), UTC), actor=SEED_ACTOR)
            report.facts += 1
    for certificate in truth["certificates"]:
        if _day(certificate["period_end"]) == current_period and not load_current:
            continue
        report.facts += _seed_certificate(db, borrower, certificate)

    # replay: one cycle per quarter, run through the same services that run live
    tested = sorted({_day(t["period_end"]) for t in truth["expected"]["covenant_tests"]})
    terms_facilities = [facilities[tv["facility_id"]] for tv in truth["terms_versions"]]
    bb_by_period = {_day(b["period_end"]): b for b in truth["borrowing_base"]}
    # one cycle per period at the borrower's reporting frequency; the covenant tests in the
    # truth say which periods the book covers
    cycle_type = "monthly" if tested and reporting_frequency(db, borrower, tested[-1]) == "monthly" else "quarterly"
    for end in period_ends_for(db, borrower, tested[0], tested[-1]) if tested else []:
        is_current = end == current_period
        if is_current and current != "seeded":
            continue
        months = ytd_months(end, borrower.fiscal_year_end_month)
        cycle = workflow.open_cycle(db, borrower_id=borrower.id, period_end=end, months=months, origin="seeded",
                                    cycle_type=cycle_type, actor=SEED_ACTOR)
        report.cycles += 1
        stops_here = is_current and not load_current
        for facility in facilities.values():
            store_line_availability(db, borrower=borrower, facility=facility, period_end=end, actor=SEED_ACTOR)
        if is_current:
            chase_missing(db, borrower=borrower, cycle=cycle, today=as_of)
            for expected in truth["expected"]["exceptions"]:
                # stand-ins only in seeded mode: on a live run the agents raise the real items
                if current == "seeded" and expected["type"] in SEEDED_ITEMS:
                    question, decisions, blocks = SEEDED_ITEMS[expected["type"]]
                    stage, permission = SEEDED_WHERE.get(expected["type"], ("spreading", "confirm_spread"))
                    raise_item(
                        db, borrower_id=borrower.id, cycle_id=cycle.id, stage=stage,
                        item_type=expected["type"], severity="high" if blocks else "medium",
                        title=f"{borrower.name}: {_seeded_title(expected)}", question=question,
                        allowed_decisions=decisions, required_permission=permission, blocks_stage=blocks,
                        evidence={"seeded": True, "note": _seeded_note(truth, expected, stage),
                                  "subject": expected.get("subject")},
                        actor=SEED_ACTOR, dedupe_key=f"{expected['type']}:{cycle.id}")
        for facility in ({} if stops_here else {f.id: f for f in terms_facilities}).values():
            report.covenant_tests += len(run_covenant_tests(
                db, borrower=borrower, facility=facility, period_end=end, cycle=cycle, origin="seeded",
                raise_items=is_current, actor=SEED_ACTOR))
            if is_current:
                raise_unapproved_amendments(db, facility, cycle_id=cycle.id, actor=SEED_ACTOR)
        for bb_end, bb in sorted(bb_by_period.items()):
            # month-end certificates belong to the quarter they fall in
            if not (end.year == bb_end.year and (bb_end.month - 1) // 3 == (end.month - 1) // 3):
                continue
            if stops_here and bb_end == end:
                continue
            facility = next(f for f in facilities.values() if f.has_borrowing_base)
            review_borrowing_base(
                db, borrower=borrower, facility=facility, period_end=bb_end, ar_rows=ar_rows(bb["ar_aging"]),
                inventory_rows=bb["inventory"], certificate=bb_certificate(bb["certificate"]),
                outstanding=_d(bb["outstanding"]), letters_of_credit=_d(bb["letters_of_credit"]), cycle=cycle,
                origin="seeded", raise_items=is_current and bb_end == end,
                source={"document": bb.get("document_id")}, actor=SEED_ACTOR)
            report.borrowing_base_reviews += 1
        report.signals += len(run_signals(db, borrower=borrower, period_end=end, as_of=as_of if is_current else end,
                                          cycle=cycle, origin="seeded", raise_items=is_current))
        _settle(db, cycle, close=not is_current)

    if current == "live":
        workflow.open_cycle(db, borrower_id=borrower.id, period_end=current_period,
                            months=ytd_months(current_period, borrower.fiscal_year_end_month),
                            cycle_type=cycle_type, actor=SEED_ACTOR)
        report.cycles += 1
    return borrower


def require_documents(root: Path, truths: list[dict[str, Any]] | None = None) -> None:
    """Stop before anything is written if a file the truth lists is not under the book's root.

    The documents are generated and git-ignored, so a fresh checkout has the truth files without them.
    Loading such a book gives borrowers with no documents on file, which reads as a product fault."""
    if truths is None:
        truths = [json.loads(path.read_text()) for path in sorted((root / "truth").glob("*.json"))]
    listed = [p for truth in truths for d in truth["documents"]
              for p in (d["path"], *([d["workbook"]["path"]] if d.get("workbook") else []))]
    missing = [p for p in listed if not (root / p).exists()]
    if missing:
        shown = ", ".join(missing[:5]) + (f" and {len(missing) - 5} more" if len(missing) > 5 else "")
        raise FileNotFoundError(
            f"{len(missing)} of {len(listed)} documents the book lists are not under {root}: {shown}. Nothing was "
            "loaded. Generate the book first: python -m synthetic.books.innovation.generate "
            "(or python -m synthetic.generate for the legacy book)")


def seed_book(db: Session, *, root: Path = SYNTHETIC_ROOT, current: str = "seeded", only: list[str] | None = None,
              password: str = "squad-demo") -> SeedReport:
    from app.domain.monitoring import WorkItem

    report = SeedReport()
    password_hash = hash_password(password)
    files = sorted((root / "truth").glob("*.json"))
    if not files:
        raise FileNotFoundError(f"no truth files under {root}/truth; run: python -m synthetic.books.innovation.generate "
                                "(or python -m synthetic.generate for the legacy book)")
    truths = [truth for truth in (json.loads(path.read_text()) for path in files)
              if not only or truth["borrower"]["id"] in only]
    require_documents(root, truths)
    as_ofs: list[date] = []
    for truth in truths:
        if db.execute(select(Borrower.id).where(Borrower.code == truth["borrower"]["id"])).first():
            continue
        as_ofs.append(_day(truth["as_of"]))
        seed_borrower(db, truth, docs_root=root, current=current, password_hash=password_hash, report=report)
    if as_ofs:
        as_of = max(as_ofs)  # books can mix as-of dates: the kept C&I four are as of 17 November
        clock.set_today(db, as_of, actor=SEED_ACTOR)
        report.slipped_funding = len(check_funding_events(db, as_of))
    report.work_items = len(db.execute(select(WorkItem.id)).all())
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--book", choices=tuple(BOOKS), default="innovation", help="which book to load")
    parser.add_argument("--current", choices=("seeded", "live", "none"), default="seeded")
    parser.add_argument("--only", nargs="*", help="borrower ids to load")
    args = parser.parse_args()
    from app.core.db import get_engine
    from app.domain import hooks  # noqa: F401
    from app.seed_users import seed_users

    with Session(get_engine()) as db:
        seed_users(db)
        report = seed_book(db, root=BOOKS[args.book], current=args.current, only=args.only)
        db.commit()
    print(json.dumps(report.__dict__, indent=1, default=str))


if __name__ == "__main__":
    main()
