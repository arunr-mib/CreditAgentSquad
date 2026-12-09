import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { createMemoryHistory, createRootRoute, createRoute, createRouter, RouterProvider } from '@tanstack/react-router';
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { ApprovalRow } from '../api/types';
import { Approvals } from '../approvals/Approvals';

const rows: ApprovalRow[] = [{ work_item_id: 'w1', borrower_id: 'b1', borrower_code: 'QFL', borrower_name: 'Quillfeather Labs, Inc.', title: 'Quillfeather Labs, Inc.: cash below minimum', subject: 'Cash below minimum', severity: 'high', due_date: null, view: 'Recommend reserving rights.', routed_by: 'Priya Raman', routed_at: '2026-11-21T09:00:00Z', returns: 0, age_words: 'waiting 3 days', sent_words: 'Sent by Priya Raman · waiting 3 days' }];
vi.mock('../api/hooks', () => ({ useApprovals: () => ({ data: rows, isPending: false, error: null, refetch: vi.fn() }) }));
vi.mock('../case/CasePanel', () => ({ CasePanel: ({ workItemId, sentShown, directShown }: { workItemId: string; sentShown?: boolean; directShown?: boolean }) => <p>case {workItemId}{sentShown ? ' (sent shown above)' : ''}{directShown ? ' (direct shown above)' : ''}</p> }));
vi.mock('../thread/Trail', () => ({ Trail: ({ workItemId }: { workItemId: string }) => <p>how Squad got here for {workItemId}</p> }));

function mount(path: string) {
  const root = createRootRoute();
  const route = createRoute({ getParentRoute: () => root, path: '/approvals', component: Approvals, validateSearch: (s: Record<string, unknown>) => ({ case: typeof s.case === 'string' ? s.case : undefined }) });
  const thread = createRoute({ getParentRoute: () => root, path: '/clients/$code', component: () => null });
  const router = createRouter({ routeTree: root.addChildren([route, thread]), history: createMemoryHistory({ initialEntries: [path] }) });
  return render(<QueryClientProvider client={new QueryClient()}><RouterProvider router={router} /></QueryClientProvider>);
}

const atWidth = (w: number) => Object.defineProperty(window, 'innerWidth', { configurable: true, value: w });
afterEach(() => atWidth(1024));

