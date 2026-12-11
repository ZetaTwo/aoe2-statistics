// Civ names for the API's civ ids (match_players.civ_id in aoe2-api). They are not the game's own
// civ ids (recordings use those), and they changed over time: the API numbers civs alphabetically
// and re-sorted the list at four releases, so an id means a different civ in each era.
//
// Era 4 (from 2023-10-31): checked on 2026-12-11 against 60k parsed recordings
// (aoe2-api replays.telemetry), which carry the game's civ id per player. Ids 0-44 are ALPHABETICAL
// below; later civs are appended in release order. The Three Kingdoms' Jurchens and Khitans were 53
// and 54 from 2025-05-06 and moved to 51 and 52 on 2025-08-12 (both pairs are mapped).
//
// Eras 0-3: no recordings from before 2026 are parsed yet, so these are inferred: each era's ids are
// ALPHABETICAL filtered to the civs released by then (Romans, added mid-era 3, were appended as 42).
// The era boundaries are the first match with a new era's ids, and each civ's share of games stays
// continuous across every boundary under this mapping (correlation 0.83-0.95 between the months
// either side, against 0.01-0.35 for the raw ids).

// As the API sorts them; Hindustanis sit where "Indians" would.
const ALPHABETICAL = [
  'Armenians', 'Aztecs', 'Bengalis', 'Berbers', 'Bohemians', 'Britons',
  'Bulgarians', 'Burgundians', 'Burmese', 'Byzantines', 'Celts', 'Chinese',
  'Cumans', 'Dravidians', 'Ethiopians', 'Franks', 'Georgians', 'Goths',
  'Gurjaras', 'Huns', 'Incas', 'Hindustanis', 'Italians', 'Japanese',
  'Khmer', 'Koreans', 'Lithuanians', 'Magyars', 'Malay', 'Malians',
  'Mayans', 'Mongols', 'Persians', 'Poles', 'Portuguese', 'Romans',
  'Saracens', 'Sicilians', 'Slavs', 'Spanish', 'Tatars', 'Teutons',
  'Turks', 'Vietnamese', 'Vikings',
]

// When each era starts (UTC): the first match using the new numbering. arabia-1v1.sql has the same
// boundaries and puts each match's era beside its civ id.
export const ERA_STARTS = [
  null,
  '2021-01-25T23:58:12Z', // Burgundians, Sicilians
  '2021-08-10T16:05:11Z', // Poles, Bohemians
  '2022-04-27T23:39:16Z', // Dravidians, Bengalis, Gurjaras
  '2023-10-31T17:17:54Z' // Armenians, Georgians
]

const ADDED_IN_ERA = {
  Burgundians: 1,
  Sicilians: 1,
  Poles: 2,
  Bohemians: 2,
  Dravidians: 3,
  Bengalis: 3,
  Gurjaras: 3,
  Romans: 4,
  Armenians: 4,
  Georgians: 4
}

const ERA_4 = {
  0: 'Armenians',
  1: 'Aztecs',
  2: 'Bengalis',
  3: 'Berbers',
  4: 'Bohemians',
  5: 'Britons',
  6: 'Bulgarians',
  7: 'Burgundians',
  8: 'Burmese',
  9: 'Byzantines',
  10: 'Celts',
  11: 'Chinese',
  12: 'Cumans',
  13: 'Dravidians',
  14: 'Ethiopians',
  15: 'Franks',
  16: 'Georgians',
  17: 'Goths',
  18: 'Gurjaras',
  19: 'Huns',
  20: 'Incas',
  21: 'Hindustanis',
  22: 'Italians',
  23: 'Japanese',
  24: 'Khmer',
  25: 'Koreans',
  26: 'Lithuanians',
  27: 'Magyars',
  28: 'Malay',
  29: 'Malians',
  30: 'Mayans',
  31: 'Mongols',
  32: 'Persians',
  33: 'Poles',
  34: 'Portuguese',
  35: 'Romans',
  36: 'Saracens',
  37: 'Sicilians',
  38: 'Slavs',
  39: 'Spanish',
  40: 'Tatars',
  41: 'Teutons',
  42: 'Turks',
  43: 'Vietnamese',
  44: 'Vikings',
  45: 'Achaemenids',
  46: 'Athenians',
  47: 'Spartans',
  48: 'Shu',
  49: 'Wu',
  50: 'Wei',
  51: 'Jurchens',
  52: 'Khitans',
  58: 'Muisca',
  59: 'Mapuche',
  60: 'Tupi',
  61: 'Saxons',
  62: 'Varangians',
  63: 'Danes',
  53: 'Jurchens',
  54: 'Khitans'
}

function eraTable(era) {
  if (era === 4) return ERA_4
  const names = ALPHABETICAL.filter((n) => (ADDED_IN_ERA[n] ?? 0) <= era && n !== 'Romans')
  if (era === 3) names.push('Romans')
  return Object.fromEntries(names.map((n, i) => [i, n]))
}

const TABLES = [0, 1, 2, 3, 4].map(eraTable)

/** The civ's name, or throws: an id the mapping doesn't know is a mapping to fix, not a civ to guess. */
export function civName(era, id) {
  const name = TABLES[era]?.[id]
  if (name === undefined) throw new Error(`no civ for API id ${id} in era ${era}`)
  return name
}
