// frontend/src/squad/thread/Trail.tsx
import { useState } from 'react';
import { word } from '@/api/words';
import { AgentBody } from '@/source/AgentBody';
import { useSource } from '@/source/context';
import { useTrail } from '../api/hooks';
import type { Trail as TrailData } from '../api/types';

const show = (value: unknown) => (typeof value === 'string' ? value : JSON.stringify(value));

function Calculation({ calc }: { calc: NonNullable<TrailData['calculation']> }) {
  const source = useSource();
  const hasOutputs = Object.keys(calc.outputs ?? {}).length > 0;
  return (
    <div role="group" aria-label="Calculation" className="sq-calc">
      {/* the calculation by its served name; its formula key is never the label (final fix round, I1) */}
      {calc.label ? <b>{calc.label}</b> : null}
      {calc.inputs.length > 0 ? (
        <ul className="sq-steps" aria-label="Inputs">
          {calc.inputs.map((input, i) => (
            <li key={`${input.fact_id ?? input.key ?? ''}-${i}`}>
              {input.label ? <span>{input.label}: </span> : null}
              {/* A stored fact shows as its figure with its source; only a stored value without a fact id is printed as stored. */}
              {input.fact_id ? <AgentBody text={`{{fact:${input.fact_id}}}`} /> : <span>{show(input.value ?? '')}</span>}
            </li>
          ))}
        </ul>
      ) : null}
      {/* the results are stored facts with their sources: they open in the calculation, never printed raw here with
          their codes for names (fix round 1, review m6) */}
      {hasOutputs ? (
        <p><button type="button" className="sq-link" onClick={() => source.open({ type: 'calculation', id: calc.id })}>{word('screen', 'trail_open_calculation')}</button></p>
      ) : null}
    </div>
  );
}

/** "How I got here": which specialist did what, the calculation and the checks, in plain words, loaded only when asked for. */
export function Trail({ workItemId }: { workItemId: string }) {
  const [open, setOpen] = useState(false);
  const trail = useTrail(workItemId, open);
  const data = trail.data;
  return (
    <div className="sq-trail" id={`trail-${workItemId}`}>
      <button type="button" className="sq-link" aria-expanded={open} aria-controls={`trail-${workItemId}`} onClick={() => setOpen((o) => !o)}>
        How I got here
      </button>
      {open ? (
        trail.error ? (
          <p role="alert" className="sq-muted">
            The trail could not be loaded. <button type="button" className="sq-link" onClick={() => void trail.refetch()}>Try again</button>
          </p>
        ) : data ? (
          data.steps.length === 0 && !data.calculation && data.checks.length === 0 ? (
            <p className="sq-muted">Nothing to show: no agent ran on this case. It was raised by code, or loaded with the book, so there are no agent steps or checks behind it.</p>
          ) : (
            <>
              <ol className="sq-steps">
                {data.steps.map((s) => (
                  <li key={s.n}>
                    <b>{s.who}</b> <small className="sq-faint">{s.role_line}</small>
                    <span>{s.text}</span>
                    {s.check ? <span className={s.failed ? 'sq-check sq-check-bad' : 'sq-check'}>{s.failed ? '✗' : '✓'} {s.check}</span> : null}
                  </li>
                ))}
              </ol>
              {data.calculation ? <Calculation calc={data.calculation} /> : null}
              {data.checks.length > 0 ? (
                <ul className="sq-steps" aria-label="Checks that ran">
                  {data.checks.map((c, i) => (
                    <li key={i}>
                      {/* served words only: the check's codes and its free-text detail are not shown here */}
                      <span>{c.layer_words ? <b>{c.layer_words}: </b> : null}{c.words}{c.action_words ? ` · ${c.action_words}` : ''}</span>
                    </li>
                  ))}
                </ul>
              ) : null}
            </>
          )
        ) : (
          <p role="status" className="sq-muted">Loading the trail.</p>
        )
      ) : null}
    </div>
  );
}
