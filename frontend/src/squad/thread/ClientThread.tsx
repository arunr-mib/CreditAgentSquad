// frontend/src/squad/thread/ClientThread.tsx
import { ClientOwner } from '../shell/ClientOwner';
import { Link, useParams, useSearch } from '@tanstack/react-router';
import { useCallback, useEffect, useRef, useState } from 'react';
import { useBorrowerByCode } from '@/api/hooks';
import { word } from '@/api/words';
import { useThread } from '../api/hooks';
import type { OpenLine, Thread } from '../api/types';
import { clientFile, threadHref } from '../links';
import { SquadMark } from '../mark/SquadMark';
import { severityTagClass } from '../severity';
import { Composer } from './Composer';
import { MessageView } from './messages';

type Message = Thread['messages'][number];
const monthOf = (m: Message) => m.month ?? m.ts.slice(0, 7);

/** Scrolls once the browser has drawn the frame, so the router's own scroll on a navigation cannot undo it (audit 10a:
 * "See the case" left the view at the top). */
function scrollSoon(selector: string) {
  const go = () => document.querySelector(selector)?.scrollIntoView?.({ block: 'start' });
  if (typeof requestAnimationFrame === 'function') requestAnimationFrame(() => requestAnimationFrame(go));
  else go();
}

/** "Open on this client" (owner, 8 Dec 2026): what is open, one line each, most serious first, as the server lists it.
 * A case or question opens in place through the address; an unsent draft opens its month and is scrolled to. */
