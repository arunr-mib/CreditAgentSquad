import type { FactSummary } from '@/api/schema';
// Shapes of the real responses from backend/app/squad (briefing.py, threads.py, drafts.py, trail.py, track_record.py).
export interface BriefingItem {
  key: string;
  kind: 'breach' | 'overdue_report' | 'signal' | 'question' | 'review' | 'funding' | 'decided';
  borrower_id: string;
  borrower_code: string;
  borrower_name: string;
  title: string;
  /** The title without the client's name in front, for a row that already names the client. */
  subject?: string;
  state: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  needs_you: boolean;
  work_item_id: string | null;
  /** Where the row is listed, from the engine's flag (`rules.needs`), always served by `briefing.py`. */
  group: 'needs_you' | 'waiting' | 'watching' | 'decided';
  /** The state the row shows, or null where the group heading already says it ("waiting for you"). */
  row_state?: string | null;
  /** The case's question, for the lead card's one line of why. */
  why?: string | null;
  due_date?: string | null;
}
export interface Briefing {
  as_of: string;
  /** served: "Hello, Priya.", or "Hello." for an account without a person's name */
  greeting?: string;
  needs_you: number;
  items: BriefingItem[];
  overnight: Array<{ agent_name: string; agent_label: string; text: string; borrower_id: string; borrower_code: string; borrower_name: string; finished_at: string }>;
  open_clients: Array<{ borrower_id: string; code: string; name: string; open: number }>;
  approvals: { offered: boolean; waiting: number };
  oversight: { offered: boolean };
  /** Counted by the server: items in "Needs you" and "Waiting on others", clients watched, recent decisions. */
  counts?: { needs_you: number; waiting: number; watching: number; decided: number };
  /** The key of the lead card: the first critical or high item that needs this person, or null. */
  lead?: string | null;
}
export interface AskOption { id: string; label: string; evidence: string }
interface MessageBase { id: string; ts: string }
export type ThreadMessage = MessageBase &
  (
    | { type: 'report'; agent_name: string; agent_label: string; task: string; text: string; run_id: string }
    | { type: 'case'; work_item_id: string; item_type: string; title: string; subject?: string; question: string; severity: string; status: string; allowed_decisions: string[]; needs_you: boolean; state_words: string; needs_words?: string | null }
    | { type: 'ask'; work_item_id: string; title: string; question: string; options: AskOption[]; status: string; choice: string | null; chosen_by: string | null; needs_you: boolean; state_words: string; habits: Habit[] }
    | { type: 'document'; document_id: string; title: string; doc_type: string | null; doc_type_words: string; pages: number; period_end: string | null; received_date?: string | null }
    | { type: 'arrivals'; title: string; period_end: string; documents: Array<MessageBase & { type: 'document'; document_id: string; title: string; doc_type: string | null; doc_type_words: string; pages: number; period_end: string | null; received_date?: string | null }> }
    | { type: 'held'; document_id: string; title: string; reason: string }
    | { type: 'draft'; /** The engine's answer for this viewer; absent from an older server. */ may_write?: boolean; write_refusal?: string | null; draft_id: string; borrower_id: string; to: string; subject: string; body: string; kind: string; status: 'draft' | 'sent' | 'withdrawn'; created_by: string; /** Who drafted it, by kind: Squad (an agent) or a person. */ created_by_kind?: 'squad' | 'user'; created_at: string; edited_by: string | null; sent_by: string | null; sent_at: string | null; work_item_id: string | null }
    | { type: 'decision'; work_item_id: string; decision: string | null; decision_words?: string; reason: string; by: string; by_id: string }
    | { type: 'handoff'; work_item_id: string; assigned_to: string | null; assigned_to_id: string | null; by: string; view?: string | null }
    | { type: 'returned'; work_item_id: string; reason: string; by: string; to: string | null }
    | { type: 'attached'; work_item_id: string; document_id: string; title: string; note: string; by: string; by_kind: 'squad' | 'user' }
    | { type: 'qa'; question: string; answer: string; fact_ids: string[]; citations: Array<{ document_id: string; page: number }>; status: string; run_id: string; asked_by: string }
  );
