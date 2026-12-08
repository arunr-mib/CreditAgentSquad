// frontend/src/squad/severity.ts
/** Severity colour, the same in every context: critical red, high amber; medium and low carry no colour. The word on
 * the capsule is the server's (`word('severities', …)`); this only picks its class. */
const TAG: Record<string, string> = { critical: 'sq-tag sq-tag-breach', high: 'sq-tag sq-tag-attention' };

export function severityTagClass(severity: string): string {
  return TAG[severity] ?? 'sq-tag';
}
