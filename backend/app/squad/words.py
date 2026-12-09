"""One mapping from a stored decision to the words people read, past tense, for the briefing and the thread."""
from collections.abc import Callable
from datetime import date
from typing import Any

from app.publishing.content import SIGNAL_LABELS

_PAST = {
    "approve": "approved", "reject": "rejected", "return_for_rework": "returned for rework",
    "acknowledged": "acknowledged", "rating_review_requested": "rating review requested",
    "add_to_watch_list": "added to the watch list", "bank_figures_stand": "kept the bank's figures",
    "borrower_to_resubmit": "asked the borrower to resubmit", "certificate_correct": "confirmed the certificate",
    "board_by_hand": "boarded by hand", "retry": "retried", "chaser_sent": "reminder email sent",
    "extension_granted": "extension granted", "received_elsewhere": "marked received elsewhere",
    "classified_by_hand": "classified by hand", "not_needed": "marked not needed",
    "request_new_document": "requested a new document", "in_thousands": "read as thousands",
    "in_dollars": "read as dollars", "input_provided": "input provided", "not_applicable": "marked not applicable",
    "listing_corrected": "listing corrected", "no_action": "no action taken", "paydown_required": "paydown required",
    "temporary_overadvance_approved": "temporary overadvance approved", "escalate_to_committee": "escalated to committee",
    "escalate": "escalated", "reservation_of_rights": "reserved rights", "reserve_rights": "reserved the bank's rights", "reading_confirmed": "reading confirmed", "key_by_hand": "keyed by hand",
    "restated_update_prior": "updated the prior period", "keep_prior": "kept the prior period",
    "ask_borrower": "asked the borrower", "wrong_document": "marked the wrong document",
    "reviewed": "reviewed", "spread_in_error": "marked the spread in error",
    "certificate_in_error": "marked the certificate in error", "terms_approved": "terms approved",
    "terms_update_requested": "terms update requested", "amendment_not_applicable": "marked the amendment not applicable",
    "values_confirmed": "values confirmed", "values_corrected": "values corrected",
    "accept_as_reported": "accepted as reported", "waiver_requested": "waiver requested",
    "not_a_breach": "marked not a breach", "breach": "confirmed a breach",
    "ask_for_new_timeline": "asked for a new timeline", "note_and_watch": "noted it and kept watching",
}


def decision_words(decision: str | None) -> str:
    """"approved", "marked not a breach": what was done, not the stored key. An unknown key reads as "decided"."""
    if not decision:
        return "decided"
    return _PAST.get(decision, "decided")


def question_choice(evidence: dict[str, Any] | None, decision: str | None) -> str | None:
    """The label of the option a question was answered with."""
    options = (evidence or {}).get("options", [])
    return next((o["label"] for o in options if o.get("id") == decision), None)


DOCUMENT_TYPE_WORDS = {
    "mrr_report": "MRR report", "bank_statement": "Bank statement", "bank_statements": "Bank statement",
    "monthly_financials": "Monthly financial statements", "credit_agreement": "Credit agreement",
    "compliance_certificate": "Compliance certificate", "borrowing_base_certificate": "Borrowing base certificate",
    "receivables_aging": "Receivables aging", "annual_statements": "Annual financial statements",
    "interim_statements": "Interim financial statements", "quarterly_statements": "Quarterly financial statements",
    "tax_return": "Tax return", "term_sheet": "Term sheet", "investor_update": "Investor update",
    "amendment": "Amendment", "waiver": "Waiver", "other": "Other document",
}


def document_type_words(doc_type: str | None) -> str:
    """"MRR report", "Bank statement": a document type as people say it. The document's own printed title
    ("Account statement, August 2026") is shown beside it unchanged. The one table: the browser is served it
    (`GET /words/document-types`) and keeps no list of its own."""
    if not doc_type:
        return "Not yet classified"
    return DOCUMENT_TYPE_WORDS.get(doc_type, DOCUMENT_TYPE_WORDS["other"])


# Stored covenant-test notes in plain words: the one source for the client file's overview and covenants view.
NOTE_WORDS = {"not_meaningful_cash_flow_positive": "Not meaningful: cash-flow positive"}


# Final fix round (9 Dec 2026): every code a screen names is named from one of these tables. A code a table does not
# list is left out, or a neutral phrase stands in; it is never printed, and never printed with its separators
# replaced. `backend/tests/squad/test_no_code_on_screen.py` holds each table to the codes the code base can produce.
AGENT_WORDS = {
    "intake": "Intake agent", "spreading": "Spreading agent", "certificate_reader": "Certificate reader agent",
    "borrowing_base_reader": "Borrowing base reader agent", "terms": "Terms agent", "covenant": "Covenant agent",
    "early_warning": "Early warning agent", "review": "Review agent", "copilot": "Copilot", "squad": "Squad",
}
AGENT_UNKNOWN = "A Squad agent"


def agent_words(recorded: str) -> str:
    """An agent's name in words: "Certificate reader agent". A name recorded with its version ("review@2") is the
    same agent. The one source for every screen that names an agent; the browser keeps no table."""
    return AGENT_WORDS.get(recorded.split("@")[0], AGENT_UNKNOWN)


# What an agent run was for: a label (Oversight, the client file's runs) and the trail's sentence for the same task.
TASK_WORDS = {
    "classify_documents": "Classify documents", "spread_statements": "Read the financial statements",
    "read_certificate": "Read the compliance certificate", "read_borrowing_base": "Read the borrowing base certificate",
    "extract_terms": "Read the loan agreement", "investigate_covenant_exception": "Look into a covenant exception",
    "explain_signals": "Explain the early warning signals", "draft_review_commentary": "Draft the review commentary",
    "answer_question": "Answer a question",
}
TASK_DONE_WORDS = {
    "classify_documents": "Sorted the documents that arrived.", "spread_statements": "Read the figures from the statements.",
    "read_certificate": "Read the compliance certificate.", "read_borrowing_base": "Read the borrowing base certificate.",
    "extract_terms": "Read the loan agreement.", "investigate_covenant_exception": "Looked into the covenant exception.",
    "explain_signals": "Explained the early warning signals.", "draft_review_commentary": "Drafted the review commentary.",
    "answer_question": "Answered a question.",
}


def task_words(task: str) -> str:
    return TASK_WORDS.get(task, "")


