// frontend/src/squad/__tests__/capsules.test.tsx
// Look-and-feel batch 1, item 5: drafts in Inter (one typeface), and capsules that never wrap because they hold one
// or two words; a sentence of state is plain text.
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { ThreadMessage } from '../api/types';
import css from '../squad.css?raw';
import { CaseHead } from '../thread/messages';

const kase: Extract<ThreadMessage, { type: 'case' }> = {
  ts: '2026-12-08T03:10:00Z', id: 'case:1', type: 'case', work_item_id: 'w1', item_type: 'x', title: 'Runway below watch', question: 'q',
  severity: 'critical', status: 'open', allowed_decisions: [], needs_you: false, state_words: 'Not yet sent to a credit officer, who decides it',
};
const rule = (selector: string) => new RegExp(`(?:^|\\n)${selector.replace(/[.]/g, '\\.')}\\s*\\{([^}]*)\\}`).exec(css)?.[1] ?? '';

describe('drafts are set in Inter', () => {
  it('no Squad class names a serif face; the draft box inherits Inter', () => {
    expect(css).not.toMatch(/Georgia|Newsreader|(?<!sans-)serif/);
    expect(rule('.sq-draftbox')).not.toMatch(/font-family/);
    expect(rule('.sq-root')).toMatch(/font-family:\s*'Inter Variable'/);
  });
});

describe('capsules do not wrap', () => {
  it('a capsule keeps its words on one line', () => {
    expect(rule('.sq-tag')).toMatch(/white-space:\s*nowrap/);
  });

  it('a case heading wraps between its parts, not inside a capsule', () => {
    expect(rule('.sq-msghead')).toMatch(/flex-wrap:\s*wrap/);
  });

  it('an actionable state is plain ink semibold text, never a capsule; a sentence of state is muted text', () => {
    // owner ruling (9 Dec 2026, batch 2 review I2): only severity is a capsule here, so "Needs your call" beside
    // "Critical" cannot read as a second red capsule
    const { rerender } = render(<CaseHead message={kase} state={{ text: 'Needs your call', needsYou: true }} />);
    expect(screen.getByText('Needs your call')).toHaveClass('sq-needsword');
    expect(screen.getByText('Needs your call')).not.toHaveClass('sq-tag');
    rerender(<CaseHead message={kase} state={{ text: kase.state_words, needsYou: false }} />);
    const sentence = screen.getByText(kase.state_words);
    expect(sentence).not.toHaveClass('sq-tag');
    expect(sentence).toHaveClass('sq-muted');
  });

  it('a medium or low case shows no severity capsule on its heading, as on home and the strip (review M13)', () => {
    render(<CaseHead message={{ ...kase, severity: 'medium' }} state={{ text: kase.state_words, needsYou: false }} />);
    expect(screen.getByText('Medium')).not.toHaveClass('sq-tag');
    expect(screen.getByText('Medium')).toHaveClass('sq-sr');
  });
});

