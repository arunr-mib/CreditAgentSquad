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
    assert r.status_code == 409 and r.json()["detail"] == words.only_the_analyst_sends_words("Priya Raman")


def test_a_returned_case_waits_again_until_it_is_re_sent(db, world):
    item = _breach(db, world["borrower"])
    route_work_item(db, item, user=world["analyst"], to_user_id=world["officer"].id, view=VIEW)
    return_work_item(db, item, user=world["officer"], reason="Attach the October bank statement.")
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
    assert row["needs_you"] is False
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
    assert row["needs_you"] is True and row["state"] == words.YOURS_TO_SEND.lower()
    # once sent it is no longer hers: it is with the officer, who now has it in Approvals with the return form
    route_work_item(db, item, user=world["analyst"], to_user_id=world["officer"].id, view=VIEW)
    assert build_case(db, item, world["analyst"])["needs_you"] is False
    officer = build_case(db, item, world["officer"])
    assert officer["may_return"] is True and officer["needs_you"] is True
    assert build_briefing(db, world["officer"])["approvals"] == {"offered": True, "waiting": 1}
