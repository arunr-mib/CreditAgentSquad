import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { createMemoryHistory, createRootRoute, createRoute, createRouter, RouterProvider } from '@tanstack/react-router';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import type { ApiUser } from '@/api/schema';
import { AuthContext } from '@/auth/context';
import type { Briefing, BriefingItem } from '../api/types';
import { SquadHome } from '../home/SquadHome';

const mockBriefing = vi.hoisted(() => ({ data: undefined as unknown, isPending: false, error: null as unknown, refetch: vi.fn() }));
const ask = vi.hoisted(() => vi.fn());
vi.mock('../api/hooks', () => ({ useBriefing: () => mockBriefing, useAskCopilot: () => ({ mutateAsync: ask, isPending: false }) }));
const working = vi.hoisted(() => vi.fn(() => () => {}));
vi.mock('../presence/Presence', () => ({ usePresence: () => ({ beginWork: working, pulse: () => {}, say: () => {} }) }));
vi.mock('@/source/AgentBody', () => ({ AgentBody: ({ text }: { text: string }) => <p>{text}</p> }));

const priya: ApiUser = { id: 'u1', email: 'p@x', name: 'Priya Raman', title: '', role: 'analyst', permissions: [] };
// test data in the server's shape: every item carries its group, as `briefing.py` serves it (the page derives none)
const groupFor = (i: Partial<BriefingItem>): BriefingItem['group'] =>
  i.needs_you !== false ? 'needs_you' : i.kind === 'decided' ? 'decided' : i.kind === 'signal' || i.kind === 'funding' ? 'watching' : 'waiting';
const item = (over: Partial<BriefingItem>): BriefingItem => ({
  key: 'k', kind: 'review', borrower_id: 'b1', borrower_code: 'QFL', borrower_name: 'Quillfeather Labs, Inc.', title: 'Confirm revenue',
  state: 'waiting for you', severity: 'medium', needs_you: true, work_item_id: 'w1', group: groupFor(over), ...over,
});
const briefing = (items: BriefingItem[], overnight: Briefing['overnight'] = []): Briefing => ({
  as_of: '2026-11-20', needs_you: items.filter((i) => i.needs_you).length, items, overnight, open_clients: [], approvals: { offered: false, waiting: 0 }, oversight: { offered: false },
});

function mount(b: Briefing) {
  mockBriefing.data = b;
  const root = createRootRoute({ component: SquadHome });
  const client = createRoute({ getParentRoute: () => root, path: '/clients/$code', component: () => null });
  const router = createRouter({ routeTree: root.addChildren([client]), history: createMemoryHistory({ initialEntries: ['/'] }) });
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <AuthContext.Provider value={{ user: priya, status: 'signed-in', can: () => true, signIn: async () => priya, signOut: async () => {}, retry: () => {} }}>
        <RouterProvider router={router} />
      </AuthContext.Provider>
    </QueryClientProvider>,
  );
}

