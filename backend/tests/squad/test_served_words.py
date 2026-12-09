"""One source for every label a screen shows: the browser keeps no table of document types, signals, ledger
events or agent names (Task 5b retired the front-end tables)."""
from datetime import UTC, datetime, timedelta

from app.core import ledger
from app.domain.agents import AgentRun
from app.publishing.content import SIGNAL_LABELS
from app.squad.briefing import build_briefing
from app.squad.threads import build_thread
from app.squad.words import describe_event, signal_words

from .conftest import sign_in


def test_a_signal_rule_reads_as_its_published_label_and_an_unknown_rule_is_left_out():
    assert signal_words("reporting_late") == SIGNAL_LABELS["reporting_late"]
    # final fix round: a rule the labels do not name is left out, never tidied (this pinned "Brand new rule")
    assert signal_words("brand_new_rule") is None
    assert _event("signal.fired", {"rule_id": "brand_new_rule", "period_end": "2026-09-30"}) == "period ended 30 Sep 2026"


def test_the_browser_is_served_the_signal_words(db, client, world):
    db.commit()
    sign_in(client, "priya.raman")
    served = client.get("/api/v1/words/signals").json()
    assert served["rules"] == SIGNAL_LABELS


def test_a_report_in_the_thread_and_an_overnight_row_carry_the_agents_words(db, world):
    db.add(AgentRun(agent_name="certificate_reader", agent_version="1", model="m", task="t", borrower_id=world["borrower"].id,
                    status="completed", finished_at=datetime.now(UTC) - timedelta(hours=1), output={"narrative": "all read"}))
    db.flush()
    report = next(m for m in build_thread(db, world["borrower"].id)["messages"] if m["type"] == "report")
    assert report["agent_label"] == "Certificate reader agent"
    assert build_briefing(db, world["analyst"])["overnight"][0]["agent_label"] == "Certificate reader agent"


def test_a_trail_step_names_its_agent_in_the_same_words(db, world):
    from app.domain.work_items import raise_item
    from app.squad.trail import case_trail
    run = AgentRun(agent_name="certificate_reader", agent_version="1", model="m", task="read_certificate",
                   borrower_id=world["borrower"].id, status="completed")
    db.add(run)
    db.flush()
    item = raise_item(db, borrower_id=world["borrower"].id, item_type="funding_slipped", title="t", question="q?",
                      allowed_decisions=["reviewed"], agent_run_id=run.id)
    assert case_trail(db, item)["steps"][0]["who"] == "Certificate reader agent"


def _event(action, payload, document_title=None):
    return describe_event(action, payload, document_title=document_title)


def test_a_ledger_event_reads_in_plain_words():
    assert _event("work_item.decided", {"decision": "reservation_of_rights", "reason": "Certificate overstates EBITDA."}) \
        == "reserved rights · “Certificate overstates EBITDA.”"
    assert _event("work_item.decided", {"decision": "not_a_breach"}) == "marked not a breach"
    assert _event("cycle.stage_changed", {"stage": "covenant_testing", "from": "needs_person", "to": "done"}) \
        == "Covenant testing: needs a person to done"
    assert _event("clock.set", {"to": "2026-11-17", "from": None}) == "to 17 Nov 2026"
    # batch 3: the outcome in its served words, not its code. Fix round 1 (I1): the covenant is named from its terms,
    # never by tidying its code, so the name comes from the lookup the screen passes in; with no name it is left out.
    tested = {"covenant": "total_leverage", "outcome": "breach_reported_compliant", "period_end": "2026-09-30"}
    assert describe_event("covenant.tested", tested, subject_name=lambda code: "Total leverage") \
        == "Total leverage · Breach, reported compliant · period ended 30 Sep 2026"
    assert _event("covenant.tested", tested) == "Breach, reported compliant · period ended 30 Sep 2026"
    assert _event("work_item.routed", {"view": "Recommend reserving rights."}) == "“Recommend reserving rights.”"
    assert _event("document.classified", {"document_type": "mrr_report"}) == "MRR report"
    late = {"rule_id": "reporting_late", "subject": "october_package"}
    assert describe_event("signal.raised", late, subject_name=lambda code: "October package") \
        == f"{SIGNAL_LABELS['reporting_late']} (October package)"
    assert _event("signal.raised", late) == SIGNAL_LABELS["reporting_late"]  # fix round 1 (I1): never the tidied code


