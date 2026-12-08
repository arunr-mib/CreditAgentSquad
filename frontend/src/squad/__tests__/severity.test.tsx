// frontend/src/squad/__tests__/severity.test.tsx
// Look-and-feel batch 1, item 3: critical is red and high is amber in every context (the audit found every Approvals
// row amber, because .sq-sev-critical fell back to the warning colour outside "needs you" rows).
import { describe, expect, it } from 'vitest';
import css from '../squad.css?raw';
import { severityTagClass } from '../severity';

const declarations = (selector: string) =>
  [...css.matchAll(/(?:^|\n)([^{}\n]+)\{([^}]*)\}/g)].filter((m) => m[1]!.split(',').map((s) => s.trim()).includes(selector)).map((m) => m[2]!);

describe('severity colour', () => {
  it('the severity mark is red for critical and amber for high, from one rule each', () => {
    expect(declarations('.sq-sev-critical').join(';')).toMatch(/background:\s*var\(--sq-bad\)/);
    expect(declarations('.sq-sev-high').join(';')).toMatch(/background:\s*var\(--sq-warn\)/);
  });

  it('the mark is drawn where it sits inline (a signal line), not only in a flex row', () => {
    expect(declarations('.sq-dotmark').join(';')).toMatch(/display:\s*inline-block/);
  });

  it('no context changes a severity colour (a "needs you" row included)', () => {
    const contextual = css.split('\n').filter((l) => /\S+\s+\.sq-sev-/.test(l.split('{')[0] ?? ''));
    expect(contextual).toEqual([]);
    expect(css).not.toMatch(/\.sq-sev-(critical|high)[^{]*\{[^}]*--sq-ember/);
  });

  it('the severity capsule is red for critical, amber for high, and neutral below', () => {
    expect(severityTagClass('critical')).toBe('sq-tag sq-tag-breach');
    expect(severityTagClass('high')).toBe('sq-tag sq-tag-attention');
    expect(severityTagClass('medium')).toBe('sq-tag');
    expect(severityTagClass('low')).toBe('sq-tag');
    expect(severityTagClass('something new')).toBe('sq-tag');
    expect(declarations('.sq-tag-breach').join(';')).toMatch(/color:\s*var\(--sq-bad\)/);
    expect(declarations('.sq-tag-attention').join(';')).toMatch(/color:\s*var\(--sq-warn\)/);
  });
});