RUN_STATUS_WORDS = {"running": "Running", "completed": "Completed", "abstained": "Abstained", "failed": "Failed",
                    "refused": "Refused"}


def run_status_words(status: str) -> str:
    return RUN_STATUS_WORDS.get(status, "")


# Guardrail notes: which layer checked, what it found, and what was done about it. Every check and action the agents
# and guardrails record (an AST scan in the guard test keeps these complete).
GUARDRAIL_LAYER_WORDS = {
    "narrative": "Figures in the text", "policy": "Bank policy", "quotes": "Quotes and citations",
    "runtime": "The run itself", "scope": "Scope", "spreading": "Reading the statements", "terms": "Reading the terms",
    "terms_drift": "Terms in force", "intake": "Filing documents", "gathering": "Gathering evidence",
    "evidence": "Evidence", "agent": "The agent's note",
}
GUARDRAIL_CHECK_WORDS = {
    # figures in text (guardrails/narrative.py and the agents that call it)
    "figure_untraceable": "A figure did not trace to a stored fact",
    "fact_unknown": "A fact referred to was not in scope",
    "reference_malformed": "A fact reference could not be read",
    "format_unknown": "A figure asked for a format that does not exist",
    "format_wrong_for_unit": "A figure asked for a format that does not fit what it measures",
    "reference_joined": "Text was joined onto a figure",
    "number_in_words": "A quantity was written in words",
    "number_check": "The figures in the answer were checked",
    "no_facts": "The text referred to no stored fact",
    "follow_up_has_figure": "A suggested follow-up stated a figure",
    "empty_answer": "No answer was written",
    "too_long": "The text was too long",
    # policy (guardrails/policy.py)
    "prohibited_phrase": "The text proposed an action reserved for a person",
    "step_cap": "The run reached its limit of steps",
    "resolve_requires_evidence": "A resolve needs a passing calculation and a verified citation",
    "margin_floor": "The test misses its threshold by more than the policy allows",
    # quotes and citations
    "quote_not_on_page": "A quote was not on the page it cited",
    "quote_too_short": "A quote was too short to find",
    "page_not_readable": "A cited page could not be read",
    "document_not_in_scope": "A cited document was not one the agent was given",
    "document_not_supplied": "A cited document was not one the agent was given",
    "no_grounding": "Nothing offered could be found on its page",
    "no_claim_survived": "No quoted claim was found on its page",
    # the run itself
    "schema": "The answer did not come back in a form that could be checked",
    "max_tokens": "The answer was cut off",
    "refusal": "The model declined to answer",
    "error": "The model could not be reached",
    "no_answer": "No answer came back",
    "failed": "The run stopped on an error", "refused": "The model declined to answer",
    "abstained": "The agent abstained", "running": "The run had not finished", "completed": "The run finished",
    # scope and evidence
    "unknown_signal": "The answer named a signal code did not raise",
    "ranking_incomplete": "The ranking left out a signal",
    "unknown_calc_id": "The answer cited a calculation that is not on file",
    # terms in force
    "terms_unknown": "The terms behind the test could not be found",
    "difference_unbacked": "A difference from the approved terms had no citation behind it",
    "terms_differ_from_approved": "The document differs from the approved terms",
    "no_terms_in_force": "No approved terms cover this period",
    # reading statements
    "not_in_template": "A line is not in the client's template",
    "unknown_key": "A line the reader named does not exist",
    "scale_quote": "The units phrase was not on the page",
    "scale_not_understood": "The units phrase could not be understood",
    "scale_millions": "The statements are in millions",
    "scale_conflict": "The pages disagree on units",
    # reading terms (agents/terms_agent.py `_REASONS`)
    "step_superseded": "A later step replaced this one",
    "no_figure_in_quote": "The quoted clause states no figure",
    "no_figure": "The printed text is not a figure of the kind the term needs",
    "ambiguous_figure": "More than one figure could be meant",
    "printed_disagrees_with_quote": "The printed text is not what the clause states",
    "date_unverified": "The date could not be read from the clause",
    "not_supported": "The term does not fit a formula code can calculate",
    "incomplete": "The row leaves out a choice it needs",
    "plan_needed": "The covenant is measured against plan figures a person approves",
    "duplicate": "The same term was reported twice",
    "covenant_missing": "The covenant this step belongs to is not in the terms",
    "amendment_not_applied": "Something cited to the amendment could not be verified",
    "amendment_states_nothing": "No term was reported from the amendment",
    "cap_not_reported": "The definition states a figure but no cap was reported",
    # filing documents and gathering evidence
    "audited_without_report": "Audited statements came without the auditor's report",
    "gather_requested": "Evidence was asked for",
    "note": "The agent left a note",
}
GUARDRAIL_ACTION_WORDS = {
    "dropped": "Left out", "section_dropped": "Section left out", "claim_dropped": "Claim left out",
    "citation_dropped": "Citation left out", "explanation_dropped": "Explanation left out",
    "follow_up_dropped": "Follow-up left out", "left_out": "Left out", "retry": "Asked again", "abstain": "Abstained",
    "refuse": "Refused", "refused": "Refused", "escalate": "Sent to a person", "person": "Sent to a person",
    "flagged": "Flagged", "ignored": "Ignored", "skipped": "Skipped", "shown": "Shown",
    "quality_changed": "Marked as a lower-quality read", "final_turn_forced": "Asked for a final answer",
    "completed_by_code": "Completed by code", "no_draft": "No draft kept", "nothing_stored": "Nothing stored",
    "passed": "Passed", "pass": "Passed", "changed": "Changed", "blocked": "Blocked",
}
GUARDRAIL_CHECK_UNKNOWN = "A check ran"


def guardrail_check_words(check: Any) -> str:
    return GUARDRAIL_CHECK_WORDS.get(str(check or ""), GUARDRAIL_CHECK_UNKNOWN)


def guardrail_action_words(action: Any) -> str:
    return GUARDRAIL_ACTION_WORDS.get(str(action or ""), "")


def guardrail_note_words(note: dict[str, Any]) -> str:
    """"A figure did not trace to a stored fact · Left out": what a guardrail check found and what was done. An
    action no table names is left out; a check no table names reads as "A check ran"."""
    action = guardrail_action_words(note.get("action"))
    return f"{guardrail_check_words(note.get('check'))}{f' · {action}' if action else ''}"