describe('Approvals', () => {
  it('counts what waits, shows the analyst’s view, and opens the case beside the list', async () => {
    atWidth(1440); // side by side (look batch 2: below 1440 a case opens on its own view)
    mount('/approvals?case=w1');
    expect(await screen.findByText('1 decision waits for you')).toBeInTheDocument();
    expect(screen.getByText(/Recommend reserving rights/)).toBeInTheDocument();
    expect(screen.getByText(/^case w1/)).toBeInTheDocument();
    expect(screen.getByText('how Squad got here for w1')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /open in quillfeather labs, inc\.’s thread/i })).toHaveAttribute('href', '/clients/QFL?case=w1');
  });

  it('names the client once, shows the decision’s subject in full and lets the view wrap (final review I5)', async () => {
    mount('/approvals');
    const row = await screen.findByRole('link', { name: /Cash below minimum/ });
    expect(row.textContent?.split('Quillfeather Labs, Inc.').length).toBe(2);
    expect(row.querySelector('.sq-rowtitle')).toHaveTextContent('Quillfeather Labs, Inc. · Cash below minimum');
    expect(row.querySelector('.sq-rowtext')).not.toBeNull();
    expect(row.querySelector('.sq-block')).toHaveTextContent('Priya Raman: Recommend reserving rights.');
  });

  it('says a case whose client has no analyst came directly, in the server’s words (send first)', async () => {
    rows.push({ ...rows[0]!, work_item_id: 'w2', borrower_name: 'Nobody’s Analytics, Inc.', view: null, routed_by: null, routed_at: null, sent_words: null,
      direct_words: 'This client has no analyst, so this case came to you directly.' });
    try {
      mount('/approvals');
      const row = await screen.findByRole('link', { name: /Nobody’s Analytics/ });
      expect(row.querySelector('.sq-block')).toHaveTextContent('This client has no analyst, so this case came to you directly.');
      // final re-review N2: opened, the header says it and the case below is told not to say it again
      cleanup();
      atWidth(1440);
      mount('/approvals?case=w2');
      expect(await screen.findByText('case w2 (direct shown above)')).toBeInTheDocument();
      expect(screen.getAllByText('This client has no analyst, so this case came to you directly.')).toHaveLength(1); // the header (the list row says it after the age, in one line)
    } finally {
      rows.pop();
    }
  });

  it('side by side at 1440 and wider, the first (most serious) decision is open before anyone chooses', async () => {
    atWidth(1440);
    mount('/approvals');
    expect(await screen.findByText(/^case w1/)).toBeInTheDocument();
    expect(screen.getByRole('list', { name: 'Decisions waiting' })).toBeInTheDocument();
    expect(screen.queryByText(/Choose a decision/)).not.toBeInTheDocument();
  });

  it('narrower, the list takes the full width, and a case opens on its own view with a way back', async () => {
    atWidth(1024);
    const { unmount } = mount('/approvals');
    expect(await screen.findByRole('list', { name: 'Decisions waiting' })).toBeInTheDocument();
    expect(screen.queryByText(/^case /)).not.toBeInTheDocument();
    expect(document.querySelector('.sq-split')).toBeNull();
    unmount();
    mount('/approvals?case=w1');
    expect(await screen.findByText(/^case w1/)).toBeInTheDocument();
    expect(screen.queryByRole('list', { name: 'Decisions waiting' })).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'All decisions' })).toHaveAttribute('href', '/approvals');
  });

  it('a row carries its severity capsule, how long it has waited and the analyst’s view in one line', async () => {
    mount('/approvals');
    const row = await screen.findByRole('link', { name: /Cash below minimum/ });
    expect(row.querySelector('.sq-tag-attention')).toHaveTextContent('High');
    expect(row.querySelector('.sq-block')).toHaveTextContent('waiting 3 days · Priya Raman: Recommend reserving rights.');
    // the view keeps to one line, cut with an ellipsis (review I3); the title may wrap once and is never cut to one
    // line (batch 3, re-review M-c: "Revenue to Plan is in bre…" hid the subject)
    expect(row.querySelector('.sq-rowtitle')).not.toHaveClass('sq-oneline');
    expect(row.querySelector('.sq-block')).toHaveClass('sq-oneline');
    expect(row.querySelector('.sq-block')).toHaveAttribute('title', 'Recommend reserving rights.');
  });

  it('the case pane opens on a header: the client, the title, the severity, and who sent it and when', async () => {
    atWidth(1440);
    mount('/approvals?case=w1');
    await screen.findByText(/^case w1/);
    const head = document.querySelector('[data-case-header]') as HTMLElement;
    expect(head).toHaveTextContent('Quillfeather Labs, Inc.');
    expect(head.querySelector('h2')).toHaveTextContent('Cash below minimum');
    expect(head.querySelector('.sq-tag-attention')).toHaveTextContent('High');
    // one "sent" line on the pane (review I3), with the server's age and no clock time beside it to contradict it (I1)
    expect(head.querySelector('.sq-casehead-meta')).toHaveTextContent(/^High\s*Sent by Priya Raman · waiting 3 days$/);
    expect(screen.getByText('case w1 (sent shown above)')).toBeInTheDocument();
  });

  it('the header line is the server’s, and says "sent" once on the day of sending (re-review M-a)', async () => {
    atWidth(1440);
    const saved = { ...rows[0]! };
    Object.assign(rows[0]!, { age_words: 'sent today', sent_words: 'Sent by Priya Raman today' });
    try {
      mount('/approvals?case=w1');
      await screen.findByText(/^case w1/);
      const meta = document.querySelector('[data-case-header] .sq-casehead-meta') as HTMLElement;
      expect(meta).toHaveTextContent(/^High\s*Sent by Priya Raman today$/);
      expect(meta.textContent?.toLowerCase().split('sent').length).toBe(2);
    } finally {
      Object.assign(rows[0]!, saved);
    }
  });
});
