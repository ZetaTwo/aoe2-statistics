# /// script
# requires-python = ">=3.12"
# dependencies = ["duckdb", "numba", "numpy", "pytz"]
# ///
"""Pilot of README.md: which way of combining players' ratings into a team's predicts best.

Replays ranked team games in order from everyone at 1000, once per setting: each match is predicted
from the ratings before it, then updates them. Settings are chosen on the tuning weeks and judged on
the last two. `uv run research/team-ratings/pilot.py [--simulate ALPHA]`, after extract.sql.

A team's rating is ln(mean(exp(alpha * r))) / alpha: the average at alpha 0, nearer the best player
above it, nearer the worst below. Unlike a power mean it doesn't depend on where ratings start.
"""

import argparse
import datetime as dt
import math
from pathlib import Path

import duckdb
import numba as nb
import numpy as np

START, TUNE, VALIDATE = "2026-10-20", "2026-11-10", "2026-12-13"
ALPHAS = np.array([-6, -4, -2, -1, 0, 0.5, 1, 1.5, 2, 3, 4, 6, 8]) / 1000
KS = np.array([12.0, 24, 36, 48, 64, 96, 128, 192, 256])
EXTRA, TAU = 40 / 24, 6.0  # a newcomer's K is (1 + EXTRA) times K_base, decaying over TAU games
MIN_GAMES = 10
SPREAD = 2.0  # official ratings predict best with their differences about doubled
C = math.log(10) / 400


@nb.njit(fastmath=True)
def strength(r, players, lo, hi, alpha, w):
    """The team's rating; w gets each player's share of its derivative, summing to the size."""
    k = hi - lo
    if alpha == 0:
        w[:k] = 1
        return sum([r[players[i]] for i in range(lo, hi)]) / k
    top = max([alpha * r[players[i]] for i in range(lo, hi)])
    total = 0.0
    for i in range(lo, hi):
        w[i - lo] = math.exp(alpha * r[players[i]] - top)
        total += w[i - lo]
    w[:k] *= k / total
    return (top + math.log(total / k)) / alpha


@nb.njit(fastmath=True)
def replay(players, first, won0, begin, alpha, k_base, weighted):
    """The rating difference (team 0 minus team 1) before each match, in order."""
    r, n = begin.copy(), np.zeros(len(begin))
    diff = np.empty(len(won0))
    wa, wb = np.empty(4), np.empty(4)
    for m in range(len(won0)):
        lo, hi = first[m], first[m + 1]
        mid = (lo + hi) // 2
        diff[m] = strength(r, players, lo, mid, alpha, wa) - strength(r, players, mid, hi, alpha, wb)
        surprise = won0[m] - 1 / (1 + math.exp(-C * diff[m]))
        for i in range(lo, hi):
            p = players[i]
            w = (wa[i - lo] if i < mid else -wb[i - mid]) if weighted else (1.0 if i < mid else -1.0)
            r[p] += k_base * (1 + EXTRA * math.exp(-n[p] / TAU)) * w * surprise
            n[p] += 1
    return diff


@nb.njit(parallel=True)
def grid(players, first, won0, begin, keep, settings):
    """The rating differences of the kept matches, one row per setting (alpha, K, weighted)."""
    out = np.empty((len(settings), len(keep)), np.float32)
    for s in nb.prange(len(settings)):
        a, k, w = settings[s]
        out[s] = replay(players, first, won0, begin, a, k, w > 0)[keep]
    return out


@nb.njit
def fewest_before(players, first, count, size, separate):
    """Per match, the fewest earlier games any of its players has (of the same size, if separate)."""
    n, out = np.zeros((count, 5), np.int32), np.empty(len(size), np.int32)
    for m in range(len(size)):
        ps, s = players[first[m] : first[m + 1]], size[m] if separate else 0
        out[m] = min([n[p, s] for p in ps])
        for p in ps:
            n[p, s] += 1
    return out


def losses(x, y):
    return np.logaddexp(0, np.where(y, -x, x))


def calibrate(d, y):
    """Intercept and slope that make a difference in ratings predict best (logistic regression)."""
    X, w = np.c_[np.ones(len(d)), d * C], np.zeros(2)
    for _ in range(15):
        p = 1 / (1 + np.exp(-X @ w))
        w += np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X, X.T @ (y - p))
    return w


def gap(a, b, day):
    """Mean of a - b, with a standard error that lets matches of a day vary together."""
    x = a - b
    sums = np.bincount(day - day.min(), x - x.mean())
    return x.mean(), math.sqrt((sums**2).sum()) / len(x)


