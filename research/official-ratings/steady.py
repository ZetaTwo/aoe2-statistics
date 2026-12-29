# /// script
# requires-python = ">=3.12"
# dependencies = ["duckdb", "numpy", "pytz"]
# ///
"""Where would team ratings settle under each team rule? (README.md) Exports frontend/src/data/steady.json.

Two estimates. `balance`: from real matches and results, how much wider or narrower all ratings would have to be
for a rule to stop changing their spread. `simulate`: made-up players whose skills are fitted so that the
10% rule gives the real ratings from just before the rule changed. Run extract.sql first.
"""

import json
from multiprocessing import Pool
from pathlib import Path

import duckdb
import numpy as np

HERE = Path(__file__).parent
OUTPUT = HERE.parent.parent / "frontend/src/data/steady.json"
CHANGED = "2026-11-03 23:00"  # the 10% rule became the 30% rule (README.md)
MIXES = {"own": 0.0, "ten": 0.1, "thirty": 0.3, "team": 1.0}  # the team average's share
K, C = 32, np.log(10) / 400
PLAYERS = 4800  # a multiple of 4, 6 and 8
SIZES, SHARES = [2, 3, 4], [0.275, 0.191, 0.534]  # of player-games since 2026-11-04
NEARBY = 0.25  # matchmaking's noise, in spreads: teammates' ratings then correlate as in the data (0.93-0.95)
ROUNDS = 20000
BAND, TOP = 50, 3000
QUANTILES = [0.01, 0.1, 0.5, 0.9, 0.99]


def regulars(con, end):
    """Ratings at `end` of the players with at least 10 team games in the two weeks before."""
    return np.sort(np.array(con.execute(f"""
        WITH f AS (SELECT started_at t, unnest(players) p, unnest(official)::DOUBLE + unnest(change) r FROM '{HERE / "changes.parquet"}'
                   WHERE size > 1 AND started_at < '{end}' AND started_at >= TIMESTAMPTZ '{end}' - INTERVAL 14 DAY)
        SELECT greatest(arg_max(r, t), 0) FROM f GROUP BY p HAVING count(*) >= 10""").fetchall(), float).ravel())


def games(con, where):
    """Per player-game after a player's first 20 in the data: rating, team's and opponents' average, won."""
    f = con.execute(f"""
        WITH f AS (SELECT size, started_at t, unnest(players) p, unnest(official)::DOUBLE r, unnest(range(1, 2 * size + 1)) i, won0,
                          list_avg(official[1:size]) a, list_avg(official[size + 1:]) b
                   FROM '{HERE / "changes.parquet"}' WHERE size > 1),
             g AS (SELECT *, row_number() OVER (PARTITION BY p ORDER BY t) n FROM f)
        SELECT r, CASE WHEN i <= size THEN a ELSE b END own, CASE WHEN i <= size THEN b ELSE a END opp, won0 = (i <= size) won
        FROM g WHERE n > 20 AND {where}""").fetchnumpy()
    return [np.asarray(f[c], float) for c in ("r", "own", "opp", "won")]


def balance(job):
    """The factor on all ratings at which their variance stays put: 2 E[r change] + E[change^2] = 0."""
    (r, own, opp, won), mix = job
    x, lead = r - r.mean(), (1 - mix) * r + mix * own - opp
    low, high = 0.2, 5.0
    for _ in range(12):
        f = (low + high) / 2
        d = K * (won - 1 / (1 + np.exp(-C * f * lead)))
        low, high = (f, high) if 2 * f * (x * d).mean() + (d * d).mean() > 0 else (low, f)
    return (low + high) / 2


