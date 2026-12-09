"""Send first (owner, 8 Dec 2026: "No, send first"). A case that needs an approver's permission cannot be decided until
the client's own analyst has sent it with a view; until then it is not in Approvals. A client with no named analyst has
nobody who may send, so its cases stay open to the approver directly, and the screens say so. The rule is the engine's
(`workflow.decision_refusal`); every list and flag reads that predicate."""
import pytest
from app.domain import workflow
from app.domain.credit import Borrower
from app.domain.routing import return_work_item, route_work_item
from app.domain.work_items import raise_item
from app.squad import words
from app.squad.briefing import build_briefing
from app.squad.cases import build_approvals, build_case
from app.squad.threads import build_thread

from .conftest import _user, sign_in

VIEW = "Cash is under the minimum for a second month; recommend reserving the bank's rights."


def _breach(db, borrower, permission="decide_breach", title="Cash below minimum"):
    return raise_item(db, borrower_id=borrower.id, item_type="test.routed_case", title=title, severity="high",
                      question="How should the bank respond?", allowed_decisions=["reserve_rights", "no_action"],
                      required_permission=permission)


def _thread_case(db, borrower_id, viewer, item):
    return next(m for m in build_thread(db, borrower_id, viewer)["messages"]
                if m["type"] == "case" and m["work_item_id"] == str(item.id))


@pytest.fixture()
def unowned(db):
    b = Borrower(code="NOA", name="Nobody's Analytics, Inc.")
    db.add(b)
    db.flush()
    return b


# ---- the engine, through the API ----