def guardrail_note_out(note: dict[str, Any]) -> dict[str, Any]:
    """A guardrail note as a screen shows it: the served words beside the codes the screen keys its marks by. The
    detail is free text written by code; it is kept, as it was, for the case panel."""
    return {**note, "layer_words": GUARDRAIL_LAYER_WORDS.get(str(note.get("layer") or ""), ""),
            "check_words": guardrail_check_words(note.get("check")),
            "action_words": guardrail_action_words(note.get("action"))}


# An agent run's steps (`AgentStep.kind` and `.name`): the tool it called, the check that ran, or the model's turn.
STEP_KIND_WORDS = {"model": "Model", "tool": "Tool", "guardrail": "Guardrail", "note": "Note"}
TOOL_WORDS = {
    "list_documents": "listed the documents", "search_documents": "searched the documents",
    "read_page": "read a page", "find_borrower": "found the client", "borrower_overview": "read the client overview",
    "covenant_tests": "read the covenant tests", "calculation_breakdown": "read a calculation",
    "spread_lines": "read the spread", "metrics": "read the review metrics", "signals": "read the signals",
    "work_items": "read the open cases", "borrowing_base_review": "read the borrowing base review",
    "reporting_calendar": "read the reporting calendar", "terms": "read the terms", "review_sheet": "read the review sheet",
    "portfolio_query": "searched the portfolio", "get_exception": "read the exception",
    "list_terms_versions": "listed the terms versions", "list_unapproved_amendments": "listed amendments not yet approved",
    "recalculate_under_version": "recalculated under other terms",
    "recalculate_with_cited_change": "recalculated with a cited change", "search_lessons": "searched the lessons",
    "response": "answered",
}


def step_words(kind: str, name: str, refused: bool) -> str:
    """"Tool: read a page", "Guardrail: A quote was not on the page it cited, refused"."""
    what = GUARDRAIL_CHECK_WORDS.get(name) if kind == "guardrail" else TOOL_WORDS.get(name)
    head = STEP_KIND_WORDS.get(kind, "Step")
    return f"{head}{f': {what}' if what else ''}{', refused' if refused else ''}"


# The families of ledger events (the part of an action before its first dot), in the words the Oversight filter shows.
LEDGER_FAMILY_WORDS = {
    "auth": "Sign-ins", "work_item": "Cases", "document": "Documents", "fact": "Facts", "cycle": "Cycles",
    "copilot": "Copilot", "draft": "Drafts", "lesson": "Lessons", "terms": "Terms", "clock": "Clock",
    "user": "People", "agent": "Agent runs", "obligation": "Reporting obligations", "covenant": "Covenant tests",
    "signal": "Signals", "borrowing_base": "Borrowing base", "funding_event": "Funding events",
    "review": "Reviews", "action": "Actions", "package": "Review packages", "facility": "Facilities",
    "borrower": "Clients", "agent_spec": "Agent versions", "commentary": "Commentary", "reading": "Readings",
    "review_meeting": "Review meetings", "review_sheet": "Review sheets", "snapshot": "Snapshots",
    "spread": "Spreads", "package_schedule": "Package schedules", "signals": "Signals",
}
LEDGER_FAMILY_UNKNOWN = "Other events"


def ledger_family_words(family: str) -> str:
    return LEDGER_FAMILY_WORDS.get(family, LEDGER_FAMILY_UNKNOWN)


# What happened, after the family ("Cases: decided"): every action the code base records (the guard test reads every
# `ledger.record` call). An action not listed reads as its family alone.
LEDGER_ACTION_WORDS = {
    "action.raised": "raised", "action.status_changed": "status changed",
    "agent.run_started": "run started", "agent.run_completed": "run completed", "agent.run_failed": "run failed",
    "agent.run_abstained": "run abstained", "agent.run_refused": "run refused", "agent.tool_called": "tool used",
    "agent.tool_refused": "tool refused", "agent_spec.registered": "version registered",
    "auth.signed_in": "signed in", "auth.signed_out": "signed out", "auth.sign_in_failed": "sign-in refused",
    "auth.locked_out": "locked out", "borrowing_base.reviewed": "reviewed", "clock.set": "set",
    "commentary.written": "written", "copilot.asked": "asked", "covenant.judged_not_applicable": "judged not to apply",
    "covenant.recommendation_recorded": "recommendation recorded", "covenant.tested": "tested",
    "cycle.closed": "closed", "cycle.opened": "opened", "cycle.run_requested": "run asked for",
    "cycle.stage_changed": "stage changed", "cycle.stage_failed": "stage stopped on an error",
    "document.classified": "classified", "document.received": "received", "document.set_aside": "set aside",
    "document.spreadsheet_unreadable": "spreadsheet could not be read",
    "draft.created": "written", "draft.edited": "edited", "draft.sent": "sent", "draft.withdrawn": "withdrawn",
    "fact.confirmed": "confirmed", "fact.corrected": "corrected", "fact.recorded": "recorded", "fact.rejected": "rejected",
    "fact.results_recalculated": "results recalculated", "fact.results_retired": "results retired",
    "fact.superseded": "superseded", "funding_event.recorded": "recorded", "funding_event.slipped": "slipped",
    "funding_event.updated": "updated", "lesson.recorded": "taught to Squad", "obligation.overdue": "overdue",
    "obligation.received": "received", "package.generated": "generated", "package.released": "released",
    "package_schedule.created": "created", "package_schedule.not_generated": "not generated",
    "package_schedule.ran": "ran", "reading.confirmed": "confirmed", "review_meeting.created": "created",
    "review_meeting.phase_changed": "moved on", "review_sheet.approved": "approved",
    "review_sheet.prepared": "prepared", "signal.acknowledged": "acknowledged", "signal.fired": "raised",
    "signals.explained": "explained", "signals.refreshed": "refreshed", "snapshot.frozen": "frozen",
    "spread.finalized": "finalised", "spread.finished": "finished", "terms.approved": "approved",
    "terms.extracted": "read from the agreement", "terms.proposed": "proposed", "terms.rejected": "rejected",
    "terms.superseded": "superseded", "user.created": "added", "work_item.assigned": "assigned",
    "work_item.decided": "decided", "work_item.dismissed": "dismissed", "work_item.due_date_set": "due date set",
    "work_item.raised": "raised", "work_item.signal_attached": "signal attached", "work_item.routed": "sent",
    "work_item.returned": "returned", "work_item.evidence_attached": "document attached",
    "work_item.gathering_failed": "evidence could not be gathered",
}


