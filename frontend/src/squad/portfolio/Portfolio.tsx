import { Link, useNavigate } from '@tanstack/react-router';
import { word } from '@/api/words';
import { useState } from 'react';
import { usePortfolio } from '../api/hooks';
import type { PortfolioRow } from '../api/types';
import { MeasureNow, TrendBars } from '../clientfile/Measure';
import { threadHref } from '../links';

/** A severity is a capsule only where it asks for action (critical, high); a lesser one is plain words. */
function Status({ row }: { row: PortfolioRow }) {
  if (!row.status || !row.status_words) return null;
  if (row.status === 'critical') return <span className="sq-tag sq-tag-breach">{row.status_words}</span>;
  if (row.status === 'high') return <span className="sq-tag sq-tag-attention">{row.status_words}</span>;
  return <span className="sq-muted">{row.status_words}</span>;
}

/** Every client, its most consequential open case first and then the measure it is watched by, lowest first, as the
 * server orders it; the whole row opens the client's thread. On a page called "My Portfolio", an analyst's own clients
 * are shown first (look audit 31). */
export function Portfolio() {
  const portfolio = usePortfolio();
  const navigate = useNavigate();
  const [mineOnly, setMineOnly] = useState(true);
  if (portfolio.isPending) return <p role="status" className="sq-muted">Reading the portfolio.</p>;
  if (portfolio.error || !portfolio.data)
    return (
      <div role="alert">
        <p>The portfolio could not be loaded.</p>
        <button type="button" className="sq-btn" onClick={() => void portfolio.refetch()}>Try again</button>
      </div>
    );
  const { sections, owns_clients: owns } = portfolio.data;
  return (
    <div className="sq-portfolio" data-ready="">
      <h1 className="sq-h1">My Portfolio</h1>
      {owns ? <label className="sq-check-label sq-filter"><input type="checkbox" checked={mineOnly} onChange={(e) => setMineOnly(e.target.checked)} /> {word('screen', 'portfolio_mine_only')}</label> : null}
      {sections.map((s) => {
        const rows = s.rows.filter((r) => !(owns && mineOnly) || r.mine);
        return (
          <section key={s.template_id} aria-label={s.title}>
            <h2 className="sq-h2">{s.title}</h2>
            {rows.length === 0 ? <p className="sq-muted">{word('screen', 'portfolio_none_yours')}</p> : (
              <div className="sq-tablewrap"><table className="sq-table" aria-label={s.title}>
                <thead><tr><th scope="col">Client</th><th scope="col">{word('screen', 'portfolio_status')}</th><th scope="col">Analyst</th><th scope="col" className="sq-num">Open</th><th scope="col" className="sq-num">{s.measure_label}</th><th scope="col">Trend</th></tr></thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.borrower_id} data-borrower={r.code} className="sq-rowlink" onClick={() => void navigate(threadHref(r.code))}>
                      <th scope="row"><Link {...threadHref(r.code)} className="sq-rowbtn" onClick={(e) => e.stopPropagation()}>{r.name}</Link></th>
                      <td><Status row={r} /></td>
                      <td>{r.analyst ?? <span className="sq-faint">{word('screen', 'portfolio_no_analyst')}</span>}</td>
                      <td className="sq-num">{r.open > 0 ? r.open : null}</td>
                      <td className="sq-num" data-measure-cell><MeasureNow series={r.measure} /></td>
                      <td><TrendBars points={r.measure.points} label={`${r.name}: ${s.measure_label}`} /></td>
                    </tr>
                  ))}
                </tbody>
              </table></div>
            )}
          </section>
        );
      })}
    </div>
  );
}
