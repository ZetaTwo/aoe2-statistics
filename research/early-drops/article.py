# /// script
# requires-python = ">=3.12"
# dependencies = ["duckdb", "numpy", "pytz", "scipy"]
# ///
"""Export what the site's article on early drops shows: frontend/src/data/early-drops.json.

`uv run research/early-drops/article.py`, after `extract.sql` and `drops.py calibrate`. Only totals and three
example players without ids or dates, their game lengths rounded: the page is public, and no proof of intent.
"""

import json

import duckdb
import numpy as np

from drops import (FALSE_ALARMS, HERE, LIMITS, PERIOD, STRONG, chance_if_honest, flagged, games_sql, honest_half, table)

OUTPUT = HERE.parent.parent / "frontend/src/data/early-drops.json"
SWEEP = [15, 30, 60, 120, 180, 240, 300, 360, 420, 480, 600, 720, 900]
DROPS = {"5–40 seconds": (5, 40), "2–4 minutes": (120, 240), "5–6 minutes": (300, 360), "8–9 minutes": (480, 540)}
GAMES = 100
SPLIT = "2026-11-23"

honest = list(json.loads((HERE / "honest.json").read_text()).values())
con = duckdb.connect()
con.execute("SET TimeZone = 'UTC'; SET threads = 4")


def verdicts(t):
    c = np.minimum(1, len(LIMITS) * chance_if_honest(t["n"], [t["k0"], t["k1"]], honest).min(0))
    return c, np.where(c < STRONG, "strong", np.where(c < FALSE_ALARMS, "suspected", "ordinary"))


t = table(*PERIOD, 50)
chance, verdict = verdicts(t)
con.register("verdicts", {"player": t["player"], "verdict": verdict.astype(object), "n": t["n"]})
con.execute(f"CREATE TABLE g AS SELECT s.*, v.verdict, v.n FROM ({games_sql(*PERIOD)}) s JOIN verdicts v USING (player)")


def lengths():
    """Lost games per in-game minute of length, as a share of all games of ordinary and of strong players."""
    rows = con.execute("""SELECT verdict, least(floor(seconds / 60), 60)::INT AS minute, count(*) FILTER (NOT won), count(*)
                          FROM g WHERE verdict <> 'suspected' GROUP BY ALL""").fetchall()
    out = {}
    for name in ("ordinary", "strong"):
        total = sum(r[3] for r in rows if r[0] == name)
        lost = {r[1]: r[2] for r in rows if r[0] == name}
        out[name] = [round(lost.get(m, 0) / total, 5) for m in range(30)]
    return out


