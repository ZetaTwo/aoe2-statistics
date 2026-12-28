# /// script
# requires-python = ">=3.12"
# dependencies = ["duckdb", "numpy", "pytz", "scipy"]
# ///
"""Find players who drop ranked 1v1 games: how much of all their games do they lose very early?

`uv run research/early-drops/drops.py score PROFILE_ID`, `list [COUNT]`, `calibrate` or `validate`;
each can end with a period (SINCE UNTIL). See README.md.
"""

import json
import sys
from pathlib import Path

import duckdb
import numpy as np
from scipy import optimize, stats

HERE = Path(__file__).parent
LIMITS = (60, 420)  # in-game seconds: leaving at once, and waiting past the usual five minutes
SPEED = 1.7  # ranked Random Map runs at Normal speed: 1.7 in-game seconds per real second
FALSE_ALARMS = 0.01  # share of honest players flagged, split evenly between the limits
STRONG = 1e-5  # chance if honest below which nearly all keep dropping later
PERIOD = ("2026-10-20", "2026-12-28")  # from when the dataset has nearly every match


def chance_if_honest(games, early_losses, honest):
    """For each limit, how likely an honest player is to lose this many games before it, or more."""
    return np.stack([stats.betabinom.sf(np.asarray(k) - 1, games, a, b) for k, (a, b) in zip(early_losses, honest)])


def cutoff(games, a, b):
    """Fewest early losses out of `games` that are flagged."""
    k = np.arange(games + 2)
    return int(k[stats.betabinom.sf(k - 1, games, a, b) < FALSE_ALARMS / len(LIMITS)][0])


def score_player(seconds, won, honest):
    """Judge one player by the in-game length in seconds and the result of all their ranked 1v1 games."""
    seconds, won = np.asarray(seconds), np.asarray(won, bool)
    n = len(seconds)
    lost = [int((~won & (seconds < t)).sum()) for t in LIMITS]
    chance = chance_if_honest(n, lost, honest)
    overall = min(1, len(LIMITS) * chance.min())
    return {
        "verdict": "strong" if overall < STRONG else "suspected" if overall < FALSE_ALARMS else "ordinary",
        "chance_if_honest": float(f"{max(overall, 1e-12):.2g}"),
        "games": n,
        **{f"lost_under_{t // 60}_min": {"games": k, "share": round(k / n, 3), "flagged_from": cutoff(n, *h)}
           for t, k, h in zip(LIMITS, lost, honest)},
    }


def games_sql(since, until):
    return f"""
        SELECT players[i] AS player, started_at, match_id, (duration_s * {SPEED})::DOUBLE AS seconds, won[i] AS won
        FROM (SELECT *, unnest([1, 2]) AS i FROM '{HERE / "matches.parquet"}'
              WHERE started_at >= '{since}' AND started_at < '{until}')"""


def table(since, until, min_games):
    """Per player: games and early losses, in all and in every other game (`a` and `b`)."""
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'; SET threads = 4")
    counts = ", ".join(
        f"count(*) FILTER ({half}) AS n{name}, "
        + ", ".join(f"count(*) FILTER ({half} AND NOT won AND seconds < {t}) AS k{i}{name}" for i, t in enumerate(LIMITS))
        for name, half in (("", "true"), ("a", "g % 2 = 0"), ("b", "g % 2 = 1")))
    t = con.execute(f"""
        SELECT player, {counts}, count(*) FILTER (g % 2 = 0 AND NOT won AND seconds < 120) AS quick,
               count(*) FILTER (seconds >= 900) AS long, count(*) FILTER (seconds >= 900 AND won) AS long_won
        FROM (SELECT *, row_number() OVER (PARTITION BY player ORDER BY started_at, match_id) AS g
              FROM ({games_sql(since, until)}))
        GROUP BY player HAVING count(*) >= {min_games} ORDER BY player""").fetchnumpy()
    return {k: np.ma.getdata(v) for k, v in t.items()}


def honest_half(t):
    """Players who rarely lose within two minutes in every other game, for judging by the games between."""
    return t["quick"] <= 0.03 * t["na"]


def calibrate(t):
    """Beta-binomial of honest players' early losses, for each limit."""
    keep = honest_half(t)
    n, out = t["nb"][keep], []
    for i in range(len(LIMITS)):
        k = t[f"k{i}b"][keep]
        fit = optimize.minimize(lambda x: -stats.betabinom.logpmf(k, n, *np.exp(x)).sum(), [0, 3], method="Nelder-Mead")
        out.append([round(float(v), 4) for v in np.exp(fit.x)])
    return out


def flagged(n, k, honest):
    return (chance_if_honest(n, k, honest) < FALSE_ALARMS / len(LIMITS)).any(0)


