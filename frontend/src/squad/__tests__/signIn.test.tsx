// Look batch 3: the sign-in screen in the Squad look (owner, 8 Dec 2026), in the look last chosen on this device.
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it } from 'vitest';
import type { ApiUser } from '@/api/schema';
import { AuthContext } from '@/auth/context';
import { SignIn } from '@/screens/SignIn';
import { LAST_LOOK_KEY, LookProvider, useLook } from '../useLook';

const signedOut = (ui: React.ReactNode, signIn = async () => ({}) as ApiUser) => (
  <AuthContext.Provider value={{ user: null, status: 'signed-out', can: () => false, signIn, signOut: async () => {}, retry: () => {} } as never}>{ui}</AuthContext.Provider>
);

afterEach(() => localStorage.clear());

describe('sign in, in the Squad look', () => {
  it('is drawn inside the Squad root, in Night when no look was chosen on this device', () => {
    const { container } = render(signedOut(<SignIn />));
    const root = container.querySelector('.sq-root') as HTMLElement;
    expect(root).not.toBeNull();
    expect(root.dataset.look).toBe('night');
  });

  it('uses the look last chosen on this device', () => {
    localStorage.setItem(LAST_LOOK_KEY, 'warm');
    const { container } = render(signedOut(<SignIn />));
    expect((container.querySelector('.sq-root') as HTMLElement).dataset.look).toBe('warm');
  });

  it('falls back to Night for a look that is not offered', () => {
    localStorage.setItem(LAST_LOOK_KEY, 'sage');
    const { container } = render(signedOut(<SignIn />));
    expect((container.querySelector('.sq-root') as HTMLElement).dataset.look).toBe('night');
  });

  it('shows the presence mark at 48 px beside Credit Squad, and an ink primary button', () => {
    const { container } = render(signedOut(<SignIn />));
    const mark = container.querySelector('svg.sq-mk') as SVGElement;
    expect(mark).toHaveAttribute('width', '48');
    expect(screen.getByText('Credit Squad')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Sign in' })).toHaveClass('sq-btn-primary');
  });

  it('reserves the line a problem is said on, so the form does not jump', async () => {
    const { container } = render(signedOut(<SignIn />));
    const line = container.querySelector('[data-signin-problem]') as HTMLElement;
    expect(line).toBeEmptyDOMElement();
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(line).toHaveTextContent('Enter your email and password.');
  });

  it('offers each demonstration person with a "Use" affordance that fills the form', async () => {
    render(signedOut(<SignIn />));
    const list = screen.getByRole('list');
    const first = within(list).getAllByRole('button')[0]!;
    expect(within(first).getByText('Use')).toBeInTheDocument();
    await userEvent.click(first);
    expect(first).toHaveAttribute('aria-pressed', 'true');
    expect((screen.getByLabelText('Email') as HTMLInputElement).value).toMatch(/@bankofstoic\.example$/);
  });
});

describe('the look chosen in the workspace', () => {
  it('is remembered for this device as well as for the person, so sign-in opens in it', async () => {
    const user = { id: 'u1', email: 'p@x', name: 'Priya Raman', title: '', role: 'analyst', permissions: [] };
    function Pick() {
      const { setLook } = useLook();
      return <button type="button" onClick={() => setLook('warm')}>warm</button>;
    }
    render(
      <AuthContext.Provider value={{ user, status: 'signed-in', can: () => true, signIn: async () => user, signOut: async () => {}, retry: () => {} } as never}>
        <LookProvider><Pick /></LookProvider>
      </AuthContext.Provider>,
    );
    await userEvent.click(screen.getByRole('button', { name: 'warm' }));
    expect(localStorage.getItem(LAST_LOOK_KEY)).toBe('warm');
    expect(localStorage.getItem('squad.look.u1')).toBe('warm');
  });

  // final review m8: the commercial and industrial clients' analyst holds breaches only he can send (send first)
  it('offers Theo Lindqvist, the analyst who sends the commercial and industrial breaches', () => {
    render(signedOut(<SignIn />));
    const theo = within(screen.getByRole('list')).getByRole('button', { name: /Theo Lindqvist/ });
    expect(theo).toHaveTextContent('Credit Analyst');
  });

  // final review m13: the role is not said twice when the title already says it
  it('does not repeat a role the title already says', () => {
    render(signedOut(<SignIn />));
    const theo = within(screen.getByRole('list')).getByRole('button', { name: /Theo Lindqvist/ });
    expect(within(theo).getAllByText(/credit analyst/i)).toHaveLength(1);
  });
});
