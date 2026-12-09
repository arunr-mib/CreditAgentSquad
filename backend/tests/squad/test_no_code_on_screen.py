"""No code reaches a Squad screen, raw or tidied (final fix round, 9 Dec 2026).

The rule: every label a screen shows is named by the server from an explicit table of words; when nothing names a code,
that part is left out or a neutral served phrase stands in. It is never printed raw, and never printed with its
underscores or dots replaced, title-cased or not.

Two kinds of test:
- completeness: each table of words covers every code the code base can produce, read from the source itself (the
  guardrail checks and actions, the ledger actions, the agents' tasks and tools, the signal rules, the metrics);
- a walk of the seeded book: every client's History, the oversight ledger, every case's trail, the signals, every fact
  label and every system-of-record connector, checked against a detector built from the known codes.
"""
import ast
import os
import re
from collections.abc import Iterable
from pathlib import Path

import pytest
from app.squad import words as W

APP = Path(__file__).resolve().parents[2] / "app"
REPO = Path(__file__).resolve().parents[3]


# ── the detector ─────────────────────────────────────────────────────────────

_RAW = re.compile(r"\b[a-z][a-z0-9]*(?:[_.@][a-z0-9]+)+\b")  # a code as stored: equity_round, cov.x.value, terms@2
_NOT_CODE = re.compile(r"\S+@\S+\.example|\S+\.(?:pdf|xlsx|xls|csv|png|jpe?g|txt)\b", re.IGNORECASE)  # emails, files
_KEY_THEN_VALUE = re.compile(r"^(?:kind|status|type|role|severity|source|state|result) [a-z]")  # "kind equity round"
# Codes that are abbreviations, never words: a screen spells them out or prints them in capitals ("MRR report")
_ABBREVIATIONS = ("rml", "dso", "dio", "dpo", "fccr", "dscr", "tnw", "ebitda", "yoy", "ttm", "t3m", "cov", "cert",
                  "sys", "vc", "saas", "mrr", "arr", "bb")
_ABBREVIATED = re.compile(r"\b(?:" + "|".join(a for a in _ABBREVIATIONS) + "|"
                          + "|".join(a.capitalize() for a in _ABBREVIATIONS) + r")\b")


def tidy(code: str) -> str:
    """The forms a tidied code takes: separators replaced, any case (compared lower-cased)."""
    return " ".join(p for p in re.split(r"[_.\-@]+", code) if p).lower()