def simulate(job):
    """Ratings of players with these skills under a rule, from `start` times their skill, over the last quarter of the rounds."""
    mix, skill, mean, start, seed, rounds = job
    g = np.random.default_rng(seed)
    r, kept = np.maximum(mean + skill * start, 0), []
    for t in range(rounds):
        k = g.choice(SIZES, p=SHARES)
        q = g.permuted(np.argsort(r + g.normal(0, NEARBY * r.std(), PLAYERS)).reshape(-1, 2 * k), axis=1)
        teams, level = r[q].reshape(-1, 2, k), skill[q].reshape(-1, 2, k).mean(2)
        won = (g.random(len(q)) < 1 / (1 + np.exp(-C * (level[:, 0] - level[:, 1])))).astype(float)
        average = teams.mean(2, keepdims=True)
        expected = 1 / (1 + np.exp(-C * ((1 - mix) * teams + mix * average - average[:, ::-1])))
        r[q] += (K * (np.stack([won, 1 - won], 1)[:, :, None] - expected)).reshape(len(q), -1)
        r = np.maximum(r + mean - r.mean(), 0)  # no rating falls below 0; the average stays put
        if t >= rounds * 3 // 4 and t % 50 == 0:
            kept.append(r.copy())
    return np.concatenate(kept)


def bands(r):
    return [round(float(v), 5) for v in np.histogram(r, np.arange(0, TOP + BAND, BAND))[0] / len(r)]


def describe(r):
    return f"spread {r.std():.0f}, mean {r.mean():.0f}, quantiles {np.quantile(r, QUANTILES).round().astype(int).tolist()}, at 0-49: {(r < 50).mean():.4f}, above {TOP}: {(r > TOP).mean():.4f}"


def main():
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'; SET threads = 4")
    real, now = regulars(con, CHANGED), regulars(con, "2026-12-27")
    print(f"before the change: {len(real)} players, {describe(real)}\nnow: {len(now)} players, {describe(now)}")
    shape = np.quantile(real, (np.arange(PLAYERS) + 0.5) / PLAYERS)
    shape = (shape - shape.mean()) / shape.std()
    with Pool(6) as pool:
        tries = np.array([200.0, 250, 300, 350, 400, 450])
        spreads = [r.std() for r in pool.map(simulate, [(0.1, shape * s, real.mean(), 0.8, 1, ROUNDS) for s in tries], 1)]
        print("spread of ratings by spread of skill", dict(zip(tries.tolist(), np.round(spreads).tolist())))
        assert spreads[0] < real.std() < spreads[-1]
        skill = np.interp(real.std(), spreads, tries)
        print(f"skill {skill:.0f}")
        starts = {"own": 0.8, "ten": 0.85, "thirty": 0.95, "team": 1.8}
        jobs = [(name, f, seed) for name in MIXES for f, seed in ((0.8, 2), (1.2, 3))]
        runs = pool.map(simulate, [(MIXES[n], shape * skill, real.mean(), starts[n] * f, seed, ROUNDS) for n, f, seed in jobs], 1)
        out = {"band": BAND, "real": bands(real), "rules": {}, "facts": {"real": [round(float(v)) for v in (real.std(), *np.quantile(real, [0.1, 0.9, 0.99]))]}}
        for name in MIXES:
            pair = [r for (n, _, _), r in zip(jobs, runs) if n == name]
            r = np.concatenate(pair)
            print(f"{name}: {describe(r)} | from narrow and wide {[round(float(x.std()), 1) for x in pair]}")
            out["rules"][name] = bands(r)
            out["facts"][name] = [round(float(v)) for v in (r.std(), *np.quantile(r, [0.1, 0.9, 0.99]))]
    OUTPUT.write_text("{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in out.items()) + "\n}\n")
    with Pool(3) as pool:
        for label, where in (("before the change", f"t < '{CHANGED}'"), ("since 2026-11-04", "t >= '2026-11-04'")):
            data = games(con, where)
            print(f"balance, {label}, {len(data[0])} player-games:", dict(zip(MIXES, np.round(pool.map(balance, [(data, m) for m in MIXES.values()], 1), 2).tolist())), flush=True)


if __name__ == "__main__":
    main()
