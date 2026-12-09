// Look batch 3 (9 Dec 2026): the client file's spreads, covenants, funding, loans, reviews and history.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { createMemoryHistory, createRootRoute, createRoute, createRouter, RouterProvider } from '@tanstack/react-router';
import { render, screen, within } from '@testing-library/react';
import type { ReactNode } from 'react';
import { describe, expect, it, vi } from 'vitest';
import type * as ApiHooks from '../api/hooks';
import { Covenants, Funding, History, Loans, Reviews, Spreads } from '../clientfile/views';

const ok = (data: unknown) => ({ data, isPending: false, error: null });
const fact = (id: string, value: string) => ({ id, key: 'k', label: 'L', value, unit: 'usd', kind: 'extracted', status: 'verified', period_end: '2026-10-31', months: 1, borrower_id: 'b1', document_id: null, page: null, calc_run_id: null });
const test = (id: string, period_end: string, covenant_name: string, outcome: string) => ({ id, period_end, covenant_name, outcome, note: null, terms_version: null, value_fact_id: null, reported_fact_id: null, threshold_fact_id: null, headroom_fact_id: null });

const state = vi.hoisted(() => ({ timeline: [] as unknown[] }));
vi.mock('@/api/hooks', () => ({
  useSpread: () => ok({ periods: [{ period_end: '2026-10-31', months: 5 }], lines: [
    { key: 'revenue', label: 'Revenue', statement: 'is', computed: false, cells: { '2026-10-31': { fact_id: 'f1' } } },
    { key: 'gross_profit', label: 'Gross profit', statement: 'is', computed: true, cells: { '2026-10-31': { fact_id: 'f2' } } },
  ] }),
  useFactsById: () => ok({ f1: fact('f1', '100'), f2: fact('f2', '60') }),
  useBorrowerCovenants: () => ok({ facts: {}, tests: [
    test('t1', '2026-10-31', 'Minimum cash', 'breach'), test('t2', '2026-10-31', 'Minimum runway', 'compliant_variance'),
    test('t3', '2026-09-30', 'Minimum cash', 'compliant'), test('t4', '2026-09-30', 'Minimum runway', 'compliant_variance'),
  ] }),
  useBorrowerTerms: () => ok([{ id: 'l1', code: 'DMR-TL-1', name: 'Venture term loan', facility_type: 'term_loan', commitment: '2000000', terms_versions: [
    { id: 'v2', version: 2, status: 'approved', in_force: true, effective_from: '2026-05-31', approved_by_name: 'Graham Sedgwick', covenants: [{ id: 'c1', name: 'Minimum cash' }, { id: 'c2', name: 'Minimum runway' }] },
    { id: 'v1', version: 1, status: 'superseded', in_force: false, effective_from: '2024-09-12', approved_by_name: null, covenants: [] },
  ] }]),
  useBorrowingBase: () => ok([]),
  useTimeline: () => ok(state.timeline),
  useReviewSheets: () => ok([]), useReviewSheet: () => ok(null), useActions: () => ok([]),
}));
vi.mock('../api/hooks', async () => ({
  ...(await vi.importActual<typeof ApiHooks>('../api/hooks')),
  useDocumentTypeWords: () => ok({ types: {}, unclassified: '', notes: {} }),
  useFundingEvents: () => ok([{ id: 'e1', kind: 'equity_round', amount: '5000000', expected_close: '2026-12-15', status: 'signed', evidence_document_ids: [] }]),
}));
vi.mock('@/source/figures', () => ({ FactFigure: ({ fact: f }: { fact: { value: string } }) => <span>{f.value}</span>, Absent: () => <span>–</span>, SourcedFigure: ({ value }: { value: string }) => <span>{value}</span> }));
vi.mock('@/source/context', () => ({ useSource: () => ({ open: () => {}, close: () => {}, current: null }) }));
vi.mock('@/squad/clientfile/review/Commentary', () => ({ Commentary: () => null }));

const borrower = { id: 'b1', code: 'QFL', name: 'Quillfeather Labs, Inc.', template_id: 'vc-1' } as never;
function mount(node: ReactNode) {
  const root = createRootRoute({ component: () => <>{node}</> });
  const router = createRouter({ routeTree: root.addChildren([createRoute({ getParentRoute: () => root, path: '/', component: () => null }), createRoute({ getParentRoute: () => root, path: '/review-room', component: () => null })]), history: createMemoryHistory({ initialEntries: ['/'] }) });
  return render(<QueryClientProvider client={new QueryClient()}><RouterProvider router={router as never} /></QueryClientProvider>);
}