ACTOR_WORDS = {"system": "System", "person": "A person"}


def actor_words(actor_type: str, actor_id: str, user_names: dict[str, str]) -> str:
    """Who acted: a person by name, an agent by its words, the system as "System"."""
    if actor_type == "agent":
        return agent_words(actor_id)
    if actor_type == "user":
        return user_names.get(actor_id, ACTOR_WORDS["person"])
    return ACTOR_WORDS["system"]


def signal_words(rule: str) -> str | None:
    """A signal rule in words, from the same published labels the review sheet and the briefing use; None for a rule
    the labels do not name (every rule in `calc.signals.RULES` is named; the guard test holds them together)."""
    return SIGNAL_LABELS.get(rule)


STAGE_WORDS = {"awaiting_package": "Awaiting package", "intake": "Intake", "spreading": "Spreading",
               "covenant_testing": "Covenant testing", "borrowing_base": "Borrowing base", "signals": "Signals",
               "review_prep": "Review preparation", "in_review": "In review", "actions_open": "Actions open",
               "closed": "Closed"}
STAGE_STATUS_WORDS = {"pending": "Not started", "running": "Running", "needs_person": "Needs a person",
                      "done": "Done", "skipped": "Skipped", "failed": "Failed"}
ROLE_WORDS = {"analyst": "Credit analyst", "portfolio_manager": "Portfolio manager", "credit_officer": "Credit officer",
              "credit_admin": "Credit administration", "credit_review": "Credit review", "admin": "Administrator"}
_STAGE_WORDS = STAGE_WORDS
_STAGE_STATUS_WORDS = {k: v.lower() for k, v in STAGE_STATUS_WORDS.items()}  # inside a sentence
_ROLE_WORDS = {k: v.lower() for k, v in ROLE_WORDS.items()}

# Final review I4: every table of words a screen shows lives here and is served (`GET /words/labels`); the browser
# keeps no table of its own. Colour, order and emphasis stay in the browser: they are presentation, not words.
SEVERITY_WORDS = {"critical": "Critical", "high": "High", "medium": "Medium", "low": "Low"}
# A covenant by its kind, used only where the client's terms and tests name no covenant with that id (fix round 1, I1):
# a screen never shows the id itself.
# In title case, as the terms name covenants ("Minimum Unrestricted Cash"), so the two never sit side by side in two
# cases (final review m10).
COVENANT_KIND_WORDS = {
    "coverage": "Coverage Ratio", "leverage": "Leverage Ratio", "current_ratio": "Current Ratio",
    "min_tangible_net_worth": "Minimum Tangible Net Worth", "min_liquidity": "Minimum Liquidity",
    "max_capex": "Maximum Capital Expenditure", "debt_to_tnw": "Debt to Tangible Net Worth",
    "min_unrestricted_cash": "Minimum Unrestricted Cash", "min_runway_months": "Minimum Runway",
    "revenue_vs_plan": "Revenue to Plan", "custom": "A covenant",
}


# Review metrics by name (`calc/metrics.py` METRICS and _VENTURE, `metrics_service.EXTRA`, the plan ratio): the label
# of a `metric.*` fact and of a named step in a calculation. Never the tidied name ("Rml", "Dso").
METRIC_WORDS = {
    "ebitda": "EBITDA", "total_debt": "Total debt", "senior_debt": "Senior debt", "tnw": "Tangible net worth",
    "tangible_net_worth": "Tangible net worth", "working_capital": "Working capital", "current_ratio": "Current ratio",
    "quick_ratio": "Quick ratio", "leverage": "Total debt to EBITDA", "senior_leverage": "Senior debt to EBITDA",
    "interest_coverage": "Interest coverage", "dscr": "Debt service coverage", "fccr": "Fixed charge coverage",
    "debt_to_tnw": "Liabilities to tangible net worth", "gross_margin": "Gross margin",
    "ebitda_margin": "EBITDA margin", "net_margin": "Net margin", "dso": "Receivable days", "dio": "Inventory days",
    "dpo": "Payable days", "revenue_growth_yoy": "Revenue growth on the year", "liquidity": "Liquidity",
    "unrestricted_cash": "Unrestricted cash", "net_burn_t3m": "Net burn, trailing three months",
    "vc_ebitda": "EBITDA (operating loss basis)", "avg_net_burn": "Average monthly net burn",
    "revenue_ttm": "Revenue, trailing twelve months", "net_income_ttm": "Net income, trailing twelve months",
    "cash": "Cash", "rml": "Runway", "plan_ratio": "Revenue to plan",
}
# A calculation by what it works out (`CalcRun.formula_key`), for the keys that are not a covenant, metric or signal.
FORMULA_WORDS = {
    "borrowing_base": "The borrowing base", "line_availability": "Availability on the line",
    "borrowing_base.reconcile": "The borrowing base against the certificate",
    "sum_of_printed_rows": "The printed rows, added up", "template_totals": "The statement totals",
    "absent_lines_verified_by_footing": "Lines shown to be absent because the statement foots",
}
# Systems of record a figure can come from (`Fact.connector`).
CONNECTOR_WORDS = {"core_loan_accounting": "Core loan accounting system",
                   "credit_agent_squad.loan_record": "Credit Agent Squad loan record"}
# A step in a calculation, by its operation.
OP_WORDS = {"add": "Sum", "sub": "Difference", "div": "Ratio", "mul": "Product", "min": "Lesser of",
            "max": "Greater of", "shift": "An earlier period", "addback": "Add-back", "const": "A fixed value"}
FIGURE_UNNAMED = "A stored figure"


def covenant_kind_words(code: str) -> str | None:
    """A covenant id that is one of the standard kinds, in words; None for any other id."""
    return COVENANT_KIND_WORDS.get(code.replace("-", "_"))


