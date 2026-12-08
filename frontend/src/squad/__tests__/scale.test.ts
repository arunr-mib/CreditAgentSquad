// frontend/src/squad/__tests__/scale.test.ts
// Look-and-feel batch 1, item 1: one type scale and three radii, defined in looks.ts, written once as CSS variables in
// tokens.css, and the only sizes and corners squad.css and the legacy tokens may use.
import { describe, expect, it } from 'vitest';
import squadCss from '../squad.css?raw';
import stylesCss from '../../styles.css?raw';
import tokensCss from '../../design/tokens.css?raw';
import { RADII, TYPE_SCALE } from '../looks';

const root = tokensCss.slice(tokensCss.indexOf(':root {'), tokensCss.indexOf('@theme'));
const value = (name: string) => {
  const m = new RegExp(`${name}:\\s*([^;]+);`).exec(root);
  if (!m?.[1]) throw new Error(`no ${name} in tokens.css`);
  return m[1].trim();
};
const SCALE_VARS = TYPE_SCALE.map((n) => `var(--sq-text-${n})`);
const RADIUS_VARS = Object.keys(RADII).map((k) => `var(--sq-radius-${k})`);

describe('one type scale and three radii', () => {
  it('the scale is 12, 13, 15, 17, 20 and 26 px; the radii are 6, 10 and 999 px', () => {
    expect(TYPE_SCALE).toEqual([12, 13, 15, 17, 20, 26]);
    expect(RADII).toEqual({ control: 6, card: 10, capsule: 999 });
  });

  it('tokens.css writes exactly the values looks.ts defines', () => {
    for (const n of TYPE_SCALE) expect(value(`--sq-text-${n}`)).toBe(`${n}px`);
    for (const [k, px] of Object.entries(RADII)) expect(value(`--sq-radius-${k}`)).toBe(`${px}px`);
  });

  it('every legacy type token is mapped onto the scale', () => {
    const types = [...root.matchAll(/--type-([a-z]+):\s*([^;]+);/g)].map((m) => [m[1]!, m[2]!.trim()] as const);
    expect(types.map(([n]) => n)).toEqual(['micro', 'caption', 'body', 'prose', 'title', 'heading', 'page', 'display']);
    for (const [name, v] of types) expect(SCALE_VARS, `--type-${name}`).toContain(v);
  });

  it('styles.css sets no font size off the scale either (review M7)', () => {
    const LEGACY = ['micro', 'caption', 'body', 'prose', 'title', 'heading', 'page', 'display'].map((n) => `var(--type-${n})`);
    const sizes = [...stylesCss.matchAll(/font-size:\s*([^;}]+)/g)].map((m) => m[1]!.trim());
    expect(sizes.length).toBeGreaterThan(1);
    expect(sizes.filter((v) => !SCALE_VARS.includes(v) && !LEGACY.includes(v))).toEqual([]);
  });

  it('every legacy radius token is mapped onto the three radii', () => {
    const radii = [...root.matchAll(/--radius-(xs|sm|md):\s*([^;]+);/g)];
    expect(radii).toHaveLength(3);
    for (const m of radii) expect(RADIUS_VARS, `--radius-${m[1]}`).toContain(m[2]!.trim());
  });

  it('squad.css sets no font size off the scale and no corner off the three radii', () => {
    const sizes = [...squadCss.matchAll(/font-size:\s*([^;}]+)/g)].map((m) => m[1]!.trim());
    const corners = [...squadCss.matchAll(/border-radius:\s*([^;}]+)/g)].map((m) => m[1]!.trim());
    expect(sizes.length).toBeGreaterThan(5);
    expect(corners.length).toBeGreaterThan(5);
    expect(sizes.filter((s) => !SCALE_VARS.includes(s))).toEqual([]);
    expect(corners.filter((c) => !RADIUS_VARS.includes(c) && c !== '0')).toEqual([]);
  });
});