describe('Spreads (look audit 21)', () => {
  it('sets a total apart from the line items, keeps the header in view, and never wraps a period heading', async () => {
    mount(<Spreads borrower={borrower} />);
    const total = (await screen.findByRole('rowheader', { name: 'Gross profit' })).closest('tr')!;
    expect(total).toHaveClass('sq-total');
    expect(screen.getByRole('rowheader', { name: 'Revenue' }).closest('tr')).not.toHaveClass('sq-total');
    expect(screen.getByRole('table', { name: 'Spread' }).querySelector('thead')).toHaveClass('sq-sticky');
    expect(screen.getByRole('columnheader', { name: /31 Oct 2026 · 5 mo/ })).toHaveClass('sq-nowrap');
  });
});

describe('Covenants (look audit 22)', () => {
  it('shows only the exceptions in words in earlier periods: compliant is a quiet check, a variance is amber', async () => {
    mount(<Covenants borrower={borrower} />);
    const earlier = await screen.findByRole('table', { name: 'Earlier periods' });
    const cash = within(earlier).getByRole('rowheader', { name: 'Minimum cash' }).closest('tr')!;
    expect(cash.querySelector('.sq-okmark')).not.toBeNull();
    expect(within(cash).getByText('Compliant')).toHaveClass('sq-sr');
    const runway = within(earlier).getByRole('rowheader', { name: 'Minimum runway' }).closest('tr')!;
    expect(within(runway).getByText('Compliant, variance')).toHaveClass('sq-attention');
    const current = screen.getByRole('table', { name: 'Covenants' });
    expect(within(current).getByText('Breach')).toHaveClass('sq-tag-breach');
    expect(within(current).getByText('Compliant, variance')).toHaveClass('sq-attention');
  });
});

describe('Funding (look audit 24)', () => {
  it('says a status in the server’s words, never its stored code', async () => {
    mount(<Funding borrower={borrower} />);
    expect(await screen.findByText('Signed')).toBeInTheDocument();
    expect(screen.queryByText('signed')).not.toBeInTheDocument();
  });
});

describe('Loans (look audit 25)', () => {
  it('lays each loan out as a term list, label beside value, with earlier terms one line each', async () => {
    mount(<Loans borrower={borrower} />);
    const card = await screen.findByRole('region', { name: 'Venture term loan' });
    const terms = Object.fromEntries([...card.querySelectorAll('.sq-terms dt')].map((dt) => [dt.textContent, dt.nextElementSibling?.textContent]));
    expect(terms).toMatchObject({ Commitment: '2000000', 'Loan type': 'Term loan', Loan: 'DMR-TL-1', 'Terms in force': 'v2', 'In force from': '31 May 2026', 'Approved by': 'Graham Sedgwick' });
    expect(terms['Covenants tested']).toContain('Minimum cash');
    expect(within(card).getByText(/v1 · Superseded · 12 Sep 2024/)).toBeInTheDocument();
    expect(card.textContent).not.toMatch(/term_loan|superseded/);
  });
});

describe('Reviews (look audit 26)', () => {
  it('says why there is no review yet and where reviews are held', async () => {
    mount(<Reviews borrower={borrower} />);
    expect(await screen.findByText('No review yet')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open the Review room' })).toHaveAttribute('href', '/review-room');
  });
});

describe('History (look audit 29)', () => {
  it('groups events by day, names who acted only when it changes, and uses the server’s event words', async () => {
    const ev = (seq: number, ts: string, actor_label: string, event_label: string, summary = '') => ({ seq, ts, day: ts.slice(0, 10), actor_label, event_label, action_label: 'Family: raw', action: 'x.y', actor_type: 'system', summary });
    state.timeline = [
      ev(4, '2026-12-09T10:00:00Z', 'Priya Raman', 'Case sent', '“Reserve rights.”'),
      ev(3, '2026-12-09T09:00:00Z', 'System', 'Case raised'),
      ev(2, '2026-12-09T08:00:00Z', 'System', 'Covenant tested', 'Minimum cash · Breach'),
      ev(1, '2026-12-08T08:00:00Z', 'System', 'Cycle opened'),
    ];
    mount(<History borrower={borrower} />);
    const days = await screen.findAllByRole('heading', { level: 2 }); // the next level under the client's h1 (axe heading-order)
    expect(days.map((d) => d.textContent)).toEqual(['9 Dec 2026', '8 Dec 2026']);
    const first = within(screen.getByRole('region', { name: '9 Dec 2026' })).getAllByRole('listitem');
    expect(first.map((li) => li.querySelector('.sq-eventactor')?.textContent ?? null)).toEqual(['Priya Raman · ', 'System · ', null]);
    expect(first[1]).toHaveTextContent('Case raised');
    expect(screen.queryByText(/Family: raw/)).not.toBeInTheDocument();
    // the switch is a plain control above the list, not a full-width option card
    expect(screen.getByRole('checkbox').closest('label')).not.toHaveClass('sq-option');
  });
});
