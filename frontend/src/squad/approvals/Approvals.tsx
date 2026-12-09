import { Link, useNavigate, useSearch } from '@tanstack/react-router';
import { useEffect, useState } from 'react';
import { word } from '@/api/words';
import { useApprovals } from '../api/hooks';
import type { ApprovalRow } from '../api/types';
import { CasePanel } from '../case/CasePanel';
import { threadHref } from '../links';
import { severityTagClass } from '../severity';
import { Trail } from '../thread/Trail';

const waits = (n: number) => (n === 1 ? '1 decision waits for you' : `${n} decisions wait for you`);

/** From this width the list and the open case sit side by side, and the first decision opens by itself (look audit,
 * Approvals). Narrower, the list takes the full width and a case opens on its own view. */
const SIDE_BY_SIDE = 1440;

function useSideBySide(): boolean {
  const [wide, setWide] = useState(() => window.innerWidth >= SIDE_BY_SIDE);
  useEffect(() => {
    const onResize = () => setWide(window.innerWidth >= SIDE_BY_SIDE);
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, []);
  return wide;
}

/** Critical and high carry a capsule; medium and low are plain words, for a screen reader only (colour is meaning). */
function Severity({ severity }: { severity: string }) {
  return severity === 'critical' || severity === 'high' ? (
    <span className={severityTagClass(severity)}>{word('severities', severity)}</span>
  ) : (
    <span className="sr-only">{word('severities', severity)}</span>
  );
}

/** The case pane's header: the client, the case title, its severity, and who sent it with how long it has waited (or
 * that it came directly), all from the approvals row the server served. This is the one "sent" line on the pane: the
 * case below does not repeat it (review I3), and the line says "sent" once (`sent_words`, re-review M-a). The age is
 * counted by the server in calendar days on the workspace clock, so no clock time is set beside it (review I1). */
function CaseHeader({ row }: { row: ApprovalRow }) {
  return (
    <header className="sq-casehead" data-case-header="">
      <p className="sq-casehead-client">{row.borrower_name}</p>
      <h2 className="sq-casehead-title">{row.subject ?? row.title}</h2>
      <p className="sq-casehead-meta">
        <Severity severity={row.severity} />
        {row.sent_words ? (
          <span className="sq-muted">{row.sent_words}</span>
        ) : row.direct_words ? (
          <span className="sq-muted">{row.direct_words}</span>
        ) : null}
      </p>
    </header>
  );
}

/** The credit officer's decisions: each with the case, its evidence and the analyst's view; the case opens beside the list. */
export function Approvals() {
  const { case: selected } = useSearch({ strict: false }) as { case?: string };
  const approvals = useApprovals();
  const navigate = useNavigate();
  const wide = useSideBySide();
  const first = approvals.data?.[0]?.work_item_id;
  // side by side, the most serious decision (the server's first row) is open before anyone chooses
  useEffect(() => {
    if (wide && !selected && first) void navigate({ to: '/approvals', search: { case: first }, replace: true });
  }, [wide, selected, first, navigate]);
  if (approvals.isPending) return <p role="status" className="sq-muted">Gathering the decisions that wait for you.</p>;
  if (approvals.error || !approvals.data)
    return (
      <div role="alert">
        <p>The decisions could not be loaded.</p>
        <button type="button" className="sq-btn" onClick={() => void approvals.refetch()}>Try again</button>
      </div>
    );
  const rows = approvals.data;
  const current = rows.find((r) => r.work_item_id === selected);
  const list = (
    <ul className="sq-list" aria-label="Decisions waiting">
      {rows.map((r) => (
        <li key={r.work_item_id}>
          <Link to="/approvals" search={{ case: r.work_item_id }} className="sq-row" aria-current={r.work_item_id === selected ? 'true' : undefined}>
            <span className={`sq-dotmark sq-sev-${r.severity}`} aria-hidden />
            <span className="sq-grow sq-rowtext">
              {/* the title wraps once at most (two lines, never cut mid-word on one line: re-review M-c); the age and
                  the view stay on one line, cut with an ellipsis; the full text is on the case, and in the row's title */}
              <span className="sq-rowtitle" title={`${r.borrower_name} · ${r.subject ?? r.title}`}><b>{r.borrower_name}</b><span className="sq-muted"> · {r.subject ?? r.title}</span></span>
              {r.view || r.direct_words || r.age_words ? (
                <span className="sq-faint sq-block sq-oneline" title={r.view ?? r.direct_words ?? undefined}>
                  {r.age_words ? <span className="sq-age">{r.age_words}</span> : null}
                  {r.age_words && (r.view || r.direct_words) ? ' · ' : null}
                  {r.view ? `${r.routed_by}: ${r.view}` : r.direct_words}
                </span>
              ) : null}
            </span>
            <Severity severity={r.severity} />
            {r.returns > 0 ? <span className="sq-faint">returned {r.returns === 1 ? 'once' : `${r.returns} times`}</span> : null}
          </Link>
        </li>
      ))}
    </ul>
  );
  const pane = selected ? (
    <div className="sq-approvalcase">
      {current ? <CaseHeader row={current} /> : null}
      <CasePanel workItemId={selected} sentShown={Boolean(current?.routed_by)} directShown={!current?.sent_words && Boolean(current?.direct_words)} onOpenCase={(id) => void navigate({ to: '/approvals', search: { case: id } })} />
      <Trail workItemId={selected} />
      {current ? (
        <Link {...threadHref(current.borrower_code, selected)} className="sq-link">Open in {current.borrower_name}’s thread</Link>
      ) : null}
    </div>
  ) : null;
  return (
    <div className="sq-approvals" data-ready="" data-layout={wide ? 'split' : 'single'}>
      <h1 className="sq-h1">Approvals</h1>
      <h2 className="sq-lede">{rows.length ? waits(rows.length) : 'Nothing waits for your decision.'}</h2>
      {wide ? (
        <div className="sq-split">
          {list}
          <div>{pane}</div>
        </div>
      ) : selected ? (
        <>
          <Link to="/approvals" search={{ case: undefined }} className="sq-link sq-back">All decisions</Link>
          {pane}
        </>
      ) : (
        list
      )}
    </div>
  );
}