def _table_values(value: object) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _table_values(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _table_values(v)


def _table_keys(value: object) -> Iterable[str]:
    if isinstance(value, dict):
        for k, v in value.items():
            if isinstance(k, str):
                yield k
            yield from _table_keys(v)


def served_words() -> set[str]:
    """Every word a table serves, lower-cased: a part that is one of these was named, not tidied."""
    from app.api.fact_labels import SYSTEM_LABELS
    from app.publishing.content import BB_LABELS, SIGNAL_LABELS
    from app.squad.oversight import EVALUATION_WORDS
    tables = [getattr(W, n) for n in dir(W) if n.isupper() and isinstance(getattr(W, n), dict)]
    tables += [W._PAST, SIGNAL_LABELS, SYSTEM_LABELS, BB_LABELS, EVALUATION_WORDS]
    out = {v.lower() for t in tables for v in _table_values(t)}
    return out | {v.lower() for v in (W.AGENT_UNKNOWN, W.LEDGER_FAMILY_UNKNOWN, W.FIGURE_UNNAMED, W.GUARDRAIL_CHECK_UNKNOWN)}


def table_codes() -> set[str]:
    from app.publishing.content import SIGNAL_LABELS
    tables = [getattr(W, n) for n in dir(W) if n.isupper() and isinstance(getattr(W, n), dict)]
    return {k for t in [*tables, W._PAST, SIGNAL_LABELS] for k in _table_keys(t)}


class Detector:
    def __init__(self, codes: Iterable[str], served: set[str], free_text: Iterable[str] = ()) -> None:
        self.served = served
        # text a person or a sender wrote (a case title, a document's title): it is theirs, not a label the server
        # names, so it is taken out before the checks; longest first so a title is not cut by one inside it
        self.free_text = sorted({t for t in free_text if t and len(t) > 3}, key=len, reverse=True)
        forms = {tidy(c) for c in codes if c and re.search(r"[a-z]", c)}
        self.single = {f for f in forms if " " not in f and f not in served}
        multi = {f for f in forms if " " in f and f not in served}
        # a tidied code inside a served phrase is that phrase, not a code ("Core loan accounting system")
        self.multi = {f: [s for s in served if f in s] for f in multi}

    def problems(self, label: str | None) -> list[str]:
        if not label:
            return []
        found = []
        text = label
        for written in self.free_text:
            text = text.replace(written, " ")
        text = _NOT_CODE.sub(" ", text)
        raw = _RAW.search(text)
        if raw:
            found.append(f"raw code {raw.group(0)!r}")
        if _ABBREVIATED.search(text):
            found.append(f"abbreviation {_ABBREVIATED.search(text).group(0)!r}")
        lower = text.lower()
        for part in (p.strip(" “”\"'().:,;").lower() for p in text.split(" · ")):
            if part in self.single or part in self.multi:
                found.append(f"tidied code {part!r}")
            if _KEY_THEN_VALUE.match(part):
                found.append(f"key and value {part!r}")
        # a long sentence is prose: "the capitalised software figure" there is English, not a tidied key. Its raw codes
        # and abbreviations are still caught above; a short label ("Ran spread statements.") is still checked here
        prose = len(text.split()) >= 10 and text.rstrip().endswith((".", "?"))
        for form, inside in self.multi.items():
            if not prose and form in lower and not any(s in lower for s in inside):
                found.append(f"tidied code {form!r}")
        return found


def _detector(extra: Iterable[str] = (), served: Iterable[str] = (), free_text: Iterable[str] = ()) -> Detector:
    return Detector([*table_codes(), *extra], served_words() | {s.lower() for s in served}, free_text)


def test_the_detector_catches_every_form_the_final_review_found():
    from app.calc import metrics as lib
    d = _detector(["equity_round", "demo_reminder", "covenant.min_unrestricted_cash", "spread_statements",
                   "core_loan_accounting", "figure_untraceable", "covenant_cushion_falling", "odd_family", *lib.METRICS,
                   "rml"])
    for shown in ("Applied covenant.min_unrestricted_cash to the two stored figures it reads each quarter.",
                  "kind demo reminder", "kind equity round", "Applied covenant.min_unrestricted_cash to 2 stored figures.",
                  "Ran spread statements.", "Rml", "Dso", "System: core loan accounting", "figure untraceable · dropped",
                  "Covenant cushion falling", "Odd family: thing", "Drafts: created · kind demo reminder"):
        assert d.problems(shown), shown
    for fine in ("Equity round", "Reminder email, for the demonstration", "Minimum Unrestricted Cash",
                 "Core loan accounting system", "Runway", "MRR report", "Receivable days", "Funding events: slipped",
                 "priya.raman@bankofstoic.example, credit analyst", "credit-agreement.pdf",
                 "Calculated Minimum Unrestricted Cash, as the terms define it, from 2 stored figures.",
                 "Cindrel Tech: the capitalised software figure may be the balance rather than the month's spending."):
        assert not d.problems(fine), (fine, d.problems(fine))


# ── completeness, read from the source ──────────────────────────────────────

def _trees(folder: Path) -> Iterable[tuple[Path, ast.Module]]:
    for path in sorted(folder.rglob("*.py")):
        yield path, ast.parse(path.read_text())


def _lit(node: ast.AST) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _notes_in_source() -> tuple[set[str], set[str], set[str]]:
    """The layer, check and action of every guardrail note the agents and guardrails write with literals."""
    layers: set[str] = set()
    checks: set[str] = set()
    actions: set[str] = set()
    for _, tree in [*_trees(APP / "agents"), *_trees(APP / "guardrails")]:
        for node in ast.walk(tree):
            if isinstance(node, ast.Dict):
                keys = [_lit(k) if k is not None else None for k in node.keys]
                if "check" in keys and "action" in keys:
                    for key, value in zip(keys, node.values, strict=True):
                        if key in ("layer", "check", "action") and _lit(value):
                            {"layer": layers, "check": checks, "action": actions}[key].add(_lit(value))
            if isinstance(node, ast.Call):
                name = getattr(node.func, "id", None) or getattr(node.func, "attr", "")
                args = list(node.args)
                if name in ("Note", "_note"):
                    if name == "_note" and len(args) == 5:
                        args = args[1:]
                    for bucket, arg in zip((layers, checks, actions), args[:3], strict=False):
                        if _lit(arg):
                            bucket.add(_lit(arg))
                if name in ("drop", "refuse") and args and _lit(args[0]):
                    checks.add(_lit(args[0]))
    return layers, checks, actions


def test_every_guardrail_check_action_and_layer_the_code_writes_has_words():
    from app.agents import copilot, terms_agent
    layers, checks, actions = _notes_in_source()
    # checks named at run time: a run's outcome reason or status, the copilot's and the terms reader's reasons
    checks |= set(copilot._MISSING) | set(terms_agent._REASONS) | {"no_answer", "error", "refusal", "max_tokens",
                                                                   "step_cap", "schema", *W.RUN_STATUS_WORDS}
    assert checks and actions and layers
    assert checks <= set(W.GUARDRAIL_CHECK_WORDS), sorted(checks - set(W.GUARDRAIL_CHECK_WORDS))
    assert actions <= set(W.GUARDRAIL_ACTION_WORDS), sorted(actions - set(W.GUARDRAIL_ACTION_WORDS))
    assert layers <= set(W.GUARDRAIL_LAYER_WORDS), sorted(layers - set(W.GUARDRAIL_LAYER_WORDS))
    assert W.guardrail_note_words({"check": "never_heard_of", "action": "whatever"}) == "A check ran"
    assert W.guardrail_note_words({"check": "figure_untraceable", "action": "dropped"}) \
        == "A figure did not trace to a stored fact · Left out"


def _module_strings(tree: ast.Module) -> dict[str, list[str]]:
    """Module-level names bound to strings (`ROUTED = "work_item.routed"`, `A, B = "x.y", "x.z"`)."""
    out: dict[str, list[str]] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and _lit(node.value):
                out[target.id] = [_lit(node.value)]
            if isinstance(target, ast.Tuple) and isinstance(node.value, ast.Tuple):
                for t, v in zip(target.elts, node.value.elts, strict=False):
                    if isinstance(t, ast.Name) and _lit(v):
                        out[t.id] = [_lit(v)]
    return out


def _ledger_actions_in_source() -> set[str]:
    trees = list(_trees(APP))
    names: dict[str, list[str]] = {}
    for _, tree in trees:
        for k, v in _module_strings(tree).items():
            names.setdefault(k, []).extend(v)
    found: set[str] = set()

    def resolve(node: ast.AST) -> list[str]:
        if _lit(node):
            return [_lit(node)]
        if isinstance(node, ast.IfExp):
            return resolve(node.body) + resolve(node.orelse)
        if isinstance(node, ast.Name):
            return names.get(node.id, [f"<unresolved {node.id}>"])
        if isinstance(node, ast.JoinedStr):  # f"agent.run_{status}": every status a run can end in
            head = "".join(v.value for v in node.values if isinstance(v, ast.Constant))
            return [head + s for s in W.RUN_STATUS_WORDS if s != "running"] + ([head + "started"] if "run_" in head else [])
        return [f"<unresolved {ast.unparse(node)}>"]

    for _, tree in trees:
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "record":
                for kw in node.keywords:
                    if kw.arg == "action":
                        found.update(resolve(kw.value))
    return found


def test_every_ledger_action_the_code_records_has_words():
    actions = _ledger_actions_in_source()
    assert "work_item.decided" in actions and "agent.run_completed" in actions and "auth.signed_in" in actions
    assert actions <= set(W.LEDGER_ACTION_WORDS), sorted(actions - set(W.LEDGER_ACTION_WORDS))
    families = {a.partition(".")[0] for a in actions}
    assert families <= set(W.LEDGER_FAMILY_WORDS), sorted(families - set(W.LEDGER_FAMILY_WORDS))


def test_every_agent_task_and_tool_has_words():
    tasks, tools, agents = set(), set(), set()
    for _, tree in _trees(APP / "agents"):
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = getattr(node.func, "id", None) or getattr(node.func, "attr", "")
                for kw in node.keywords:
                    if kw.arg == "task" and _lit(kw.value):
                        tasks.add(_lit(kw.value))
                    if name == "AgentSpec" and kw.arg == "name" and _lit(kw.value):
                        agents.add(_lit(kw.value))
                if name == "Tool" and node.args and _lit(node.args[0]):
                    tools.add(_lit(node.args[0]))
    assert len(tasks) >= 9 and len(tools) >= 20 and len(agents) >= 9
    assert tasks <= set(W.TASK_WORDS) and tasks <= set(W.TASK_DONE_WORDS), sorted(tasks - set(W.TASK_WORDS))
    assert tools <= set(W.TOOL_WORDS), sorted(tools - set(W.TOOL_WORDS))
    assert agents <= set(W.AGENT_WORDS), sorted(agents - set(W.AGENT_WORDS))


def test_every_signal_rule_metric_role_stage_and_decision_has_words():
    from app.calc import metrics as lib
    from app.calc import signals as sig
    from app.core.roles import Role
    from app.domain import metrics_service
    from app.publishing.content import SIGNAL_LABELS
    assert {r.id for r in sig.RULES} <= set(SIGNAL_LABELS)
    metric_names = {*lib.METRICS, *lib._VENTURE, *metrics_service.EXTRA, "plan_ratio"}
    assert metric_names <= set(W.METRIC_WORDS), sorted(metric_names - set(W.METRIC_WORDS))
    assert {r.value for r in Role} <= set(W.ROLE_WORDS)
    assert set(W.DECISION_WORDS) <= set(W._PAST), sorted(set(W.DECISION_WORDS) - set(W._PAST))
    assert {"message", "reminder", "demo_reminder", "evidence_request"} <= set(W.DRAFT_KIND_WORDS)


def test_every_connector_and_formula_key_the_code_writes_has_words():
    connectors, formulas = set(), set()
    for _, tree in _trees(APP):
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                for kw in node.keywords:
                    if kw.arg == "connector" and _lit(kw.value):
                        connectors.add(_lit(kw.value))
                    if kw.arg == "formula_key" and _lit(kw.value):
                        formulas.add(_lit(kw.value))
    assert connectors and connectors <= set(W.CONNECTOR_WORDS), sorted(connectors - set(W.CONNECTOR_WORDS))
    assert formulas <= set(W.FORMULA_WORDS), sorted(formulas - set(W.FORMULA_WORDS))


def test_an_unknown_code_is_left_out_everywhere_never_tidied():
    from app.api.fact_labels import _pretty
    assert W.signal_words("brand_new_rule") is None and W.stage_words("brand_new_stage") == ""
    assert W.run_status_words("paused_for_lunch") == "" and W.task_words("brand_new_task") == ""
    assert W.agent_words("brand_new_agent") == "A Squad agent" and W.action_words("brand.new") == "Other events"
    assert _pretty("rml") == "Runway" and _pretty("dso") == "Receivable days" and _pretty("x_y") == "A stored figure"
    shown = W.describe_event("cycle.stage_changed", {"stage": "brand_new", "from": "pending", "to": "done"})
    assert shown == ""
    shown = W.describe_event("borrowing_base.reviewed", {"outcome": "over_advance", "period_end": "2026-07-31"})
    assert shown == "Over-advanced · period ended 31 Jul 2026"
    assert W.describe_event("user.created", {"email": "a@b.example", "role": "brand_new_role"}) == "a@b.example"


# ── the seeded book, walked ─────────────────────────────────────────────────

@pytest.fixture(scope="module")
def book(tmp_path_factory) -> Path:
    import subprocess
    import sys
    out = tmp_path_factory.mktemp("innovation") / "out"
    subprocess.run([sys.executable, "-m", "synthetic.books.innovation.generate", "--out", str(out), "--oracle",
                    str(out.parent / "oracle.csv")], cwd=REPO, check=True, capture_output=True)
    return out


@pytest.fixture(scope="module")
def seeded(engine, book, tmp_path_factory):
    from app.core.config import get_settings
    from app.core.db import get_db
    from app.domain import hooks  # noqa: F401
    from app.main import create_app
    from app.seed_book import seed_book
    from app.seed_users import seed_users
    from app.squad_demo import seed_squad_demo
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import Session

    os.environ["FILE_STORE_DIR"] = str(tmp_path_factory.mktemp("files"))
    get_settings.cache_clear()
    conn = engine.connect()
    outer = conn.begin()
    db = Session(bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False)
    seed_users(db, password="pw")
    seed_book(db, root=book, current="seeded", password="pw")
    seed_squad_demo(db)
    db.flush()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as client:
        assert client.post("/api/v1/auth/login",
                           json={"email": "admin@bankofstoic.example", "password": "pw"}).status_code == 200
        yield db, client
    db.close()
    outer.rollback()
    conn.close()
    os.environ.pop("FILE_STORE_DIR", None)
    get_settings.cache_clear()


def _book_codes(db) -> set[str]:
    """Codes the seeded book holds: fact keys and their parts, covenant ids, item types, ledger actions and every
    identifier-shaped value in a ledger payload, formula keys, connectors, rule ids, stages. (A payload's keys are not
    codes a screen could show: a summary never prints a key, and "file name" or "as of" are plain words.)"""
    from app.core.ledger import LedgerEvent
    from app.domain.facts import CalcRun, Fact
    from app.domain.monitoring import CovenantTest, Signal, WorkItem
    from sqlalchemy import select
    codes: set[str] = set()
    for (key,) in db.execute(select(Fact.key).distinct()).all():
        codes |= {key, *key.split(".")}
    codes |= {c for (c,) in db.execute(select(CovenantTest.covenant_id).distinct()).all()}
    codes |= {c for (c,) in db.execute(select(WorkItem.item_type).distinct()).all()}
    codes |= {c for (c,) in db.execute(select(CalcRun.formula_key).distinct()).all()}
    codes |= {c for (c,) in db.execute(select(Fact.connector).distinct()).all() if c}
    codes |= {c for (c,) in db.execute(select(Signal.rule_id).distinct()).all()}
    for action, payload in db.execute(select(LedgerEvent.action, LedgerEvent.payload)).all():
        codes |= {action, *action.split(".")}
        for value in (payload or {}).values():
            if isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9]*(?:[_.][a-z0-9]+)+", value):
                codes.add(value)
    return codes


