import { Link } from '@tanstack/react-router';
import { useEffect, useState } from 'react';
import { useAuth } from '@/auth/context';
import { word } from '@/api/words';
import { formatDate } from '@/design';
import { AgentBody } from '@/source/AgentBody';
import { useBriefing, type CopilotReply } from '../api/hooks';
import type { BriefingItem } from '../api/types';
import { threadHref } from '../links';
import { SquadMark } from '../mark/SquadMark';
import { usePresence } from '../presence/Presence';
import { severityTagClass } from '../severity';
import { AskReply } from '../thread/AskReply';
import { Composer } from '../thread/Composer';

const count = (n: number) => (n === 1 ? '1 needs you' : `${n} need you`);
/** Severity is a capsule only where it changes what a person does first: critical and high (look audit 02). */
const LOUD = new Set(['critical', 'high']);

/** The row's group, as the server names it (`briefing.py`): the browser holds no second rule for it. */
const groupOf = (i: BriefingItem) => i.group;

function Severity({ severity }: { severity: string }) {
  return LOUD.has(severity)
    ? <span className={severityTagClass(severity)}>{word('severities', severity)}</span>
    : <span className="sq-sr">{word('severities', severity)}: </span>;
}

/** What a row says on its right: only a state that differs from its group's heading. Squad's own question is Squad's
 * colour, with its mark. */
function RowState({ item }: { item: BriefingItem }) {
  const text = item.row_state === undefined ? item.state : item.row_state;
  if (!text) return null;
  if (item.kind === 'question') return <span className="sq-state sq-state-squad"><SquadMark size={14} /> {text}</span>;
  return <span className={item.needs_you ? 'sq-state sq-state-needs' : 'sq-state'}>{text}</span>;
}

function Row({ item, showClient = true }: { item: BriefingItem; showClient?: boolean }) {
  const href = threadHref(item.borrower_code, item.work_item_id ?? undefined);
  // who it waits on is a sentence, not a state: it goes under the title, in full, never squeezed on the right
  const under = groupOf(item) === 'waiting';
  return (
    <li>
      <Link {...href} className={item.needs_you ? 'sq-row sq-row-needs' : 'sq-row'}>
        <span className={`sq-dotmark sq-sev-${item.severity}`} aria-hidden />
        <span className="sq-grow sq-rowtext">
          {/* the server's subject has the client's name taken off the front: the row names the client once */}
          <span className="sq-rowtitle">{showClient ? <><b>{item.borrower_name}</b><span className="sq-muted"> · {item.subject ?? item.title}</span></> : item.subject ?? item.title}</span>
          {under ? <span className="sq-faint sq-block">{item.state}</span> : null}
        </span>
        <Severity severity={item.severity} />
        {under ? null : <RowState item={item} />}
      </Link>
    </li>
  );
}

/** The most serious thing that needs this person, set out larger: client and title, one line of why, the due date,
 * then the action. Which item leads is the server's (`lead`); the card is the row's own link. */
function Lead({ item }: { item: BriefingItem }) {
  const href = threadHref(item.borrower_code, item.work_item_id ?? undefined);
  const state = item.row_state === undefined ? item.state : item.row_state;
  return (
    <li>
      <Link {...href} className="sq-lead" data-lead="">
        <span className="sq-leadtop">
          <span className={`sq-dotmark sq-sev-${item.severity}`} aria-hidden />
          <Severity severity={item.severity} />
          {state ? <span className="sq-state sq-state-needs">{state}</span> : null}
        </span>
        <span className="sq-leadtitle"><b>{item.borrower_name}</b> · {item.subject ?? item.title}</span>
        {item.why ? <span className="sq-leadwhy">{item.why}</span> : null}
        <span className="sq-leadfoot">
          {item.due_date ? <span className="sq-faint">Due {formatDate(item.due_date)}</span> : <span />}
          <span className="sq-btn sq-btn-primary" aria-hidden>Open the case</span>
        </span>
      </Link>
    </li>
  );
}

/** A question about the whole portfolio: no thread holds it, so the answer is shown here, under the same guarantees. */
function PortfolioAsk() {
  const [reply, setReply] = useState<CopilotReply | null>(null);
  return (
    <section aria-label="Ask about the portfolio">
      <h2 className="sq-h2">Ask Squad</h2>
      <Composer borrowerId={null} onReply={setReply} />
      {reply ? <AskReply reply={reply} /> : null}
    </section>
  );
}

/** While the briefing loads: the mark works and three rows hold the shape of what is coming (look audit 33). The
 * placeholders do not move: nothing animates longer than 240 ms, and nothing at all under reduced motion. */
