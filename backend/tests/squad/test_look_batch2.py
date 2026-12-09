"""Look and feel, batch 2 (8 Dec 2026): the groups, lead, counts and words the five most-seen screens show are served
by the read model, so the browser neither sorts by its own rule nor counts. "Needs you" is the engine's flag
(`rules.needs`); every other group is where an item already lands in the briefing."""
from datetime import UTC, date, datetime, timedelta

from app.agents.covenant import ITEM_TYPES as COVENANT_AGENT_ITEMS
from app.core import clock
from app.domain.monitoring import COVENANT_AGENT_ITEM_TYPES
from app.domain.routing import route_work_item
from app.domain.work_items import raise_item
from app.squad.briefing import build_briefing
from app.squad.cases import build_approvals, build_case
from app.squad.threads import build_thread

VIEW = "Cash is under the minimum; recommend reserving rights."


def _breach(db, borrower, title="Cash below minimum", severity="critical"):
    return raise_item(db, borrower_id=borrower.id, item_type="covenant.breach", title=title, severity=severity,
                      question="The calculated covenant fails. How should the bank respond?",
                      allowed_decisions=["waiver_requested", "not_a_breach"], required_permission="decide_breach")


def _review(db, borrower, title="Confirm revenue", severity="medium"):
    return raise_item(db, borrower_id=borrower.id, item_type="funding_slipped", title=title, severity=severity,
                      question="Should the runway outlook be reviewed?",
                      allowed_decisions=["ask_for_new_timeline", "note_and_watch"])


def _signal(db, borrower):
    from app.domain.monitoring import Signal
    db.add(Signal(borrower_id=borrower.id, period_end=clock.today(db), rule_id="dso_increase", rule_version="1",
                  severity="low", status="open"))
    db.flush()


def test_every_item_names_its_group_from_the_engines_flag(db, world):
    _breach(db, world["borrower"])
    _review(db, world["other"])
    _signal(db, world["other"])
    analyst = {i["kind"]: i for i in build_briefing(db, world["analyst"])["items"]}
    assert analyst["breach"]["group"] == "needs_you"  # hers to send
    assert analyst["review"]["group"] == "needs_you"
    assert analyst["signal"]["group"] == "watching"
    officer = {i["kind"]: i for i in build_briefing(db, world["officer"])["items"]}
    # not yet sent to her: it waits on the analyst, so it is listed under "Waiting on others", never counted
    assert officer["breach"]["group"] == "waiting" and officer["breach"]["needs_you"] is False
    assert officer["review"]["group"] == "waiting"
    officer_items = build_briefing(db, world["officer"])["items"]
    assert all(i["needs_you"] for i in officer_items if i["group"] == "needs_you")
    assert {i["kind"]: i["group"] for i in officer_items if not i["needs_you"]} == {
        "breach": "waiting", "review": "waiting", "signal": "watching"}


def test_the_groups_are_counted_by_the_server(db, world):
    _breach(db, world["borrower"])
    _review(db, world["other"])
    _signal(db, world["other"])
    _signal(db, world["borrower"])
    officer = build_briefing(db, world["officer"])
    assert officer["counts"] == {"needs_you": 0, "waiting": 2, "watching": 2, "decided": 0}
    analyst = build_briefing(db, world["analyst"])
    assert analyst["counts"]["needs_you"] == analyst["needs_you"] == 2


def test_a_row_says_its_state_only_where_it_differs_from_its_group(db, world):
    _breach(db, world["borrower"])
    _review(db, world["other"])
    rows = {i["kind"]: i for i in build_briefing(db, world["analyst"])["items"]}
    assert rows["review"]["state"] == "waiting for you" and rows["review"]["row_state"] is None
    assert rows["breach"]["row_state"] == "Yours to send"  # batch 3: served in sentence case (re-review M-b)


def test_the_lead_is_the_first_critical_or_high_item_that_needs_you_with_why_and_due_date(db, world):
    _review(db, world["other"])
    breach = _breach(db, world["borrower"])
    breach.due_date = clock.today(db) + timedelta(days=5)
    db.flush()
    b = build_briefing(db, world["analyst"])
    lead = next(i for i in b["items"] if i["key"] == b["lead"])
    assert lead["work_item_id"] == str(breach.id)
    assert lead["why"] == "The calculated covenant fails. How should the bank respond?"
    assert lead["due_date"] == breach.due_date.isoformat()


def test_no_lead_when_nothing_serious_needs_you(db, world):
    _review(db, world["other"])
    assert build_briefing(db, world["analyst"])["lead"] is None
    _breach(db, world["borrower"])
    assert build_briefing(db, world["officer"])["lead"] is None  # waiting on the analyst, so not the officer's lead


