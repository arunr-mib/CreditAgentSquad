"""What Squad tells the signed-in person on opening: what needs them, most serious first,
and what agents finished overnight. Every count is taken from the list that is returned."""
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.roles import Permission, approves, can
from app.domain import workflow
from app.domain.agents import AgentRun
from app.domain.credit import Borrower
from app.domain.funding import FundingEvent
from app.domain.monitoring import Signal, WorkItem
from app.domain.org import User
from app.domain.terms import ReportingObligation
from app.publishing.content import SIGNAL_LABELS
from app.squad import rules
from app.squad.cases import build_approvals
from app.squad.oversight import OVERSIGHT_ROLES
from app.squad.portfolio import open_work_item_counts
from app.squad.threads import REPORT_TEXT_KEYS
from app.squad.words import (
    FUNDING_KIND_WORDS,
    FUNDING_STATUS_WORDS,
    YOURS_TO_SEND,
    agent_words,
    decision_words,
    document_type_words,
    question_choice,
    subject_words,
)

BREACH_TYPES = frozenset({"covenant.breach", "covenant.reported_breach_unconfirmed", "bb.over_advance"})
KIND_RANK = {"breach": 0, "overdue_report": 1, "signal": 2, "question": 3, "review": 4, "funding": 5, "decided": 6}
SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}
RECENT = timedelta(days=2)
FUNDING_WINDOW_DAYS = 14
OVERNIGHT_LIMIT = 8


WAITING_FOR_YOU = "waiting for you"
LEAD_SEVERITIES = frozenset({"critical", "high"})


def _group(item: dict[str, Any]) -> str:
    """Where a row is listed: "needs_you" is the engine's flag (`rules.needs`, or an overdue report of the client's
    analyst); an open case or report held by someone else is "waiting" (on others); a signal or an expected round is
    "watching"; a recent decision is "decided". No second rule: each follows from the branch the row came from."""
    if item["needs_you"]:
        return "needs_you"
    if item["kind"] == "decided":
        return "decided"
    if item["kind"] in ("signal", "funding"):
        return "watching"
    return "waiting"


def _decided_state(w: WorkItem, who: str) -> str:
    choice = question_choice(w.evidence, w.decision) if w.item_type == "question" else None
    return f"{choice} \u2014 chosen by {who}" if choice else f"{decision_words(w.decision)} by {who}"


def greeting_words(user: User) -> str:
    """"Hello, Priya.": a person by first name. A platform account (the administrator) has no first name to use, so
    it is greeted without one (look audit 50: "Hello, Platform.")."""
    if user.role == "admin":
        return "Hello."
    first = (user.name or "").split(" ")[0]
    return f"Hello, {first}." if first else "Hello."


def _days(n: int) -> str:
    return f"{n} day overdue" if n == 1 else f"{n} days overdue"


