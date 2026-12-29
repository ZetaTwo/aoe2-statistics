// The game's rating rule and a better guess at who wins team games, as worked out in
// research/official-ratings (README.md), and that research's export (article.py).
import raw from '@/data/ratings.json'
import steadyRaw from '@/data/steady.json'

export type Size = 1 | 2 | 3 | 4
export type TeamSize = 2 | 3 | 4

/** changes[size]: [lead, expected, won, average change, player-games] by how far a side is ahead. */
export const changes = raw.changes as unknown as Record<Size, number[][]>
/** teams[size]: [lead, won, our formula, Elo on averages, matches] for the team ahead on average. */
export const teams = raw.teams as unknown as Record<TeamSize, number[][]>
export const newcomers = raw.newcomers as Record<TeamSize, { teams: number; won: number; average: number; corrected: number }>

/** Games until a new player's rating stops changing faster. */
export const NEW_GAMES = 20
export const K = 32
export const SCALE: Record<TeamSize, number> = { 2: 240, 3: 200, 4: 210 }
export const NEWCOMER = 800

const mean = (x: number[]) => x.reduce((a, b) => a + b, 0) / x.length
const elo = (lead: number, scale: number) => 1 / (1 + 10 ** (-lead / scale))

/** What the game expects of the first player of `team`, and their change in rating for a win and a loss. */
export function ratingChange(team: number[], opponents: number[], games: number) {
  const expected = elo(0.7 * team[0] + 0.3 * mean(team) - mean(opponents), 400)
  const k = K * (1 + 2 * Math.max(0, 1 - games / NEW_GAMES))
  return { expected, win: k * (1 - expected), loss: -k * expected }
}

type Change = (own: number, team: number[], opponents: number[], won: number) => number
const past = (side: (own: number, team: number[]) => number, against = mean): Change =>
  (own, team, opponents, won) => K * (won - elo(side(own, team) - against(opponents), 400))
const mix = (share: number) => (own: number, team: number[]) => (1 - share) * own + share * mean(team)

/** The team rules the game has used (README.md, "How the game updates ratings"). */
export const ruleHistory: { since: string; name: string; tex: string; change: Change }[] = [
  { since: 'Until May 2021', name: 'You against the best opponent', tex: 'S = r,\\; O = \\max o', change: past(mix(0), (x) => Math.max(...x)) },
  { since: 'From May 2021', name: 'Team against team', tex: 'S = \\bar r,\\; O = \\bar o', change: past(mix(1)) },
  { since: 'From July 2022', name: 'You against the opponents', tex: 'S = r,\\; O = \\bar o', change: past(mix(0)) },
  { since: 'By October 2026', name: 'You, with 10% team', tex: 'S = 0.9\\,r + 0.1\\,\\bar r,\\; O = \\bar o', change: past(mix(0.1)) },
  { since: 'From 3 November 2026', name: 'You, with 30% team', tex: 'S = 0.7\\,r + 0.3\\,\\bar r,\\; O = \\bar o', change: past(mix(0.3)) }
]

/**
 * Where team ratings would settle under the rules that have a team share, from a simulation (steady.py), and the real
 * ratings from just before 3 November 2026: `shares` of players per `BAND` points from 0, and [spread, 10%, 90%, 99%].
 */
export const BAND = steadyRaw.band
export const steady = [
  { name: 'You against the opponents', shares: steadyRaw.rules.own, facts: steadyRaw.facts.own },
  { name: 'You, with 10% team', shares: steadyRaw.rules.ten, facts: steadyRaw.facts.ten },
  { name: 'You, with 30% team (now)', shares: steadyRaw.rules.thirty, facts: steadyRaw.facts.thirty },
  { name: 'Team against team', shares: steadyRaw.rules.team, facts: steadyRaw.facts.team },
  { name: 'Real ratings, 3 November', shares: steadyRaw.real, facts: steadyRaw.facts.real, dashed: true }
]

/** The chance that team `a` beats team `b`: averages, with a newcomer's 1000 counted as 800 (unless `countNew` is false). */
export function teamChance(a: number[], b: number[], countNew = true): number {
  const level = (team: number[]) => mean(team.map((r) => (countNew && r === 1000 ? NEWCOMER : r)))
  return elo(level(a) - level(b), SCALE[a.length as TeamSize])
}

/** Log-loss on the recent matches against the average's, in 1e-5; `none` is without ratings (README.md, "Results"). */
const log = {
  2: { none: 2668, best: 1178, worst: 1044, lean: 16, ranks: 0, spread: 1, curve: -37 },
  3: { none: 4570, best: 2430, worst: 2330, lean: -1, ranks: -3, spread: -2, curve: -33 },
  4: { none: 3519, best: 1808, worst: 2582, lean: -44, ranks: -37, spread: -46, curve: -27 }
}
export type Measure = 'average' | Exclude<keyof (typeof log)[2], 'none'>
/** How much a measure of team strength helps over no ratings, as a share of what the average does. */
export function gain(size: TeamSize, measure: Measure): number {
  const { none, ...rest } = log[size]
  return measure === 'average' ? 1 : (none - rest[measure]) / none
}
/** Gains in log-loss over the official team rule for other settings (README.md, "Would another rule predict better?"). */
export const otherRules = { scale: 140, team: 467, k: 565, all: 1011 }
