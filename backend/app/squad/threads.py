"""A client's thread: the record, mapped to the message types the conversation shows (spec 6).
Nothing here is stored; the thread is rebuilt on every read so it cannot drift from the ledger."""
import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.serialize import plain
from app.core.ledger import LedgerEvent
from app.domain.agents import AgentRun
from app.domain.credit import Borrower
from app.domain.documents import Document
from app.domain.monitoring import WorkItem
from app.domain.org import User
from app.domain.work_items import offered
from app.squad import rules
from app.squad.portfolio import lessons_for
from app.squad.words import (
    YOURS_TO_SEND,
    agent_words,
    decision_words,
    document_type_words,
    question_choice,
    subject_words,
)

RANK = {"arrivals": 0, "document": 0, "held": 0, "report": 1, "case": 2, "ask": 2, "draft": 3, "qa": 4,
        "handoff": 5, "returned": 5, "attached": 5, "decision": 6}
REPORT_TEXT_KEYS = ("narrative", "summary", "explanation")  # an agent's written output, with {{fact:…}} references


EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def _sort_key(m: dict[str, Any]) -> tuple[datetime, int, int, str]:
    """Order by the second, then by how a case unfolds, then by ledger sequence (one transaction writes many
    events in the same second: lesson latest-means-a-sequence-not-a-timestamp)."""
    try:
        ts = datetime.fromisoformat(m["ts"]).replace(microsecond=0)
    except (KeyError, TypeError, ValueError):
        ts = EPOCH
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=UTC)
    return ts, RANK[m["type"]], int(m.get("seq") or 0), m["id"]


def _names(db: Session) -> dict[str, str]:
    return {str(u.id): u.name for u in db.execute(select(User)).scalars()}


def _iso(value: datetime | None) -> str:
    return value.isoformat() if value else ""


def _events(db: Session, action_prefix: str, ids: list[str] | None = None, entity_type: str | None = None,
            borrower_id: str | None = None):
    query = select(LedgerEvent).where(LedgerEvent.action.like(action_prefix + "%")).order_by(LedgerEvent.seq)
    if borrower_id is not None:
        query = query.where(LedgerEvent.payload["borrower_id"].astext == borrower_id)
    if ids is not None:
        query = query.where(LedgerEvent.entity_id.in_(ids or ["-"]))
    if entity_type:
        query = query.where(LedgerEvent.entity_type == entity_type)
    return db.execute(query).scalars().all()


def drafts_messages(db: Session, borrower_id: uuid.UUID, names: dict[str, str],
                    viewer: User | None = None) -> list[dict[str, Any]]:
    from app.squad.drafts import drafts_for, write_refusal

    # the engine's own answer, so the screen cannot offer a Send the server would refuse
    refused = write_refusal(db, borrower_id, viewer)
    return [{**d, "id": f"draft:{d['draft_id']}", "type": "draft", "ts": d["created_at"],
             "may_write": refused is None, "write_refusal": str(refused) if refused else None}
            for d in drafts_for(db, borrower_id)]


