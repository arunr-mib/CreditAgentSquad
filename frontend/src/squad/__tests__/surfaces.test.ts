// frontend/src/squad/__tests__/surfaces.test.ts
// Look-and-feel batch 1, item 4: cards and their edges are visible on the ground in the shipped looks. The audit
// measured Warm paper at card 1.11:1 and card edge 1.21:1 against the ground; computed here from the look tokens.
import { describe, expect, it } from 'vitest';
import { contrast, LOOKS, type LookId } from '../looks';

const SHIPPED: LookId[] = ['night', 'warm'];

describe('card surfaces and lines in the shipped looks', () => {
  it.each(SHIPPED)('%s: the card line is at least 1.5:1 against the card and 1.4:1 against the ground', (id) => {
    const v = LOOKS[id].vars;
    expect(contrast(v.line, v.surface)).toBeGreaterThanOrEqual(1.5);
    expect(contrast(v.line, v.ground)).toBeGreaterThanOrEqual(1.4);
  });

  it('Warm paper: a white card stands off the paper ground (at least 1.2:1); Night at least 1.12:1', () => {
    expect(LOOKS.warm.vars.surface).toBe('#ffffff');
    expect(contrast(LOOKS.warm.vars.surface, LOOKS.warm.vars.ground)).toBeGreaterThanOrEqual(1.2);
    expect(contrast(LOOKS.night.vars.surface, LOOKS.night.vars.ground)).toBeGreaterThanOrEqual(1.12);
  });

  it.each(SHIPPED)('%s: a hover or selected tint (sunk) is visible on the card and on the ground (review M2)', (id) => {
    expect(contrast(LOOKS[id].vars.sunk, LOOKS[id].vars.surface)).toBeGreaterThanOrEqual(1.1);
    expect(contrast(LOOKS[id].vars.sunk, LOOKS[id].vars.ground)).toBeGreaterThanOrEqual(1.1);
  });

  it.each(SHIPPED)('%s: every text colour still reads at 4.5:1 on the darker grounds, and the needs-you ember at 3:1', (id) => {
    const v = LOOKS[id].vars;
    for (const t of ['ink', 'ink2', 'ink3', 'squad', 'ok', 'warn', 'bad'] as const) {
      for (const s of ['ground', 'surface', 'sunk', 'squadSoft'] as const) expect(contrast(v[t], v[s]), `${t} on ${s}`).toBeGreaterThanOrEqual(4.5);
    }
    for (const s of ['ground', 'surface', 'sunk'] as const) expect(contrast(v.ember, v[s]), `ember on ${s}`).toBeGreaterThanOrEqual(3);
  });

  it.each(SHIPPED)('%s: a control edge, where the edge is the only cue, is at least 3:1 on every surface', (id) => {
    const v = LOOKS[id].vars;
    for (const s of ['ground', 'surface', 'sunk'] as const) expect(contrast(v.lineStrong, v[s]), `lineStrong on ${s}`).toBeGreaterThanOrEqual(3);
  });
});