def test_an_approval_row_says_how_long_it_has_waited(db, world):
    item = _breach(db, world["borrower"])
    route_work_item(db, item, user=world["analyst"], to_user_id=world["officer"].id, view=VIEW)
    [row] = build_approvals(db, world["officer"])
    assert row["age_words"] == "sent today"
    from app.squad.cases import age_words
    today = date(2026, 12, 8)
    # batch 3 (re-review N1): the age counts from the workspace date stamped at sending; an unstamped send falls back
    # to its ledger date, so these keep their meaning with the stamp absent
    from app.squad.cases import _utc_date
    def aged(at):
        return age_words(None, today, fallback=_utc_date(at))
    assert aged(datetime(2026, 12, 7, 23, 30, tzinfo=UTC)) == "waiting 1 day"  # across midnight
    assert aged(datetime(2026, 12, 8, 0, 30, tzinfo=UTC)) == "sent today"
    assert aged(datetime(2026, 12, 5, 9, 0, tzinfo=UTC)) == "waiting 3 days"
    assert aged(datetime(2026, 12, 9, 1, 0, tzinfo=UTC)) == "sent today"  # never a negative age


def test_approval_age_counts_calendar_days_on_the_workspace_clock(db, world):
    """The age is counted against `clock.today(db)`, the same "today" that makes a report "12 days overdue" on the
    home page: a demo that moves the clock forward ages every approval with it."""
    item = _breach(db, world["borrower"])
    route_work_item(db, item, user=world["analyst"], to_user_id=world["officer"].id, view=VIEW)
    sent = datetime.fromisoformat(build_approvals(db, world["officer"])[0]["routed_at"]).date()
    clock.set_today(db, sent + timedelta(days=2))
    assert build_approvals(db, world["officer"])[0]["age_words"] == "waiting 2 days"


def test_a_thread_pins_what_is_open_and_folds_history_by_month(db, world):
    breach = _breach(db, world["borrower"])
    t = build_thread(db, world["borrower"].id, world["analyst"])
    assert [o["work_item_id"] for o in t["open"]] == [str(breach.id)]
    first = t["open"][0]
    assert first["message_id"] == f"case:{breach.id}" and first["severity"] == "critical"
    assert first["needs_you"] is True and first["state"] == "Yours to send"
    assert all("month" in m for m in t["messages"])
    month = t["messages"][0]["month"]
    assert [g["month"] for g in t["months"]] == [month]
    assert t["months"][-1]["expanded"] is True
    assert t["months"][0]["summary"] == "1 case raised"


def test_month_summaries_count_documents_and_only_the_newest_month_is_expanded(db, world):
    from app.domain.documents import Document
    old = datetime(2024, 9, 3, 9, tzinfo=UTC)
    for n in range(3):
        db.add(Document(borrower_id=world["borrower"].id, title=f"Statement {n}", doc_type="bank_statement",
                        page_count=1, status="received", file_name=f"s{n}.pdf", storage_path=f"x/s{n}.pdf",
                        sha256=f"{n:064d}", created_at=old + timedelta(hours=n)))
    db.flush()
    _breach(db, world["borrower"])
    t = build_thread(db, world["borrower"].id, world["analyst"])
    assert [g["month"] for g in t["months"]][0] == "2024-09"
    sept = t["months"][0]
    assert sept["label"] == "September 2024" and sept["summary"] == "3 documents arrived" and sept["expanded"] is False
    assert t["months"][-1]["expanded"] is True


def test_a_document_belongs_to_the_month_the_client_sent_it_not_the_day_it_was_put_on_file(db, world):
    from datetime import date

    from app.domain.documents import Document
    db.add(Document(borrower_id=world["borrower"].id, title="Statement", doc_type="bank_statement", page_count=1,
                    status="received", file_name="s.pdf", storage_path="x/s.pdf", sha256="9" * 64,
                    received_date=date(2025, 3, 4)))
    db.flush()
    _breach(db, world["borrower"])
    t = build_thread(db, world["borrower"].id, world["analyst"])
    doc = next(m for m in t["messages"] if m["type"] == "document")
    assert doc["month"] == "2025-03"
    assert [g["month"] for g in t["months"]][0] == "2025-03" and t["months"][0]["expanded"] is False


def test_a_quiet_client_has_nothing_pinned(db, world):
    t = build_thread(db, world["other"].id, world["analyst"])
    assert t["open"] == [] and t["months"] == []


def test_a_case_says_whether_an_agent_recommendation_was_expected(db, world):
    """The case panel says "No agent recommendation" only where an agent investigates that kind of case (the Covenant
    Agent's item types); a review or a signal never gets one, so saying so there is noise."""
    breach = _breach(db, world["borrower"])
    review = _review(db, world["other"])
    assert COVENANT_AGENT_ITEMS is COVENANT_AGENT_ITEM_TYPES  # one list: the agent reads the domain's
    assert "covenant.breach" in COVENANT_AGENT_ITEM_TYPES
    assert build_case(db, breach, world["analyst"])["recommendation_expected"] is True
    assert build_case(db, review, world["analyst"])["recommendation_expected"] is False


def test_an_unsent_draft_on_the_strip_says_who_wrote_it(db, world):
    """The strip marks a draft as Squad's (lavender dot) only when Squad wrote it, as the draft card does."""
    from app.squad.drafts import create_draft
    create_draft(db, borrower_id=world["borrower"].id, to="finance@client.example", subject="October MRR report",
                 body="Could you send it?")
    [line] = [o for o in build_thread(db, world["borrower"].id, world["analyst"])["open"] if o["kind"] == "draft"]
    assert line["created_by_kind"] == "squad"

