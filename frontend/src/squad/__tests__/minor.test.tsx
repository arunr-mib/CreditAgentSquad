// Final-review minor fixes: wording and states in the Squad thread.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { ApiUser } from '@/api/schema';
import { AuthContext } from '@/auth/context';
import { SignIn } from '@/screens/SignIn';
import type { ThreadMessage, Trail as TrailData } from '../api/types';
import { PresenceProvider } from '../presence/Presence';
import { AskMessage } from '../thread/AskMessage';
import { caseState } from '../thread/messages';
import { Time } from '../thread/Time';
import { Trail } from '../thread/Trail';

const hooks = vi.hoisted(() => ({ trail: undefined as unknown }));
vi.mock('../api/hooks', () => ({
  useAnswer: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useTrail: () => ({ data: hooks.trail, isPending: false, error: null, refetch: vi.fn() }),
}));
vi.mock('@/source/AgentBody', () => ({ AgentBody: ({ text }: { text: string }) => <p data-testid="body">{text}</p> }));
const sourceOpen = vi.hoisted(() => vi.fn());
vi.mock('@/source/context', () => ({ useSource: () => ({ open: sourceOpen, close: () => {}, current: null }) }));

const priya: ApiUser = { id: 'u1', email: 'p@x', name: 'Priya Raman', title: '', role: 'analyst', permissions: ['decide_work_item'] };
const asPriya = (ui: React.ReactNode) => (
  <AuthContext.Provider value={{ user: priya, status: 'signed-in', can: () => true, signIn: async () => priya, signOut: async () => {}, retry: () => {} }}>
    <PresenceProvider needs={0}>{ui}</PresenceProvider>
  </AuthContext.Provider>
);

describe('sign in', () => {
  it('says Credit Squad', () => {
    render(
      <AuthContext.Provider value={{ user: null, status: 'signed-out', can: () => false, signIn: async () => priya, signOut: async () => {}, retry: () => {} } as never}>
        <SignIn />
      </AuthContext.Provider>,
    );
    expect(screen.getByText('Credit Squad')).toBeInTheDocument();
    expect(screen.queryByText('Credit Agent Squad')).not.toBeInTheDocument();
  });
});

describe('Time', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date(Date.UTC(2026, 10, 20, 15, 30)));
  });
  afterEach(() => vi.useRealTimers());

  it('shows only the time for today, in UTC and saying so', () => {
    render(<Time ts="2026-11-20T14:02:00Z" />);
    expect(screen.getByText('14:02 UTC')).toBeInTheDocument();
    expect(screen.queryByText(/Nov/)).not.toBeInTheDocument();
  });

  it('shows the date, then the time, for another day', () => {
    render(<Time ts="2026-11-18T14:02:00Z" />);
    expect(screen.getByText('18 Nov, 14:02 UTC')).toBeInTheDocument();
  });

  it('adds the year for another year', () => {
    render(<Time ts="2025-11-18T14:02:00Z" />);
    expect(screen.getByText(/18 Nov 2025/)).toBeInTheDocument();
  });
});

const ask = (over: Partial<Extract<ThreadMessage, { type: 'ask' }>> = {}): Extract<ThreadMessage, { type: 'ask' }> => ({
  id: 'ask:1', ts: 't', type: 'ask', work_item_id: 'w1', title: 'T', question: 'Which?', options: [{ id: 'a', label: 'A', evidence: '' }, { id: 'b', label: 'B', evidence: '' }],
  status: 'open', choice: null, chosen_by: null, needs_you: true, state_words: '', habits: [], ...over,
});

describe('AskMessage when it is no longer open', () => {
  it('says "Closed without an answer" when nobody chose, never "null chose null"', () => {
    render(asPriya(<AskMessage message={ask({ status: 'closed' })} focused={false} />));
    expect(screen.getByText('Closed without an answer')).toBeInTheDocument();
    expect(screen.queryByText(/null/)).not.toBeInTheDocument();
  });

  it('names who chose what once answered', () => {
    render(asPriya(<AskMessage message={ask({ status: 'decided', choice: 'Map to ARR', chosen_by: 'Priya Raman' })} focused={false} />));
    expect(screen.getByText('Priya Raman chose Map to ARR')).toBeInTheDocument();
  });
});

