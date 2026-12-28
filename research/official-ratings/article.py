# /// script
# requires-python = ">=3.12"
# dependencies = ["duckdb", "numba", "numpy", "pytz"]
# ///
"""Export what the site's two articles on ratings show: frontend/src/data/ratings.json. Only totals.

`uv run research/official-ratings/article.py`, after extract.sql here and in ../team-ratings.
"""

import json
from pathlib import Path

import duckdb
import numpy as np

from replay import OFFICIAL, SPEED, expected, load

HERE = Path(__file__).parent
OUTPUT = HERE.parent.parent / "frontend/src/data/ratings.json"
STEP = 20
FEWEST = 1000  # player-games or matches behind every point
SCALE = {2: 240, 3: 200, 4: 210}  # the practical formula in README.md
NEWCOMER = 800


def changes():
    """By how far a player's side is ahead: the game's expected result, the real one and the average change.

    As in README.md, since the present team rule and without the larger changes of new players."""
    out = {}
    for sizes in ("(1)", "(2, 3, 4)"):
        d = load(sizes)
        won, e, lead = expected(d, *OFFICIAL[1:])
        size = np.repeat(d["size"], 2 * d["size"])
        usual = np.abs(d["change"] - 32 * (won - e)) < 1
        for s in np.unique(size):
            rows = []
            for a in range(0, 400, STEP):
                m = usual & (size == s) & (lead >= max(a, 0.01)) & (lead < a + STEP)
                if m.sum() < FEWEST:
                    break
                rows.append([round(float(lead[m].mean()), 1), round(float(e[m].mean()), 4), round(float(won[m].mean()), 4),
                             round(float(d["change"][m].mean()), 2), int(m.sum())])
            out[int(s)] = rows
            m = usual & (size == s) & (lead >= 100) & (lead < 200)
            print(f"{s}v{s}, 100-200 ahead: expected {e[m].mean():.3f}, won {won[m].mean():.3f}, {d['change'][m].mean():+.1f} a game")
    return out


def teams():
    """The favourite's win rate by its lead on average, since 2026-10-20, and what formulas expect; and teams with a newcomer."""
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'; SET threads = 4")
    lead, new = {}, {}
    for size, scale in SCALE.items():
        t = con.execute(f"""SELECT won0, official FROM '{HERE / "changes.parquet"}'
                            WHERE size = {size} AND started_at >= '2026-10-20' AND duration_s * {SPEED} >= 300""").fetchall()
        won = np.array([r[0] for r in t], float)
        r = np.array([r[1] for r in t], float)
        a, b = r[:, :size], r[:, size:]
        counted = lambda x: np.where(x == 1000, NEWCOMER, x)
        chance = lambda gap, d: 1 / (1 + 10 ** (-gap / d))
        gap, fixed = a.mean(1) - b.mean(1), counted(a).mean(1) - counted(b).mean(1)
        up = np.where(gap >= 0, 1, -1)
        first = np.where(up > 0, won, 1 - won)
        rows = []
        for x in range(0, 400, STEP):
            m = (up * gap >= max(x, 0.01)) & (up * gap < x + STEP)
            if m.sum() < FEWEST:
                break
            rows.append([round(float((up * gap)[m].mean()), 1), round(float(first[m].mean()), 4),
                         round(float(chance(up * fixed, scale)[m].mean()), 4), round(float(chance(up * gap, 400)[m].mean()), 4), int(m.sum())])
        lead[size] = rows
        na, nb = (a == 1000).any(1), (b == 1000).any(1)
        m, side = na != nb, np.where(na, 1, -1)
        new[size] = {"teams": int(m.sum()), "won": round(float(np.where(na, won, 1 - won)[m].mean()), 4),
                     "average": round(float(chance(side * gap, scale)[m].mean()), 4),
                     "corrected": round(float(chance(side * fixed, scale)[m].mean()), 4)}
        print(size, new[size], "matches", len(t), "with a newcomer", round((na | nb).mean(), 4))
    return lead, new


by_change = changes()
lead, new = teams()
data = {"changes": by_change, "teams": lead, "newcomers": new}
OUTPUT.write_text("{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in data.items()) + "\n}\n")
for k in ("changes", "teams"):
    for s, rows in data[k].items():
        print(k, s, len(rows), "points; last", rows[-1], "| sixth", rows[5] if len(rows) > 5 else None)