COVENANT_OUTCOME_WORDS = {
    "breach_reported_compliant": {"label": "Breach, reported compliant",
                                  "explanation": "The calculated value fails the test and the certificate claims "
                                                 "compliance."},
    "breach": {"label": "Breach", "explanation": "The calculated value fails the test."},
    "cannot_test": {"label": "Cannot test", "explanation": "An input is missing or no terms are in force."},
    "compliant_variance": {"label": "Compliant, variance",
                           "explanation": "The calculated value passes but differs from the certificate beyond "
                                          "tolerance. The variance is logged; no decision is needed."},
    "compliant": {"label": "Compliant", "explanation": "The calculated value passes and agrees with the certificate. "
                                                       "Nothing is needed from a person."},
}
FUNDING_KIND_WORDS = {"equity_round": "Equity round", "extension": "Extension", "milestone_tranche": "Milestone tranche",
                      "venture_debt": "Venture debt"}
RECOMMENDATION_WORDS = {"resolve": "Recommends resolve", "escalate": "Recommends escalate",
                        "request": "Recommends request", "abstain": "Abstains", "draft": "Drafted for approval"}
DOCUMENT_READ_WORDS = {"indexed": "read page by page", "image_only": "image only, with no readable text",
                       "received": "received"}
CADENCE_WORDS = {"quarterly": "Quarterly", "monthly": "Monthly"}
STATEMENT_WORDS = {"is": "Income statement", "bs": "Balance sheet", "cf": "Cash flow statement", "sup": "Supplemental"}
HOLD_REASON_WORDS = {
    "mapping_doubt": "The check on the line this figure was filed under did not pass.",
    "label_mismatch": "The row label the reader reported is not on the page.",
    "not_found": "The figure the reader reported is not on the page it cited.",
    "column_unconfirmed": "The figure is on the page, but its column could not be confirmed as the one for this "
                          "period.",
    "ambiguous": "The figure appears more than once on the page, so its row could not be settled.",
    "unparseable": "The printed figure could not be read as a number.",
}
CHECK_FINDING_WORDS = {
    "missing_input": "No figure is on file for this line", "total_not_read": "The printed total was not read",
    "absent_not_verified": "Not shown to be absent from the statement",
    "does_not_foot": "The lines do not add to the printed total",
    "does_not_balance": "Assets do not equal liabilities and equity",
    "does_not_tie": "The cash flow statement does not tie to the income statement",
    "cash_roll_mismatch": "The change in cash does not match the balance sheet",
}
CHECK_COMPARED_WORDS = {
    "does_not_foot": ["Lines add to", "Printed total"],
    "does_not_balance": ["Total assets", "Total liabilities and equity"],
    "does_not_tie": ["Cash flow statement", "Income statement"],
    "cash_roll_mismatch": ["Net change in cash", "Change in the cash balance"],
}
FACT_STATUS_WORDS = {"verified": "Verified by code", "confirmed": "Confirmed by a person",
                     "proposed": "Proposed, not verified", "rejected": "Rejected", "superseded": "Superseded",
                     "from_terms": "From approved terms"}
VERIFIED_BY_KIND_WORDS = {"extracted": "Verified on the page by code", "calculated": "Calculated by code",
                          "system": "From a system of record", "seeded": "Loaded history, not extracted from a document"}
UNIT_WORDS = {"usd": "whole US dollars", "ratio": "a ratio", "pct": "a fraction: 0.072 is 7.2%", "days": "days",
              "count": "a count", "months": "months"}
CASE_HISTORY_WORDS = {"routed": "sent this to", "returned": "returned this to", "evidence_attached": "attached a document"}
CASE_STATUS_WORDS = {"open": "Open", "decided": "Decided", "withdrawn": "Withdrawn", "superseded": "Superseded"}

# Send first (owner, 8 Dec 2026): a case that needs an approver waits for the client's analyst to send it with a view.
# The engine's refusals and every screen's state read these words (`workflow.awaits_sending`).
YOURS_TO_SEND = "Yours to send"
NO_ANALYST_DIRECT = "This client has no analyst, so this case came to you directly."
NO_ANALYST_STATE = "This client has no analyst, so an approver decides it directly"


def not_yet_sent_words(analyst: str) -> str:
    """Where a case stands for an approver whose client's analyst has not sent it yet. A state, so no closing full
    stop: the case view adds its own sentence, and the engine's refusal adds the stop."""
    return f"Not yet sent to you. {analyst}, the client’s analyst, sends it with a view first"


def waiting_to_send_words(analyst: str) -> str:
    """To anyone else who sees such a case."""
    return f"With {analyst}, not yet sent for a decision"


def not_yours_words(state: str, *, yet: bool = False) -> str:
    """The line under a case the viewer may not decide: where it stands, then that it is not theirs to decide, or not
    yet (send first: the client's analyst has still to send it)."""
    return f"{state}. This case is not yours to decide{' yet' if yet else ''}."


def only_the_analyst_sends_words(analyst: str) -> str:
    """To someone other than the client's analyst who tries to send (or assign) a case that has not been sent yet."""
    return f"Only {analyst}, the client’s analyst, sends this case for a decision, with a view."


# Look batch 3 (9 Dec 2026): the words behind codes a screen used to print raw, and the client file's document shelf.
FUNDING_STATUS_WORDS = {"expected": "Expected", "signed": "Signed", "closed": "Closed", "slipped": "Slipped"}
TERMS_STATUS_WORDS = {"proposed": "Proposed, not yet approved", "approved": "Approved", "superseded": "Superseded",
                      "rejected": "Rejected"}
FACILITY_TYPE_WORDS = {"term_loan": "Term loan", "revolver": "Revolving line"}
DOCUMENT_KIND_WORDS = {"statements": "Statements", "certificates": "Certificates",
                       "agreements": "Agreements and terms", "other": "Other"}
DOCUMENT_KIND_OF = {
    "monthly_financials": "statements", "annual_statements": "statements", "interim_statements": "statements",
    "quarterly_statements": "statements", "bank_statement": "statements", "bank_statements": "statements",
    "mrr_report": "statements", "receivables_aging": "statements", "tax_return": "statements",
    "compliance_certificate": "certificates", "borrowing_base_certificate": "certificates",
    "credit_agreement": "agreements", "amendment": "agreements", "waiver": "agreements", "term_sheet": "agreements",
}
DOCUMENT_STANDING_WORDS = {"on_file": "On file", "held": "Held for a person"}