# Fields a person writes. Only a person's own event exempts them: code writes "name" (an agent spec's) and "reason" (a
# run's end reason) too, and those must be named like any other label (final re-review N3).
_WRITTEN = ("reason", "note", "question", "comment", "body", "subject", "text")


def _book_served_and_written(db) -> tuple[set[str], set[str]]:
    """The names the book serves beyond the tables (template line labels, the covenants' names from their terms) and the
    text people and senders wrote: documents' titles and file names (the sender's), and the notes and reasons a person
    wrote on their own ledger events. Nothing code writes is exempt, case titles included."""
    from app.calc import template
    from app.core.ledger import LedgerEvent
    from app.domain.documents import Document
    from app.squad.names import SubjectNames
    from sqlalchemy import select
    served = {line.label for line in [*template.ALL_LINE_BY_KEY.values(), *template.EXTRA_LINES.values()]}
    served |= set(SubjectNames(db)._load(None).values())
    written: set[str] = set()  # a case's title is not taken out: code writes most of them, and they are checked
    for title, file_name in db.execute(select(Document.title, Document.file_name)).all():
        written |= {title, file_name}
    people = select(LedgerEvent.payload).where(LedgerEvent.actor_type == "user")
    for (payload,) in db.execute(people).all():
        for key, value in (payload or {}).items():
            if key in _WRITTEN and isinstance(value, str):
                written.add(value)
    return served, {w for w in written if w}


