import { describe, expect, it } from 'vitest'

import { type Dataset, halfRange, monthLabel, monthRows, summary } from './stats'

const data: Dataset = {
  exportedAt: '2026-12-11',
  months: ['2024-12', '2025-01'],
  civs: ['Aztecs', 'Britons', 'Franks', 'Shu'],
  games: [
    [200, 100, 50, 0],
    [400, 300, 200, 100]
  ],
  wins: [
    [80, 60, 40, 0],
    [200, 150, 140, 10]
  ]
}

describe('monthRows', () => {
  it('ranks by win rate, leaves out civs without games and flags thin ones', () => {
    expect(monthRows(data, 0)).toEqual([
      { civ: 'Franks', games: 50, wins: 40, rate: 0.8, thin: true },
      { civ: 'Britons', games: 100, wins: 60, rate: 0.6, thin: false },
      { civ: 'Aztecs', games: 200, wins: 80, rate: 0.4, thin: false }
    ])
  })

  it('breaks ties by games, then name', () => {
    expect(monthRows(data, 1).map((r) => r.civ)).toEqual(['Franks', 'Aztecs', 'Britons', 'Shu'])
  })
})

describe('halfRange', () => {
  it('covers every month, ignoring thin civ-months, rounded up to a whole percent', () => {
    // Shu's 10% (Jan) is from 100 games, so it counts; Franks' 80% (Dec) is from 50 and does not.
    expect(halfRange(data)).toBe(0.4)
    const noShu = { ...data, games: data.games.map((r) => [...r.slice(0, 3), 0]) }
    // Then the widest is Franks' 70% in Jan (200 games): 20 points from 50%.
    expect(halfRange(noShu)).toBeCloseTo(0.2)
  })
})

describe('summary', () => {
  it('counts matches as half the player-games', () => {
    const s = summary(data)
    expect(s.matches).toBe((350 + 1000) / 2)
    expect(s.firstMonth).toBe('2024-12')
    expect(s.lastMonth).toBe('2025-01')
    // No full year: the first and last years present.
    expect(s.early).toEqual({ year: '2024', perMonth: 175 })
    expect(s.late).toEqual({ year: '2025', perMonth: 500 })
  })
})

describe('monthLabel', () => {
  it('names the month', () => {
    expect(monthLabel('2024-05')).toBe('May 2024')
  })
})
