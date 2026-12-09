import { useDocumentTypeWords, useSignalWordsTable } from './api/hooks';

/** Document types and signal rules in the server's words (`GET /words/document-types`, `/words/signals`). The browser
 * keeps no list: before a table arrives nothing is shown; a type the table lacks reads as the served "other" type, and
 * a rule it lacks is left out. A stored key is never shown (final fix round). */

export function useDocWords(): (type: string | null | undefined) => string {
  const table = useDocumentTypeWords().data;
  return (type) => (!table ? '' : !type ? table.unclassified : (table.types[type] ?? table.types.other ?? ''));
}

export function useSignalWords(): (rule: string) => string {
  const table = useSignalWordsTable().data;
  return (rule) => (!table ? '' : (table.rules?.[rule] ?? ''));
}

export function DocType({ type }: { type: string | null }) {
  const words = useDocWords();
  return <>{words(type)}</>;
}
