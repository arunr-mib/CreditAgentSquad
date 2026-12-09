"""Oversight as people read it. The evaluation scorecard: a share (accuracy, a rate, precision, recall, the share of
cycles needing no person) is a percentage; anything else is a count. Converted here with Decimals, so the browser does
no arithmetic on a figure; an unmeasured metric stays null. Agent runs and agents carry their words from the one
source (`app.squad.words`); the browser builds no names."""
from decimal import Decimal
from typing import Any

from app.squad.words import (
    agent_words,
    guardrail_note_out,
    guardrail_note_words,
    run_status_words,
    task_words,
)

OVERSIGHT_ROLES = frozenset({"admin", "credit_review", "credit_admin"})  # the one copy; the browser is told
SHARE_MARKERS = ("accuracy", "rate", "precision", "recall", "needing_no_person", "to_need_no_person")


# The evaluation's measures by name (evals/scorecard.py `metrics`). A measure no table names is left off the screen:
# its key is never printed with its separators replaced (final fix round).
EVALUATION_WORDS = {
    "extraction_accuracy": "Extraction accuracy", "extraction_facts_expected": "Facts expected",
    "extraction_facts_correct": "Facts read correctly", "extraction_abstain_rate": "Extraction abstain rate",
    "cycles_needing_no_person": "Cycles needing no person",
    "cycles_expected_to_need_no_person": "Cycles the book expects to need no person",
    "exception_precision": "Exception precision", "exception_recall": "Exception recall",
    "covenant_outcome_accuracy": "Covenant outcome accuracy", "covenant_abstain_rate": "Covenant abstain rate",
    "cycles_run": "Cycles run", "cycles_closed": "Cycles closed",
    "cycles_reaching_signals": "Cycles reaching the signals stage", "disagreements": "Other disagreements with the truth",
    "input_tokens": "Model tokens in", "output_tokens": "Model tokens out",
}


def _label(key: str) -> str | None:
    return EVALUATION_WORDS.get(key)


def evaluation_rows(metrics: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for key, value in metrics.items():
        if _label(key) is None:
            continue
        share = any(m in key for m in SHARE_MARKERS)
        if value is None or isinstance(value, (dict, list, bool)):
            shown = None
        elif share:
            shown = format((Decimal(str(value)) * 100).normalize(), "f")
        else:
            shown = format(Decimal(str(value)).normalize(), "f")
        rows.append({"key": key, "label": _label(key), "value": shown, "unit": "pct" if share else "count"})
    return rows


def run_words(run: dict[str, Any]) -> dict[str, Any]:
    """A run's row with the words for its agent, task, outcome and each guardrail note."""
    return {**run, "agent_label": agent_words(run["agent_name"]), "task_label": task_words(run["task"]),
            "status_label": run_status_words(run["status"]),
            "guardrail_notes": [{**guardrail_note_out(n), "words": guardrail_note_words(n)}
                                for n in run.get("guardrail_notes") or []]}
