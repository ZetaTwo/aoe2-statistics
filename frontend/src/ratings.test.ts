import { describe, expect, it } from 'vitest'

import { BAND, gain, ratingChange, ruleHistory, steady, teamChance } from './ratings'

describe('the rating rule', () => {
  it('moves equal players by half of K, and new ones three times as much', () => {
    expect(ratingChange([1000], [1000], 100)).toEqual({ expected: 0.5, win: 16, loss: -16 })
    expect(ratingChange([1000], [1000], 0).win).toBe(48)
    expect(ratingChange([1000], [1000], 10).win).toBe(32)
  })

  it('counts 70% of a player and 30% of their team', () => {
    // 0.7 * 1200 + 0.3 * 1100 = 1170, 70 ahead of 1100.
    expect(ratingChange([1200, 1000], [1100, 1100], 50).expected).toBeCloseTo(1 / (1 + 10 ** (-70 / 400)), 10)
  })
})

describe('the past rules', () => {
  const [best, average, own, , now] = ruleHistory.map((r) => r.change)

  it("give the changes of the game's own examples", () => {
    // From the announcements of May 2021 and July 2022.
    expect(Math.round(average(2000, [2000, 1000], [1500, 1500], 1))).toBe(16)
    expect(Math.round(own(2000, [2000, 1000], [1500, 1500], 1))).toBe(2)
    expect(Math.round(own(1000, [2000, 1000], [1500, 1500], 1))).toBe(30)
    expect(Math.round(own(1500, [1500, 1500], [2000, 1000], 0))).toBe(-16)
    expect(Math.round(best(1500, [1500, 1500], [2000, 1000], 0))).toBe(-2)
  })

  it('end with the present one', () => {
    expect(now(1200, [1200, 1000], [1100, 1100], 1)).toBeCloseTo(ratingChange([1200, 1000], [1100, 1100], 50).win, 10)
  })
})

describe('the settled ratings', () => {
  it('cover nearly all players, around the same average', () => {
    for (const { shares } of steady) {
      const total = shares.reduce((a, b) => a + b, 0)
      expect(total).toBeGreaterThan(0.99)
      expect(total).toBeLessThan(1.001)
      expect(shares.reduce((a, b, i) => a + b * (i + 0.5) * BAND, 0) / total).toBeCloseTo(1089, -1)
    }
  })
})

describe('the favourite', () => {
  it('goes by averages, with a newcomer counted as 800 unless turned off', () => {
    expect(teamChance([1300, 900], [1100, 1100])).toBeCloseTo(0.5, 10)
    expect(teamChance([1240, 1240], [1000, 1000])).toBeCloseTo(1 / (1 + 10 ** (-440 / 240)), 10)
    expect(teamChance([1200, 1000], [1100, 1100], false)).toBeCloseTo(0.5, 10)
  })

  it('compares measures with the average', () => {
    expect(gain(2, 'average')).toBe(1)
    expect(gain(2, 'best')).toBeCloseTo(0.558, 3)
    expect(gain(4, 'spread')).toBeCloseTo(1.013, 3)
  })
})
