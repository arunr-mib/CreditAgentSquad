"""Look and feel, batch 3 (9 Dec 2026): what the remaining screens show is served in words by the read model, and an
approval's age compares like with like (the workspace's date at sending against the workspace's today)."""
from datetime import date

from app.core import clock
from app.core.ledger import LedgerEvent
from app.domain.routing import route_work_item
from app.domain.work_items import raise_item
from app.squad.briefing import build_briefing
from app.squad.cases import age_words, build_approvals
from sqlalchemy import select

VIEW = "Cash is under the minimum; recommend reserving rights."


def _breach(db, borrower, title="Cash below minimum", severity="critical"):
    return raise_item(db, borrower_id=borrower.id, item_type="covenant.breach", title=title, severity=severity,
                      question="The calculated covenant fails. How should the bank respond?",
                      allowed_decisions=["waiver_requested", "not_a_breach"], required_permission="decide_breach")


def _send(db, world, today):
    clock.set_today(db, today)
    item = _breach(db, world["borrower"])
    route_work_item(db, item, user=world["analyst"], to_user_id=world["officer"].id, view=VIEW)
    return item


# N1 (batch 2 re-review): the send is stamped with the workspace's date, so the age never compares a wall-clock instant
# with a book date.
def test_a_send_is_stamped_with_the_workspace_date(db, world):
    item = _send(db, world, date(2026, 11, 19))
    event = db.execute(select(LedgerEvent).where(LedgerEvent.entity_id == str(item.id),
                                                 LedgerEvent.action == "work_item.routed")).scalar_one()
    assert event.payload["sent_on"] == "2026-11-19"


def test_moving_the_workspace_clock_forward_ages_a_send_by_that_many_days(db, world):
    _send(db, world, date(2026, 11, 19))
    clock.set_today(db, date(2026, 11, 22))
    assert build_approvals(db, world["officer"])[0]["age_words"] == "waiting 3 days"


def test_a_send_reads_sent_today_on_its_workspace_day_however_far_the_real_clock_is(db, world):
    # the real (ledger) clock is weeks after the seeded book date; on the day of sending it is still "sent today"
    _send(db, world, date(2025, 1, 6))
    assert build_approvals(db, world["officer"])[0]["age_words"] == "sent today"
    clock.set_today(db, date(2025, 1, 7))
    assert build_approvals(db, world["officer"])[0]["age_words"] == "waiting 1 day"


def test_an_unstamped_send_falls_back_to_its_ledger_date_never_below_zero():
    assert age_words(None, date(2026, 12, 8), fallback=date(2026, 12, 5)) == "waiting 3 days"
    assert age_words(None, date(2026, 12, 8), fallback=date(2026, 12, 20)) == "sent today"
    assert age_words(date(2026, 12, 7), date(2026, 12, 8), fallback=date(2030, 1, 1)) == "waiting 1 day"


# Batch 2 re-review M-a: the header names the sender and the age once, never "sent … sent today".
def test_the_case_header_says_who_sent_it_and_when_without_repeating_sent(db, world):
    _send(db, world, date(2026, 11, 19))
    [row] = build_approvals(db, world["officer"])
    assert row["sent_words"] == "Sent by Priya Raman today"
    clock.set_today(db, date(2026, 11, 21))
    [row] = build_approvals(db, world["officer"])
    assert row["sent_words"] == "Sent by Priya Raman · waiting 2 days"
    assert row["sent_words"].lower().count("sent") == 1


# Batch 2 re-review M-b: the needs-you words are served in sentence case, as the thread and the case serve them.
def test_the_needs_you_words_are_served_in_sentence_case(db, world):
    _breach(db, world["borrower"])
    [row] = build_briefing(db, world["analyst"])["items"]
    assert row["state"] == "Yours to send" and row["row_state"] == "Yours to send"


# ---- Client file: Documents (W28 "Filter on Documents") ----

