import { render } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import type { WorkItemDetail } from '@/api/schema';
import { KeyFigures } from './KeyFigures';

const test1 = { id: 't-1', covenant_name: 'Minimum Unrestricted Cash', operator: '>=', outcome: 'fail', value_fact_id: 'v', threshold_fact_id: 'th', headroom_fact_id: null, reported_fact_id: 'r', reported_in_compliance: true };
vi.mock('@/api/hooks', () => ({
  useBorrowerCovenants: () => ({ data: { tests: [test1] }, isPending: false }),
  useCalculation: () => ({ data: undefined, isPending: false }),
  useFactsById: () => ({ data: { v: { value: '4600000' }, th: { value: '5000000' }, r: { value: '6100000' } }, isPending: false }),
}));
vi.mock('@/source/figures', () => ({ FactFigure: ({ fact }: { fact?: { value: string } }) => <span>{fact?.value}</span>, SourcedFigure: () => null }));

describe('key figures (look audit: they survive the evidence drawer)', () => {
  it('measure their own container, stack as label-left value-right rows below 480 px, and never wrap a value', () => {
    const item = { borrower_id: 'b-1', evidence: { covenant_test_id: 't-1' } } as unknown as WorkItemDetail;
    const { container } = render(<KeyFigures item={item} />);
    const section = container.querySelector('[data-key-figures="covenant"]')!;
    expect(section.className).toContain('@container');
    // from 480 px the tiles wrap by content: a row of tiles that wraps, each never narrower than its value (review C1)
    expect(section.querySelector('.flex')!.className).toMatch(/flex-col @min-\[480px\]:flex-row @min-\[480px\]:flex-wrap/);
    const tiles = container.querySelectorAll('[data-figure-tile]');
    expect(tiles).toHaveLength(3);
    for (const tile of tiles) {
      expect(tile.className).toMatch(/grid-cols-\[minmax\(0,1fr\)_auto\]/); // label left, value right
      expect(tile.className).toContain('@min-[480px]:block'); // a tile again where there is room
      expect(tile.className).toContain('@min-[480px]:min-w-min'); // never narrower than its value
      expect(tile.children[1]!.className).toContain('whitespace-nowrap');
    }
  });
});
