// The bundled export (export/README.md) and what the chart needs from it.

export interface Dataset {
  /** The day the export ran (YYYY-MM-DD). */
  exportedAt: string
  /** Whole months, oldest first (YYYY-MM). */
  months: string[]
  /** Civ names. */
  civs: string[]
  /** games[month][civ]: player-games, one per match a civ played; 0 when it didn't. */
  games: number[][]
  /** wins[month][civ], beside games. */
  wins: number[][]
}

export interface Row {
  civ: string
  games: number
  wins: number
  /** wins / games, 0-1. */
  rate: number
  /** Fewer games than MIN_GAMES: shown, but too few to tell much. */
  thin: boolean
}

/** Below this many games in a month, a civ's win rate is mostly noise (±10 points at 95%). */
export const MIN_GAMES = 100

/** A month's civs, best win rate first. Civs with no games that month are left out. */
export function monthRows(data: Dataset, month: number): Row[] {
  const rows: Row[] = []
  data.civs.forEach((civ, i) => {
    const games = data.games[month][i]
    if (games === 0) return
    const wins = data.wins[month][i]
    rows.push({ civ, games, wins, rate: wins / games, thin: games < MIN_GAMES })
  })
  return rows.sort((a, b) => b.rate - a.rate || b.games - a.games || a.civ.localeCompare(b.civ))
}

/**
 * Half the width of the x axis around 50%, the same for every month so the axis never moves: the
 * largest distance from 50% of any civ-month with at least MIN_GAMES games, rounded up to a whole
 * percent. Thin civ-months further out are drawn clipped to the edge.
 */
export function halfRange(data: Dataset): number {
  let widest = 0.01
  data.games.forEach((row, m) =>
    row.forEach((games, i) => {
      if (games >= MIN_GAMES) widest = Math.max(widest, Math.abs(data.wins[m][i] / games - 0.5))
    })
  )
  return Math.ceil(widest * 100 - 1e-9) / 100
}

export interface Summary {
  matches: number
  firstMonth: string
  lastMonth: string
  /** Matches per month on average in the first and last full years (any years, if none is full). */
  early: { year: string; perMonth: number }
  late: { year: string; perMonth: number }
}

export function summary(data: Dataset): Summary {
  const perMonth = data.games.map((row) => row.reduce((a, b) => a + b, 0) / 2)
  const byYear = new Map<string, number[]>()
  data.months.forEach((m, i) => {
    const year = m.slice(0, 4)
    byYear.set(year, [...(byYear.get(year) ?? []), perMonth[i]])
  })
  const full = [...byYear].filter(([, months]) => months.length === 12)
  const years = full.length ? full : [...byYear]
  const average = ([year, months]: [string, number[]]) => ({
    year,
    perMonth: Math.round(months.reduce((a, b) => a + b, 0) / months.length)
  })
  return {
    matches: Math.round(perMonth.reduce((a, b) => a + b, 0)),
    firstMonth: data.months[0],
    lastMonth: data.months[data.months.length - 1],
    early: average(years[0]),
    late: average(years[years.length - 1])
  }
}

/** "2024-05" as "May 2024". */
export function monthLabel(month: string): string {
  const [year, m] = month.split('-').map(Number)
  return new Date(Date.UTC(year, m - 1, 1)).toLocaleDateString('en-GB', {
    month: 'long',
    year: 'numeric',
    timeZone: 'UTC'
  })
}
