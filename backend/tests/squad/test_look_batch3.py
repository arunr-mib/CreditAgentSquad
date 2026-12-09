"""Look and feel, batch 3 (9 Dec 2026): what the remaining screens show is served in words by the read model, and an
approval's age compares like with like (the workspace's date at sending against the workspace's today)."""
from datetime import date, timedelta

from sqlalchemy import select

from app.core import clock
from app.core.ledger import LedgerEvent
from app.domain.routing import route_work_item
from app.domain.work_items import raise_item
from app.squad.briefing import build_briefing
from app.squad.cases import age_words, build_approvals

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
