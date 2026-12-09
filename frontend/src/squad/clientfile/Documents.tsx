// frontend/src/squad/clientfile/Documents.tsx
import { useRouterState, useSearch } from '@tanstack/react-router';
import { ChevronRight } from 'lucide-react';
import { Fragment, useEffect, useMemo, useRef, useState } from 'react';
import { word } from '@/api/words';
import type { BorrowerRow } from '@/api/schema';
import { useAuth } from '@/auth/context';
import { formatDate } from '@/design';
import { useSource } from '@/source/context';
import { useDocumentShelf } from '../api/hooks';
import type { ShelfFacet } from '../api/types';
import { DocType } from '../DocType';
import { UploadDocument } from './UploadDocument';

const ALL = 'all';
const NO_PERIOD = 'none';
const sw = (key: string) => word('screen', key);

/** One row of filter choices: each with the server's count, the chosen one pressed. Counts are never re-counted here. */
/** A filter's chips. `counted` is false while another filter is on: the served counts are over every document, so they
 * would not match the rows shown (fix round 1, m10); the browser counts nothing, so the numbers are left out. */
function Chips({ label, value, onChange, all, options, counted }: { label: string; value: string; onChange: (v: string) => void; all: number; options: ShelfFacet[]; counted: boolean }) {
  return (
    <div className="sq-chips" role="group" aria-label={label}>
      <span className="sq-chiplabel" aria-hidden>{label}</span>
      {[{ id: ALL, label: sw('documents_all'), count: all }, ...options].map((o) => (
        <button key={o.id} type="button" className="sq-chip" aria-pressed={value === o.id} onClick={() => onChange(o.id)}>
          {o.label}{counted ? <> <span className="sq-chipcount">{o.count}</span></> : null}
        </button>
      ))}
    </div>
  );
}

/**
 * The client file's Documents (look audit W28): the count in the heading, filters by kind, period and standing (each
 * with the server's count), the list grouped by period, newest first. A title is shown without the period its heading
 * already names; the row opens the document beside the file.
 */