# Event labels for a client's history: what happened, said once ("Case raised"), in place of "Cases: raised". An
# action not listed reads as its family and verb (`action_words`).
EVENT_WORDS = {
    "work_item.raised": "Case raised", "work_item.decided": "Case decided", "work_item.routed": "Case sent",
    "work_item.returned": "Case returned", "work_item.evidence_attached": "Document attached to a case",
    "work_item.assigned": "Case assigned", "signal.fired": "Signal raised", "covenant.tested": "Covenant tested",
    "cycle.opened": "Cycle opened", "cycle.closed": "Cycle closed", "cycle.stage_changed": "Cycle moved on",
    "document.received": "Document received", "document.classified": "Document classified",
    "obligation.received": "Report received", "obligation.overdue": "Report overdue",
    "funding_event.recorded": "Funding event recorded", "funding_event.slipped": "Funding round slipped",
    "funding_event.updated": "Funding event updated", "borrowing_base.reviewed": "Borrowing base reviewed",
    "draft.created": "Draft written", "draft.sent": "Draft sent", "lesson.recorded": "Lesson taught to Squad",
    "terms.proposed": "Terms proposed", "terms.approved": "Terms approved", "fact.recorded": "Figure recorded",
    "fact.corrected": "Figure corrected",
}

# Words a Squad screen shows that are not a code's label: empty states, the client file's "not on file" line, the
# document filters. Served with the tables so the browser keeps no copy of its own (CLAUDE.md, labels from the server).
SCREEN_WORDS = {
    "not_on_file": "Not on file yet",
    "date_not_recorded": "No date recorded",
    "overview_exposure": "exposure figures",
    "overview_signals": "open signals",
    "overview_track_record": "an agent track record",
    "overview_lessons": "lessons taught to Squad",
    "documents_kind": "Kind",
    "documents_period": "Period",
    "documents_standing": "Standing",
    "documents_all": "All",
    "documents_all_periods": "All periods",
    "documents_no_period": "No period",
    "documents_none_match": "No document matches these filters.",
    "documents_clear": "Show every document",
    "history_quiet": "Include routine events (received, overdue, stage changes)",
    "reviews_empty_title": "No review yet",
    "reviews_empty_why": "A review sheet is built when the cycle reaches review preparation; reviews are held in the "
                         "Review room.",
    "reviews_empty_action": "Open the Review room",
    "actions_empty": "No action has been raised for this client.",
    "thread_empty_title": "Nothing has happened on this client yet",
    "thread_empty_why": "Documents, cases and Squad’s notes appear here as they arrive.",
    "runs_empty_title": "No agent runs yet",
    "runs_empty_why": "Runs appear here as soon as a stage runs.",
    "evaluations_empty_title": "No evaluation yet",
    "evaluations_empty_why": "Results appear here once an evaluation has been run against the answer key.",
    "loan_commitment": "Commitment",
    "loan_type": "Loan type",
    "loan_code": "Loan",
    "loan_terms": "Terms in force",
    "loan_effective": "In force from",
    "loan_approved_by": "Approved by",
    "loan_covenants": "Covenants tested",
    "loan_earlier": "Earlier terms",
    "loan_no_terms": "No terms are in force",
    "trail_open_calculation": "Open the calculation",
    # Fix round 1 (m5): the rest of the Documents, Portfolio and client-file copy, served beside the rest
    "documents_loading": "Reading the documents.", "documents_failed": "The documents could not be loaded. Try again in a moment.",
    "documents_missing": "That document is not on file for this client.", "documents_file": "File a document",
    "documents_empty": "No document is on file for this client.", "documents_filter": "Filter the documents",
    "documents_col_document": "Document", "documents_col_type": "Type", "documents_col_received": "Received",
    "documents_col_open": "Open", "documents_period_ended": "Period ended", "documents_set_aside": "set aside",
    "documents_image_only": "image only", "portfolio_mine_only": "Only my clients",
    "portfolio_none_yours": "None of these clients is yours.", "portfolio_no_analyst": "No analyst",
    "terms_no_correction": "No correction yet", "not_measured": "Not measured",
    "agents_off": "Agents are off on this site: no model is connected.",
    "signin_use": "Use",
    "portfolio_status": "Status",
    "review_room_lede": "Before the meeting: sheets and commentary. During: decisions and actions. After: actions followed "
                        "to completion.",
    "date_hint": "Day Month Year",  # a hint, not a value that reads like a date and goes stale (fix round 1, m8)
    "date_invalid": "Write the date as 8 Dec 2026.",
    "no_recommendation": "No agent recommendation is attached. The evidence above was produced by code.",
    "no_recommendation_agents_off": "Agents are off here, so no agent has looked at this case. The evidence above was "
                                    "produced by code.",
    "decision_yours": "The decision is yours.",
    "evaluation_source_workspace": "Run in this workspace",
    "evaluation_source_file": "From the answer key file",
    "compliant": "Compliant",
    # Final fix round: neutral words where no table names a code (the code itself is never shown)
    "line_unnamed": "A line not in the template", "hold_unknown": "A check on this figure did not pass.",
    "addback": "Add-back", "figure_unnamed": "A stored figure", "section_unnamed": "A section",
    "check_unnamed": "A check ran", "not_recorded": "Not recorded",
    "review_title_hint": "Name the meeting", "review_create_needs": "Give the meeting a title, a date and a period to create it.",
}


# Review sheet and action states, and commentary sections, as a screen says them (fix round 1, review m6).
REVIEW_STATUS_WORDS = {"draft": "Draft, not yet approved", "ready": "Ready for review", "reviewed": "Reviewed",
                       "released": "Released"}
ACTION_STATUS_WORDS = {"open": "Open", "in_progress": "In progress", "done": "Done", "cancelled": "Cancelled"}
PACKAGE_SCOPE_WORDS = {"borrower": "Client", "portfolio": "Portfolio", "meeting": "Meeting"}
COMMENTARY_SECTION_WORDS = {"summary": "Summary", "performance": "Financial performance", "covenants": "Covenants",
                            "collateral": "Collateral", "risks": "Risks", "outlook": "Outlook", "note": "Note"}


