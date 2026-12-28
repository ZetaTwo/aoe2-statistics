# /// script
# requires-python = ">=3.12"
# dependencies = ["duckdb", "numba", "numpy", "pytz"]
# ///
"""Would the official team rating predict better with another K, scale or mix? (README.md)

Replays ranked team games since the rule's last change with the game's own rule, one rating per player across
team sizes, from each player's first official rating. A player's expected result is Elo's for
MIX * team average + (1 - MIX) * own rating against the opponents' average. A new player's K is
three times as high, falling evenly to K over their first 20 games. Settings are chosen on the
tuning weeks and judged on the last two, as in ../team-ratings/pilot.py. Run extract.sql first.
"""

import itertools
import math
import sys
from pathlib import Path

import duckdb
import numba as nb
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent / "team-ratings"))
import pilot

KS = [4.0, 8, 12, 16, 24, 32, 48, 64]
SCALES = [100.0, 150, 200, 250, 300, 400, 600]
MIXES = [0.0, 0.3, 0.6, 1.0]
OFFICIAL = (32.0, 400.0, 0.3)
SINCE = "2026-11-04"  # the first full day of the present team rule (README.md)
NEW = 20  # games until a new player's K is down to normal
SPEED = 1.7  # ranked Random Map runs at Normal speed: 1.7 in-game seconds per real second


@nb.njit(fastmath=True)
def replay(players, first, won0, begin, games, k, scale, mix, before):
    """The difference in average rating before each match; `before` gets every player's rating."""
    r, n, out = begin.copy(), games.copy(), np.empty(len(won0))
    c = math.log(10) / scale
    for m in range(len(won0)):
        lo, hi = first[m], first[m + 1]
        mid = (lo + hi) // 2
        a = b = 0.0
        for i in range(lo, mid):
            a += r[players[i]] / (mid - lo)
        for i in range(mid, hi):
            b += r[players[i]] / (mid - lo)
        out[m] = a - b
        if len(before):
            before[lo:hi] = r[players[lo:hi]]
        for i in range(lo, hi):
            p = players[i]
            own, opp, won = (a, b, won0[m]) if i < mid else (b, a, 1 - won0[m])
            r[p] += k * (1 + 2 * max(0, 1 - n[p] / NEW)) * (won - 1 / (1 + math.exp(-c * (mix * own + (1 - mix) * r[p] - opp))))
            n[p] += 1
    return out


@nb.njit(parallel=True)
def grid(players, first, won0, begin, games, keep, settings):
    out = np.empty((len(settings), len(keep)), np.float32)
    for s in nb.prange(len(settings)):
        k, scale, mix = settings[s]
        out[s] = replay(players, first, won0, begin, games, k, scale, mix, np.empty(0))[keep]
    return out


def load(sizes):
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    path = Path(__file__).with_name("changes.parquet")
    chosen = f"size IN {sizes} AND started_at >= '{SINCE}'"
    t = con.execute(f"SELECT epoch(started_at)::BIGINT s, size::BIGINT size, duration_s, won0 FROM '{path}' WHERE {chosen}").fetchnumpy()
    f = con.execute(f"SELECT unnest(players) p, unnest(official)::DOUBLE o, unnest(change)::DOUBLE c FROM '{path}' WHERE {chosen}").fetchnumpy()
    ids, players = np.unique(f["p"], return_inverse=True)
    d = dict(s=np.asarray(t["s"]), size=np.asarray(t["size"]), long=np.asarray(t["duration_s"]) * SPEED >= 300,
             won0=np.asarray(t["won0"]).astype(float), first=np.r_[0, np.cumsum(2 * np.asarray(t["size"]))],
             players=players.astype(np.int64), official=np.asarray(f["o"]), change=np.asarray(f["c"]), count=len(ids))
    assert (np.diff(d["s"]) >= 0).all() and d["first"][-1] == len(players)
    return d


def expected(d, scale, mix):
    """Per player: whether they won, the official rule's expectation, and their team's lead."""
    size = np.repeat(d["size"], 2 * d["size"])
    starts = np.c_[d["first"][:-1], d["first"][:-1] + d["size"]].ravel()
    team = np.repeat(np.add.reduceat(d["official"], starts).reshape(-1, 2) / d["size"][:, None], 2 * d["size"], 0)
    zero = np.arange(len(size)) - np.repeat(d["first"][:-1], 2 * d["size"]) < size
    own, opp = np.where(zero, team[:, 0], team[:, 1]), np.where(zero, team[:, 1], team[:, 0])
    won0 = np.repeat(d["won0"], 2 * d["size"])
    won = np.where(zero, won0, 1 - won0)
    return won, 1 / (1 + 10 ** (-(mix * own + (1 - mix) * d["official"] - opp) / scale)), own - opp


