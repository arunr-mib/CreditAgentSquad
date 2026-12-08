import { Info } from 'lucide-react';
import { useAgentsStatus } from '@/api/hooks';

/** The deployment's own answer: agents are off (no model), with the server's reason, or null while unknown or on. */
export function useAgentsOff(): string | null {
  const model = useAgentsStatus().data;
  return model?.model_connected === false && model.reason ? model.reason : null;
}

/** One full-width line in place of a control that cannot work here (look audit, cross-cutting "agents-off"): an info
 * glyph and the server's sentence. No dead text box or button is drawn beside it, so nothing squeezes or wraps. */
export function AgentsOff({ reason }: { reason: string }) {
  return (
    <p className="sq-agentsoff" role="note" data-agents-off="">
      <Info size={16} aria-hidden className="sq-agentsoff-glyph" />
      <span>{reason}</span>
    </p>
  );
}