describe('decision words', () => {
  const base = { ts: 't' };
  const kase: Extract<ThreadMessage, { type: 'case' }> = { ...base, id: 'case:1', type: 'case', work_item_id: 'w1', item_type: 'x', title: 'C', question: 'q', severity: 'high', status: 'decided', allowed_decisions: [], needs_you: false, state_words: '' };

  it('reads a decided case in the backend\'s past tense', () => {
    const decision: ThreadMessage = { ...base, id: 'decision:1', type: 'decision', work_item_id: 'w1', decision: 'approve', decision_words: 'approved', reason: '', by: 'Helen Strand', by_id: 'u2' };
    expect(caseState(kase, [kase, decision]).text).toBe('approved by Helen Strand');
  });

  it('falls back to the server’s table of decision words when the message carries none', () => {
    const decision = { ...base, id: 'decision:1', type: 'decision', work_item_id: 'w1', decision: 'not_a_breach', reason: '', by: 'Helen Strand', by_id: 'u2' } as ThreadMessage;
    expect(caseState(kase, [kase, decision]).text).toBe('marked not a breach by Helen Strand');
  });

  it('says an unsent case is the analyst’s to send, in the server’s words (send first)', () => {
    const open = { ...kase, status: 'open', needs_you: true, state_words: 'Yours to send', needs_words: 'Yours to send' };
    expect(caseState(open, [open])).toEqual({ text: 'Yours to send', needsYou: true });
    expect(caseState({ ...open, needs_words: null }, [open])).toEqual({ text: 'Needs your call', needsYou: true });
  });
});

describe('Trail', () => {
  const data = (over: Partial<TrailData>): TrailData => ({ work_item_id: 'w1', steps: [], calculation: null, checks: [], ...over });
  const mount = () => render(<QueryClientProvider client={new QueryClient()}><Trail workItemId="w1" /></QueryClientProvider>);
  const open = async () => userEvent.click(screen.getByRole('button', { name: /how i got here/i }));

  it('marks a failed run as failed, not as a tick', async () => {
    hooks.trail = data({ steps: [{ n: 1, who: 'Spreading agent', role_line: 'reads', text: 'Read the figures from the statements.', check: 'Failed', failed: true, run_id: 'r1' }, { n: 2, who: 'Code', role_line: 'c', text: 'Calculated.', check: 'exact arithmetic', failed: false, run_id: null }] });
    mount();
    await open();
    expect(screen.getByText('✗ Failed')).toBeInTheDocument();
    expect(screen.getByText('✓ exact arithmetic')).toBeInTheDocument();
    expect(screen.queryByText('✓ Failed')).not.toBeInTheDocument();
  });

  // Final fix round (I1): this pinned the formula key on screen (`getByText('cov.min_cash')`). The calculation is now
  // named by the server, and neither the formula key nor an input's key is shown.
  it('names the calculation and its inputs in served words, never by their codes, and opens its results in the calculation', async () => {
    hooks.trail = data({
      steps: [{ n: 1, who: 'Code', role_line: 'c', text: 'Calculated Minimum Cash, as the terms define it, from 2 stored figures.', check: 'exact arithmetic', failed: false, run_id: null }],
      calculation: { id: 'c1', formula_key: 'covenant.min_cash', label: 'Minimum Cash, as the terms define it', inputs: [{ label: 'Unrestricted cash', key: 'bs.cash_unrestricted', fact_id: 'f-123' }, { label: null, key: 'floor_code', value: 'n/a' }], outputs: { headroom: '4417' } },
    });
    mount();
    await open();
    const calc = screen.getByRole('group', { name: /calculation/i });
    expect(within(calc).getByText('Minimum Cash, as the terms define it')).toBeInTheDocument();
    expect(within(calc).queryByText(/covenant\.min_cash|min cash|bs\.cash_unrestricted|floor_code|floor code/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/covenant\.min_cash/)).not.toBeInTheDocument();
    expect(within(calc).getByText(/Unrestricted cash/)).toBeInTheDocument();
    expect(within(calc).getByTestId('body')).toHaveTextContent('{{fact:f-123}}');
    expect(within(calc).queryByText(/headroom/)).not.toBeInTheDocument(); // an output key, raw, with an unsourced figure
    expect(within(calc).queryByText(/4417/)).not.toBeInTheDocument();
    await userEvent.click(within(calc).getByRole('button', { name: 'Open the calculation' }));
    expect(sourceOpen).toHaveBeenCalledWith({ type: 'calculation', id: 'c1' });
  });

  // Final fix round (I1): this showed the raw layer, check and action codes; the checks are now served in words.
  it('lists the checks that ran in served words, never their codes', async () => {
    hooks.trail = data({ steps: [{ n: 1, who: 'A', role_line: 'r', text: 't', check: 'Completed', failed: false, run_id: null }], checks: [{ words: 'A figure did not trace to a stored fact', action_words: 'Left out', layer_words: 'Figures in the text' }] });
    mount();
    await open();
    const checks = screen.getByRole('list', { name: /checks/i });
    expect(within(checks).getByText(/Figures in the text/)).toBeInTheDocument();
    expect(within(checks).getByText(/A figure did not trace to a stored fact · Left out/)).toBeInTheDocument();
    expect(within(checks).queryByText(/figure_untraceable|figure untraceable|dropped/i)).not.toBeInTheDocument();
  });

  it('says no agent ran when there is nothing at all', async () => {
    hooks.trail = data({});
    mount();
    await open();
    expect(screen.getByText(/no agent ran on this case/i)).toBeInTheDocument();
  });
});
