// frontend/src/squad/__tests__/motion.test.ts
// Look-and-feel batch 1, item 6 (owner decision 6): every animation and transition is 240 ms or less, except the
// Squad presence mark, which is exempt and still stops under prefers-reduced-motion.
import { describe, expect, it } from 'vitest';
import squadCss from '../squad.css?raw';
import stylesCss from '../../styles.css?raw';
import tokensCss from '../../design/tokens.css?raw';

/** The presence mark's own classes: the only movement allowed over 240 ms. */
const MARK = ['.sq-orbit', '.sq-core-breathe', '.sq-ripple', '.sq-mk-responding .sq-orbit'];

const ms = (v: string) => (v.endsWith('ms') ? Number(v.slice(0, -2)) : Number(v.slice(0, -1)) * 1000);
/** Every rule (selector, body) that sets an animation or transition, outside @keyframes and @media blocks' own headers. */
function moving(css: string): Array<{ selector: string; durations: number[] }> {
  const out: Array<{ selector: string; durations: number[] }> = [];
  for (const m of css.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    const body = m[2]!;
    const decl = [...body.matchAll(/(?:animation|transition)(?:-duration)?\s*:\s*([^;]+)/g)].map((d) => d[1]!);
    if (!decl.length) continue;
    const durations = decl.flatMap((d) => [...d.matchAll(/(?<![\w-])(\d*\.?\d+)(ms|s)\b/g)].map((x) => ms(`${x[1]}${x[2]}`)));
    out.push({ selector: m[1]!.trim().replace(/\s+/g, ' '), durations });
  }
  return out;
}

describe('motion', () => {
  it('the check can fail: it reads seconds and milliseconds', () => {
    expect(moving('.x { animation: spin 9s linear infinite; }')[0]!.durations).toEqual([9000]);
    expect(moving('.y { transition: color 80ms ease-out, width 0.3s; }')[0]!.durations).toEqual([80, 300]);
  });

  it('every motion token is 240 ms or less', () => {
    const tokens = [...tokensCss.matchAll(/--motion-[a-z]+:\s*(\d+)ms/g)].map((m) => Number(m[1]));
    expect(Math.max(...tokens)).toBeLessThanOrEqual(240);
  });

  it('outside the presence mark, nothing in squad.css or styles.css moves for longer than 240 ms', () => {
    const over = [...moving(squadCss), ...moving(stylesCss)]
      .filter((r) => !MARK.includes(r.selector) && !r.selector.startsWith('@media'))
      .filter((r) => r.durations.some((d) => d > 240));
    expect(over).toEqual([]);
  });

  it('the presence mark stops under prefers-reduced-motion, every one of its moving classes', () => {
    // every rule inside every reduced-motion block (review M8), not only the first rule of the first block
    const reduced: string[] = [];
    for (const block of squadCss.matchAll(/@media \(prefers-reduced-motion: reduce\)\s*\{((?:[^{}]*\{[^}]*\})*)\s*\}/g)) {
      for (const r of block[1]!.matchAll(/([^{}]+)\{([^}]*)\}/g)) {
        if (/animation:\s*none/.test(r[2]!)) reduced.push(...r[1]!.split(',').map((x) => x.trim()));
      }
    }
    for (const selector of MARK) expect(reduced, selector).toContain(selector);
  });

  it('the page-wide reduced-motion rule cuts every other animation and transition to 1 ms', () => {
    expect(stylesCss).toMatch(/@media \(prefers-reduced-motion: reduce\)[\s\S]*animation-duration:\s*1ms !important;[\s\S]*transition-duration:\s*1ms !important;/);
  });
});