@pytest.mark.slow
def test_no_label_on_any_seeded_screen_is_a_code_raw_or_tidied(seeded):
    from app.api.fact_labels import FactLabels
    from app.domain.credit import Borrower
    from app.domain.facts import Fact
    from app.domain.monitoring import WorkItem
    from sqlalchemy import select
    db, client = seeded
    served, written = _book_served_and_written(db)
    detect = _detector(_book_codes(db), served, written)
    bad: list[tuple[str, str, list[str]]] = []

    def check(where: str, *labels: str | None) -> None:
        for label in labels:
            problems = detect.problems(label)
            if problems:
                bad.append((where, str(label), problems))

    borrowers = list(db.execute(select(Borrower)).scalars())
    assert len(borrowers) >= 20
    seen = 0
    for b in borrowers:  # each client's History, with routine events
        for r in client.get(f"/api/v1/ui/borrowers/{b.id}/timeline?include_routine=true&limit=1000").json():
            check(f"history {b.code} {r['action']}", r["summary"], r["event_label"], r["action_label"], r["actor_label"])
            seen += 1
    before, ledger_rows = None, 0
    while True:  # the whole oversight ledger, page by page
        page = client.get("/api/v1/oversight/ledger", params={"limit": 500, **({"before_seq": before} if before else {})}).json()
        if not page:
            break
        for r in page:
            check(f"ledger {r['action']}", r["summary"], r["action_label"], r["actor_label"])
        ledger_rows += len(page)
        before = page[-1]["seq"]
    items = list(db.execute(select(WorkItem)).scalars())
    trails_with_calc = 0
    for item in items:  # every case's trail
        t = client.get(f"/api/v1/cases/{item.id}/trail").json()
        for s in t["steps"]:
            check(f"trail {item.item_type}", s["who"], s["role_line"], s["text"], s["check"])
        if t["calculation"]:
            trails_with_calc += 1
            check(f"trail calc {item.item_type}", t["calculation"]["label"],
                  *(i["label"] for i in t["calculation"]["inputs"]))
        for c in t["checks"]:
            check(f"trail check {item.item_type}", c["words"], c["action_words"], c["layer_words"])
    for s in client.get("/api/v1/signals?status=all").json():  # signals: the rule in words and its subject
        check(f"signal {s['rule_id']}", W.signal_words(s["rule_id"]) or "", s["subject_label"])
        assert W.signal_words(s["rule_id"]), s["rule_id"]
    labels = FactLabels(db)  # every fact label in the book
    for borrower_id, key in db.execute(select(Fact.borrower_id, Fact.key).distinct()).all():
        check(f"fact {key}", labels.label_key(key, borrower_id))
    system = list(db.execute(select(Fact).where(Fact.kind == "system")).scalars())
    for fact in {f.connector: f for f in system}.values():  # the exposure drawer's system of record
        source = client.get(f"/api/v1/ui/facts/{fact.id}/source").json()["fact"]
        assert source["connector_label"], fact.connector
        check(f"connector {fact.connector}", source["connector_label"])
    tables = client.get("/api/v1/words/labels").json()  # roles, stages, outcomes as served
    check("tables", *tables["roles"].values(), *tables["stages"].values(), *tables["stage_statuses"].values(),
          *(o["label"] for o in tables["covenant_outcomes"].values()))
    # the walk saw the book: every client's history, the ledger, trails with a calculation, a system of record
    assert seen > 1000 and ledger_rows > 10000 and trails_with_calc >= 5 and system
    unique = sorted({f"{w}: {label!r} {p}" for w, label, p in bad})
    assert not unique, f"{len(unique)} distinct labels:\n" + "\n".join(unique[:60])