def label_tables() -> dict[str, Any]:
    """Every table of words the browser shows, in one payload (`GET /words/labels`)."""
    return {
        "severities": SEVERITY_WORDS, "stages": STAGE_WORDS, "stage_statuses": STAGE_STATUS_WORDS, "roles": ROLE_WORDS,
        "covenant_outcomes": COVENANT_OUTCOME_WORDS, "funding_kinds": FUNDING_KIND_WORDS,
        "recommendations": RECOMMENDATION_WORDS, "document_reads": DOCUMENT_READ_WORDS, "cadences": CADENCE_WORDS,
        "statements": STATEMENT_WORDS, "hold_reasons": HOLD_REASON_WORDS, "check_findings": CHECK_FINDING_WORDS,
        "check_compared": CHECK_COMPARED_WORDS, "fact_statuses": FACT_STATUS_WORDS,
        "verified_by_kind": VERIFIED_BY_KIND_WORDS, "units": UNIT_WORDS, "case_history": CASE_HISTORY_WORDS,
        "case_statuses": CASE_STATUS_WORDS, "decisions": {k: v for k, v in _PAST.items()},
        "funding_statuses": FUNDING_STATUS_WORDS, "terms_statuses": TERMS_STATUS_WORDS,
        "facility_types": FACILITY_TYPE_WORDS, "document_kinds": DOCUMENT_KIND_WORDS,
        "document_standings": DOCUMENT_STANDING_WORDS, "screen": SCREEN_WORDS,
        "review_statuses": REVIEW_STATUS_WORDS, "action_statuses": ACTION_STATUS_WORDS,
        "commentary_sections": COMMENTARY_SECTION_WORDS, "package_scopes": PACKAGE_SCOPE_WORDS,
    }


_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

# Drafts and documents by kind and source (ledger payloads), in words.
DRAFT_KIND_WORDS = {"message": "Message", "reminder": "Reminder email",
                    "demo_reminder": "Reminder email, for the demonstration", "evidence_request": "Request for a document"}
DOCUMENT_SOURCE_WORDS = {"seed": "Loaded with the book", "upload": "Uploaded", "connector": "From a connected system"}


def _date_words(iso: str) -> str:
    try:
        d = date.fromisoformat(iso[:10])
    except ValueError:
        return iso
    return f"{d.day} {_MONTHS[d.month - 1]} {d.year}"


def stage_words(stage: str) -> str:
    return _STAGE_WORDS.get(stage, "")


def subject_words(title: str, borrower_name: str) -> str:
    """A case's title as a row shows it beside the client's name: without a leading "<client>: ", first letter
    capitalised. The stored title is unchanged (final review I5: rows named the client twice)."""
    prefix = f"{borrower_name}: "
    if borrower_name and title.startswith(prefix) and len(title) > len(prefix):
        rest = title[len(prefix):]
        return rest[0].upper() + rest[1:]
    return title


def figure_free(text: str) -> bool:
    """True when the text states no figure, by the guardrail's own detector (`check_narrative` with no facts in scope):
    dates, periods and section references pass; an amount, a ratio or a count does not."""
    from app.guardrails.narrative import check_narrative

    return not check_narrative(text, {})


def _payload_words() -> dict[str, dict[str, dict[str, str]]]:
    """The last resort for a payload nothing above describes: a kind, a status or a source, named only from the
    table for that family of event. Anything else is left out (final fix round: no "kind equity round")."""
    return {
        "draft": {"kind": DRAFT_KIND_WORDS},
        "funding_event": {"kind": FUNDING_KIND_WORDS, "status": FUNDING_STATUS_WORDS},
        "cycle": {"type": CADENCE_WORDS},
        "fact": {"kind": VERIFIED_BY_KIND_WORDS, "status": FACT_STATUS_WORDS},
        "document": {"source": DOCUMENT_SOURCE_WORDS},
        "action": {"status": ACTION_STATUS_WORDS},
        "review_sheet": {"status": REVIEW_STATUS_WORDS},
        "work_item": {"severity": SEVERITY_WORDS},
        "signal": {"severity": SEVERITY_WORDS},
    }


def describe_event(action: str, payload: dict[str, Any] | None, document_title: str | None = None, *,
                   subject_name: Callable[[str], str | None] | None = None,
                   key_label: Callable[[str], str | None] | None = None) -> str:
    """A ledger event's payload in a few plain words: the decision and its reason first, then whatever else is there.
    The one source for Oversight's ledger and the client file's history; the browser keeps no table of its own.
    `subject_name` names a covenant or reporting requirement by id (the client's terms and tests), and `key_label` a
    fact key; without them, or where they know nothing, a covenant is named by its kind and anything else is left
    out. An id is never printed (fix round 1, I1), and no code is printed with its separators replaced: every part
    comes from a table of words, or is left out (final fix round, I2)."""
    payload = payload or {}

    def named(code: str) -> str | None:
        return (subject_name(code) if subject_name else None) or covenant_kind_words(code)

    def text(key: str) -> str | None:
        value = payload.get(key)
        return value if isinstance(value, str) and value else None

    parts: list[str] = []
    if text("decision"):
        parts.append(decision_words(text("decision")))
    if text("reason") and not action.startswith("agent."):  # an agent event's reason is exception or model text: not shown
        parts.append(f"“{text('reason')}”")
    if text("title") and figure_free(str(text("title"))):  # a title is shown unsourced: one with a figure is dropped
        parts.append(str(text("title")))
    key_words = key_label(str(text("key"))) if text("key") and key_label else None
    if key_words:
        parts.append(key_words)
    covenant = text("covenant") or text("covenant_id")
    covenant_words = named(covenant) if covenant else None
    if covenant_words:
        parts.append(covenant_words)
    rule = text("rule") or text("rule_id")
    rule_words = signal_words(rule) if rule else None
    if rule_words:
        subject_words = named(str(text("subject"))) if text("subject") else None
        parts.append(f"{rule_words}{f' ({subject_words})' if subject_words else ''}")
    if text("outcome"):
        outcome = str(text("outcome"))
        outcome_words = COVENANT_OUTCOME_WORDS.get(outcome, {}).get("label") or BASE_OUTCOME_WORDS.get(outcome)
        if outcome_words:
            parts.append(outcome_words)
    stage = _STAGE_WORDS.get(str(text("stage") or ""))
    if stage:
        before, after = (_STAGE_STATUS_WORDS.get(str(payload.get(k))) for k in ("from", "to"))
        parts.append(f"{stage}: {before} to {after}" if before and after else
                     f"{stage}: {after}" if after else stage)
    if text("document_type"):
        parts.append(document_type_words(text("document_type")))
    if text("period_end"):
        parts.append(f"period ended {_date_words(str(text('period_end')))}")
    if action == "clock.set" and text("to"):
        parts.append(f"to {_date_words(str(text('to')))}")
    if text("received_date"):
        parts.append(f"received {_date_words(str(text('received_date')))}")
    if text("email"):
        role = _ROLE_WORDS.get(str(text("role") or ""))
        parts.append(f"{text('email')}{f', {role}' if role else ''}")
    if document_title:
        parts.append(document_title)
    elif text("file_name"):
        parts.append(str(text("file_name")))
    if text("view"):
        parts.append(f"“{text('view')}”")
    if not parts and not action.startswith("agent."):
        # Last resort, deterministic: a kind, status or source, named from its family's table, in key order. Anything
        # else in a payload (amounts, notes, ids, free text, a code no table names) is not shown: a figure is shown
        # only from a stored fact, and prose only where a branch above knows what it is.
        tables = _payload_words().get(action.partition(".")[0], {})
        for key in sorted(tables):
            value = payload.get(key)
            if isinstance(value, str) and value in tables[key]:
                parts.append(tables[key][value])
    return " · ".join(parts)


