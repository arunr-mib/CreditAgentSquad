// frontend/src/squad/clientfile/views.tsx
import { Link } from '@tanstack/react-router';
import { Check } from 'lucide-react';
import { useMemo, useState } from 'react';
import {
  useActions, useBorrowerCovenants, useBorrowerOverview, useBorrowerTerms, useFactsById,
  useReviewSheet, useReviewSheets, useSignals, useSpread, useTimeline,
} from '@/api/hooks';
import type { BorrowerRow, FactSummary, LedgerEvent } from '@/api/schema';
import type { MeasurePoint, MeasureSeries } from '../api/types';
import { word } from '@/api/words';
import { formatDate } from '@/design';
import { outcomeOf } from '@/domain/labels';
import { RunStage } from '@/squad/clientfile/RunStage';
import { Commentary } from '@/squad/clientfile/review/Commentary';
import { Absent, FactFigure, SourcedFigure } from '@/source/figures';
import { useDocumentTypeWords, useFundingEvents, useLessons, useMeasure, useTrackRecord } from '../api/hooks';
import { SignalList } from './SignalList';
import { Time } from '../thread/Time';
import { BorrowingBase } from './BorrowingBase';
import { MeasureNow, TrendBars } from './Measure';

type Props = { borrower: BorrowerRow };

function Loading({ what }: { what: string }) {
  return <p role="status" className="sq-muted">Reading {what}.</p>;
}
function Failed({ what }: { what: string }) {
  return <p role="alert">{what} could not be loaded. Try again in a moment.</p>;
}

/** The client file's overview (look audit 20): two columns, each card as tall as its content. A card with nothing in it
 * is not drawn; what is missing is said once, in one line at the end, in the server's words. */