export function Documents({ borrower }: { borrower: BorrowerRow }) {
  const shelf = useDocumentShelf(borrower.id);
  const { can } = useAuth();
  const source = useSource();
  const search = useSearch({ strict: false }) as { document?: string; page?: number; quote?: string };
  const opened = useRef<string | undefined>(undefined);
  const nav = useRouterState({ select: (s) => (s.location.state as { visit?: number }).visit }); // the drawer's link stamps each visit, so a second click on the same address opens it again
  const [uploading, setUploading] = useState(false);
  const [kind, setKind] = useState(ALL);
  const [standing, setStanding] = useState(ALL);
  const [period, setPeriod] = useState(ALL);
  const rows = useMemo(() => shelf.data?.documents ?? [], [shelf.data]);
  useEffect(() => {
    const doc = rows.find((d) => d.id === search.document);
    const visit = `${doc?.id}|${nav}`;
    if (!doc || opened.current === visit) return;
    opened.current = visit;
    source.open({ type: 'document', documentId: doc.id, page: search.page ?? 1, quote: search.quote ?? null, title: doc.title, borrowerCode: borrower.code });
  }, [rows, search.document, search.page, search.quote, source, borrower.code, nav]);
  if (shelf.isPending) return <p role="status" className="sq-muted">{sw('documents_loading')}</p>;
  if (shelf.error || !shelf.data) return <p role="alert">{sw('documents_failed')}</p>;
  const { total, kinds, standings, periods } = shelf.data;
  const missing = Boolean(search.document) && !rows.some((d) => d.id === search.document);
  const periodKey = (p: string | null) => p ?? NO_PERIOD;
  const shown = rows.filter((d) => (kind === ALL || d.kind === kind) && (standing === ALL || d.standing === standing)
    && (period === ALL || periodKey(d.period_end) === period));
  // grouped by period in the server's order (newest first, then no period); grouping only, nothing is counted
  const groups = periods.map((p) => ({ key: periodKey(p.period_end), period: p.period_end, docs: shown.filter((d) => d.period_end === p.period_end) }))
    .filter((g) => g.docs.length > 0);
  const filtered = kind !== ALL || standing !== ALL || period !== ALL;
  const periodCounted = kind === ALL && standing === ALL;
  const clear = () => { setKind(ALL); setStanding(ALL); setPeriod(ALL); };
  return (
    <div className="sq-docs">
      {missing ? <p role="alert">{sw('documents_missing')}</p> : null}
      <div className="sq-viewhead">
        <h2 className="sq-h2 sq-viewtitle">Documents <span className="sq-faint">· {total}</span></h2>
        {can('upload_document') ? <button type="button" className="sq-btn sq-btn-sm" onClick={() => setUploading((u) => !u)} aria-expanded={uploading}>{sw('documents_file')}</button> : null}
      </div>
      {uploading && can('upload_document') ? <UploadDocument borrowerId={borrower.id} code={borrower.code} onClose={() => setUploading(false)} /> : null}
      {total === 0 ? <p className="sq-muted">{sw('documents_empty')}</p> : (
        <>
          <div className="sq-filters" aria-label={sw('documents_filter')} role="search">
            <Chips label={sw('documents_kind')} value={kind} onChange={setKind} all={total} options={kinds} counted={standing === ALL && period === ALL} />
            {standings.length > 1 ? <Chips label={sw('documents_standing')} value={standing} onChange={setStanding} all={total} options={standings} counted={kind === ALL && period === ALL} /> : null}
            <label className="sq-chips">
              <span className="sq-chiplabel">{sw('documents_period')}</span>
              <select className="sq-input sq-select" value={period} onChange={(e) => setPeriod(e.target.value)}>
                <option value={ALL}>{sw('documents_all_periods')}{periodCounted ? ` (${total})` : ''}</option>
                {periods.map((p) => (
                  <option key={periodKey(p.period_end)} value={periodKey(p.period_end)}>
                    {p.period_end ? formatDate(p.period_end) : sw('documents_no_period')}{periodCounted ? ` (${p.count})` : ''}
                  </option>
                ))}
              </select>
            </label>
          </div>
          {groups.length === 0 ? (
            <p className="sq-muted">{sw('documents_none_match')} <button type="button" className="sq-link" onClick={clear}>{sw('documents_clear')}</button></p>
          ) : (
            <div className="sq-tablewrap">
              <table className="sq-table sq-doctable" aria-label="Documents">
                <thead><tr><th scope="col">{sw('documents_col_document')}</th><th scope="col">{sw('documents_col_type')}</th><th scope="col">{sw('documents_col_received')}</th><th scope="col"><span className="sq-sr">{sw('documents_col_open')}</span></th></tr></thead>
                {groups.map((g) => (
                  <Fragment key={g.key}>
                    <tbody>
                      <tr className="sq-grouprow"><th scope="rowgroup" colSpan={4}>{g.period ? `${sw('documents_period_ended')} ${formatDate(g.period)}` : sw('documents_no_period')}</th></tr>
                      {g.docs.map((d) => {
                        const open = () => source.open({ type: 'document', documentId: d.id, page: 1, title: d.title, borrowerCode: borrower.code });
                        return (
                          <tr key={d.id} className="sq-rowlink" onClick={open}>
                            <th scope="row">
                              <button type="button" className="sq-rowbtn" aria-label={`Open ${d.title}`} onClick={(e) => { e.stopPropagation(); open(); }}>{d.short_title}</button>
                              {d.standing === 'held' ? <span className="sq-faint"> · {d.status === 'rejected' ? sw('documents_set_aside') : d.status === 'image_only' ? sw('documents_image_only') : word('document_standings', 'held')}</span> : null}
                            </th>
                            <td><DocType type={d.doc_type} /></td>
                            <td className="sq-nowrap">{d.received_date ? formatDate(d.received_date) : <span className="sq-faint" aria-label={sw('date_not_recorded')}>–</span>}</td>
                            <td className="sq-chev" aria-hidden><ChevronRight size={16} /></td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </Fragment>
                ))}
              </table>
            </div>
          )}
          {filtered && groups.length > 0 ? <p className="sq-faint"><button type="button" className="sq-link" onClick={clear}>{sw('documents_clear')}</button></p> : null}
        </>
      )}
    </div>
  );
}