def test_a_ledger_event_with_nothing_known_shows_only_listed_words_never_a_figure_in_any_form():
    payload = {"zeta": "z-note", "ref": "0a1b2c3d-0a1b-0a1b-0a1b-0a1b2c3d4e5f", "kind": "equity_round", "status": "open"}
    # final fix round (I2): a kind or status is named only from its family's table; this pinned "kind equity round ·
    # status open". An event family with no table shows nothing; a value the table lacks is left out.
    assert _event("x.y", payload) == ""
    out = _event("funding_event.slipped", payload)
    assert out == "Equity round"  # "open" is not a funding status: left out, never "status open"
    assert _event("funding_event.slipped", dict(reversed(list(payload.items())))) == out
    assert _event("draft.created", {"kind": "demo_reminder", "to": "x@client.example"}) == "Reminder email, for the demonstration"
    assert _event("fact.recorded", {"key": "is.revenue", "kind": "seeded", "status": "verified"}) \
        == "Loaded history, not extracted from a document · Verified by code"
    for amount in ("$5,000,000 USD", "USD 5,000,000", "5000000.00 USD", "raised 5000000 dollars", "Pays down $12.4 million", "5000000", "about two million"):
        for key in ("amount", "note", "headline", "kind", "x"):
            shown = _event("funding_event.recorded", {key: amount})
            assert not any(ch.isdigit() for ch in shown) and "million" not in shown, (key, amount, shown)


def test_an_agent_failure_does_not_print_the_exception_text():
    assert "Traceback" not in _event("agent.run_failed", {"reason": "Traceback: boom", "agent": "review"})
    assert _event("agent.run_refused", {"reason": "{'stop': 'x'}"}) == ""


def test_the_ledger_and_the_timeline_are_served_with_the_words(db, client, world):
    ledger.record(db, actor_type="system", actor_id="intake", action="document.classified", entity_type="borrower",
                  entity_id=world["borrower"].id, payload={"document_type": "bank_statements"})
    db.commit()
    sign_in(client, "admin")
    rows = client.get("/api/v1/oversight/ledger?action=document").json()
    assert rows and rows[0]["summary"] == "Bank statement"
    sign_in(client, "priya.raman")
    timeline = client.get(f"/api/v1/ui/borrowers/{world['borrower'].id}/timeline").json()
    assert any(r["summary"] == "Bank statement" for r in timeline)
    assert {r["actor_label"] for r in timeline if r["actor_type"] == "system"} == {"System"}  # a name in words, never "system"/"agent" raw


def test_anyone_who_may_see_a_client_can_read_its_runs_in_plain_words_and_no_figure_reaches_them(db, client, world):
    import json

    from app.domain.agents import AgentStep
    run = AgentRun(agent_name="certificate_reader", agent_version="1", model="m", task="read_certificate", borrower_id=world["borrower"].id,
                   status="failed", error="ValueError: loan 5000000 exceeds 4400000", guardrail_notes=[{"layer": "quotes", "check": "quote_not_on_page", "action": "dropped", "detail": "figure 8800000 not found"}], output={"narrative": "private"}, raw_output="raw model text")
    db.add(run)
    db.flush()
    db.add(AgentStep(run_id=run.id, n=1, kind="tool", name="read_page", input_summary="{'amount': 5000000}", output_summary="out 7300000",
                     detail={"x": "secret"}, refused=False))
    db.add(AgentStep(run_id=run.id, n=2, kind="guardrail", name="quote_not_on_page", input_summary="'$9,100,000'", output_summary="", refused=True))
    db.commit()
    sign_in(client, "priya.raman")
    listed = client.get(f"/api/v1/borrowers/{world['borrower'].id}/runs").json()
    # final fix round: task, check and action from the served tables (this pinned "Read certificate" and the tidied
    # check "quote on page · dropped", a check name no code records)
    assert listed[0]["agent_label"] == "Certificate reader agent" and listed[0]["task_label"] == "Read the compliance certificate"
    assert listed[0]["guardrail_notes"] == [{"words": "A quote was not on the page it cited · Left out"}]
    assert listed[0]["status_label"] == "Failed" and "raw_output" not in listed[0] and "output" not in listed[0]
    one = client.get(f"/api/v1/runs/{run.id}").json()
    assert [s["words"] for s in one["steps"]] == ["Tool: read a page", "Guardrail: A quote was not on the page it cited, refused"]
    assert one["error_words"] == "The run stopped on an error; administrators can see the detail in Oversight."
    for body in (json.dumps(listed), json.dumps(one)):
        for leaked in ("5000000", "7300000", "9,100,000", "4400000", "ValueError", "8800000", "secret", "raw model text", "private"):
            assert leaked not in body, leaked
    assert "error" not in one and "scope" not in one and "input_summary" not in json.dumps(one)
    assert client.get("/api/v1/runs/00000000-0000-0000-0000-000000000000").status_code == 404