def load(since, simulate, seeded):
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    path = Path(__file__).with_name("matches.parquet")
    t = con.execute(
        f"SELECT epoch(started_at)::BIGINT s, size::INT size, won0 FROM '{path}' WHERE started_at >= '{since}'"
    ).fetchnumpy()
    f = con.execute(
        f"SELECT unnest(players) p, unnest(official)::DOUBLE o FROM '{path}' WHERE started_at >= '{since}'"
    ).fetchnumpy()
    size = np.asarray(t["size"], np.int64)
    first = np.r_[0, np.cumsum(2 * size)]
    ids, players = np.unique(f["p"], return_inverse=True)
    d = dict(s=np.asarray(t["s"]), size=size, won0=np.asarray(t["won0"]).astype(float), first=first,
             players=players.astype(np.int64), official=np.asarray(f["o"]), count=len(ids))
    assert (np.diff(d["s"]) >= 0).all() and first[-1] == len(players)
    if simulate is not None:
        # The real schedule, with made-up results: fixed skills, SPREAD as official ratings.
        mean = np.bincount(players, d["official"]) / np.bincount(players)
        skill = 1000 + SPREAD * (mean - mean.mean())
        w = np.empty(4)
        x = [strength(skill, d["players"], lo, (lo + hi) // 2, simulate, w)
             - strength(skill, d["players"], (lo + hi) // 2, hi, simulate, w)
             for lo, hi in zip(first, first[1:])]
        rng = np.random.default_rng(1)
        d["won0"] = (rng.random(len(x)) < 1 / (1 + np.exp(-C * np.array(x)))).astype(float)
    d["begin"] = np.full(len(ids), 1000.0)
    if seeded:
        _, at = np.unique(players, return_index=True)
        d["begin"] += SPREAD * (d["official"][at] - 1000)
    return d


def pick(d, mask):
    """Only some matches."""
    idx = np.flatnonzero(mask)
    flat = np.repeat(mask, 2 * d["size"])
    return dict(d, s=d["s"][idx], size=d["size"][idx], won0=d["won0"][idx], players=d["players"][flat],
                official=d["official"][flat], first=np.r_[0, np.cumsum(2 * d["size"][idx])])


def average_gap(d):
    side = np.repeat(np.tile([1.0, -1.0], len(d["size"])), np.repeat(d["size"], 2))
    return np.add.reduceat(d["official"] * side, d["first"][:-1]) / d["size"]


def stamp(day):
    return dt.datetime.fromisoformat(day + "T00:00:00+00:00").timestamp()


def report(name, d, keep, alphas, ks):
    """Replays d per setting and prints how the kept matches were predicted."""
    keep = np.flatnonzero(keep & (d["s"] >= stamp(TUNE)))
    y, day = d["won0"][keep], d["s"][keep] // 86400
    tune, val = d["s"][keep] < stamp(VALIDATE), d["s"][keep] >= stamp(VALIDATE)
    settings = np.array([(a, k, w) for w in (0, 1) for a in alphas for k in ks])
    diffs = grid(d["players"], d["first"], d["won0"], d["begin"], keep, settings)
    fits = [calibrate(x[tune].astype(float), y[tune]) for x in diffs]
    loss = np.array([losses(b + s * C * x, y) for (b, s), x in zip(fits, diffs)])
    raw = np.array([losses(C * x, y)[tune].mean() for x in diffs])
    t = loss[:, tune].mean(1).reshape(2, len(alphas), len(ks))
    print(f"\n## {name}: {tune.sum()} matches to tune on, {val.sum()} to validate")
    print("alpha*1000 |" + "".join(f"{a*1000:8.1f}" for a in alphas))
    for w, label in enumerate(("equal", "weighted")):
        print(f"{label:>10} |" + "".join(f"{x:8.5f}" for x in t[w].min(1)))
        print(f"{'best K':>10} |" + "".join(f"{ks[j]:8.0f}" for j in t[w].argmin(1)))
    print("raw-loss optimum (alpha*1000, K, weighted):", settings[raw.argmin()] * [1000, 1, 1])
    index = lambda w, a, k: (w * len(alphas) + a) * len(ks) + k
    zero = int(np.flatnonzero(alphas == 0)[0])
    base = index(0, zero, t[0, zero].argmin())
    off = average_gap(d)[keep]
    b, s = calibrate(off[tune], y[tune])
    official = losses(b + s * C * off, y)
    coin = losses(np.full(len(y), np.log(y[tune].mean() / (1 - y[tune].mean()))), y)
    print("validation log-loss, and against the average (alpha 0) in 1e-5 ± standard error")
    rows = [("no ratings", coin, ""), ("official, averaged", official, f"slope {s:.2f}")]
    for w, label in enumerate(("equal", "weighted")):
        a, k = np.unravel_index(t[w].argmin(), t[w].shape)
        i = index(w, a, k)
        rows.append((f"shadow, best {label}", loss[i], f"alpha*1000 {alphas[a]*1000:g}, K {ks[k]:g}, slope {fits[i][1]:.2f}"))
    rows.insert(2, ("shadow, averaged", loss[base], f"K {settings[base][1]:g}, slope {fits[base][1]:.2f}"))
    for label, x, note in rows:
        g, e = gap(x[val], loss[base][val], day[val])
        print(f"  {label:22} {x[val].mean():.5f}  {g*1e5:+8.1f} ± {e*1e5:4.1f}  {note}")
    return loss, keep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--simulate", type=float, metavar="ALPHA", help="made-up results with this alpha*1000")
    ap.add_argument("--since", default=START, help="replay from this day; earlier matches are a sample")
    ap.add_argument("--shared", action="store_true", help="one rating across team sizes")
    ap.add_argument("--seeded", action="store_true", help="start players at their first official rating")
    ap.add_argument("--coarse", action="store_true", help="fewer settings")
    a = ap.parse_args()
    alphas = np.array([-2, -1, 0, 0.5, 1, 2, 4]) / 1000 if a.coarse else ALPHAS
    ks = np.array([6.0, 12, 24, 48, 96, 192]) if a.coarse else KS
    d = load(a.since, None if a.simulate is None else a.simulate / 1000, a.seeded)
    enough = fewest_before(d["players"], d["first"], d["count"], d["size"], True) >= MIN_GAMES
    print(f"{len(d['size'])} matches since {a.since}, {d['count']} players")
    for size in (2, 3, 4):
        this = d["size"] == size
        if a.shared:
            report(f"{size}v{size}, shared ratings", d, this & enough, alphas, ks)
        else:
            report(f"{size}v{size}", pick(d, this), enough[this], alphas, ks)


if __name__ == "__main__":
    main()
