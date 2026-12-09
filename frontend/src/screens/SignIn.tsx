import { useEffect, useState, type FormEvent } from 'react';
import { errorMessage } from '@/api/client';
import { word } from '@/api/words';
import { useAuth } from '@/auth/context';
import { DEMO_PASSWORD, DEMO_USERS, SHOW_DEMO_USERS } from '@/auth/demoUsers';
import { Button, Input } from '@/design';
import { roleLabel } from '@/domain/labels';
import { SquadMark } from '@/squad/mark/SquadMark';
import { applyLook } from '@/squad/looks';
import { lastLook } from '@/squad/useLook';

export function SignIn() {
  const { signIn, status, retry } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  // Squad's look before anyone is known: the one last chosen on this device, else Night (owner, 8 Dec 2026)
  const [root, setRoot] = useState<HTMLDivElement | null>(null);
  useEffect(() => applyLook(lastLook(), root), [root]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!email.trim() || !password) {
      setProblem('Enter your email and password.');
      return;
    }
    setBusy(true);
    setProblem(null);
    try {
      await signIn(email.trim(), password);
    } catch (error) {
      setProblem(errorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="sq-root sq-signin" ref={setRoot} data-look={lastLook()}>
      <main data-ready className="sq-signin-main">
        <section aria-labelledby="sign-in-title" className="sq-signin-form">
          <div className="sq-signin-brand">
            <SquadMark size={48} state="rest" />
            <span className="sq-signin-product">Credit Squad</span>
          </div>
          <h1 id="sign-in-title" className="sq-h1">Sign in</h1>
          <p className="sq-muted sq-signin-lede">
            Bank of Stoic, commercial lending. Agents read, spread and test. Every figure traces to its source. People decide.
          </p>
          <form onSubmit={submit} noValidate className="sq-signin-fields">
            <Input label="Email" type="email" name="email" autoComplete="username" value={email} onChange={(event) => setEmail(event.target.value)} />
            <Input
              label="Password"
              type="password"
              name="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            {/* one reserved line, so a problem appearing does not move the button */}
            <p role="alert" className="sq-signin-problem" data-signin-problem="">{problem ?? ''}</p>
            {status === 'unreachable' ? (
              <p role="alert" className="sq-muted">
                The server could not be reached.{' '}
                <button type="button" className="sq-link" onClick={retry}>
                  Try again
                </button>
              </p>
            ) : null}
            <Button type="submit" variant="primary" className="sq-signin-submit" disabled={busy}>
              {busy ? 'Signing in' : 'Sign in'}
            </Button>
          </form>
          <p className="sq-faint sq-small sq-signin-foot">Synthetic data, for demonstration. No real borrower appears in this workspace.</p>
        </section>

        {SHOW_DEMO_USERS ? (
          <section aria-labelledby="demo-title" className="sq-card sq-signin-demo">
            <h2 id="demo-title" className="sq-h2">Demonstration users</h2>
            <p className="sq-muted sq-small">
              Choose a person to fill in the form. Each role may decide different things: a breach needs a credit officer, the clock needs an administrator.
            </p>
            <ul className="sq-signin-people">
              {DEMO_USERS.map((user) => (
                <li key={user.email}>
                  <button
                    type="button"
                    onClick={() => {
                      setEmail(user.email);
                      setPassword(DEMO_PASSWORD);
                      setProblem(null);
                    }}
                    aria-pressed={email === user.email}
                    className="sq-signin-person"
                  >
                    <span className="sq-signin-name">{user.name}</span>
                    <span className="sq-signin-what">
                      <span className="sq-muted">{user.title}</span>
                      {/* the role only when the title does not already say it (final review m13) */}
                      {roleLabel(user.role).toLowerCase() !== user.title.toLowerCase() ? <span className="sq-faint sq-small">{roleLabel(user.role)}</span> : null}
                    </span>
                    <span className="sq-signin-use" aria-hidden>{word('screen', 'signin_use')}</span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
        ) : null}
      </main>
    </div>
  );
}