@pytest.mark.slow
def test_every_analyst_who_must_send_a_case_is_on_the_sign_in_panel(seeded):
    """Send first: a case that needs an approver waits for the client's analyst. Every analyst who holds such a case in
    the seeded book is offered on the sign-in panel, or nobody listed could send it (final review m8: Theo Lindqvist,
    the commercial and industrial clients' analyst, held three critical breaches)."""
    from app.domain import workflow
    from app.domain.credit import Borrower
    from app.domain.monitoring import WorkItem
    from app.domain.org import User
    from sqlalchemy import select
    db, _ = seeded
    panel = set(re.findall(r"email: '([^']+)'", (REPO / "frontend" / "src" / "auth" / "demoUsers.ts").read_text()))
    holders = set()
    for item in db.execute(select(WorkItem).where(WorkItem.status == "open")).scalars():
        borrower = db.get(Borrower, item.borrower_id)
        if borrower.analyst_id and workflow.needs_approver(item):
            holders.add(db.get(User, borrower.analyst_id).email)
    assert "theo.lindqvist@bankofstoic.example" in holders
    assert holders <= panel, sorted(holders - panel)


@pytest.mark.slow
def test_only_what_a_person_or_a_sender_wrote_is_exempt_from_the_check(seeded):
    """Final re-review N3: an agent spec's name and a run's end reason are written by code, so they are checked like any
    label; a note a person wrote on their own event, and a document's title from its sender, are theirs."""
    from app.core import ledger
    from app.domain.documents import Document
    from sqlalchemy import select
    db, _ = seeded
    ledger.record(db, actor_type="system", actor_id="runtime", action="agent_spec.registered", entity_type="agent_spec",
                  entity_id="spec-n3", payload={"name": "brand_new_agent", "version": "1"})
    ledger.record(db, actor_type="agent", actor_id="covenant@1", action="agent.run_failed", entity_type="agent_run",
                  entity_id="run-n3", payload={"task": "investigate", "reason": "brand_new_reason"})
    ledger.record(db, actor_type="user", actor_id="u-n3", action="work_item.decided", entity_type="work_item",
                  entity_id="w-n3", payload={"note": "Spoke to the CFO on Tuesday."})
    db.flush()
    _, written = _book_served_and_written(db)
    assert "brand_new_agent" not in written and "brand_new_reason" not in written
    assert "Spoke to the CFO on Tuesday." in written
    title = db.execute(select(Document.title)).scalars().first()
    assert title in written