def test_an_officer_cannot_decide_an_unsent_breach_and_can_once_the_analyst_sends_it(db, client, world):
    item = _breach(db, world["borrower"])
    db.commit()
    sign_in(client, "helen.strand")
    r = client.post(f"/api/v1/work-items/{item.id}/decide", json={"decision": "no_action"})
    assert r.status_code == 403, r.text
    assert r.json()["detail"] == words.not_yet_sent_words("Priya Raman") + "."
    db.refresh(item)
    assert item.status == "open"
    route_work_item(db, item, user=world["analyst"], to_user_id=world["officer"].id, view=VIEW)
    db.commit()
    r = client.post(f"/api/v1/work-items/{item.id}/decide", json={"decision": "no_action"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "decided"


@pytest.mark.parametrize("permission, who", [("approve_terms", "helen.strand"), ("approve_commentary", "dana.whitfield")])
def test_every_approver_permission_waits_for_the_analyst_not_only_breaches(db, world, permission, who):
    item = _breach(db, world["borrower"], permission=permission, title="Needs an approver")
    approver = _user(db, who)
    why = workflow.decision_refusal(db, item, user_id=approver.id, user_role=approver.role, decision="no_action")
    assert isinstance(why, PermissionError) and str(why) == words.not_yet_sent_words("Priya Raman") + "."
    route_work_item(db, item, user=world["analyst"], to_user_id=approver.id, view=VIEW)
    assert workflow.decision_refusal(db, item, user_id=approver.id, user_role=approver.role,
                                     decision="no_action") is None


def test_an_analysts_own_item_is_unchanged(db, world):
    item = _breach(db, world["borrower"], permission="decide_work_item", title="Confirm revenue")
    assert workflow.decision_refusal(db, item, user_id=world["analyst"].id, user_role="analyst",
                                     decision="no_action") is None


def test_a_client_with_no_analyst_is_open_to_the_officer_directly_and_says_why(db, client, world, unowned):
    item = _breach(db, unowned)
    db.commit()
    case = build_case(db, item, world["officer"])
    assert all(d["permitted"] for d in case["decisions"]) and case["needs_you"] is True
    assert case["direct_words"] == words.NO_ANALYST_DIRECT
    rows = build_approvals(db, world["officer"])
    assert [r["work_item_id"] for r in rows] == [str(item.id)] and rows[0]["direct_words"] == words.NO_ANALYST_DIRECT
    sign_in(client, "helen.strand")
    r = client.post(f"/api/v1/work-items/{item.id}/decide", json={"decision": "no_action"})
    assert r.status_code == 200, r.text


def test_only_the_clients_analyst_sends_an_unsent_case(db, client, world):
    item = _breach(db, world["borrower"], permission="approve_terms", title="Terms need approval")
    li = _user(db, "li.zhang")  # another approver (credit administration approves terms) the officer could send it to
    with pytest.raises(PermissionError) as refused:
        route_work_item(db, item, user=world["officer"], to_user_id=li.id, view=VIEW)
    assert str(refused.value) == words.only_the_analyst_sends_words("Priya Raman")
    assert build_case(db, item, world["officer"])["may_route"] is False
    assert [p["name"] for p in build_case(db, item, world["analyst"])["route_to"]] == ["Helen Strand", "Li Zhang",
                                                                                      "Omar Haddad"]
    db.commit()
    sign_in(client, "helen.strand")
    assert client.post(f"/api/v1/work-items/{item.id}/route",
                       json={"to": str(li.id), "view": VIEW}).status_code == 403
    # nor can it be assigned around the send
    r = client.post(f"/api/v1/work-items/{item.id}/assign", json={"assigned_to": str(li.id)})
    assert r.status_code == 403 and r.json()["detail"] == words.only_the_analyst_sends_words("Priya Raman")


def test_a_return_does_not_unsend_a_case_and_it_waits_until_re_sent(db, world):
    """The return rule is older than send first; what send first adds: a return does not make the case unsent, so the
    officer is told it was returned (not that the analyst has yet to send it), and only Priya holds it."""
    item = _breach(db, world["borrower"])
    route_work_item(db, item, user=world["analyst"], to_user_id=world["officer"].id, view=VIEW)
    return_work_item(db, item, user=world["officer"], reason="Attach the October bank statement.")
    assert workflow.awaits_sending(db, item) is None
    why = workflow.decision_refusal(db, item, user_id=world["officer"].id, user_role="credit_officer",
                                    decision="no_action")
    assert "returned to Priya Raman" in str(why)
    assert workflow.decision_refusal(db, item, user_id=world["officer"].id, user_role="credit_officer",
                                     decision="no_action") is not None
    assert build_approvals(db, world["officer"]) == []
    route_work_item(db, item, user=world["analyst"], to_user_id=world["officer"].id, view=VIEW)
    assert [r["work_item_id"] for r in build_approvals(db, world["officer"])] == [str(item.id)]


# ---- every list and flag reads the engine ----

def test_an_unsent_breach_is_not_in_approvals_nor_counted_for_the_officer(db, world):
    item = _breach(db, world["borrower"])
    assert build_approvals(db, world["officer"]) == []
    b = build_briefing(db, world["officer"])
    assert b["approvals"] == {"offered": True, "waiting": 0}
    row = next(i for i in b["items"] if i["work_item_id"] == str(item.id))
    assert row["needs_you"] is False and row["state"] == words.not_yet_sent_words("Priya Raman")  # M1: one wording
    case = build_case(db, item, world["officer"])
    assert case["needs_you"] is False and not any(d["permitted"] for d in case["decisions"])
    assert case["may_return"] is False and case["direct_words"] is None
    assert case["state_words"] == words.not_yet_sent_words("Priya Raman")
    thread = _thread_case(db, world["borrower"].id, world["officer"], item)
    assert thread["needs_you"] is False and thread["state_words"] == words.not_yet_sent_words("Priya Raman")


def test_the_analyst_is_told_an_unsent_case_is_hers_to_send(db, world):
    item = _breach(db, world["borrower"])
    case = build_case(db, item, world["analyst"])
    assert case["may_route"] is True and case["needs_you"] is True
    assert case["state_words"] == words.YOURS_TO_SEND
    thread = _thread_case(db, world["borrower"].id, world["analyst"], item)
    assert thread["needs_you"] is True and thread["state_words"] == words.YOURS_TO_SEND
    b = build_briefing(db, world["analyst"])
    row = next(i for i in b["items"] if i["work_item_id"] == str(item.id))
    assert row["needs_you"] is True and row["state"] == words.YOURS_TO_SEND  # batch 3: one casing everywhere (re-review M-b)
    # once sent it is no longer hers: it is with the officer, who now has it in Approvals with the return form
    route_work_item(db, item, user=world["analyst"], to_user_id=world["officer"].id, view=VIEW)
    assert build_case(db, item, world["analyst"])["needs_you"] is False
    officer = build_case(db, item, world["officer"])
    assert officer["may_return"] is True and officer["needs_you"] is True
    assert build_briefing(db, world["officer"])["approvals"] == {"offered": True, "waiting": 1}


# ---- fix round 1, I1: send first is per decision, by the permission the decision needs ----

def test_a_breach_grade_decision_on_an_analysts_item_waits_for_the_send(db, client, world, monkeypatch):
    """A slipped funding round is the analyst's to decide, but reserving rights on it needs `decide_breach`
    (`workflow.DECISION_PERMISSIONS`): the officer may not take that decision until Priya sends the case."""
    monkeypatch.setitem(workflow.DECISION_PERMISSIONS, ("test.routed_case", "reserve_rights"), "decide_breach")
    item = raise_item(db, borrower_id=world["borrower"].id, item_type="test.routed_case", title="Round slipped",
                      severity="high", question="How should the bank respond?",
                      allowed_decisions=["note_and_watch", "reserve_rights"], required_permission="decide_work_item")
    db.commit()
    sign_in(client, "helen.strand")
    r = client.post(f"/api/v1/work-items/{item.id}/decide", json={"decision": "reserve_rights", "reason": "Letter."})
    assert r.status_code == 403 and r.json()["detail"] == words.not_yet_sent_words("Priya Raman") + "."
    offered = {d["id"]: d["permitted"] for d in build_case(db, item, world["officer"])["decisions"]}
    assert offered == {"note_and_watch": True, "reserve_rights": False}
    # the analyst's own decisions stay hers, with no send
    assert workflow.decision_refusal(db, item, user_id=world["analyst"].id, user_role="analyst",
                                     decision="note_and_watch") is None
    route_work_item(db, item, user=world["analyst"], to_user_id=world["officer"].id, view=VIEW)
    db.commit()
    r = client.post(f"/api/v1/work-items/{item.id}/decide", json={"decision": "reserve_rights", "reason": "Letter."})
    assert r.status_code == 200, r.text


# ---- fix round 1, I2: "sent" is fixed when it is sent, and no case is left where nobody can act ----

def _name_analyst(db, borrower, analyst):
    borrower.analyst_id = analyst.id
    db.flush()


def test_a_send_stands_when_the_clients_analyst_changes_and_a_return_goes_to_the_new_analyst(db, world):
    item = _breach(db, world["borrower"], permission="approve_terms", title="Terms need approval")
    li, tomas = _user(db, "li.zhang"), _user(db, "tomas.keller")
    route_work_item(db, item, user=world["analyst"], to_user_id=li.id, view=VIEW)
    _name_analyst(db, world["borrower"], tomas)
    assert workflow.awaits_sending(db, item) is None
    assert workflow.decision_refusal(db, item, user_id=li.id, user_role=li.role, decision="no_action") is None
    assert build_case(db, item, li)["may_return"] is True and build_case(db, item, li)["return_to"] == "Tomas Keller"
    return_work_item(db, item, user=li, reason="Attach the amendment.")
    assert item.assigned_to == tomas.id  # the client's analyst now, not Priya, who no longer holds the client
    assert build_case(db, item, tomas)["may_route"] is True
    route_work_item(db, item, user=tomas, to_user_id=li.id, view="Amendment attached.")
    assert workflow.decision_refusal(db, item, user_id=li.id, user_role=li.role, decision="no_action") is None


def test_a_case_sent_directly_while_the_client_had_no_analyst_stays_decidable_once_one_is_named(db, world, unowned):
    item = _breach(db, unowned, permission="approve_terms", title="Terms need approval")
    li, omar = _user(db, "li.zhang"), _user(db, "omar.haddad")
    route_work_item(db, item, user=li, to_user_id=omar.id, view=VIEW)
    _name_analyst(db, unowned, world["analyst"])
    assert workflow.awaits_sending(db, item) is None
    assert workflow.decision_refusal(db, item, user_id=omar.id, user_role=omar.role, decision="no_action") is None


def test_a_route_recorded_before_send_first_counts_as_sent(db, world):
    """Databases from before 8 Dec 2026 (the hosted v2) hold routes with no send mark, some made by an officer. Such a
    route was the hand-off of its day: the person it went to may decide, as before, so the case is never stuck."""
    from app.core import ledger

    item = _breach(db, world["borrower"], permission="approve_terms", title="Terms need approval")
    li, omar = _user(db, "li.zhang"), _user(db, "omar.haddad")
    item.assigned_to = omar.id
    ledger.record(db, actor_type="user", actor_id=li.id, action=workflow.ROUTED, entity_type="work_item",
                  entity_id=item.id, payload={"borrower_id": item.borrower_id, "assigned_to": omar.id, "view": VIEW})
    db.flush()
    assert workflow.awaits_sending(db, item) is None
    assert workflow.decision_refusal(db, item, user_id=omar.id, user_role=omar.role, decision="no_action") is None


def test_the_clients_analyst_picks_up_an_unsent_case_held_by_someone_else(db, world, unowned):
    """A case assigned (not sent) while its client had no analyst is unsent once an analyst is named: the holder may
    not decide it, so the new analyst may pick it up and send it, or nobody could act."""
    item = _breach(db, unowned)
    item.assigned_to = world["officer"].id
    db.flush()
    _name_analyst(db, unowned, world["analyst"])
    assert workflow.decision_refusal(db, item, user_id=world["officer"].id, user_role="credit_officer",
                                     decision="no_action") is not None
    assert build_case(db, item, world["analyst"])["may_route"] is True
    route_work_item(db, item, user=world["analyst"], to_user_id=world["officer"].id, view=VIEW)
    assert workflow.decision_refusal(db, item, user_id=world["officer"].id, user_role="credit_officer",
                                     decision="no_action") is None


# ---- fix round 2: a case held by someone who no longer holds the client is never stuck ----

def _refused_route(db, item, user, to):
    with pytest.raises((PermissionError, ValueError)):
        with db.begin_nested():
            route_work_item(db, item, user=user, to_user_id=to.id, view=VIEW)


def test_a_case_returned_to_the_analyst_is_taken_over_by_the_new_analyst_after_a_change(db, world):
    """(a) Priya sends, Li returns it to her, then Tomas becomes the client's analyst: Priya no longer holds the client,
    so Tomas takes the case over and sends it on. An approver gains nothing: the client has an analyst."""
    item = _breach(db, world["borrower"], permission="approve_terms", title="Terms need approval")
    li, tomas, helen = _user(db, "li.zhang"), _user(db, "tomas.keller"), world["officer"]
    route_work_item(db, item, user=world["analyst"], to_user_id=li.id, view=VIEW)
    return_work_item(db, item, user=li, reason="Attach the amendment.")
    assert item.assigned_to == world["analyst"].id
    _name_analyst(db, world["borrower"], tomas)
    _refused_route(db, item, world["analyst"], li)  # not her client now
    _refused_route(db, item, helen, li)  # an approver may not take over a client that has an analyst
    assert build_case(db, item, helen)["may_route"] is False
    assert build_case(db, item, tomas)["may_route"] is True
    route_work_item(db, item, user=tomas, to_user_id=li.id, view="Amendment attached.")
    assert workflow.decision_refusal(db, item, user_id=li.id, user_role=li.role, decision="no_action") is None


def test_a_case_returned_after_the_analyst_was_cleared_goes_to_an_approver_directly(db, world):
    """(b) Priya sends, the client's analyst is cleared, then Li returns it: it lands with Priya, who no longer holds the
    client, and the client has nobody to send, so an approver takes it over directly (send first's exception)."""
    item = _breach(db, world["borrower"], permission="approve_terms", title="Terms need approval")
    li, helen = _user(db, "li.zhang"), world["officer"]
    route_work_item(db, item, user=world["analyst"], to_user_id=li.id, view=VIEW)
    world["borrower"].analyst_id = None
    db.flush()
    return_work_item(db, item, user=li, reason="Attach the amendment.")
    _refused_route(db, item, world["analyst"], li)
    assert build_case(db, item, helen)["may_route"] is True
    route_work_item(db, item, user=helen, to_user_id=li.id, view="Amendment checked; back to you.")
    assert workflow.decision_refusal(db, item, user_id=li.id, user_role=li.role, decision="no_action") is None


def test_a_return_of_an_older_unmarked_route_goes_to_the_new_analyst(db, world):
    """(c) A route recorded before send first (no mark) by Priya, then Tomas becomes the analyst, then Li returns it:
    it goes to Tomas, who holds the client now, and he can send it on."""
    from app.core import ledger

    item = _breach(db, world["borrower"], permission="approve_terms", title="Terms need approval")
    li, tomas = _user(db, "li.zhang"), _user(db, "tomas.keller")
    item.assigned_to = li.id
    ledger.record(db, actor_type="user", actor_id=world["analyst"].id, action=workflow.ROUTED, entity_type="work_item",
                  entity_id=item.id, payload={"borrower_id": item.borrower_id, "assigned_to": li.id, "view": VIEW})
    db.flush()
    _name_analyst(db, world["borrower"], tomas)
    assert build_case(db, item, li)["return_to"] == "Tomas Keller"
    return_work_item(db, item, user=li, reason="Attach the amendment.")
    assert item.assigned_to == tomas.id
    route_work_item(db, item, user=tomas, to_user_id=li.id, view="Amendment attached.")
    assert workflow.decision_refusal(db, item, user_id=li.id, user_role=li.role, decision="no_action") is None


def test_an_unsent_case_held_by_a_former_analyst_is_still_sent_only_by_the_new_one(db, world):
    """Taking over never lets an approver make a case count as sent: an unsent case left with Priya after a change of
    analyst is Tomas's to send; an approver can neither take it over nor decide it."""
    item = _breach(db, world["borrower"], permission="approve_terms", title="Terms need approval")
    li, tomas, helen = _user(db, "li.zhang"), _user(db, "tomas.keller"), world["officer"]
    item.assigned_to = world["analyst"].id
    db.flush()
    _name_analyst(db, world["borrower"], tomas)
    _refused_route(db, item, helen, li)
    _refused_route(db, item, li, helen)
    assert workflow.awaits_sending(db, item).id == tomas.id
    route_work_item(db, item, user=tomas, to_user_id=li.id, view=VIEW)
    assert workflow.decision_refusal(db, item, user_id=li.id, user_role=li.role, decision="no_action") is None


# ---- fix round 1, M3: the line under a case one may not decide is served ----

def test_the_line_for_a_case_not_yours_is_served_and_says_yet_when_it_waits_for_the_send(db, world):
    item = _breach(db, world["borrower"])
    officer = build_case(db, item, world["officer"])
    assert officer["not_yours_words"] == words.not_yours_words(words.not_yet_sent_words("Priya Raman"), yet=True)
    assert officer["not_yours_words"].endswith("not yours to decide yet.")
    route_work_item(db, item, user=world["analyst"], to_user_id=world["officer"].id, view=VIEW)
    admin = build_case(db, item, world["admin"])
    assert admin["not_yours_words"] == "With Helen Strand. This case is not yours to decide."