def _doc(db, borrower, n, doc_type, period, title, status="indexed"):
    from app.domain.documents import Document
    d = Document(borrower_id=borrower.id, title=title, file_name=f"d{n}.pdf", storage_path=f"x/d{n}.pdf",
                 sha256=f"{n:064d}", page_count=1, doc_type=doc_type, period_end=period, status=status,
                 received_date=date(2026, 11, 1))
    db.add(d)
    db.flush()
    return d


def _shelf(db, world):
    _doc(db, world["borrower"], 1, "compliance_certificate", date(2026, 10, 31), "Monthly compliance certificate, October 2026")
    _doc(db, world["borrower"], 2, "monthly_financials", date(2026, 10, 31), "Management financial statements, October 2026")
    _doc(db, world["borrower"], 3, "bank_statement", date(2026, 9, 30), "Account statement, September 2026")
    _doc(db, world["borrower"], 4, "credit_agreement", None, "Venture Loan and Security Agreement")
    _doc(db, world["borrower"], 5, None, None, "Untitled upload")
    from app.squad.client_file import document_shelf
    return document_shelf(db, world["borrower"])


def test_the_documents_view_is_served_with_its_kinds_standings_periods_and_counts(db, world):
    shelf = _shelf(db, world)
    assert shelf["total"] == 5
    kinds = {k["id"]: (k["label"], k["count"]) for k in shelf["kinds"]}
    assert kinds == {"statements": ("Statements", 2), "certificates": ("Certificates", 1),
                     "agreements": ("Agreements and terms", 1), "other": ("Other", 1)}
    standings = {s["id"]: s["count"] for s in shelf["standings"]}
    assert standings == {"on_file": 4, "held": 1}  # a file no one has classified waits for a person
    # periods newest first, then the documents with no period
    assert [(p["period_end"], p["count"]) for p in shelf["periods"]] == [("2026-10-31", 2), ("2026-09-30", 1), (None, 2)]


def test_a_document_title_does_not_repeat_its_period(db, world):
    shelf = _shelf(db, world)
    by = {d["title"]: d for d in shelf["documents"]}
    assert by["Monthly compliance certificate, October 2026"]["short_title"] == "Monthly compliance certificate"
    assert by["Account statement, September 2026"]["short_title"] == "Account statement"
    assert by["Venture Loan and Security Agreement"]["short_title"] == "Venture Loan and Security Agreement"
    assert by["Untitled upload"]["kind"] == "other" and by["Untitled upload"]["standing"] == "held"


def test_documents_are_listed_newest_period_first_then_those_with_no_period(db, world):
    shelf = _shelf(db, world)
    assert [d["period_end"] for d in shelf["documents"]][:3] == ["2026-10-31", "2026-10-31", "2026-09-30"]
    assert [d["period_end"] for d in shelf["documents"]][3:] == [None, None]


def test_the_documents_view_is_served_at_its_address(db, client, world):
    from .conftest import sign_in
    _shelf(db, world)
    db.commit()
    sign_in(client, "priya.raman")
    body = client.get(f"/api/v1/borrowers/{world['borrower'].id}/document-shelf").json()
    assert body["total"] == 5 and len(body["documents"]) == 5


# ---- Client file: History by day, in words ----

def test_a_history_event_carries_its_day_and_a_label_in_words(db, client, world):
    from app.core import ledger

    from .conftest import sign_in
    item = _breach(db, world["borrower"])
    ledger.record(db, actor_type="system", actor_id="cycle", action="covenant.tested", entity_type="work_item",
                  entity_id=item.id, payload={"covenant": "min_runway_months", "outcome": "compliant_variance",
                                              "period_end": "2026-10-31"})
    db.commit()
    sign_in(client, "priya.raman")
    rows = client.get(f"/api/v1/ui/borrowers/{world['borrower'].id}/timeline").json()
    tested = next(r for r in rows if r["action"] == "covenant.tested")
    assert tested["day"] == tested["ts"][:10]
    assert tested["event_label"] == "Covenant tested"
    assert "Compliant, variance" in tested["summary"] and "compliant variance" not in tested["summary"]
    raised = next(r for r in rows if r["action"] == "work_item.raised")
    assert raised["event_label"] == "Case raised"