def build_briefing(db: Session, user: User) -> dict[str, Any]:
    today = clock.today(db)
    offered = approves(user.role)
    borrowers = {b.id: b for b in db.execute(select(Borrower)).scalars()}
    names = {u.id: u.name for u in db.execute(select(User)).scalars()}
    can_decide = can(user.role, Permission.DECIDE_WORK_ITEM)

    def mine(borrower_id) -> bool:
        """Overdue reports are the client's analyst's to work; others see them listed."""
        return can_decide and rules.is_clients_analyst(user, borrowers[borrower_id])

    def ref(borrower_id) -> dict[str, Any]:
        b = borrowers[borrower_id]
        return {"borrower_id": str(b.id), "borrower_code": b.code, "borrower_name": b.name}

    items: list[dict[str, Any]] = []
    now = datetime.now(UTC)
    open_or_recent = or_(WorkItem.status == "open",
                         and_(WorkItem.status == "decided", WorkItem.decided_at >= now - RECENT))
    for w in db.execute(select(WorkItem).where(open_or_recent)).scalars():
        if w.borrower_id not in borrowers:
            continue
        kind = "question" if w.item_type == "question" else "breach" if w.item_type in BREACH_TYPES else "review"
        base = {**ref(w.borrower_id), "title": w.title, "subject": subject_words(w.title, borrowers[w.borrower_id].name),
                "severity": w.severity, "work_item_id": str(w.id),
                "why": w.question or None, "due_date": w.due_date.isoformat() if w.due_date else None}
        if w.status == "open":
            prepared_by_me = rules.prepared_by(user, w)
            second_person_blocked = rules.second_person_blocked(user, w)
            if rules.yours(user, w, borrowers[w.borrower_id]):
                state = "Squad asks" if kind == "question" else WAITING_FOR_YOU
                items.append({**base, "key": f"item:{w.id}", "kind": kind, "state": state, "needs_you": True,
                              "_due": w.due_date})
            elif rules.awaits_reroute(user, w):
                items.append({**base, "key": f"item:{w.id}", "kind": kind, "state": "Returned to you",
                              "needs_you": True, "_due": w.due_date})
            elif rules.yours_to_send(user, w):  # send first: the client's analyst sends it with her view
                items.append({**base, "key": f"item:{w.id}", "kind": kind, "state": YOURS_TO_SEND,
                              "needs_you": True, "_due": w.due_date})
            elif (rules.holds_permission(user, w) and not second_person_blocked and w.assigned_to is None
                  and borrowers[w.borrower_id].analyst_id is not None):  # the client's analyst's: listed, not counted
                owner = names.get(borrowers[w.borrower_id].analyst_id, "a colleague")
                waits = workflow.awaits_sending(db, w) is not None  # send first: the thread's and case's own words
                state = (rules.state_words(w, {str(k): v for k, v in names.items()}, borrowers[w.borrower_id], user)
                         if waits else f"with {owner}")
                items.append({**base, "key": f"item:{w.id}", "kind": kind, "state": state,
                              "needs_you": False, "_due": w.due_date})
            elif prepared_by_me and (second_person_blocked or (w.assigned_to and w.assigned_to != user.id)):
                who = names.get(w.assigned_to, "a colleague") if w.assigned_to else "a second person"
                items.append({**base, "key": f"item:{w.id}", "kind": kind, "state": f"with {who}",
                              "needs_you": False, "_due": w.due_date})
        else:
            items.append({**base, "key": f"item:{w.id}", "kind": "decided",
                          "state": _decided_state(w, names.get(w.decided_by, "a colleague")),
                          "needs_you": False, "_due": None})

    for ob in db.execute(select(ReportingObligation).where(ReportingObligation.status == "overdue")).scalars():
        if ob.borrower_id in borrowers:
            days = (today - ob.due_date).days
            items.append({**ref(ob.borrower_id), "key": f"overdue:{ob.id}", "kind": "overdue_report",
                          "title": f"{document_type_words(ob.document_type)} for {ob.period_end:%B %Y} is overdue",
                          "state": _days(days), "severity": "medium",
                          "needs_you": mine(ob.borrower_id), "why": None, "due_date": ob.due_date.isoformat(),
                          "work_item_id": None, "_due": ob.due_date})

    # A signal that has an open work item (raised from it, or attached to a chaser) is listed once, as the item.
    raised: set[tuple[Any, str]] = set()
    for w in db.execute(select(WorkItem).where(WorkItem.status == "open")).scalars():
        evidence = w.evidence or {}
        rules_raised = {evidence.get("rule_id")} | {e.get("rule_id") for e in evidence.get("signals", [])}
        raised |= {(w.borrower_id, r) for r in rules_raised if r}
    # Signals are listed, not counted: a signal that needs a decision has a work item, and that item counts.
    signals = [s for s in db.execute(select(Signal).where(Signal.status == "open")).scalars()
               if (s.borrower_id, s.rule_id) not in raised and s.borrower_id in borrowers]
    signals.sort(key=lambda x: (SEVERITY_RANK.get(x.severity, 9), -x.created_at.timestamp()))
    by_client: dict[Any, list[Signal]] = {}
    for s in signals:
        by_client.setdefault(s.borrower_id, []).append(s)
    for bid, rows in by_client.items():
        labels = list(dict.fromkeys(SIGNAL_LABELS.get(s.rule_id, s.rule_id.replace("_", " ")) for s in rows))
        title = f"Signal: {labels[0]}" if len(labels) == 1 else f"Signals: {', '.join(labels)}"
        first, last = min(s.period_end for s in rows), max(s.period_end for s in rows)
        period = f"{last:%B %Y}" if first == last else f"{first:%B %Y} to {last:%B %Y}"
        items.append({**ref(bid), "key": f"signal:{bid}", "kind": "signal", "title": title,
                      "state": f"watching \u00b7 {period}",
                      "severity": rows[0].severity, "needs_you": False, "work_item_id": None, "_due": None,
                      "why": None, "due_date": None})

    horizon = today + timedelta(days=FUNDING_WINDOW_DAYS)
    for f in db.execute(select(FundingEvent).where(FundingEvent.status.in_(("expected", "signed")),
                                                   FundingEvent.expected_close <= horizon)).scalars():
        if f.borrower_id in borrowers:
            items.append({**ref(f.borrower_id), "key": f"funding:{f.id}", "kind": "funding",
                          # m11: the workspace's date style; a kind with no word is "Funding", never its tidied code
                          "title": f"{FUNDING_KIND_WORDS.get(f.kind, 'Funding')} "
                                   f"expected to close {f.expected_close.day} {f.expected_close:%b %Y}",
                          "state": FUNDING_STATUS_WORDS.get(f.status, f.status), "severity": "low", "needs_you": False, "work_item_id": None,
                          "why": None, "due_date": f.expected_close.isoformat(),
                          "_due": f.expected_close})

    # Most serious first; among equals a breach before an overdue report before a signal, then the earlier due date.
    items.sort(key=lambda i: (SEVERITY_RANK.get(i["severity"], 9), KIND_RANK[i["kind"]], i["_due"] or today))
    for i in items:
        i.pop("_due")
        i["group"] = _group(i)
        # the group heading says "waiting for you" once; a row keeps only a state that differs (look audit 02)
        i["row_state"] = None if i["needs_you"] and i["state"] == WAITING_FOR_YOU else i["state"]
    group_counts = {"needs_you": sum(1 for i in items if i["group"] == "needs_you"),
              "waiting": sum(1 for i in items if i["group"] == "waiting"),
              "watching": len({i["borrower_id"] for i in items if i["group"] == "watching"}),
              "decided": sum(1 for i in items if i["group"] == "decided")}
    # The lead card: the most serious thing that needs this person, when it is critical or high (look audit 02).
    lead = next((i["key"] for i in items if i["needs_you"] and i["severity"] in LEAD_SEVERITIES), None)

    overnight = []
    since = now - timedelta(hours=18)
    runs = db.execute(select(AgentRun).where(
        AgentRun.status == "completed", AgentRun.agent_name != "copilot", AgentRun.borrower_id.is_not(None),
        AgentRun.finished_at >= since).order_by(AgentRun.finished_at.desc()).limit(OVERNIGHT_LIMIT * 4)).scalars()
    for run in runs:
        out = run.output or {}
        text = next((out[k] for k in REPORT_TEXT_KEYS if isinstance(out.get(k), str) and out[k].strip()), None)
        if text and run.borrower_id in borrowers:
            overnight.append({"agent_name": run.agent_name, "agent_label": agent_words(run.agent_name), "text": text, "finished_at": run.finished_at.isoformat(),
                              **ref(run.borrower_id)})
        if len(overnight) == OVERNIGHT_LIMIT:
            break

    counts = open_work_item_counts(db)  # the same count the Portfolio's "Open" column shows
    open_clients = sorted(({"borrower_id": str(bid), "code": borrowers[bid].code, "name": borrowers[bid].name, "open": n}
                           for bid, n in counts.items() if bid in borrowers and n > 0), key=lambda c: c["name"])
    return {"as_of": today.isoformat(), "greeting": greeting_words(user), "needs_you": sum(1 for i in items if i["needs_you"]), "items": items,
            "counts": group_counts, "lead": lead,
            "overnight": overnight, "open_clients": open_clients,
            "approvals": {"offered": offered, "waiting": len(build_approvals(db, user)) if offered else 0},
            "oversight": {"offered": user.role in OVERSIGHT_ROLES}}
