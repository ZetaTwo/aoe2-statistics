// Turns the CSV rows of arabia-1v1.sql (month, era, API civ id, games, wins) on stdin into the
// columnar JSON the site bundles (frontend/src/data/arabia-1v1.json) on stdout, with civs by name.
// Leading months with fewer than MIN_MATCHES matches are dropped: the first one holds a single match.
import { readFileSync } from 'node:fs'

import { civName } from './civ-eras.mjs'

const MIN_MATCHES = 100

const rows = readFileSync(0, 'utf8')
  .trim()
  .split('\n')
  .map((line) => {
    const [month, era, id, games, wins] = line.split(',')
    return { month, civ: civName(Number(era), Number(id)), games: Number(games), wins: Number(wins) }
  })

const matchesPerMonth = new Map()
for (const r of rows) matchesPerMonth.set(r.month, (matchesPerMonth.get(r.month) ?? 0) + r.games / 2)
let months = [...matchesPerMonth.keys()].sort()
while (months.length && matchesPerMonth.get(months[0]) < MIN_MATCHES) months.shift()

const civs = [...new Set(rows.map((r) => r.civ))].sort()
const monthIndex = new Map(months.map((m, i) => [m, i]))
const civIndex = new Map(civs.map((c, i) => [c, i]))
const games = months.map(() => civs.map(() => 0))
const wins = months.map(() => civs.map(() => 0))
for (const r of rows) {
  const m = monthIndex.get(r.month)
  if (m === undefined) continue
  // A month that spans an era boundary has rows for the same civ under two ids.
  games[m][civIndex.get(r.civ)] += r.games
  wins[m][civIndex.get(r.civ)] += r.wins
}

const exportedAt = process.argv[2] ?? new Date().toISOString().slice(0, 10)
// One line per month keeps the file diffable.
const lines = [
  '{',
  `  "exportedAt": ${JSON.stringify(exportedAt)},`,
  `  "months": ${JSON.stringify(months)},`,
  `  "civs": ${JSON.stringify(civs)},`,
  '  "games": [',
  games.map((g) => `    ${JSON.stringify(g)}`).join(',\n'),
  '  ],',
  '  "wins": [',
  wins.map((w) => `    ${JSON.stringify(w)}`).join(',\n'),
  '  ]',
  '}'
]
process.stdout.write(lines.join('\n') + '\n')