/** One line of "Open on this client": an open case or question, or an unsent draft. */
export interface OpenLine { message_id: string; work_item_id: string | null; kind: 'case' | 'ask' | 'draft'; title: string; severity: string | null; needs_you: boolean; state: string; month: string; created_by_kind?: 'squad' | 'user' | null }
/** A month of history, folded to one counted line; only the newest is open on arrival. */
export interface ThreadMonth { month: string; label: string; summary: string; count: number; expanded: boolean }
export interface Thread {
  borrower: { id: string; code: string; name: string; template_id: string };
  head_seq: number;
  opening_id: string | null;
  /** Every message carries `month` ("2024-09") on a current server. */
  messages: Array<ThreadMessage & { month?: string }>;
  open?: OpenLine[];
  months?: ThreadMonth[];
}
/** One line of "How I got here", every word served (final fix round, I1). `failed` marks a run that did not complete. */
export interface TrailStep { n: number; who: string; role_line: string; text: string; check: string; failed?: boolean; run_id: string | null }
/** A calculation input: `label` is the served name of its stored line; the key is never shown. */
export interface TrailInput { label?: string | null; key?: string; fact_id?: string; value?: unknown }
export interface Trail {
  work_item_id: string;
  steps: TrailStep[];
  calculation: { id: string; formula_key: string; label: string | null; inputs: TrailInput[]; outputs: Record<string, unknown> } | null;
  /** A guardrail check in words: what it found, and what was done about it ('' when no table names the action). */
  checks: Array<{ words: string; action_words: string; layer_words: string }>;
}
/** A draft as returned by the draft routes; sending records who sent it and delivers nothing. */
export type DraftMessage = Extract<ThreadMessage, { type: 'draft' }>;
export type Draft = Omit<DraftMessage, 'id' | 'ts' | 'type'>;
export type DraftSendResult = Draft & { delivered: false };
export interface TrackRecordRow {
  task: string;
  agent_name: string;
  agent_label: string;
  task_label: string;
  right: number;
  corrected: number;
  unreviewed: number;
  checked: number;
  since: string;
  last_correction_at: string | null;
}
export interface CaseHistoryEntry { kind: 'routed' | 'returned' | 'evidence_attached'; seq: number; at: string; by: string; by_id: string; to: string | null; to_id: string | null; text: string; document_id: string | null }
export interface CaseDecisionOption { id: string; label: string; hint: string; needs_reason: boolean; permitted: boolean }
export interface CaseNeed {
  index: number;
  doc_type: string;
  period_end: string;
  words: string;
  state: 'attached' | 'requested_from_client' | 'waiting_for_you' | 'not_gathered';
  state_words: string;
  document_id: string | null;
  question_id: string | null;
  draft_id: string | null;
}
export interface NeedInput { doc_type: string; period_end: string }
export interface CaseView {
  work_item_id: string;
  borrower: { id: string; code: string; name: string };
  item_type: string;
  title: string;
  question: string;
  severity: string;
  status: string;
  due_date: string | null;
  decision: string | null;
  decision_words: string | null;
  decision_reason: string;
  decided_by: string | null;
  requires_second_person: boolean;
  with: string | null;
  state_words: string;
  needs_you: boolean;
  view: { text: string; by: string; at: string } | null;
  /** Send first's exception: the client has no analyst, so the case came to this approver without a view. */
  direct_words?: string | null;
  /** The served line for a case that is not this viewer's to decide ("... not yours to decide yet." while it waits for the send). */
  not_yours_words?: string;
  /** Who a return goes to: the client's current analyst for a case she sent, else the person who sent it. */
  return_to?: string | null;
  needs: CaseNeed[];
  history: CaseHistoryEntry[];
  attached: Array<{ document_id: string; title: string; by: string; note: string }>;
  candidates: Array<{ document_id: string; title: string; doc_type: string | null; pages: number }>;
  decisions: CaseDecisionOption[];
  route_to: Array<{ id: string; name: string; title: string }>;
  may_route: boolean;
  may_return: boolean;
  may_attach: boolean;
  /** The engine's answer for this viewer: the case is theirs to hold, so they may keep, enter or reject a held figure. */
  may_repair: boolean;
  /** Why Route is not offered yet (Squad waits for a person to confirm a document), or null. */
  route_blocked_words: string | null;
  /** True where an agent investigates this kind of case, so its absence is worth saying (look batch 2). */
  recommendation_expected?: boolean;
}
export interface ApprovalRow {
  work_item_id: string;
  borrower_id: string;
  borrower_code: string;
  borrower_name: string;
  title: string;
  /** The title without the client's name in front, for a row that already names the client. */
  subject?: string;
  severity: string;
  due_date: string | null;
  view: string | null;
  routed_by: string | null;
  routed_at: string | null;
  /** Send first's exception: the client has no analyst, so the case came here without a view. */
  direct_words?: string | null;
  returns: number;
  /** "waiting 3 days", counted by the server from when it was sent. */
  age_words?: string;
  /** The case header's one line about the send: "Sent by Priya Raman today", "Sent by Priya Raman · waiting 3 days". */
  sent_words?: string | null;
}

export interface MeasurePoint { period_end: string; fact: FactSummary | null; note: string | null }
export interface MeasureSeries { kind: 'rml' | 'headroom'; label: string; points: MeasurePoint[] }
export interface FundingEventRow { id: string; kind: string; amount: string; expected_close: string; status: string; evidence_document_ids: string[] }

export interface PortfolioRow {
  borrower_id: string; code: string; name: string; analyst: string | null; mine: boolean; open: number; measure: MeasureSeries;
  /** the most severe open case, served with its words; null when nothing is open */
  status?: 'critical' | 'high' | 'medium' | 'low' | null; status_words?: string | null;
}
export interface PortfolioSection { template_id: 'vc-1' | 'ci-1'; title: string; measure_label: string; rows: PortfolioRow[] }
export interface Habit { id: string; text: string; by: string; at: string }
export interface LessonRow extends Habit { topic: string; tag: string | null; work_item_id: string | null }

/** The client file's Documents view, served with its counts (`GET /borrowers/{id}/document-shelf`). */
export interface ShelfDocument {
  id: string; title: string; short_title: string; doc_type: string | null; kind: string; standing: 'on_file' | 'held';
  status: string; period_end: string | null; received_date: string | null; page_count: number | null;
}
export interface ShelfFacet { id: string; label: string; count: number }
export interface DocumentShelf {
  total: number; kinds: ShelfFacet[]; standings: ShelfFacet[]; periods: Array<{ period_end: string | null; count: number }>;
  documents: ShelfDocument[];
}