describe('SquadHome', () => {
  it('greets with the served words, never a service account\'s name (W28 "Hello, Platform.")', async () => {
    mount({ ...briefing([]), greeting: 'Hello.' });
    expect(await screen.findByRole('heading', { level: 1, name: 'Hello.' })).toBeInTheDocument();
  });

  it('asks Squad about the whole portfolio and shows the answer, or its refusal, on the page', async () => {
    ask.mockResolvedValueOnce({ status: 'answered', answer: 'Kestrel Bay.', answer_with_references: 'Kestrel Bay.', fact_ids: ['f1'], citations: [] });
    mount(briefing([]));
    await userEvent.type(await screen.findByLabelText('Ask Squad about the whole portfolio'), 'Which clients have a reported-compliant breach?');
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }));
    expect(ask).toHaveBeenCalledWith({ question: 'Which clients have a reported-compliant breach?', borrower_id: null });
    expect(await screen.findByText('Kestrel Bay.')).toBeInTheDocument();
    ask.mockResolvedValueOnce({ status: 'refused', answer: 'I cannot ground that in stored figures.', answer_with_references: '', fact_ids: [], citations: [] });
    await userEvent.type(screen.getByLabelText('Ask Squad about the whole portfolio'), 'Guess.');
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }));
    expect(await screen.findByRole('group', { name: 'Squad could not answer' })).toHaveTextContent('I cannot ground that');
  });

  it('names the client once on a row whose stored title begins with it (final review I5)', async () => {
    mount(briefing([item({ key: 'd', borrower_name: 'Datamarrow Inc', title: 'Datamarrow Inc: runway below watch', subject: 'Runway below watch' })]));
    const row = await screen.findByRole('link', { name: /Runway below watch/ });
    expect(row.textContent?.split('Datamarrow Inc').length).toBe(2);
    expect(row.querySelector('.sq-rowtitle')).toHaveTextContent('Datamarrow Inc · Runway below watch');
  });

  it('scopes the ember dot to needs-you rows and makes the count a heading', async () => {
    mount(briefing([
      item({ key: 'a', severity: 'high' }),
      item({ key: 'b', work_item_id: 'w2', severity: 'high', kind: 'decided', needs_you: false, state: 'reviewed by Priya Raman', title: 'Done thing' }),
    ]));
    expect(await screen.findByRole('heading', { name: '1 needs you' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /confirm revenue/i })).toHaveClass('sq-row-needs');
    expect(screen.getByRole('link', { name: /done thing/i })).not.toHaveClass('sq-row-needs');
  });

  it('offers Try again on error, which refetches', async () => {
    mockBriefing.data = undefined;
    mockBriefing.error = new Error('x');
    const root = createRootRoute({ component: SquadHome });
    const router = createRouter({ routeTree: root.addChildren([]), history: createMemoryHistory({ initialEntries: ['/'] }) });
    render(
      <QueryClientProvider client={new QueryClient()}>
        <AuthContext.Provider value={{ user: priya, status: 'signed-in', can: () => true, signIn: async () => priya, signOut: async () => {}, retry: () => {} }}>
          <RouterProvider router={router} />
        </AuthContext.Provider>
      </QueryClientProvider>,
    );
    (await screen.findByRole('button', { name: 'Try again' })).click();
    expect(mockBriefing.refetch).toHaveBeenCalled();
    mockBriefing.error = null;
  });

  it('says plainly that nothing needs her, and does not paint zero as an alarm', async () => {
    mount(briefing([]));
    expect(await screen.findByText('Nothing needs you.')).toBeInTheDocument();
    expect(screen.queryByRole('list', { name: /needs you/i })).not.toBeInTheDocument();
  });

  it('counts exactly the needs-you items it lists', async () => {
    mount(briefing([
      item({ key: 'a', work_item_id: 'w1' }),
      item({ key: 'b', work_item_id: 'w2', borrower_code: 'ZZZ', borrower_name: 'Zephyr Zinc Works, Inc.', kind: 'question', state: 'Squad asks' }),
      item({ key: 'c', work_item_id: 'w3', kind: 'decided', state: 'reviewed by Priya Raman', needs_you: false }),
    ]));
    expect(await screen.findByText('2 need you')).toBeInTheDocument();
    const list = screen.getByRole('list', { name: /needs you/i });
    expect(within(list).getAllByRole('listitem')).toHaveLength(2);
    expect(screen.getByText('reviewed by Priya Raman')).toBeInTheDocument();
  });

  it('opens the client thread at the case, not the first screen of someone else', async () => {
    mount(briefing([item({ work_item_id: 'w9', borrower_code: 'ZZZ', borrower_name: 'Zephyr Zinc Works, Inc.' })]));
    const link = await screen.findByRole('link', { name: /zephyr zinc works.*confirm revenue/i });
    expect(link).toHaveAttribute('href', '/clients/ZZZ?case=w9');
  });

  it('opens an item without a case (a signal) at the client thread alone', async () => {
    mount(briefing([item({ kind: 'signal', work_item_id: null, title: 'A signal needs a look' })]));
    expect(await screen.findByRole('link', { name: /signal/i })).toHaveAttribute('href', '/clients/QFL');
  });

  // Look batch 2 (audit 03): Watching was one disclosure per client with rows inside; it is now one folded list with one
  // line per client, so it no longer weighs as much as what needs her.
  it('lists signals under Watching, folded, one line per client, and never counts them', async () => {
    mount(briefing([
      item({ key: 'a', needs_you: true }),
      item({ key: 's1', kind: 'signal', needs_you: false, group: 'watching', state: 'watching', title: 'Signals: runway falling, burn rising', work_item_id: null }),
      item({ key: 'f1', kind: 'funding', needs_you: false, group: 'watching', state: 'expected', title: 'Expected equity round closes 30 November', work_item_id: null }),
      item({ key: 's2', kind: 'signal', needs_you: false, group: 'watching', state: 'watching', title: 'Signal: revenue below plan', work_item_id: null, borrower_id: 'b2', borrower_code: 'ZZZ', borrower_name: 'Zephyr Zinc Works, Inc.' }),
    ]));
    expect(await screen.findByText('1 needs you')).toBeInTheDocument();
    const list = screen.getByRole('list', { name: 'Watching', hidden: true });
    expect(list.closest('details')).not.toHaveAttribute('open');
    const lines = within(list).getAllByRole('listitem', { hidden: true });
    expect(lines).toHaveLength(2);
    expect(lines[0]).toHaveTextContent('Quillfeather Labs, Inc. · Signals: runway falling, burn rising; Expected equity round closes 30 November');
    expect(within(lines[1]!).getByRole('link', { hidden: true })).toHaveAttribute('href', '/clients/ZZZ');
  });

  it('heads Watching with the number of clients the server counted', async () => {
    const b = briefing([item({ key: 's2', kind: 'signal', needs_you: false, group: 'watching', state: 'watching', title: 'Signal: Revenue below plan', work_item_id: null })]);
    mount({ ...b, counts: { needs_you: 0, waiting: 0, watching: 1, decided: 0 } });
    expect(await screen.findByText('Watching · 1 client')).toBeInTheDocument();
  });

  it('lists what agents did overnight with the client named', async () => {
    mount(briefing([], [{ agent_name: 'spreading', agent_label: 'Statement reader agent', text: 'Read the October package.', borrower_id: 'b1', borrower_code: 'QFL', borrower_name: 'Quillfeather Labs, Inc.', finished_at: '2026-11-20T02:00:00Z' }]));
    await userEvent.click(await screen.findByText(/what squad did overnight/i));
    expect(await screen.findByText('Read the October package.')).toBeInTheDocument();
    expect(screen.getByText(/statement reader agent/i)).toBeInTheDocument();
  });

  it('splits Needs you from Waiting on others by the server’s group, with the server’s counts said once', async () => {
    const b = briefing([
      item({ key: 'a', group: 'needs_you', row_state: null }),
      item({ key: 'w', work_item_id: 'w5', needs_you: false, group: 'waiting', severity: 'critical', title: 'Cash below minimum', state: 'Not yet sent to you. Priya Raman, the client’s analyst, sends it with a view first' }),
    ]);
    mount({ ...b, counts: { needs_you: 1, waiting: 1, watching: 0, decided: 0 } });
    // the count is said once, in the lede; the Needs you heading does not repeat it (review M11)
    expect(await screen.findByRole('heading', { name: 'Needs you' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: '1 needs you' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Needs you · 1' })).not.toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Waiting on others · 1' })).toBeInTheDocument();
    const waiting = screen.getByRole('list', { name: 'Waiting on others' });
    expect(within(waiting).getByRole('link')).toHaveTextContent('Not yet sent to you. Priya Raman');
    expect(within(screen.getByRole('list', { name: 'Needs you' })).getAllByRole('listitem')).toHaveLength(1);
  });

  it('says "waiting for you" once, in the heading, and keeps a row state only where the server says it differs', async () => {
    mount(briefing([item({ key: 'a', row_state: null }), item({ key: 'b', work_item_id: 'w2', title: 'Send this', state: 'Yours to send', row_state: 'Yours to send' })]));
    await screen.findByText('2 need you');
    expect(screen.queryByText('waiting for you')).toBeNull();
    expect(screen.getByText('Yours to send')).toBeInTheDocument();
  });

  it('shows the severity word as a capsule on critical and high only', async () => {
    mount(briefing([
      item({ key: 'c', severity: 'critical', title: 'Critical thing' }),
      item({ key: 'h', work_item_id: 'w2', severity: 'high', title: 'High thing' }),
      item({ key: 'm', work_item_id: 'w3', severity: 'medium', title: 'Medium thing' }),
    ]));
    expect((await screen.findByText('Critical')).className).toContain('sq-tag-breach');
    expect(screen.getByText('High').className).toContain('sq-tag-attention');
    expect(screen.getByText('Medium:').className).toContain('sq-sr');
  });

  it('sets the server’s lead out as a larger card first in Needs you: title, one line of why, due date, the action', async () => {
    const b = briefing([
      item({ key: 'h', work_item_id: 'w2', severity: 'high', title: 'High thing' }),
      item({ key: 'c', severity: 'critical', borrower_name: 'Datamarrow Inc', title: 'Cash fails', why: 'The calculated covenant fails. How should the bank respond?', due_date: '2026-12-12' }),
    ]);
    mount({ ...b, lead: 'c' });
    const list = await screen.findByRole('list', { name: 'Needs you' });
    const [first] = within(list).getAllByRole('listitem');
    const card = within(first!).getByRole('link', { name: /Datamarrow Inc · Cash fails/ });
    expect(card).toHaveAttribute('data-lead');
    expect(card).toHaveTextContent('The calculated covenant fails. How should the bank respond?');
    expect(card).toHaveTextContent('Due 12 Dec 2026');
    expect(card).toHaveTextContent('Open the case');
    expect(within(list).getAllByRole('listitem')).toHaveLength(2);
  });

  it('draws no lead card when the server names none', async () => {
    mount(briefing([item({ key: 'c', severity: 'critical' })]));
    await screen.findByText('1 needs you');
    expect(document.querySelector('[data-lead]')).toBeNull();
  });

  it('marks Squad’s own question with Squad’s colour and its mark', async () => {
    mount(briefing([item({ key: 'q', kind: 'question', state: 'Squad asks', row_state: 'Squad asks', title: 'How should I map this line?' })]));
    const state = await screen.findByText('Squad asks');
    expect(state.className).toContain('sq-state-squad');
    expect(state.querySelector('svg.sq-mk')).not.toBeNull();
  });

  it('while loading, shows three placeholder rows and puts the mark to work', async () => {
    mockBriefing.data = undefined;
    mockBriefing.isPending = true;
    try {
      const root = createRootRoute({ component: SquadHome });
      const router = createRouter({ routeTree: root.addChildren([]), history: createMemoryHistory({ initialEntries: ['/'] }) });
      render(
        <QueryClientProvider client={new QueryClient()}>
          <AuthContext.Provider value={{ user: priya, status: 'signed-in', can: () => true, signIn: async () => priya, signOut: async () => {}, retry: () => {} }}>
            <RouterProvider router={router} />
          </AuthContext.Provider>
        </QueryClientProvider>,
      );
      expect(await screen.findByRole('status')).toHaveTextContent('Squad is reading the overnight record.');
      expect(document.querySelectorAll('[data-skeleton] li')).toHaveLength(3);
      expect(working).toHaveBeenCalled();
    } finally {
      mockBriefing.isPending = false;
    }
  });

  it('names the folded groups as headings, so a screen reader can move between them (review M12)', async () => {
    mount(briefing([item({ key: 's', kind: 'signal', needs_you: false, work_item_id: null })]));
    expect(await screen.findByRole('heading', { name: /^Watching/ })).toBeInTheDocument();
  });

  it('draws a severity dot only for critical and high; medium and low keep the space but no mark (review M1)', async () => {
    const { container } = mount(briefing([item({ key: 'm', severity: 'medium' }), item({ key: 'h', severity: 'high', work_item_id: 'w2' })]));
    await screen.findByRole('list', { name: 'Needs you' });
    const css = (await import('../squad.css?raw')).default;
    expect(css).toMatch(/\.sq-row \.sq-dotmark\.sq-sev-medium[^{]*\{[^}]*background: transparent/);
    expect(container.querySelector('.sq-dotmark.sq-sev-high')).not.toBeNull();
  });
});

