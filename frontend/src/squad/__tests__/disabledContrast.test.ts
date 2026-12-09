// Look batch 3: every disabled control keeps its words readable in both shipped looks. A disabled control is drawn in
// the third ink, never dimmed with opacity (opacity takes Warm paper's labels under 3:1 on a white card).
import { describe, expect, it } from 'vitest';
import css from '../squad.css?raw';
import choiceCard from '../../design/ChoiceCard.tsx?raw';
import { contrast, LOOKS, type LookId } from '../looks';

const SHIPPED: LookId[] = ['night', 'warm'];

describe('disabled controls', () => {
  it('are never dimmed with opacity', () => {
    const disabledRules = [...css.matchAll(/([^{}]*:disabled[^{}]*)\{([^}]*)\}/g)];
    expect(disabledRules.length).toBeGreaterThan(0);
    for (const [, selector, body] of disabledRules) expect(body, selector).not.toMatch(/opacity/);
    expect(choiceCard).not.toMatch(/disabled:opacity/);
  });

  it('draw their words in the third ink, which holds 4.5:1 on the ground and on a card in Night and Warm paper', () => {
    expect(css).toMatch(/\.sq-options:disabled[^{]*\{[^}]*color:\s*var\(--sq-ink3\)/);
    for (const id of SHIPPED) {
      const v = LOOKS[id].vars;
      expect(contrast(v.ink3, v.ground), `${id} ground`).toBeGreaterThanOrEqual(4.5);
      expect(contrast(v.ink3, v.surface), `${id} surface`).toBeGreaterThanOrEqual(4.5);
      expect(contrast(v.lineStrong, v.surface), `${id} dashed border`).toBeGreaterThanOrEqual(3);
    }
  });
});
