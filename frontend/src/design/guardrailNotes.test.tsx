// Final fix round (final review I2): a guardrail note shows the check and what was done in the server's words. It never
// shows the check's code, or the code with its underscores replaced; a note the server did not name reads as a neutral phrase.
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { GuardrailNotes } from './AgentNote';

describe('guardrail notes', () => {
  it('show the served words for the check and the action', () => {
    render(<GuardrailNotes notes={[{ layer: 'output', check: 'figure_untraceable', action: 'changed', detail: 'One sentence was left out.', check_words: 'A figure did not trace to a stored fact', action_words: 'Left out' }]} />);
    expect(screen.getByText('A figure did not trace to a stored fact')).toBeInTheDocument();
    expect(screen.getByText('Left out')).toBeInTheDocument();
    expect(screen.queryByText(/figure.untraceable/i)).toBeNull();
  });

  it('show a neutral phrase, not the code, when the server sent no words', () => {
    const { container } = render(<GuardrailNotes notes={[{ layer: 'output', check: 'brand_new_check', action: 'blocked', detail: '' }]} />);
    expect(screen.getByText('A check ran')).toBeInTheDocument();
    expect(container).not.toHaveTextContent(/brand.new.check|blocked/i);
  });
});
