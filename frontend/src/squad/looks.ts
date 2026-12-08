// frontend/src/squad/looks.ts
/** The five looks (two offered: OFFERED_LOOKS). Source of truth for colour in the Squad experience; applied as --sq-* variables. */
export type LookId = 'night' | 'warm' | 'cool' | 'lavender' | 'sage';
export type TokenName =
  | 'ground' | 'surface' | 'sunk' | 'line' | 'lineStrong' | 'ink' | 'ink2' | 'ink3' | 'onInk' | 'onEmber'
  | 'squad' | 'squadSoft' | 'squadLine' | 'ok' | 'warn' | 'bad' | 'ember' | 'paper' | 'paperInk';
export interface Look {
  id: LookId;
  label: string;
  dark: boolean;
  swatch: [string, string];
  vars: Record<TokenName, string>;
}

const LIGHT = { lineStrong: '#6f695f', onInk: '#ffffff', onEmber: '#ffffff', squad: '#3d2a9e', squadSoft: '#f2efff', squadLine: '#ddd5ff', ok: '#1c6e42', warn: '#8f5a00', bad: '#a8261c', ember: '#c4421a', paper: '#fbfaf6', paperInk: '#2b2925' };

export const LOOKS: Record<LookId, Look> = {
  night: {
    id: 'night', label: 'Night', dark: true, swatch: ['#141318', '#8f7bf0'],
    // Batch 1 (8 Dec 2026): a lifted card and a stronger line (card 1.13:1 on the ground, line 1.61:1 on the card).
    vars: { ground: '#141318', surface: '#201f26', sunk: '#2a2930', line: '#42404b', lineStrong: '#8a8696', ink: '#f1eff5', ink2: '#bbb7c6', ink3: '#9a96a6', onInk: '#141318', onEmber: '#1c0c05',
      squad: '#cbbfff', squadSoft: '#262140', squadLine: '#3d3561', ok: '#7fd3a0', warn: '#f0c06a', bad: '#ff9b8f', ember: '#f2643a', paper: '#fbfaf6', paperInk: '#2b2925' },
  },
  warm: {
    id: 'warm', label: 'Warm paper', dark: false, swatch: ['#ece8df', '#2f2d28'],
    // Batch 1 (8 Dec 2026): a darker paper ground and a stronger line so white cards stand off it (card 1.22:1, line 1.79:1 on the card);
    // the tint (sunk) reads on the ground too (1.11:1), and amber is a step darker so it keeps 4.5:1 on that tint.
    vars: { ...LIGHT, ground: '#ece8df', surface: '#ffffff', sunk: '#e3ddd1', line: '#c9c1b2', ink: '#161513', ink2: '#4f4a42', ink3: '#645e54', lineStrong: '#645e54', warn: '#855400' },
  },
  cool: {
    id: 'cool', label: 'Cool slate', dark: false, swatch: ['#f1f3f6', '#33557a'],
    vars: { ...LIGHT, ground: '#f1f3f6', surface: '#ffffff', sunk: '#e7ebf0', line: '#dce1e8', ink: '#13161b', ink2: '#49505b', ink3: '#5d6776', lineStrong: '#5d6776' },
  },
  lavender: {
    id: 'lavender', label: 'Lavender mist', dark: false, swatch: ['#f4f2fb', '#4a35b8'],
    vars: { ...LIGHT, ground: '#f4f2fb', surface: '#ffffff', sunk: '#ebe7f7', line: '#e0dbf0', ink: '#1a1726', ink2: '#4d4862', ink3: '#625c79', lineStrong: '#625c79' },
  },
  sage: {
    id: 'sage', label: 'Sage', dark: false, swatch: ['#f0f3ee', '#3f6b4a'],
    vars: { ...LIGHT, ground: '#f0f3ee', surface: '#ffffff', sunk: '#e5eae1', line: '#d9e0d4', ink: '#151a14', ink2: '#4a5347', ink3: '#5c6656', lineStrong: '#5c6656' },
  },
};

