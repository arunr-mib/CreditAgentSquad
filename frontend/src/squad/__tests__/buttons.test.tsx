// frontend/src/squad/__tests__/buttons.test.tsx
// Look-and-feel batch 1, item 2: one button style set (primary ink, secondary, quiet), a disabled state that holds 3:1
// in both shipped looks, ink links and ink focus rings; lavender only where it means Squad.
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { Button } from '@/design';
import css from '../squad.css?raw';
import tokens from '../../design/tokens.css?raw';
import { contrast, legacyTokens, LOOKS, type LookId } from '../looks';

const SHIPPED: LookId[] = ['night', 'warm'];
/** The declarations of the rule whose selector list is exactly `selector`. */
const rule = (selector: string): string => {
  const m = new RegExp(`(?:^|\\n)${selector.replace(/[.[\]()'=:]/g, '\\$&')}\\s*\\{([^}]*)\\}`).exec(css);
  if (!m?.[1]) throw new Error(`no rule for ${selector}`);
  return m[1];
};

describe('Button: one style set', () => {
  it('renders the Squad button classes for each variant and size', () => {
    render(
      <>
        <Button variant="primary">Record decision</Button>
        <Button>Cancel</Button>
        <Button variant="quiet" size="sm">Dismiss</Button>
      </>,
    );
    expect(screen.getByRole('button', { name: 'Record decision' })).toHaveClass('sq-btn', 'sq-btn-primary');
    const secondary = screen.getByRole('button', { name: 'Cancel' });
    expect(secondary).toHaveClass('sq-btn');
    expect(secondary.className).not.toMatch(/sq-btn-(primary|quiet)/);
    expect(screen.getByRole('button', { name: 'Dismiss' })).toHaveClass('sq-btn', 'sq-btn-quiet', 'sq-btn-sm');
  });

  it('does not fade a disabled button with opacity or a cobalt fill', () => {
    render(<Button variant="primary" disabled>Send</Button>);
    const button = screen.getByRole('button', { name: 'Send' });
    expect(button).toBeDisabled();
    expect(button.className).not.toMatch(/opacity|cobalt|text-white/);
  });

  it('a link styled as a button carries the same classes', () => {
    render(<Button asChild variant="primary"><a href="/x">Open</a></Button>);
    expect(screen.getByRole('link', { name: 'Open' })).toHaveClass('sq-btn', 'sq-btn-primary');
  });
});

describe('squad.css buttons', () => {
  it('primary is ink with the look\'s text on ink; sizes are 34 and 28 px', () => {
    expect(rule('.sq-btn-primary')).toMatch(/background:\s*var\(--sq-ink\)/);
    expect(rule('.sq-btn-primary')).toMatch(/color:\s*var\(--sq-on-ink\)/);
    expect(rule('.sq-btn')).toMatch(/height:\s*34px/);
    expect(rule('.sq-btn-sm')).toMatch(/height:\s*28px/);
  });

  it('disabled is an outline in the strong line with tertiary ink, never opacity', () => {
    const d = rule(".sq-btn:disabled, .sq-btn[aria-disabled='true']");
    expect(d).toMatch(/border-color:\s*var\(--sq-line-strong\)/);
    expect(d).toMatch(/color:\s*var\(--sq-ink3\)/);
    expect(d).toMatch(/background:\s*transparent/);
    expect(css).not.toMatch(/\.sq-btn[^{]*\{[^}]*opacity/);
  });

  it('disabled differs from an enabled secondary button in its edge, not only its label colour (review I1)', () => {
    const d = rule(".sq-btn:disabled, .sq-btn[aria-disabled='true']");
    const base = rule('.sq-btn');
    expect(d).toMatch(/border-style:\s*dashed/);
    expect(base).not.toMatch(/dashed/);
    expect(d).toMatch(/cursor:\s*not-allowed/);
    // no hover or press change on a disabled button: every hover rule excludes it
    for (const m of css.matchAll(/(\.sq-btn[^{,]*):(hover|active)\b/g)) expect(m[1], m[0]).toMatch(/:not\(:disabled\):not\(\[aria-disabled='true'\]\)/);
  });

  it.each(SHIPPED)('%s: the disabled label is at least 4.5:1 and its outline at least 3:1 on every surface it sits on', (id) => {
    const v = LOOKS[id].vars;
    for (const s of ['ground', 'surface', 'sunk', 'squadSoft'] as const) {
      expect(contrast(v.ink3, v[s]), `ink3 on ${s}`).toBeGreaterThanOrEqual(4.5);
      expect(contrast(v.lineStrong, v[s]), `lineStrong on ${s}`).toBeGreaterThanOrEqual(3);
    }
  });

  it.each(SHIPPED)('%s: the primary label and its hover hold 4.5:1', (id) => {
    const v = LOOKS[id].vars;
    expect(contrast(v.onInk, v.ink)).toBeGreaterThanOrEqual(4.5);
    expect(contrast(v.onInk, v.ink2)).toBeGreaterThanOrEqual(4.5);
  });
});

describe('interactive is ink; lavender only for Squad', () => {
  it('links and focus rings are ink in the Squad classes', () => {
    expect(rule('.sq-link')).toMatch(/color:\s*var\(--sq-ink\)/);
    // every focus ring is ink; the focused case (a selection, not focus) is the quieter strong line (review M4)
    for (const m of css.matchAll(/([^{}\n]+)\{[^}]*outline:\s*2px solid var\((--sq-[a-z-]+)\)/g)) {
      expect(m[2], m[1]).toBe(m[1]!.includes('[data-focused') ? '--sq-line-strong' : '--sq-ink');
    }
    expect(css).toMatch(/\.sq-msg\[data-focused='true'\]\s*\{[^}]*outline:\s*2px solid var\(--sq-line-strong\)/);
  });

  it('only Squad\'s own marks use the lavender tokens', () => {
    const lavender = css.split('\n').filter((l) => /var\(--sq-squad(-soft|-line)?\)/.test(l)).map((l) => l.split('{')[0]!.trim());
    // Batch 2 (look audit) adds three marks that say "Squad did this": the "Squad asks" state on home,
    // the Squad dot in the thread's open strip, and the "drafted by Squad" label. None is a control.
    expect(lavender).toEqual(['.sq-squad', '.sq-presence-id', '.sq-state-squad', '.sq-dot-squad', '.sq-squadword']);
  });

  it.each(SHIPPED)('%s: the legacy interactive tokens (cobalt) are ink and neutrals, not lavender', (id) => {
    const t = legacyTokens(id);
    const v = LOOKS[id].vars;
    expect(t['--cobalt']).toBe(v.ink);
    expect(t['--cobalt-strong']).toBe(v.ink2); // hover is visible inside a look (review M5), as on the ink button
    for (const name of ['--cobalt', '--cobalt-strong', '--cobalt-bg', '--cobalt-border']) {
      expect([v.squad, v.squadSoft, v.squadLine], name).not.toContain(t[name]);
    }
    expect(t['--iris']).toBe(v.squad); // agent-written work stays lavender
  });

  it('outside a look (sign-in), the cobalt tokens are ink too', () => {
    const root = tokens.slice(tokens.indexOf(':root {'), tokens.indexOf('@theme'));
    const hex = (name: string) => new RegExp(`--${name}:\\s*(#[0-9a-f]{6})`).exec(root)?.[1];
    expect(hex('cobalt')).toBe(hex('ink-900'));
  });
});