def test_a_ledger_action_reads_in_words():
    from app.squad.words import action_words
    assert action_words("work_item.decided") == "Cases: decided"
    assert action_words("cycle.stage_changed") == "Cycles: stage changed"
    # final fix round: an action or family no table names is never tidied (this pinned "Odd family: thing", "Bare")
    assert action_words("odd_family.thing") == "Other events" and action_words("bare") == "Other events"
    assert action_words("draft.created") == "Drafts: written"


# ---- final review I3: no figure in a ledger summary unless it was rendered from a stored fact ----

def test_a_title_that_carries_a_figure_is_dropped_from_the_summary():
    assert _event("work_item.raised", {"title": "Expected equity round of $15,000,000 has slipped"}) == ""
    assert _event("work_item.raised", {"title": "Cash below 1.5x"}) == ""
    assert _event("work_item.raised", {"title": "Bank statement for September 2026 is overdue"}) \
        == "Bank statement for September 2026 is overdue"


def test_the_funding_slip_reads_in_the_ledger_without_its_amount(db, world):
    from datetime import date
    from decimal import Decimal as D

    from app.core.ledger import LedgerEvent
    from app.domain.funding import FundingEvent, check_funding_events
    from app.guardrails.narrative import check_narrative
    from sqlalchemy import select

    db.add(FundingEvent(borrower_id=world["borrower"].id, kind="equity_round", amount=D("15000000"),
                        expected_close=date(2026, 11, 1), status="expected"))
    db.flush()
    check_funding_events(db, date(2026, 11, 20))
    events = list(db.execute(select(LedgerEvent).where(LedgerEvent.action.in_(
        ("work_item.raised", "funding_event.slipped")))).scalars())
    assert events
    for e in events:
        summary = describe_event(e.action, e.payload)
        assert check_narrative(summary, {}) == [], (e.action, summary)
        assert "15,000,000" not in summary and "$" not in summary


# ---- final review I4: the browser keeps no table of words ----

def test_every_label_table_is_served_and_open_before_sign_in(client):
    from app.squad.words import label_tables

    served = client.get("/api/v1/words/labels")
    assert served.status_code == 200 and served.json() == label_tables()
    for table in ("severities", "stages", "stage_statuses", "roles", "covenant_outcomes", "funding_kinds",
                  "recommendations", "document_reads", "cadences", "statements", "hold_reasons", "check_findings",
                  "fact_statuses", "verified_by_kind", "units", "case_history", "decisions"):
        assert served.json()[table], table


def test_the_browser_tests_snapshot_is_what_the_server_serves():
    """`frontend/src/test/words.json` is what the browser tests are given; it must be the served tables, so a word
    changed here is changed there (regenerate it from `label_tables()`)."""
    import json
    from pathlib import Path

    from app.squad.words import label_tables

    snapshot = Path(__file__).resolve().parents[3] / "frontend" / "src" / "test" / "words.json"
    assert json.loads(snapshot.read_text()) == json.loads(json.dumps(label_tables()))
