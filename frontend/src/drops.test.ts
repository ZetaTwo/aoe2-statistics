import { describe, expect, it } from 'vitest'

import { chanceIfHonest, cutoff, drops, judge } from './drops'

describe('the rule for early drops', () => {
  it('gives the same chances as scipy', () => {
    expect(chanceIfHonest(100, 6, 0.6069, 125.201)).toBeCloseTo(0.0028058, 6)
    expect(chanceIfHonest(100, 5, 0.6069, 125.201)).toBeCloseTo(0.0069162, 6)
    expect(chanceIfHonest(50, 8, 1.0021, 50.938)).toBeCloseTo(0.0026820, 6)
    expect(chanceIfHonest(30, 0, 1.0021, 50.938)).toBe(1)
  })

  it('has the cutoffs of the research', () => {
    expect([30, 50, 100, 200].map((n) => [cutoff(n, 0), cutoff(n, 1)])).toEqual([[3, 6], [4, 8], [6, 13], [9, 23]])
  })

  it('tells the examples apart', () => {
    const verdicts = drops.examples.map((e) => {
      const lost = drops.limits.map((s) => e.minutes.filter((m, i) => !e.won[i] && m * 60 < s).length)
      return judge(e.minutes.length, lost).verdict
    })
    expect(verdicts).toEqual(['ordinary', 'ordinary', 'strong'])
  })
})