def examples():
    """Three players with about 120 games: ordinary, one who loses early in honest ways, and a strong case."""
    share = con.execute("""SELECT player, any_value(verdict), avg((NOT won AND seconds < 60)::INT),
                                  avg((NOT won AND seconds BETWEEN 600 AND 1500)::INT), avg(won::INT),
                                  avg((NOT won AND seconds < 420)::INT)
                           FROM g WHERE n BETWEEN 110 AND 130 GROUP BY player ORDER BY player""").fetchall()
    middle = lambda rows, key: sorted(rows, key=key)[len(rows) // 2]
    even = [r for r in share if 0.45 <= r[4] <= 0.55]
    ordinary = middle([r for r in even if r[1] == "ordinary" and 0 < r[5] <= 0.03 and r[3] < 0.12], lambda r: r[3])
    early = max((r for r in even if r[1] == "ordinary" and r[2] <= 0.01 and r[5] <= 0.04), key=lambda r: r[3])
    strong = middle([r for r in even if r[1] == "strong" and 0.25 <= r[2] <= 0.4], lambda r: r[2])
    out = []
    for name, r in (("ordinary", ordinary), ("early", early), ("strong", strong)):
        g = con.execute("SELECT seconds, won FROM g WHERE player = ? ORDER BY started_at, match_id", [r[0]]).fetchall()
        # Rounded to about 5%, so that the games can't be looked up by their length.
        minutes = [float(f"{1.05 ** round(np.log(max(s, 3)) / np.log(1.05)) / 60:.2g}") for s, _ in g]
        out.append({"kind": name, "minutes": minutes, "won": [int(w) for _, w in g]})
    return out


def sweep():
    """Made-up droppers found by one limit alone, at 1% false alarms, for every limit, drop time and rate."""
    counts = ", ".join(f"count(*) FILTER (NOT won AND seconds < {x})" for x in SWEEP)
    rows = con.execute(f"""
        WITH h AS (SELECT *, row_number() OVER (PARTITION BY player ORDER BY started_at, match_id) % 2 AS half FROM g),
        fine AS (SELECT player FROM h WHERE half = 0 GROUP BY player HAVING avg((NOT won AND seconds < 120)::INT) <= 0.03)
        SELECT count(*), {counts} FROM h JOIN fine USING (player) WHERE half = 1
        GROUP BY player HAVING count(*) >= {GAMES} ORDER BY player""").fetchall()
    rows = np.repeat(np.array(rows), 20, 0)
    rng = np.random.default_rng(0)
    # Losses between one limit and the next, for GAMES of each player's games; the last column is all other games.
    parts = np.column_stack([np.diff(rows[:, 1:], axis=1, prepend=0), rows[:, 0] - rows[:, -1]])
    base = rng.multivariate_hypergeometric
    kept = np.stack([base(p, GAMES) for p in parts])
    lost = kept[:, :-1].cumsum(1)
    cutoffs = [int(next(k for k in range(GAMES) if (lost[:, i] >= k).mean() <= FALSE_ALARMS)) for i in range(len(SWEEP))]
    found = {}
    for rate in (0.05, 0.1, 0.2):
        found[f"{rate:g}"] = []
        for a, b in DROPS.values():
            drops = rng.binomial(GAMES, rate, len(rows))
            inside = np.clip((np.array(SWEEP) - a) / (b - a), 0, 1)
            steps = np.diff(inside, append=1, prepend=0)
            added = np.stack([rng.multinomial(d, steps) for d in drops])[:, :-1].cumsum(1)
            stay = rng.binomial(kept[:, :-1], 1 - 2 * rate).cumsum(1)
            found[f"{rate:g}"].append([round(float((stay[:, i] + added[:, i] >= c).mean()), 3) for i, c in enumerate(cutoffs)])
    return {"limits": SWEEP, "drops": list(DROPS), "games": GAMES, "players": len(rows) // 20, "cutoffs": cutoffs, "found": found}


def later():
    """How players judged before SPLIT do after it."""
    a, b = table(PERIOD[0], SPLIT, 50), table(SPLIT, PERIOD[1], 30)
    c, _ = verdicts(a)
    _, i, j = np.intersect1d(a["player"], b["player"], return_indices=True)
    again = flagged(b["n"], [b["k0"], b["k1"]], honest)[j]
    won, long = b["long_won"][j] / np.maximum(b["long"][j], 1), b["long"][j] >= 15
    out = []
    for lo, hi in ((0.1, 1.01), (0.01, 0.1), (1e-3, 0.01), (STRONG, 1e-3), (-1, STRONG)):
        q = (c[i] >= lo) & (c[i] < hi)
        out.append({"from": max(lo, 0), "to": min(hi, 1), "players": int(q.sum()), "again": round(float(again[q].mean()), 3),
                    "longWon": round(float(won[q & long].mean()), 3)})
    return out


data = {
    "period": PERIOD, "split": SPLIT, "limits": LIMITS, "falseAlarms": FALSE_ALARMS, "strongBelow": STRONG, "honest": honest,
    "players": {k: int((verdict == k).sum()) for k in ("ordinary", "suspected", "strong")},
    "lengths": lengths(), "examples": examples(), "sweep": sweep(), "later": later(),
}
OUTPUT.write_text("{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in data.items()) + "\n}\n")
for e in data["examples"]:
    m, w = np.array(e["minutes"]), np.array(e["won"], bool)
    print(e["kind"], len(m), "games, won", w.mean().round(2), "lost under 1 min", int((~w & (m < 1)).sum()), "under 7", int((~w & (m < 7)).sum()), "10-25", int((~w & (m >= 10) & (m <= 25)).sum()))
print({k: data[k] for k in ("players", "later")}, {k: v[:8] for k, v in data["lengths"].items()})
print(data["sweep"])