function Loading() {
  const { beginWork } = usePresence();
  useEffect(() => beginWork(), [beginWork]);
  return (
    <div className="sq-home" aria-busy="true">
      <p role="status" className="sq-muted">Squad is reading the overnight record.</p>
      <ul className="sq-list" aria-hidden data-skeleton="">
        {[0, 1, 2].map((n) => (
          <li key={n} className="sq-row sq-skel-row"><span className="sq-skel sq-skel-dot" /><span className="sq-skel sq-skel-line" /><span className="sq-skel sq-skel-tag" /></li>
        ))}
      </ul>
    </div>
  );
}

export function SquadHome() {
  const { user } = useAuth();
  const briefing = useBriefing();
  if (briefing.isPending) return <Loading />;
  if (briefing.error || !briefing.data)
    return (
      <div role="alert">
        <p>The briefing could not be loaded.</p>
        <button type="button" className="sq-btn" onClick={() => void briefing.refetch()}>Try again</button>
      </div>
    );
  const { items, overnight, counts, lead: leadKey } = briefing.data;
  const needs = items.filter((i) => groupOf(i) === 'needs_you');
  const waiting = items.filter((i) => groupOf(i) === 'waiting');
  const decided = items.filter((i) => groupOf(i) === 'decided');
  const watching = items.filter((i) => groupOf(i) === 'watching');
  const lead = needs.find((i) => i.key === leadKey);
  const clients = [...new Map(watching.map((i) => [i.borrower_id, i.borrower_name])).entries()];
  return (
    <div className="sq-home" data-ready="">
      <h1 className="sq-h1">{briefing.data.greeting ?? `Hello, ${user?.name.split(' ')[0] ?? 'there'}.`}</h1>
      <h2 className="sq-lede">{needs.length ? count(needs.length) : 'Nothing needs you.'}</h2>
      {needs.length > 0 ? (
        <section aria-labelledby="sq-needs-h">
          {/* the lede above already says how many: the heading does not repeat it */}
          <h2 id="sq-needs-h" className="sq-h2">Needs you</h2>
          <ul className="sq-list" aria-label="Needs you">
            {lead ? <Lead item={lead} /> : null}
            {needs.filter((i) => i !== lead).map((i) => <Row key={i.key} item={i} />)}
          </ul>
        </section>
      ) : null}
      {waiting.length > 0 ? (
        <section aria-labelledby="sq-waiting-h">
          <h2 id="sq-waiting-h" className="sq-h2">Waiting on others{counts ? ` · ${counts.waiting}` : ''}</h2>
          <ul className="sq-list" aria-label="Waiting on others">{waiting.map((i) => <Row key={i.key} item={i} />)}</ul>
        </section>
      ) : null}
      {clients.length > 0 ? (
        <details className="sq-group sq-watching">
          <summary><h2 className="sq-h2 sq-summaryh">Watching{counts ? ` · ${counts.watching} ${counts.watching === 1 ? 'client' : 'clients'}` : ''}</h2></summary>
          <ul className="sq-watchlist" aria-label="Watching">
            {clients.map(([id, name]) => {
              const rows = watching.filter((i) => i.borrower_id === id);
              const first = rows[0]!;
              return (
                <li key={id}>
                  <Link {...threadHref(first.borrower_code)} className="sq-watchrow">
                    <span className={`sq-dotmark sq-sev-${first.severity}`} aria-hidden />
                    <span className="sq-grow"><b>{name}</b> <span className="sq-faint">· {rows.map((r) => r.subject ?? r.title).join('; ')}</span></span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </details>
      ) : null}
      {decided.length > 0 ? (
        <details className="sq-group">
          <summary><h2 className="sq-h2 sq-summaryh">Recently decided</h2></summary>
          <ul className="sq-list" aria-label="Recently decided">{decided.map((i) => <Row key={i.key} item={i} />)}</ul>
        </details>
      ) : null}
      {overnight.length > 0 ? (
        <details className="sq-group">
          <summary><h2 className="sq-h2 sq-summaryh">What Squad did overnight ({overnight.length})</h2></summary>
          <ul className="sq-list" aria-label="Overnight">
            {overnight.map((o) => (
              <li key={`${o.agent_name}|${o.finished_at}|${o.borrower_id}`} className="sq-card sq-squad">
                <p className="sq-faint"><b>{o.agent_label}</b> · {o.borrower_name}</p>
                <AgentBody text={o.text} />
              </li>
            ))}
          </ul>
        </details>
      ) : null}
      <PortfolioAsk />
    </div>
  );
}
