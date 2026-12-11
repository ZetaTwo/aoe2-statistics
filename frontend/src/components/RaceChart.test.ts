import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import type { Dataset } from '@/stats'
import RaceChart from './RaceChart.vue'

const data: Dataset = {
  exportedAt: '2026-12-11',
  months: ['2025-01', '2025-02'],
  civs: ['Aztecs', 'Britons', 'Franks'],
  games: [
    [200, 100, 0],
    [400, 300, 50]
  ],
  wins: [
    [80, 60, 0],
    [200, 180, 40]
  ]
}

const names = (w: ReturnType<typeof mount>) => w.findAll('text.name').map((t) => t.text())

describe('RaceChart', () => {
  it('draws the month best first, with its win rates and games', async () => {
    const w = mount(RaceChart, { props: { data, month: 0, duration: 0 } })
    expect(names(w)).toEqual(['Britons', 'Aztecs'])
    expect(w.findAll('text.value')[0].text()).toBe('60.0% · 100 games')
    expect(w.findAll('path.above')).toHaveLength(1)
    expect(w.findAll('path.below')).toHaveLength(1)
    // Britons above Aztecs.
    const ys = w.findAll('g.civ').map((g) => g.attributes('transform'))
    expect(ys).toEqual(['translate(0, 0)', 'translate(0, 18)'])

    await w.setProps({ month: 1 })
    expect(names(w)).toEqual(['Britons', 'Aztecs', 'Franks'].filter((n) => names(w).includes(n)))
    expect(w.find('g.civ.thin').text()).toContain('Franks')
  })
})
