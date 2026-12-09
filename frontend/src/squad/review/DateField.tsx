import { useState } from 'react';
import { word } from '@/api/words';
import { formatDate, Input } from '@/design';

const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];

/** A typed day as an ISO date, or null: "8 Dec 2026", "8 December 2026" or "2026-12-08". A day that does not exist
 * (31 Feb) is null; the browser's mm/dd/yyyy is not read, so a date is never guessed the wrong way round. */
export function readDay(text: string): string | null {
  const t = text.trim().toLowerCase();
  let y: number, m: number, d: number;
  const iso = /^(\d{4})-(\d{2})-(\d{2})$/.exec(t);
  const words = /^(\d{1,2})\s+([a-z]+)\.?\s+(\d{4})$/.exec(t);
  if (iso) [y, m, d] = [Number(iso[1]), Number(iso[2]), Number(iso[3])];
  else if (words) {
    const month = MONTHS.findIndex((name) => words[2]!.startsWith(name));
    if (month < 0) return null;
    [y, m, d] = [Number(words[3]), month + 1, Number(words[1])];
  } else return null;
  const day = new Date(Date.UTC(y, m - 1, d));
  if (day.getUTCFullYear() !== y || day.getUTCMonth() !== m - 1 || day.getUTCDate() !== d) return null;
  return `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
}

/** A date field that shows the workspace's own format ("8 Dec 2026"), never the browser's mm/dd/yyyy (look audit,
 * Review room). `value` is the ISO date or ''; a typed day is read as it is written, and an unreadable one is said so. */
export function DateField({ label, value, onChange, className, hint }: { label: string; value: string; onChange: (iso: string) => void; className?: string; hint?: string }) {
  const [text, setText] = useState(value ? formatDate(value) : '');
  const [bad, setBad] = useState(false);
  // a change of value from outside (the form cleared, the workspace date arrived) re-draws the text, during render
  const [shownFor, setShownFor] = useState(value);
  if (value !== shownFor) {
    setShownFor(value);
    if (value && readDay(text) !== value) setText(formatDate(value));
    if (!value && readDay(text)) setText('');
  }
  return (
    <Input
      label={label}
      className={className}
      value={text}
      placeholder={word('screen', 'date_example')}
      hint={hint}
      error={bad ? word('screen', 'date_invalid') : undefined}
      onChange={(event) => {
        setText(event.target.value);
        setBad(false);
        onChange(readDay(event.target.value) ?? '');
      }}
      onBlur={() => {
        const iso = readDay(text);
        if (iso) setText(formatDate(iso));
        setBad(Boolean(text.trim()) && !iso);
      }}
    />
  );
}
