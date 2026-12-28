// The rule for early drops, as in research/early-drops/drops.py, and the export its article shows
// (research/early-drops/article.py).
import raw from '@/data/early-drops.json'

export type Verdict = 'ordinary' | 'suspected' | 'strong'

export interface Example {
  kind: string
  /** In-game length of each game in minutes (1.7× real time), oldest first, rounded. */
  minutes: number[]
  /** 1 where the player won. */
  won: number[]
}

export const drops = raw

function logGamma(x: number): number {
  // Stirling's series, after moving x up to where it is accurate.
  let shift = 0
  for (; x < 10; x++) shift -= Math.log(x)
  const i = 1 / (x * x)
  return shift + (x - 0.5) * Math.log(x) - x + 0.5 * Math.log(2 * Math.PI) + (1 / 12 - i * (1 / 360 - i / 1260)) / x
}
const logBeta = (a: number, b: number) => logGamma(a) + logGamma(b) - logGamma(a + b)

/** How likely an honest player is to lose `lost` or more of `games` early, for a beta-binomial with a and b. */
export function chanceIfHonest(games: number, lost: number, a: number, b: number): number {
  if (lost <= 0) return 1
  let sum = 0
  for (let k = lost; k <= games; k++) {
    const ways = -Math.log(games + 1) - logBeta(k + 1, games - k + 1)
    sum += Math.exp(ways + logBeta(k + a, games - k + b) - logBeta(a, b))
  }
  return Math.min(sum, 1)
}

/** Judges a player by their losses under each of `drops.limits`. */
export function judge(games: number, lost: number[]): { verdict: Verdict; chance: number } {
  const each = lost.map((k, i) => chanceIfHonest(games, k, drops.honest[i][0], drops.honest[i][1]))
  const chance = Math.min(1, each.length * Math.min(...each))
  const verdict = chance < drops.strongBelow ? 'strong' : chance < drops.falseAlarms ? 'suspected' : 'ordinary'
  return { verdict, chance }
}

/** Fewest losses under limit `i` that make a player suspected. */
export function cutoff(games: number, i: number): number {
  const [a, b] = drops.honest[i]
  let k = 0
  while (k <= games && chanceIfHonest(games, k, a, b) >= drops.falseAlarms / drops.limits.length) k++
  return k
}