def validate(honest, period):
    t = table(*period, 50)
    n, k = t["n"], [t["k0"], t["k1"]]
    f = flagged(n, k, honest)
    print(f"{len(n)} players, flagged {f.sum()} ({f.mean():.1%})")
    each = chance_if_honest(n, k, honest) < FALSE_ALARMS / 2
    print(f"  by the first limit only {(each[0] & ~each[1]).sum()}, the second only {(each[1] & ~each[0]).sum()}, both {each.all(0).sum()}")
    h = honest_half(t)
    print(f"honest players flagged by their other games: {flagged(t['nb'], [t['k0b'], t['k1b']], honest)[h].mean():.2%} of {h.sum()}")
    rng = np.random.default_rng(0)
    print("made-up droppers found, at 100% drops under 1 min / at 1-7 min:")
    for games in (30, 50, 100, 200):
        p = np.flatnonzero(h & (t["nb"] >= games))
        if len(p) < 30:
            continue
        k0 = rng.hypergeometric(t["k0b"][p], t["nb"][p] - t["k0b"][p], games)
        k1 = k0 + rng.hypergeometric(t["k1b"][p] - t["k0b"][p], t["nb"][p] - t["k1b"][p] + t["k0b"][p], games)
        line = [f"none {flagged(np.full(len(p), games), [k0, k1], honest).mean():.1%}"]
        for rate in (0.05, 0.1, 0.2):
            d = rng.binomial(games, rate, len(p))
            # The rest of the early losses stay, less those that turn to wins as Elo restores the win rate.
            stay = max(1 - 2 * rate, 0)
            r0 = rng.binomial(k0, stay)
            r1 = r0 + rng.binomial(k1 - k0, stay)
            m = np.full(len(p), games)
            line.append(f"{rate:.0%}: {flagged(m, [r0 + d, r1 + d], honest).mean():.0%} / {flagged(m, [r0, r1 + d], honest).mean():.0%}")
        print(f"  {games:3} games ({len(p)} players)  " + "   ".join(line) + f"   flagged from {[cutoff(games, *x) for x in honest]}")
    return t, f


def later(honest, first, second):
    t, f = validate(honest, first)
    u = table(*second, 30)
    _, a, b = np.intersect1d(t["player"], u["player"], return_indices=True)
    c = np.minimum(1, 2 * chance_if_honest(t["n"], [t["k0"], t["k1"]], honest).min(0))[a]
    share, long = u["k1"][b] / u["n"][b], u["long"][b] >= 15
    won = u["long_won"][b] / np.maximum(u["long"][b], 1)
    again = flagged(u["n"], [u["k0"], u["k1"]], honest)[b]
    print(f"later games ({second[0]} to {second[1]}), by chance if honest:")
    for lo, hi in ((0.1, 1.01), (0.01, 0.1), (1e-3, 0.01), (1e-5, 1e-3), (-1, 1e-5)):
        q = (c >= lo) & (c < hi)
        print(f"  {max(lo, 0):g} to {min(hi, 1):g}: {q.sum():5} players, flagged again {again[q].mean():.0%}, "
              f"lost at least 10% under 7 min {(share[q] >= 0.1).mean():.0%}, won {won[q & long].mean():.0%} of 15+ min games")


if __name__ == "__main__":
    command, *rest = sys.argv[1:] or [""]
    dates = tuple(x for x in rest if "-" in x) or PERIOD
    parameters = HERE / "honest.json"
    if command == "calibrate":
        found = calibrate(table(*dates, 50))
        parameters.write_text(json.dumps(dict(zip(map(str, LIMITS), found)), indent=2) + "\n")
        print(found)
    elif command in ("score", "list", "validate"):
        honest = list(json.loads(parameters.read_text()).values())
        if command == "score":
            con = duckdb.connect()
            con.execute("SET TimeZone = 'UTC'")
            g = con.execute(f"SELECT seconds, won FROM ({games_sql(*dates)}) WHERE player = {int(rest[0])}").fetchnumpy()
            if not len(g["won"]):
                sys.exit(f"no ranked 1v1 games of {rest[0]} from {dates[0]} to {dates[1]}")
            print(json.dumps(score_player(np.ma.getdata(g["seconds"]), np.ma.getdata(g["won"]), honest), indent=2))
        elif command == "list":
            t = table(*dates, 50)
            c = np.minimum(1, len(LIMITS) * chance_if_honest(t["n"], [t["k0"], t["k1"]], honest).min(0))
            print(f"{len(c)} players with at least 50 games: {(c < FALSE_ALARMS).sum()} suspected, {(c < STRONG).sum()} of them strong")
            print("player games lost_under_1_min lost_under_7_min")
            for i in np.lexsort((-t["k1"] / t["n"], np.maximum(c, 1e-12)))[:int(rest[0]) if rest and "-" not in rest[0] else 20]:
                print(t["player"][i], t["n"][i], *(f"{t[k][i] / t['n'][i]:.0%}" for k in ("k0", "k1")))
        else:
            later(honest, (PERIOD[0], "2026-11-23"), ("2026-11-23", PERIOD[1]))
            print("\nolder games, not used to calibrate:")
            later(honest, ("2024-01-01", "2025-07-01"), ("2025-07-01", PERIOD[0]))
    else:
        sys.exit(__doc__)