BASE_OUTCOME_WORDS = {"agrees": "Agrees with the certificate", "mismatch": "Certificate differs from the recalculation",
                      "over_advance": "Over-advanced", "cannot_compute": "Could not be recalculated"}


# What each decision is called on a button, and what it means: the one table (a person's decision in the past tense is `decision_words`).
DECISION_WORDS: dict[str, dict[str, str]] = {
    "waiver_requested": {"label": "Waiver requested", "hint": "The borrower has asked for a waiver; the breach stands until one is granted."},
    "reservation_of_rights": {"label": "Reserve rights", "hint": "Send a reservation of rights letter while the breach is worked through."},
    "escalate_to_committee": {"label": "Escalate to committee", "hint": "Take the breach to credit committee."},
    "ask_for_new_timeline": {"label": "Ask for a new timeline", "hint": "Ask the client for a new expected close. Squad drafts the email; a person sends it."},
    "note_and_watch": {"label": "Note and keep watching", "hint": "Noted; Squad keeps watching for the close."},
    "reserve_rights": {"label": "Reserve the bank’s rights", "hint": "The bank reserves its rights while the round is late."},
    "escalate": {"label": "Escalate", "hint": "Take it to the credit officer or committee."},
    "not_a_breach": {"label": "Not a breach", "hint": "The calculation is wrong or the terms differ. Say why."},
    "paydown_required": {"label": "Require a paydown", "hint": "The borrower must repay down to the borrowing base."},
    "temporary_overadvance_approved": {"label": "Approve a temporary over-advance", "hint": "Allow the excess for a stated period."},
    "bank_figures_stand": {"label": "The bank’s figures stand", "hint": "Use the recalculation; the certificate is wrong."},
    "borrower_to_resubmit": {"label": "Ask the borrower to resubmit", "hint": "Request a corrected certificate."},
    "certificate_correct": {"label": "The certificate is correct", "hint": "The recalculation is wrong. Say why."},
    # the stored key keeps its old name (it is in the ledger); the owner's word for it is "reminder email" (24 Nov)
    "chaser_sent": {"label": "I sent the reminder email",
                    "hint": "You sent it yourself, outside Squad. Squad records this and emails nothing."},
    "extension_granted": {"label": "Extension granted", "hint": "The borrower has more time. Say until when."},
    "received_elsewhere": {"label": "Received elsewhere", "hint": "The document arrived outside the workspace."},
    "acknowledged": {"label": "Acknowledge", "hint": "Seen; no change to the risk rating."},
    "rating_review_requested": {"label": "Request a rating review", "hint": "The risk rating should be looked at again."},
    "add_to_watch_list": {"label": "Add to the watch list", "hint": "Monitor this borrower more closely."},
    "values_confirmed": {"label": "Values confirmed", "hint": "Every held figure is accepted as read, and the spread is finished from them."},
    "values_corrected": {"label": "Values corrected", "hint": "The figures have been corrected with a citation."},
    "accept_as_reported": {"label": "Accept as reported", "hint": "Use the statement as it stands. Say why."},
    "request_new_document": {"label": "Request a new document", "hint": "Ask the borrower for a complete, readable copy."},
    "key_by_hand": {"label": "Key by hand", "hint": "A person will enter the figures from the page."},
    "restated_update_prior": {"label": "Restated: update the prior period", "hint": "The borrower restated; supersede the earlier figures."},
    "keep_prior": {"label": "Keep the prior figures", "hint": "Leave last year’s confirmed spread as it is."},
    "ask_borrower": {"label": "Ask the borrower", "hint": "Find out why the comparative column changed."},
    "terms_update_requested": {"label": "Request a terms update", "hint": "Prepare a new terms version from the amendment for approval."},
    "amendment_not_applicable": {"label": "Amendment does not apply", "hint": "The amendment does not change the tested terms. Say why."},
    "terms_approved": {"label": "Approve the terms", "hint": "The proposed terms govern from their effective date."},
    "not_applicable": {"label": "Not applicable", "hint": "Say why this does not apply."},
    "approve": {"label": "Approve", "hint": "The commentary is approved as written."},
    "return_for_rework": {"label": "Return for rework", "hint": "Send it back with what needs to change."},
    "reject": {"label": "Reject", "hint": "Say why."},
    "no_action": {"label": "No action", "hint": "Nothing more is needed."},
}


def event_words(action: str) -> str:
    """A ledger action as a client's history names it: "Case raised", "Covenant tested"."""
    return EVENT_WORDS.get(action) or action_words(action)


def document_kind(doc_type: str | None) -> str:
    return DOCUMENT_KIND_OF.get(doc_type or "", "other")


def action_words(action: str) -> str:
    """A ledger action in words: "Cases: decided". The family is the part before the first dot; an action the table
    does not list reads as its family alone."""
    family = ledger_family_words(action.partition(".")[0])
    verb = LEDGER_ACTION_WORDS.get(action)
    return f"{family}: {verb}" if verb else family
