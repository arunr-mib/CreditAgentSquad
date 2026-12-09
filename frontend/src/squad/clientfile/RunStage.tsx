import { word } from '@/api/words';
import { Link } from '@tanstack/react-router';
import { errorMessage } from '@/api/client';
import { useAgentsStatus, useRunCycle } from '@/api/hooks';
import type { BorrowerOverview } from '@/api/schema';
import { useAuth } from '@/auth/context';
import { Button } from '@/design';
import { stageLabel, stageStatusLabel } from '@/domain/labels';
import { Notice } from '@/screens/parts';
import { AgentsOff } from '../shell/AgentsOff';

type Cycle = NonNullable<BorrowerOverview['cycle']>;

/**
 * Lets a person who may run agents move the cycle one stage, now. The stage calls its agent and
 * its code checks in the request; what it did is then listed under Agent activity. Where no model
 * is connected there is no button: one line says why (the shared agents-off line), so nothing dead is offered.
 */
export function RunStage({ cycle, code }: { cycle: Cycle; code?: string }) {
  const { can } = useAuth();
  const status = useAgentsStatus();
  const run = useRunCycle(cycle.id);
  if (!can('run_agents') || cycle.status === 'closed') return null;

  const current = cycle.stages.find((stage) => stage.stage === cycle.stage);
  const next = cycle.stages.find((stage) => stage.status === 'pending' || stage.status === 'running');
  const waitingForPerson = current?.status === 'needs_person' || current?.status === 'failed';
  const label = next ? stageLabel(next.stage) : null;
  const connected = status.data?.model_connected ?? false;
  const result = run.data;

  // agents off (no model on this site): no dead button and no squeezed sentence; one full-width line in the server's
  // words, the same line the thread and home show (look audit 30, W28 "the agents-off sentence by Run")
  if (status.data && !connected) {  // with no reason served, the served agents-off line, never "(model null)" (m9)
    return <div data-run-stage className="sq-runstage"><AgentsOff reason={status.data.reason || word('screen', 'agents_off')} /></div>;
  }
  return (
    <div data-run-stage className="sq-runstage">
      <Button variant="primary" disabled={!connected || !label || waitingForPerson || run.isPending} onClick={() => run.mutate()}>
        {run.isPending ? `Running ${label ?? 'the stage'}` : label ? `Run ${label} now` : 'Nothing to run'}
      </Button>
      <p className="sq-runnote">
        {run.isPending
          ? 'The agent is reading and code is checking its answer. This can take a minute or two; stay on this page.'
          : waitingForPerson
            ? `${stageLabel(cycle.stage)} is waiting for a person. The next stage can run once its open items are decided.`
            : !status.data
              ? 'Checking whether a model is connected.'
              : `Runs one stage with its agent (model ${status.data.model}) and stops. Each run is billable and is recorded in the ledger in your name.`}
      </p>
      {run.error ? (
        <Notice tone="attention" title="The stage was not run" className="mt-3">
          The server said: “{errorMessage(run.error)}”
        </Notice>
      ) : null}
      {result && !run.isPending ? (
        <Notice
          tone={result.ran.some((entry) => entry.result === 'failed') ? 'attention' : 'neutral'}
          title={result.ran.length > 0 ? 'What ran' : 'Nothing ran'}
          className="mt-3"
        >
          {result.ran.length > 0 ? (
            <ul className="space-y-0.5">
              {result.ran.map((entry) => (
                <li key={entry.stage}>
                  <span className="font-medium text-ink">{stageLabel(entry.stage)}</span>:{' '}
                  {entry.result ? stageStatusLabel(entry.result) : 'Not run'}
                  {entry.error ? `. ${entry.error}` : ''}
                </li>
              ))}
            </ul>
          ) : (
            <p>No stage was ready to run.</p>
          )}
          <p className="mt-1">
            {result.open_blocking_items > 0
              ? `${result.open_blocking_items} open ${result.open_blocking_items === 1 ? 'item needs' : 'items need'} a person before the cycle moves on. `
              : ''}
            {code ? (
              <Link to="/clients/$code/file/$view" params={{ code, view: 'runs' }} className="link font-medium">
                See what the agents did
              </Link>
            ) : null}
          </p>
        </Notice>
      ) : null}
    </div>
  );
}