def rule(d, sizes):
    """How well the official rule explains the real changes, and what favourites get."""
    won, e, lead = expected(d, *OFFICIAL[1:])
    size = np.repeat(d["size"], 2 * d["size"])
    for s in sizes:
        m = size == s
        k = d["change"][m] / (won - e)[m]
        off = np.abs(32 * (won - e)[m] - d["change"][m])
        f = m & (lead >= 100) & (lead < 200) & (np.abs(d["change"] - 32 * (won - e)) < 1)
        w, x = won[f], d["change"][f]
        print(f"{s}v{s}: {(off < 1).mean():.3f} of {m.sum()} changes within 1 of K 32 (median K {np.median(k):.1f}) | teams ahead by {lead[f].mean():.0f}: "
              f"expected {e[f].mean():.3f}, won {w.mean():.3f}, win {x[w == 1].mean():+.1f}, loss {x[w == 0].mean():+.1f}, on average {x.mean():+.1f}")


def main():
    rule(load("(1)"), (1,))
    d = load("(2, 3, 4)")
    rule(d, (2, 3, 4))
    _, at = np.unique(d["players"], return_index=True)
    begin = d["official"][at].astype(float)
    # A player's first change tells their K, and so how many games they had played.
    won, e, _ = expected(d, *OFFICIAL[1:])
    games = np.clip(np.round((3 - d["change"][at] / (won - e)[at] / 32) * NEW / 2), 0, NEW)
    print(f"players new at first sight: {(games == 0).mean():.3f}, with under {NEW} games: {(games < NEW).mean():.3f}")
    data = d["players"], d["first"], d["won0"], begin, games

    before = np.empty(len(d["players"]))
    replay(*data, *OFFICIAL, before)
    late = np.repeat(d["s"] >= pilot.stamp(pilot.VALIDATE), 2 * d["size"])
    off = (before - d["official"])[late]
    print(f"check, official rule against the real ratings in the last two weeks: off by {np.median(np.abs(off)):.1f} (median), "
          f"{np.quantile(np.abs(off), 0.9):.1f} (90%), correlation {np.corrcoef(before[late], d['official'][late])[0, 1]:.4f}")

    enough = pilot.fewest_before(d["players"], d["first"], d["count"], d["size"], False) >= pilot.MIN_GAMES
    keep = np.flatnonzero(enough & d["long"] & (d["s"] >= pilot.stamp(pilot.TUNE)))
    y, day, size = d["won0"][keep], d["s"][keep] // 86400, d["size"][keep]
    tune = d["s"][keep] < pilot.stamp(pilot.VALIDATE)
    val = ~tune
    settings = np.array(list(itertools.product(KS, SCALES, MIXES)))

    def score(x):
        """Log-loss per match and the slopes, calibrated per team size on the tuning weeks."""
        out, slopes = np.empty(len(y)), []
        for s in (2, 3, 4):
            m = size == s
            b, w = pilot.calibrate(x[m & tune].astype(float), y[m & tune])
            out[m] = pilot.losses(b + w * pilot.C * x[m], y[m])
            slopes.append(w)
        return out, slopes

    scored = [score(x) for x in grid(*data, keep, settings)]
    loss = np.array([l for l, _ in scored])
    t = loss[:, tune].mean(1)
    i0 = int(np.flatnonzero((settings == OFFICIAL).all(1))[0])
    real, slopes = score(pilot.average_gap(d)[keep])
    print(f"{tune.sum()} matches to tune on, {val.sum()} to validate; against the replayed official rule, in 1e-5")

    def show(label, l, w):
        cells = []
        for m in (val, *(val & (size == s) for s in (2, 3, 4))):
            g, e = pilot.gap(l[m], loss[i0][m], day[m])
            cells.append(f"{g * 1e5:+7.1f} ± {e * 1e5:4.1f}")
        print(f"  {label:42} {l[val].mean():.5f} | all {cells[0]} | 2v2 {cells[1]} | 3v3 {cells[2]} | 4v4 {cells[3]} | slopes {np.round(w, 2)}")

    show("real official ratings", real, slopes)
    show("replayed official rule", *scored[i0])
    def best(label, mask):
        i = np.flatnonzero(mask)[t[mask].argmin()]
        show(f"{label}: K {settings[i][0]:g}, {settings[i][1]:g}, mix {settings[i][2]:g}", *scored[i])
    k, s, m = settings.T
    best("K only", (s == 400) & (m == 0.3))
    best("scale only", (k == 32) & (m == 0.3))
    best("mix only", (k == 32) & (s == 400))
    best("K and scale", m == 0.3)
    best("scale and mix", k == 32)
    for x in MIXES:
        best(f"all, mix {x:g}", m == x)
    print("tuning loss by K (rows) and scale, mix 0.3 | mix 1:", SCALES)
    for x in KS:
        print(f"  {x:3g} ", *(" ".join(f"{t[(k == x) & (s == c) & (m == q)][0]:.5f}" for c in SCALES) + "  |" for q in (0.3, 1.0)))


if __name__ == "__main__":
    main()