def _group_arrivals(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Documents for one period become one message ("3 documents arrived for October 2026"). A lone document, a held
    one, or one with no period stays on its own. The group sits where its last document arrived."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for m in messages:
        if m["type"] == "document" and m.get("period_end"):
            groups.setdefault(m["period_end"][:7], []).append(m)
    grouped = {k: v for k, v in groups.items() if len(v) > 1}
    out = [m for m in messages if not (m["type"] == "document" and (m.get("period_end") or "")[:7] in grouped)]
    for key, docs in grouped.items():
        label = date.fromisoformat(docs[0]["period_end"]).strftime("%B %Y")
        out.append({"id": f"arrivals:{key}", "type": "arrivals", "ts": max(d["ts"] for d in docs),
                    "title": f"{len(docs)} documents arrived for {label}", "period_end": docs[0]["period_end"],
                    "documents": sorted(docs, key=lambda d: d["title"])})
    return out


def _opening(messages: list[dict[str, Any]]) -> str | None:
    """Where a person starts reading: the first thing still open (a case or ask, an unsent draft); else the newest
    arrivals or document; else the last message."""
    for m in messages:
        if (m["type"] in ("case", "ask") and m.get("status") == "open") or (
                m["type"] == "draft" and m.get("status") == "draft"):
            return m["id"]
    for m in reversed(messages):
        if m["type"] in ("arrivals", "document", "held"):
            return m["id"]
    return messages[-1]["id"] if messages else None


SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def _month_of(m: dict[str, Any]) -> str:
    """The month a message belongs to, "2024-09": a document by the day the client sent it (its own record; a seeded
    or uploaded book puts every file on record at once), a group of arrivals by the last of those days, anything else
    by its own instant. Two clocks meet here on purpose: a document's day is the book's (the client's own record),
    while a case, a question, a draft or a decision falls in the month it happened on the wall clock, the ledger's
    time. So under a demo clock moved forward, cases raised by a run land in the real month."""
    if m["type"] == "document" and m.get("received_date"):
        return str(m["received_date"])[:7]
    if m["type"] == "arrivals":
        days = [str(d["received_date"]) for d in m["documents"] if d.get("received_date")]
        if days:
            return max(days)[:7]
    return (m.get("ts") or "")[:7] or "0000-00"


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _month_summary(messages: list[dict[str, Any]]) -> str:
    """What a folded month holds, counted: "4 documents arrived · 1 case raised"."""
    docs = sum(len(m["documents"]) if m["type"] == "arrivals" else 1
               for m in messages if m["type"] in ("arrivals", "document", "held"))
    cases = sum(1 for m in messages if m["type"] == "case")
    asks = sum(1 for m in messages if m["type"] == "ask")
    decisions = sum(1 for m in messages if m["type"] == "decision")
    reports = sum(1 for m in messages if m["type"] == "report")
    drafts = sum(1 for m in messages if m["type"] == "draft")
    questions = sum(1 for m in messages if m["type"] == "qa")
    parts = [_plural(docs, "document arrived", "documents arrived") if docs else "",
             _plural(cases, "case raised", "cases raised") if cases else "",
             _plural(asks, "question from Squad", "questions from Squad") if asks else "",
             _plural(reports, "report from Squad", "reports from Squad") if reports else "",
             _plural(drafts, "draft", "drafts") if drafts else "",
             _plural(decisions, "decision recorded", "decisions recorded") if decisions else "",
             _plural(questions, "question asked", "questions asked") if questions else ""]
    words = " · ".join(p for p in parts if p)
    return words or _plural(len(messages), "entry", "entries")


def _months(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """History folded by month (owner, 8 Dec 2026): one line per month, in the thread's order; only the newest month
    opens on arrival."""
    keys = sorted(dict.fromkeys(m["month"] for m in messages))
    out = []
    for key in keys:
        held = [m for m in messages if m["month"] == key]
        try:
            label = date.fromisoformat(f"{key}-01").strftime("%B %Y")
        except ValueError:
            label = "Undated"
        out.append({"month": key, "label": label, "summary": _month_summary(held), "count": len(held),
                    "expanded": key == keys[-1]})
    return out


def _open_strip(db: Session, messages: list[dict[str, Any]], items: dict[str, WorkItem], borrower: Borrower,
                viewer: User | None) -> list[dict[str, Any]]:
    """"Open on this client" (owner, 8 Dec 2026): one line per open case or question and per unsent draft, most serious
    first. Whether it needs the viewer is the engine's flag (`rules.needs`, the draft's `may_write`), never a second rule."""
    rows = []
    for order, m in enumerate(messages):
        if m["type"] in ("case", "ask") and m.get("status") == "open":
            item = items[m["work_item_id"]]
            if m["needs_you"] and viewer is not None:
                state = (YOURS_TO_SEND if rules.yours_to_send(viewer, item)
                         else "Returned to you" if rules.awaits_reroute(viewer, item)
                         else "Squad asks" if m["type"] == "ask" else "Needs your call")
            else:
                state = m["state_words"] or "Open"
            rows.append({"message_id": m["id"], "work_item_id": m["work_item_id"], "kind": m["type"],
                         "title": subject_words(m["title"], borrower.name), "severity": item.severity,
                         "needs_you": bool(m["needs_you"]), "state": state, "month": m["month"], "_order": order})
        elif m["type"] == "draft" and m.get("status") == "draft":
            rows.append({"message_id": m["id"], "work_item_id": m.get("work_item_id"), "kind": "draft",
                         "title": f"Draft to {m['to']}: {m['subject']}", "severity": None,
                         "needs_you": bool(m.get("may_write")), "state": "Not sent", "month": m["month"],
                         "created_by_kind": m.get("created_by_kind"), "_order": order})
    rows.sort(key=lambda r: (SEVERITY_RANK.get(r["severity"] or "", 4), r["_order"]))
    for r in rows:
        r.pop("_order")
    return rows


def build_thread(db: Session, borrower_id: uuid.UUID, viewer: User | None = None) -> dict[str, Any]:
    borrower = db.get(Borrower, borrower_id)
    if borrower is None:
        raise LookupError("borrower not found")
    names = _names(db)
    bid = str(borrower_id)
    messages: list[dict[str, Any]] = []

    docs = db.execute(select(Document).where(Document.borrower_id == borrower_id)).scalars().all()
    aside = {e.entity_id: e for e in _events(db, "document.set_aside", [str(d.id) for d in docs])}
    for d in docs:
        base = {"id": f"doc:{d.id}", "ts": _iso(d.created_at), "document_id": str(d.id), "title": d.title}
        if d.status == "rejected":
            event = aside.get(str(d.id))
            messages.append({**base, "type": "held", "reason": (event.payload or {}).get("reason", "") if event else ""})
        else:
            messages.append({**base, "type": "document", "doc_type": d.doc_type,
                             "doc_type_words": document_type_words(d.doc_type), "pages": d.page_count,
                             "period_end": plain(d.period_end), "received_date": plain(d.received_date)})

    items = db.execute(select(WorkItem).where(WorkItem.borrower_id == borrower_id)).scalars().all()
    lessons = lessons_for(db, borrower_id, names={u.id: u.name for u in db.execute(select(User)).scalars()})
    question_ids = {str(i.id) for i in items if i.item_type == "question"}  # their answer is the ask's choice
    item_ids = [str(i.id) for i in items]
    for i in items:
        needs_you = viewer is not None and rules.needs(viewer, i, borrower)
        words = rules.state_words(i, names, borrower, viewer) if i.status == "open" else ""
        if i.item_type == "question":
            options = (i.evidence or {}).get("options", [])
            messages.append({"id": f"ask:{i.id}", "type": "ask", "ts": _iso(i.created_at), "work_item_id": str(i.id),
                             "title": i.title, "question": i.question, "options": options, "status": i.status,
                             "choice": question_choice(i.evidence, i.decision),
                             "chosen_by": names.get(str(i.decided_by)) if i.decided_by else None,
                             "needs_you": needs_you, "state_words": words,
                             "habits": [{"id": h["id"], "text": h["text"], "by": h["by"], "at": h["at"]}
                                        for h in lessons if h["topic"] == (i.evidence or {}).get("topic")
                                        and h["work_item_id"] != str(i.id)
                                        and datetime.fromisoformat(h["at"]) <= i.created_at]})
        else:
            messages.append({"id": f"case:{i.id}", "type": "case", "ts": _iso(i.created_at), "work_item_id": str(i.id),
                             "item_type": i.item_type, "title": i.title,
                             "subject": subject_words(i.title, borrower.name), "question": i.question,
                             "severity": i.severity, "status": i.status,
                             "allowed_decisions": offered(i.item_type, i.allowed_decisions),
                             "needs_you": needs_you, "state_words": words,
                             # send first: the capsule says the case is hers to send, not to decide
                             "needs_words": YOURS_TO_SEND if viewer is not None and rules.yours_to_send(viewer, i)
                             else None})

    for e in _events(db, "work_item.decided", item_ids):
        if e.entity_id in question_ids:
            continue
        p = e.payload or {}
        messages.append({"id": f"decision:{e.seq}", "type": "decision", "seq": e.seq, "ts": _iso(e.ts),
                         "work_item_id": e.entity_id, "decision": p.get("decision"),
                         "decision_words": decision_words(p.get("decision")), "reason": p.get("reason", ""),
                         "by": names.get(e.actor_id, e.actor_id), "by_id": e.actor_id})
    for e in [*_events(db, "work_item.assigned", item_ids), *_events(db, "work_item.routed", item_ids)]:
        p = e.payload or {}
        to = p.get("assigned_to")
        messages.append({"id": f"handoff:{e.seq}", "type": "handoff", "seq": e.seq, "ts": _iso(e.ts),
                         "work_item_id": e.entity_id, "assigned_to": names.get(str(to)) if to else None,
                         "assigned_to_id": to, "by": names.get(e.actor_id, e.actor_id), "view": p.get("view")})
    for e in _events(db, "work_item.returned", item_ids):
        p = e.payload or {}
        to = p.get("returned_to")
        messages.append({"id": f"returned:{e.seq}", "type": "returned", "seq": e.seq, "ts": _iso(e.ts),
                         "work_item_id": e.entity_id, "reason": p.get("reason", ""),
                         "by": names.get(e.actor_id, e.actor_id), "to": names.get(str(to)) if to else None})
    titles = {str(d.id): d.title for d in docs}
    for e in _events(db, "work_item.evidence_attached", item_ids):
        p = e.payload or {}
        messages.append({"id": f"attached:{e.seq}", "type": "attached", "seq": e.seq, "ts": _iso(e.ts),
                         "work_item_id": e.entity_id, "document_id": p.get("document_id"),
                         "title": titles.get(str(p.get("document_id")), "A document"), "note": p.get("note", ""),
                         "by": "Squad" if e.actor_type != "user" else names.get(e.actor_id, e.actor_id),
                         "by_kind": "user" if e.actor_type == "user" else "squad"})

    for run in db.execute(select(AgentRun).where(AgentRun.borrower_id == borrower_id, AgentRun.status == "completed",
                                                 AgentRun.agent_name != "copilot")).scalars():
        out = run.output or {}
        text = next((out[k] for k in REPORT_TEXT_KEYS if isinstance(out.get(k), str) and out[k].strip()), None)
        if text:
            messages.append({"id": f"run:{run.id}", "type": "report", "ts": _iso(run.finished_at or run.created_at),
                             "agent_name": run.agent_name, "agent_label": agent_words(run.agent_name), "task": run.task,
                             "text": text, "run_id": str(run.id)})

    for e in _events(db, "copilot.asked", borrower_id=bid):
        p = e.payload or {}
        messages.append({"id": f"qa:{e.seq}", "type": "qa", "ts": _iso(e.ts), "question": p.get("question", ""),
                         "answer": p.get("answer_with_references", ""), "fact_ids": p.get("fact_ids", []),
                         "citations": p.get("citations", []), "status": p.get("status", "answered"),
                         "run_id": e.entity_id, "asked_by": names.get(e.actor_id, e.actor_id)})

    messages += drafts_messages(db, borrower_id, names, viewer)
    messages = _group_arrivals(messages)
    # Ledger instants are whole seconds while rows carry microseconds, so order by the second and then by
    # how a case unfolds (documents in, then the case, then who it was handed to, then the decision).
    messages.sort(key=_sort_key)
    for m in messages:
        m["month"] = _month_of(m)
    head = db.execute(select(func.coalesce(func.max(LedgerEvent.seq), 0))).scalar_one()
    return {"borrower": {"id": bid, "code": borrower.code, "name": borrower.name, "template_id": borrower.template_id},
            "head_seq": int(head), "opening_id": _opening(messages), "messages": messages,
            "open": _open_strip(db, messages, {str(i.id): i for i in items}, borrower, viewer),
            "months": _months(messages)}