function OpenStrip({ lines, code, onReveal }: { lines: OpenLine[]; code: string; onReveal: (line: OpenLine) => void }) {
  return (
    <section className="sq-openstrip" aria-labelledby="sq-open-h" data-open-strip="">
      <h2 id="sq-open-h" className="sq-h2">Open on this client</h2>
      {lines.length === 0 ? (
        <p className="sq-muted">Nothing is open on this client.</p>
      ) : (
        <ul className="sq-openlist">
          {lines.map((l) => {
            const body = (
              <>
                {/* the dot is severity (critical, high); a draft gets Squad's dot only when Squad wrote it (review M6) */}
                {l.severity ? <span className={`sq-dotmark sq-sev-${l.severity}`} aria-hidden />
                  : <span className={l.created_by_kind === 'squad' ? 'sq-dotmark sq-dot-squad' : 'sq-dotmark sq-dot-none'} aria-hidden />}
                <span className="sq-grow sq-openttl">{l.title}</span>
                {l.severity === 'critical' || l.severity === 'high' ? <span className={severityTagClass(l.severity)}>{word('severities', l.severity)}</span> : null}
                {/* Squad's question is Squad's colour with its mark, as on home; a state that needs this person is plain ink
                    semibold, never a capsule beside the severity capsule (owner ruling, review I2) */}
                {/* lavender only for Squad's question itself; "Returned to you" or "Yours to send" on a question is the
                    person's turn, so it is ink like any other needs-you state (re-review M-d) */}
                {l.kind === 'ask' && l.state === 'Squad asks' ? <span className="sq-state sq-state-squad"><SquadMark size={14} /> {l.state}</span>
                  : l.needs_you ? <span className="sq-needsword">{l.state}</span> : <span className="sq-openstate sq-muted">{l.state}</span>}
              </>
            );
            return (
              <li key={l.message_id}>
                {l.work_item_id && l.kind !== 'draft' ? (
                  <Link {...threadHref(code, l.work_item_id)} className="sq-openrow">{body}</Link>
                ) : (
                  <button type="button" className="sq-openrow" onClick={() => onReveal(l)}>{body}</button>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}

export function ClientThread() {
  const { code } = useParams({ strict: false }) as { code: string };
  const { case: focusId } = useSearch({ strict: false }) as { case?: string };
  const { borrower, notFound, error: borrowersError, refetch: refetchBorrowers } = useBorrowerByCode(code);
  const thread = useThread(borrower?.id);
  // months a person opened or closed by hand; otherwise the server's choice (only the newest is open)
  const [toggled, setToggled] = useState<Record<string, boolean>>({});

  const focusMonth = focusId ? thread.data?.messages.find((m) => 'work_item_id' in m && m.work_item_id === focusId && (m.type === 'case' || m.type === 'ask')) : undefined;
  const scrolled = useRef<string | undefined>(undefined);
  useEffect(() => {
    if (!focusId || scrolled.current === focusId || !thread.data) return;
    if (!document.querySelector('[data-focused="true"]')) return;
    scrolled.current = focusId;
    // To the start of what is new for this case, not the bottom of the thread; once per case, so a poll never re-scrolls.
    scrollSoon('[data-focused="true"]');
  }, [focusId, thread.data, toggled]);
  // Once more when the case panel says it has drawn (audit 10a): before that the page may be too short to bring the
  // case up. Once per case, whatever the thread's polls do meanwhile (review M9).
  const panelScrolled = useRef<string | undefined>(undefined);
  const onCaseReady = useCallback(() => {
    if (!focusId || panelScrolled.current === focusId) return;
    panelScrolled.current = focusId;
    scrollSoon('[data-focused="true"]');
  }, [focusId]);

  const opened = useRef<string | undefined>(undefined);
  useEffect(() => {
    const data = thread.data;
    // With the open strip at the top, the thread opens on it; only a client with nothing open opens at its newest entry.
    if (focusId || !data?.opening_id || opened.current === data.borrower.id || (data.open?.length ?? 0) > 0) return;
    if (!document.querySelector(`[data-message-id="${data.opening_id}"]`)) return;
    opened.current = data.borrower.id;
    scrollSoon(`[data-message-id="${data.opening_id}"]`);
  }, [focusId, thread.data]);

  if (notFound) {
    return (
      <div role="alert" className="sq-card">
        <p>There is no client with that code.</p>
        <Link to="/" className="sq-link">Back to Squad</Link>
      </div>
    );
  }
  if (!borrower && borrowersError) {
    return (
      <div role="alert" className="sq-card">
        <p>The client list could not be loaded.</p>
        <button type="button" className="sq-btn" onClick={() => void refetchBorrowers()}>Try again</button>
      </div>
    );
  }
  if (!borrower || thread.isPending) return <p role="status" className="sq-muted">Opening the thread.</p>;
  if (thread.error || !thread.data) return <p role="alert">The thread could not be loaded. Try again in a moment.</p>;
  const { messages, months, open } = thread.data;
  const isOpen = (month: string, expanded: boolean) => toggled[month] ?? (expanded || (focusMonth !== undefined && monthOf(focusMonth) === month));
  const reveal = (line: OpenLine) => {
    setToggled((t) => ({ ...t, [line.month]: true }));
    scrollSoon(`[data-message-id="${line.message_id}"]`);
  };
  const view = (m: Message) => (
    <div key={m.id} data-message-id={m.id}>
      <MessageView message={m} thread={messages} borrowerCode={borrower.code} onCaseReady={onCaseReady}
        focused={Boolean(focusId) && 'work_item_id' in m && m.work_item_id === focusId && (m.type === 'case' || m.type === 'ask')} />
    </div>
  );
  return (
    <section className="sq-thread" aria-label={`${borrower.name} thread`} data-ready="">
      <header className="sq-threadhead">
        <div>
          <h1 className="sq-h1">{borrower.name}</h1>
          <ClientOwner analyst={borrower.analyst} lookOnly={borrower.look_only} />
        </div>
        <Link to={clientFile(borrower.code)} className="sq-link">Open in client file</Link>
      </header>
      {open && messages.length > 0 ? <OpenStrip lines={open} code={borrower.code} onReveal={reveal} /> : null}
      {messages.length === 0 ? (
        <div className="sq-empty">
          <p className="sq-emptytitle">{word('screen', 'thread_empty_title')}</p>
          <p className="sq-muted">{word('screen', 'thread_empty_why')}</p>
        </div>
      ) : null}
      <div className="sq-messages">
        {months && months.length > 0 ? (
          <>
            <h2 className="sq-h2 sq-historyh">History</h2>
            {months.map((g) => (
              <details key={g.month} className="sq-month" data-month={g.month} open={isOpen(g.month, g.expanded)}
                onToggle={(e) => {
                  const now = e.currentTarget.open;
                  if (now !== isOpen(g.month, g.expanded)) setToggled((t) => ({ ...t, [g.month]: now }));
                }}>
                <summary className="sq-monthsum"><b>{g.label}</b> <span className="sq-faint">· {g.summary}</span></summary>
                <div className="sq-monthbody">{messages.filter((m) => monthOf(m) === g.month).map(view)}</div>
              </details>
            ))}
          </>
        ) : messages.map(view)}
      </div>
      <Composer borrowerId={borrower.id} borrowerName={borrower.name} />
    </section>
  );
}