# ---- Server labels for codes a screen used to print raw ----

def test_funding_terms_and_loan_codes_have_served_words():
    from app.squad.words import label_tables
    t = label_tables()
    assert t["funding_statuses"] == {"expected": "Expected", "signed": "Signed", "closed": "Closed", "slipped": "Slipped"}
    assert t["terms_statuses"]["approved"] == "Approved" and t["terms_statuses"]["superseded"] == "Superseded"
    assert t["facility_types"] == {"term_loan": "Term loan", "revolver": "Revolving line"}
    assert t["document_kinds"]["agreements"] == "Agreements and terms"
    assert t["document_standings"] == {"on_file": "On file", "held": "Held for a person"}


def test_home_shows_a_funding_event_in_words_not_its_stored_status(db, world):
    from decimal import Decimal

    from app.domain.funding import FundingEvent
    clock.set_today(db, date(2026, 11, 19))
    db.add(FundingEvent(borrower_id=world["borrower"].id, kind="equity_round", amount=Decimal("1000000"),
                        expected_close=date(2026, 11, 30), status="signed"))
    db.flush()
    row = next(i for i in build_briefing(db, world["analyst"])["items"] if i["kind"] == "funding")
    assert row["state"] == "Signed" and "equity_round" not in row["title"] and "Equity round" in row["title"]


# ---- Greeting (audit 50: "Hello, Platform.") ----

def test_a_person_is_greeted_by_first_name_and_a_platform_account_without_a_name(db, world):
    assert build_briefing(db, world["analyst"])["greeting"] == "Hello, Priya."
    assert build_briefing(db, world["admin"])["greeting"] == "Hello."


# W28: a seeded item's note is a real evidence note, never "Stand-in for the item ... raises on a live run".
def test_a_seeded_item_note_says_why_it_is_held_and_never_says_stand_in():
    from app.seed_book import SEEDED_ITEMS, _seeded_note

    held = {"scenario": {"details": {"held_file": {"reason": "no company name; rows are 2025, not 2026"}}}}
    note = _seeded_note(held, {"type": "intake.unclassified"}, "intake")
    assert note == ("The file names no company, and its rows are dated a year earlier than this package. "
                    "Open it to see the rows. It is set aside until someone says which client and month it belongs to.")
    for item_type in [*SEEDED_ITEMS, "something.else"]:
        words = _seeded_note({}, {"type": item_type}, "spreading")
        assert words and "stand-in" not in words.lower() and "live run" not in words.lower(), item_type


# My Portfolio (audit 31): the most consequential open status first, served in words; then the measure, lowest first.
def test_the_portfolio_lists_the_most_consequential_status_first_with_its_words(db, world):
    from app.squad.portfolio import build_portfolio

    from .test_portfolio import _venture

    low = _venture(db, "LOW", "Lowmeadow Bio, Inc.", "3.0")
    _venture(db, "MID", "Midfield Labs, Inc.", "9.0")
    crit = _venture(db, "CRT", "Crestline Robotics, Inc.", "30.0")
    raise_item(db, borrower_id=crit.id, item_type="covenant.breach", title="t", severity="critical",
               question="How should the bank respond?", allowed_decisions=["waiver_requested"])
    raise_item(db, borrower_id=low.id, item_type="test.portfolio", title="t", severity="low",
               question="Is this fine?", allowed_decisions=["yes"])
    venture = next(s for s in build_portfolio(db, world["analyst"])["sections"] if s["template_id"] == "vc-1")
    rows = [r for r in venture["rows"] if r["code"] in {"LOW", "MID", "CRT"}]
    assert [r["code"] for r in rows] == ["CRT", "LOW", "MID"]
    assert [(r["status"], r["status_words"]) for r in rows] == [("critical", "Critical"), ("low", "Low"), (None, None)]