export function Overview({ borrower }: Props) {
  const overview = useBorrowerOverview(borrower.id);
  const measure = useMeasure(borrower.id);
  const signals = useSignals({ borrower_id: borrower.id });
  const track = useTrackRecord(borrower.id);
  const lessons = useLessons(borrower.id);
  if (overview.isPending) return <Loading what="the overview" />;
  if (overview.error || !overview.data) return <Failed what="The overview" />;
  const { exposure, cycle } = overview.data;
  const hasExposure = Object.keys(exposure).length > 0;
  const signalRows = signals.data ?? [];
  const trackRows = track.data ?? [];
  const lessonRows = lessons.data ?? [];
  // only what has loaded and is empty is said to be missing; a list still loading is neither drawn nor listed
  const missing = [
    !hasExposure ? 'overview_exposure' : null,
    signals.data && signalRows.length === 0 ? 'overview_signals' : null,
    track.data && trackRows.length === 0 ? 'overview_track_record' : null,
    lessons.data && lessonRows.length === 0 ? 'overview_lessons' : null,
  ].filter((k): k is string => k !== null);
  return (
    <div className="sq-overview">
      <section className="sq-card" aria-label="This cycle">
        <h2 className="sq-h2">This cycle</h2>
        {cycle ? (
          <>
            <p className="sq-cycleline">Period ended {formatDate(cycle.period_end)} · {cycle.status === 'closed' ? 'closed' : `at ${(cycle.stage_label ?? cycle.stage).toLowerCase()}`}</p>
            {cycle.status !== 'closed' ? <RunStage cycle={cycle} code={borrower.code} /> : null}
          </>
        ) : <p className="sq-muted">No cycle has been opened for this client yet.</p>}
      </section>
      <section className="sq-card" aria-label={measure.data?.label ?? 'Measure'} data-measure>
        <h2 className="sq-h2">{measure.data?.label ?? 'Measure'}</h2>
        {measure.data ? <MeasureCard series={measure.data} /> : <Loading what="the measure" />}
      </section>
      {hasExposure ? (
        <section className="sq-card" aria-label="Exposure">
          <h2 className="sq-h2">Exposure</h2>
          <dl className="sq-defs">
            {Object.entries(exposure).map(([key, fact]) => (
              <div key={key}><dt>{fact?.label ?? key}</dt><dd>{fact ? <FactFigure fact={fact} /> : <Absent />}</dd></div>
            ))}
          </dl>
        </section>
      ) : null}
      {signalRows.length > 0 ? (
        <section className="sq-card" aria-label="Signals">
          <h2 className="sq-h2">Signals</h2>
          <SignalList signals={signalRows} />
        </section>
      ) : null}
      {trackRows.length > 0 ? (
        <section className="sq-card sq-span" aria-label="Track record">
          <h2 className="sq-h2">Track record</h2>
          <div className="sq-tablewrap">
            <table className="sq-table">
              <thead><tr><th scope="col">Task</th><th scope="col" className="sq-num">Checked</th><th scope="col" className="sq-num">Right</th><th scope="col" className="sq-num">Corrected</th><th scope="col" className="sq-num">Not yet reviewed</th><th scope="col">Last correction</th></tr></thead>
              <tbody>
                {trackRows.map((t) => (
                  <tr key={`${t.agent_name}|${t.task}`}>
                    <th scope="row">{t.agent_label} · {t.task_label} <span className="sq-faint">since {formatDate(t.since)}</span></th>
                    <td className="sq-num">{t.checked}</td><td className="sq-num">{t.right}</td><td className="sq-num">{t.corrected}</td><td className="sq-num">{t.unreviewed}</td>
                    <td>{t.last_correction_at ? formatDate(t.last_correction_at) : <span className="sq-faint" aria-label={word('screen', 'terms_no_correction')}>–</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}
      {lessonRows.length > 0 ? (
        <section className="sq-card" aria-label="What Squad remembers">
          <h2 className="sq-h2">What Squad remembers</h2>
          <ul className="sq-plainlist">{lessonRows.map((l) => <li key={l.id}>{l.text} <span className="sq-faint">· {l.by}, <Time ts={l.at} /></span></li>)}</ul>
        </section>
      ) : null}
      {missing.length > 0 ? (
        <p className="sq-faint sq-span sq-notonfile" data-not-on-file="">{word('screen', 'not_on_file')}: {missing.map((k) => word('screen', k)).join(', ')}.</p>
      ) : null}
    </div>
  );
}

/** The measure now (its stored figure with its source), then the trend bars between the first and the last period's
 * stored figures, each with its source and its date, so the plot has a scale and no number of its own. */
function MeasureCard({ series }: { series: MeasureSeries }) {
  const first = series.points[0];
  const last = series.points.at(-1);
  const end = (p: MeasurePoint | undefined) => (!p ? null : p.fact ? <FactFigure fact={p.fact} /> : <span className="sq-faint">{p.note ?? word('screen', 'not_measured')}</span>);
  return (
    <>
      <span data-measure-now className="sq-measurenow"><MeasureNow series={series} /></span>
      {series.points.length > 1 ? (
        <div className="sq-trend">
          <span className="sq-trendend">{end(first)}<span className="sq-faint sq-trenddate">{first ? formatDate(first.period_end) : null}</span></span>
          <TrendBars points={series.points} label={series.label} />
          <span className="sq-trendend sq-trendlast">{end(last)}<span className="sq-faint sq-trenddate">{last ? formatDate(last.period_end) : null}</span></span>
        </div>
      ) : null}
    </>
  );
}

export function Spreads({ borrower }: Props) {
  const spread = useSpread(borrower.id);
  const periods = useMemo(() => (spread.data?.periods ?? []).slice(-6), [spread.data]);
  const ids = useMemo(() => (spread.data?.lines ?? []).flatMap((l) => periods.map((p) => l.cells[p.period_end]?.fact_id)), [spread.data, periods]);
  const facts = useFactsById(ids);
  if (spread.isPending) return <Loading what="the spread" />;
  if (spread.error || !spread.data) return <Failed what="The spread" />;
  const lines = spread.data.lines.filter((l) => periods.some((p) => l.cells[p.period_end]));
  if (lines.length === 0) return <p className="sq-muted">Nothing has been spread for this client yet.</p>;
  return (
    <div className="sq-tablewrap sq-tablewrap-tall">
      <table className="sq-table" aria-label="Spread">
        <thead className="sq-sticky"><tr><th scope="col">Line</th>{periods.map((p) => <th key={p.period_end} scope="col" className="sq-num sq-nowrap">{formatDate(p.period_end)}{p.months ? ` · ${p.months} mo` : ''}</th>)}</tr></thead>
        <tbody>
          {lines.map((l) => (
            // a total or subtotal (the server's `computed` line) stands out: semibold over a rule; line items are regular
            <tr key={l.key} className={l.computed ? 'sq-total' : undefined}>
              <th scope="row" className="sq-nowrap">{l.label}</th>
              {periods.map((p) => {
                const cell = l.cells[p.period_end];
                const fact: FactSummary | undefined = cell ? facts.data?.[cell.fact_id] : undefined;
                return <td key={p.period_end} className="sq-num">{cell ? (fact ? <FactFigure fact={fact} align="column" /> : <span className="sq-faint">Reading</span>) : <Absent align="column" />}</td>;
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** A covenant outcome in the server's words, coloured by meaning (look audit 22): a breach is a red capsule; a variance
 * needs attention, so it is amber text; compliant in the earlier periods is a quiet check, its word for a screen reader,
 * so the exceptions stand out of the wall of "Compliant". */
function Outcome({ outcome, quiet = false }: { outcome: string; quiet?: boolean }) {
  const label = outcomeOf(outcome).label;
  if (outcome === 'breach' || outcome === 'breach_reported_compliant') return <span className="sq-tag sq-tag-breach">{label}</span>;
  if (outcome === 'compliant_variance') return <span className="sq-attention">{label}</span>;
  if (outcome === 'compliant' && quiet) return <span className="sq-okmark" title={label}><Check size={14} aria-hidden /><span className="sq-sr">{label}</span></span>;
  return <>{label}</>;
}

export function Covenants({ borrower }: Props) {
  const covenants = useBorrowerCovenants(borrower.id);
  const noteWords = useDocumentTypeWords().data?.notes ?? {};
  if (covenants.isPending) return <Loading what="the covenants" />;
  if (covenants.error || !covenants.data) return <Failed what="The covenants" />;
  const { tests, facts } = covenants.data;
  const latest = tests[0]?.period_end ?? null;
  const current = tests.filter((t) => t.period_end === latest);
  if (current.length === 0) return <p className="sq-muted">No covenant has been tested for this client yet.</p>;
  return (
    <div className="sq-tablewrap">
      <p className="sq-faint">Tested for the period ended {formatDate(latest as string)}</p>
      <table className="sq-table" aria-label="Covenants">
        <thead><tr><th scope="col">Covenant</th><th scope="col" className="sq-num">Value</th><th scope="col" className="sq-num">Reported</th><th scope="col" className="sq-num">Limit</th><th scope="col" className="sq-num">Headroom</th><th scope="col">Outcome</th></tr></thead>
        <tbody>
          {current.map((t) => {
            const note = t.note ? (noteWords[t.note] ?? null) : null; // a note code with no served word is not shown (fix round 1, I1)
            return (
              <tr key={t.id}>
                <th scope="row">{t.covenant_name}{t.terms_version ? <span className="sq-faint"> · terms v{t.terms_version.version}</span> : null}</th>
                <td className="sq-num">{t.value_fact_id && facts[t.value_fact_id] ? <FactFigure fact={facts[t.value_fact_id]} align="column" /> : <Absent align="column" reason={note ?? word('screen', 'not_measured')} />}</td>
                <td className="sq-num">{t.reported_fact_id && facts[t.reported_fact_id] ? <FactFigure fact={facts[t.reported_fact_id]} align="column" /> : <Absent align="column" reason="Not reported" />}</td>
                <td className="sq-num">{t.threshold_fact_id && facts[t.threshold_fact_id] ? <FactFigure fact={facts[t.threshold_fact_id]} align="column" /> : <Absent align="column" />}</td>
                <td className="sq-num">{t.headroom_fact_id && facts[t.headroom_fact_id] ? <FactFigure fact={facts[t.headroom_fact_id]} align="column" /> : <Absent align="column" />}</td>
                <td><Outcome outcome={t.outcome} /></td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {(() => {
        const periods = [...new Set(tests.map((t) => t.period_end))].filter((p) => p !== latest).sort().reverse().slice(0, 6);
        if (periods.length === 0) return null;
        const names = [...new Set(tests.map((t) => t.covenant_name))];
        return (
          <>
            <h2 className="sq-h2">Earlier periods</h2>
            <table className="sq-table" aria-label="Earlier periods">
              <thead><tr><th scope="col">Covenant</th>{periods.map((p) => <th key={p} scope="col" className="sq-nowrap">{formatDate(p)}</th>)}</tr></thead>
              <tbody>
                {names.map((name) => (
                  <tr key={name}>
                    <th scope="row">{name}</th>
                    {periods.map((p) => {
                      const t = tests.find((x) => x.covenant_name === name && x.period_end === p);
                      return <td key={p}>{t ? <Outcome outcome={t.outcome} quiet /> : <span className="sq-faint">Not tested</span>}</td>;
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        );
      })()}
    </div>
  );
}

const fundingKind = (kind: string) => word('funding_kinds', kind);

export function Funding({ borrower }: Props) {
  const events = useFundingEvents(borrower.id);
  if (events.isPending) return <Loading what="the funding events" />;
  if (events.error || !events.data) return <Failed what="The funding events" />;
  if (events.data.length === 0) return <p className="sq-muted">No funding event is recorded for this client.</p>;
  return (
    <div className="sq-tablewrap"><table className="sq-table" aria-label="Funding events">
      <thead><tr><th scope="col">Event</th><th scope="col" className="sq-num">Amount</th><th scope="col">Expected close</th><th scope="col">Status</th></tr></thead>
      <tbody>
        {events.data.map((e) => (
          <tr key={e.id}>
            <th scope="row">{fundingKind(e.kind)}</th>
            <td className="sq-num">
              <SourcedFigure value={e.amount} unit="usd" kind="manual" label={`${fundingKind(e.kind)} amount`} align="column"
                source={{ type: 'record', kind: 'manual', title: 'Funding event', value: e.amount, rows: [['Kind', fundingKind(e.kind)], ['Expected close', formatDate(e.expected_close)], ['Status', word('funding_statuses', e.status)]], note: 'Recorded by a person on the funding event; not read from a document.' }} />
            </td>
            <td>{formatDate(e.expected_close)}</td>
            <td>{e.status === 'slipped' ? <span className="sq-tag sq-tag-attention">{word('funding_statuses', e.status)}</span> : word('funding_statuses', e.status)}</td>
          </tr>
        ))}
      </tbody>
    </table></div>
  );
}

/** Each loan as a term list (look audit 25): label left, value right, tabular figures, each figure with its source;
 * the terms in force, then any earlier versions, one line each. Codes read in the server's words. */
export function Loans({ borrower }: Props) {
  const terms = useBorrowerTerms(borrower.id);
  if (terms.isPending) return <Loading what="the loans" />;
  if (terms.error || !terms.data) return <Failed what="The loans" />;
  const sw = (key: string) => word('screen', key);
  return (
    <div className="sq-overview">
      {terms.data.map((loan) => {
        const inForce = loan.terms_versions.find((v) => v.in_force);
        const earlier = loan.terms_versions.filter((v) => v !== inForce);
        const type = word('facility_types', loan.facility_type);
        return (
          <section key={loan.id} className="sq-card" aria-label={loan.name}>
            <h2 className="sq-h2">{loan.name}</h2>
            <dl className="sq-terms">
              <div><dt>{sw('loan_commitment')}</dt><dd>
                <SourcedFigure value={loan.commitment} unit="usd" kind="system" label={`${loan.name} commitment`}
                  source={{ type: 'record', kind: 'system', title: loan.name, value: loan.commitment, rows: [['Loan', loan.code], ['Type', type]], note: 'From the loan record.' }} />
              </dd></div>
              <div><dt>{sw('loan_type')}</dt><dd>{type}</dd></div>
              <div><dt>{sw('loan_code')}</dt><dd><span className="sq-mono">{loan.code}</span></dd></div>
              <div><dt>{sw('loan_terms')}</dt><dd>{inForce ? `v${inForce.version}` : <span className="sq-faint">{sw('loan_no_terms')}</span>}</dd></div>
              {inForce ? <div><dt>{sw('loan_effective')}</dt><dd>{formatDate(inForce.effective_from)}</dd></div> : null}
              {inForce?.approved_by_name ? <div><dt>{sw('loan_approved_by')}</dt><dd>{inForce.approved_by_name}</dd></div> : null}
              {inForce && inForce.covenants.length > 0 ? (
                <div><dt>{sw('loan_covenants')}</dt><dd><ul className="sq-plainlist sq-termlist">{inForce.covenants.map((c) => <li key={c.id}>{c.name}</li>)}</ul></dd></div>
              ) : null}
            </dl>
            {earlier.length > 0 ? (
              <>
                <h3 className="sq-h3">{sw('loan_earlier')}</h3>
                <ul className="sq-plainlist sq-faint">
                  {earlier.map((v) => (
                    <li key={v.id}>v{v.version} · {word('terms_statuses', v.status)} · {formatDate(v.effective_from)}{v.approved_by_name ? ` · ${v.approved_by_name}` : ''}</li>
                  ))}
                </ul>
              </>
            ) : null}
          </section>
        );
      })}
      <BorrowingBase borrower={borrower} />
    </div>
  );
}

export function Reviews({ borrower }: Props) {
  const sheets = useReviewSheets({ borrower_id: borrower.id });
  const actions = useActions({ status: 'all', borrower_id: borrower.id });
  const [open, setOpen] = useState<string | null>(null);
  const sheet = useReviewSheet(open);
  if (sheets.isPending) return <Loading what="the reviews" />;
  if (sheets.error || !sheets.data) return <Failed what="The reviews" />;
  return (
    <div>
      {sheets.data.length === 0 ? (
        <div className="sq-empty">
          <p className="sq-emptytitle">{word('screen', 'reviews_empty_title')}</p>
          <p className="sq-muted">{word('screen', 'reviews_empty_why')}</p>
          <Link to="/review-room" className="sq-link">{word('screen', 'reviews_empty_action')}</Link>
        </div>
      ) : (
        <ul className="sq-plainlist" aria-label="Review sheets">
          {sheets.data.map((s) => (
            <li key={s.id}><button type="button" className="sq-link" aria-expanded={open === s.id} onClick={() => setOpen(open === s.id ? null : s.id)}>Review for the period ended {formatDate(s.period_end)}</button> · <span className="sq-faint">{word('review_statuses', s.status)}</span> · <Link to="/review-room" search={{ sheet: s.id }} className="sq-link">Open in the review room</Link></li>
          ))}
        </ul>
      )}
      {open && sheet.data ? <Commentary sheet={sheet.data} /> : null}
      <h2 className="sq-h2">Actions</h2>
      {(actions.data ?? []).length === 0 ? <p className="sq-muted">{word('screen', 'actions_empty')}</p> : (
        <ul className="sq-plainlist">{(actions.data ?? []).map((a) => <li key={a.id}>{a.title} · <span className="sq-faint">{a.owner_name ?? 'No owner'}{a.due_date ? ` · due ${formatDate(a.due_date)}` : ''}</span></li>)}</ul>
      )}
    </div>
  );
}

/** A client's history (look audit 29): grouped by day under a date heading, newest first; who acted is said only when
 * it changes; each event in the server's words; the routine-events switch is a plain control above the list. */
export function History({ borrower }: Props) {
  const [routine, setRoutine] = useState(false);
  const timeline = useTimeline(borrower.id, routine);
  const days = useMemo(() => {
    const out: Array<{ day: string; events: LedgerEvent[] }> = [];
    for (const e of timeline.data ?? []) {
      const day = e.day ?? e.ts.slice(0, 10);
      const last = out.at(-1);
      if (last && last.day === day) last.events.push(e);
      else out.push({ day, events: [e] });
    }
    return out;
  }, [timeline.data]);
  return (
    <>
      <label className="sq-check-label sq-inlinecheck"><input type="checkbox" checked={routine} onChange={(e) => setRoutine(e.target.checked)} /> <span>{word('screen', 'history_quiet')}</span></label>
      {timeline.isPending ? <Loading what="the history" /> : timeline.error || !timeline.data ? <Failed what="The history" /> : timeline.data.length === 0 ? (
        <p className="sq-muted">Nothing has been recorded for this client yet.</p>
      ) : (
        <div className="sq-history" aria-label="History">
          {days.map((d) => (
            <section key={d.day} aria-label={formatDate(d.day)}>
              <h2 className="sq-dayhead">{formatDate(d.day)}</h2>
              <ol className="sq-plainlist sq-events">
                {d.events.map((e, i) => {
                  const actor = e.actor_label ?? e.actor_name ?? e.actor_type;
                  const prev = i > 0 ? d.events[i - 1] : undefined;
                  const same = prev !== undefined && (prev.actor_label ?? prev.actor_name ?? prev.actor_type) === actor;
                  return (
                    <li key={e.seq} className="sq-event">
                      <Time ts={e.ts} />
                      <span className="sq-eventbody">
                        {same ? <span className="sq-sr">{actor} · </span> : <span className="sq-eventactor">{actor} · </span>}
                        <span className="sq-eventlabel">{e.event_label ?? e.action_label ?? e.action}</span>
                        {e.summary ? <span className="sq-muted"> · {e.summary}</span> : null}
                      </span>
                    </li>
                  );
                })}
              </ol>
            </section>
          ))}
        </div>
      )}
    </>
  );
}
