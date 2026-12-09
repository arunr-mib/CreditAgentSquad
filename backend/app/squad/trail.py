"""The work trail under a case ("How I got here"): which specialist did what, and which checks it passed. Every line is
named from the served tables (`squad/words.py`): a task, a run's status, a calculation, a check and what was done about
it. A code no table names is left out; it is never printed, raw or tidied (final fix round, I1)."""
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.api.fact_labels import FactLabels
from app.domain.agents import AgentRun
from app.domain.facts import CalcRun
from app.domain.monitoring import CovenantTest, WorkItem
from app.squad.names import SubjectNames
from app.squad.words import RUN_STATUS_WORDS, TASK_DONE_WORDS, agent_words, guardrail_note_out

ROLE_LINES = {
    "intake": "files incoming documents",
    "spreading": "reads figures from documents",
    "covenant": "tests covenants against the loan terms",
    "terms": "reads the loan agreement",
    "code": "calculation, no AI",
}
ROLE_LINE_UNKNOWN = "works for Squad"
EXACT_ARITHMETIC = "exact arithmetic"
RAN_UNNAMED = "Did its part of the work."
FAILED_STATUSES = frozenset({"failed", "refused", "abstained"})


def _who(agent_name: str) -> str:
    return agent_words(agent_name)


def _check(note: dict[str, Any]) -> dict[str, Any]:
    """A guardrail note in words only: the check and what was done. Its free-text detail is not shown here (it can
    quote what the agent wrote); the run's own record keeps it."""
    out = guardrail_note_out(note)
    return {"words": out["check_words"], "action_words": out["action_words"], "layer_words": out["layer_words"]}


def calculation_sentence(label: str | None, count: int) -> str:
    """"Calculated Minimum Unrestricted Cash, as the terms define it, from 2 stored figures." The count is of the
    stored inputs the calculation read (counted here, so the browser counts nothing)."""
    figures = f"{count} stored figure{'' if count == 1 else 's'}"
    if not label:
        return f"Calculated a result from {figures}."
    # a label with its own clause ("…, as the terms define it") closes it with a comma; a plain name takes none
    return f"Calculated {label}{',' if ',' in label else ''} from {figures}."


def case_trail(db: Session, item: WorkItem) -> dict[str, Any]:
    steps: list[dict[str, Any]] = []
    checks: list[dict[str, Any]] = []
    run = db.get(AgentRun, item.agent_run_id) if item.agent_run_id else None
    if run is not None:
        steps.append({"n": len(steps) + 1, "who": _who(run.agent_name),
                      "role_line": ROLE_LINES.get(run.agent_name.split("@")[0], ROLE_LINE_UNKNOWN),
                      "text": TASK_DONE_WORDS.get(run.task, RAN_UNNAMED),
                      "check": RUN_STATUS_WORDS.get(run.status, ""), "failed": run.status in FAILED_STATUSES,
                      "run_id": str(run.id)})
        checks += [_check(n) for n in (run.guardrail_notes or []) if isinstance(n, dict)]
    checks += [_check(n) for n in (item.guardrail_notes or []) if isinstance(n, dict)]
    calc = None
    calc_id = (item.evidence or {}).get("calc_run_id")
    if not calc_id and (item.evidence or {}).get("covenant_test_id"):
        try:
            test = db.get(CovenantTest, uuid.UUID(str(item.evidence["covenant_test_id"])))
        except ValueError:
            test = None
        calc_id = str(test.calc_run_id) if test and test.calc_run_id else None
    try:
        calc_row = db.get(CalcRun, uuid.UUID(str(calc_id))) if calc_id else None
    except ValueError:
        calc_row = None
    if calc_row is not None:
        label = SubjectNames(db).formula(calc_row.borrower_id, calc_row.formula_key)
        labels = FactLabels(db)
        inputs = [{**i, "label": labels.label_key(str(i["key"]), calc_row.borrower_id) if i.get("key") else None}
                  for i in (calc_row.inputs or []) if isinstance(i, dict)]
        calc = {"id": str(calc_row.id), "formula_key": calc_row.formula_key, "label": label, "inputs": inputs,
                "outputs": calc_row.outputs}
        steps.append({"n": len(steps) + 1, "who": "Code", "role_line": ROLE_LINES["code"],
                      "text": calculation_sentence(label, len(inputs)), "check": EXACT_ARITHMETIC, "failed": False,
                      "run_id": None})
    return {"work_item_id": str(item.id), "steps": steps, "calculation": calc, "checks": checks}