export const LOOK_IDS = Object.keys(LOOKS) as LookId[];
/** The looks a person can choose (owner, 8 Dec 2026): Night and Warm paper. Cool slate, Lavender mist and Sage keep
 * their tokens but are hidden until they pass a contrast scan; a remembered choice of one falls back to Night. */
export const OFFERED_LOOKS: LookId[] = ['night', 'warm'];
export const isOffered = (id: LookId) => OFFERED_LOOKS.includes(id);

/** The one type scale, in px, for every screen (written as `--sq-text-<n>` in design/tokens.css, which maps the legacy
 * `--type-*` tokens onto it). The same in every look. */
export const TYPE_SCALE = [12, 13, 15, 17, 20, 26] as const;
/** The three corner radii, in px (written as `--sq-radius-<name>`): inputs and small controls, cards, capsules and avatars. */
export const RADII = { control: 6, card: 10, capsule: 999 } as const;

function luminance(hex: string): number {
  const channels = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * (channels[0] ?? 0) + 0.7152 * (channels[1] ?? 0) + 0.0722 * (channels[2] ?? 0);
}

/** WCAG contrast ratio of two six-digit hex colours. */
export function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x) as [number, number];
  return (hi + 0.05) / (lo + 0.05);
}

/** Owner decision 3: Warm paper for credit officers, Night for everyone else. */
export function defaultLookFor(role: string): LookId {
  return role === 'credit_officer' ? 'warm' : 'night';
}

/** The older token names the reused source drawer, AgentBody and the interim cockpit screens read, mapped to the look. */
export function legacyTokens(id: LookId): Record<string, string> {
  const v = LOOKS[id].vars;
  return {
    '--canvas': v.ground, '--surface': v.surface, '--surface-sunken': v.sunk, '--surface-hover': v.sunk,
    '--ink-900': v.ink, '--ink-700': v.ink2, '--ink-500': v.ink2, '--ink-400': v.lineStrong,
    '--hairline': v.line, '--hairline-strong': v.line,
    // Interactive is ink (owner, 8 Dec 2026): the old cobalt names read ink and neutrals; lavender stays for Squad (iris).
    '--cobalt': v.ink, '--cobalt-strong': v.ink2, '--cobalt-bg': v.sunk, '--cobalt-border': v.lineStrong, '--on-ink': v.onInk,
    '--iris': v.squad, '--iris-mark': v.squad, '--iris-bg': v.squadSoft, '--iris-border': v.squadLine,
    '--red': v.bad, '--red-mark': v.bad, '--red-bg': v.sunk, '--red-border': v.line,
    '--amber': v.warn, '--amber-mark': v.warn, '--amber-bg': v.sunk, '--amber-border': v.line,
    '--green': v.ok, '--green-mark': v.ok, '--green-bg': v.sunk, '--green-border': v.line,
  };
}
const LEGACY_TOKENS = Object.keys(legacyTokens('night'));

const cssName = (token: string) => `--sq-${token.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`)}`;

/** Sets the look on the Squad root (default: the `.sq-root` container), never on the page, so the legacy cockpit is untouched. */
export function applyLook(id: LookId, root: HTMLElement | null = document.querySelector<HTMLElement>('.sq-root')): void {
  if (!root) return;
  root.dataset.look = id;
  root.style.colorScheme = LOOKS[id].dark ? 'dark' : 'light';
  for (const [token, value] of Object.entries(LOOKS[id].vars)) root.style.setProperty(cssName(token), value);
  for (const [name, value] of Object.entries(legacyTokens(id))) root.style.setProperty(name, value);
}

/** Removes what applyLook set. */
export function clearLook(root: HTMLElement): void {
  delete root.dataset.look;
  root.style.colorScheme = '';
  for (const token of Object.keys(LOOKS.night.vars)) root.style.removeProperty(cssName(token));
  for (const name of LEGACY_TOKENS) root.style.removeProperty(name);
}
