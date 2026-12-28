# /// script
# requires-python = ">=3.12"
# dependencies = ["duckdb", "lightgbm", "numpy", "pytz"]
# ///
"""Predict ranked team games from official ratings alone, better than by averages.

Every formula is fitted on the training period and judged on later matches. Reads the matches
of ../team-ratings/extract.sql. `uv run research/official-ratings/aggregate.py SIZE TRAIN VALIDATE END`
"""

import math
import sys
from pathlib import Path

import duckdb
import lightgbm as lgb
import numpy as np

C = math.log(10) / 400
ALPHAS = np.array([-4, -2, -1, 0.5, 1, 1.5, 2, 3, 4, 6, 8, 12]) / 1000


SPEED = 1.7  # ranked Random Map runs at Normal speed: 1.7 in-game seconds per real second


def load(size, since, until):
    here = Path(__file__).parent
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'; SET threads = 4")
    cols = ", ".join(f"official[{i + 1}]::DOUBLE r{i}" for i in range(2 * size))
    if since >= "2026-10-20" and (here / "changes.parquet").exists():
        where = f"FROM '{here / 'changes.parquet'}' WHERE size = {size} AND duration_s * {SPEED} >= 300"
    else:
        where = f"FROM '{here.parent / 'team-ratings/matches.parquet'}' WHERE size = {size}"
    t = con.execute(f"SELECT epoch(started_at)::BIGINT // 86400 AS day, won0, {cols} {where} "
                    f"AND started_at >= '{since}' AND started_at < '{until}'").fetchnumpy()
    r = np.stack([np.asarray(t[f"r{i}"]) for i in range(2 * size)], 1)
    # Best player first in each team.
    a, b = -np.sort(-r[:, :size], 1), -np.sort(-r[:, size:], 1)
    return a, b, np.asarray(t["won0"]).astype(float), np.asarray(t["day"])


def fit(X, y):
    w = np.zeros(X.shape[1])
    ridge = 1e-6 * len(y) * np.eye(len(w))
    for _ in range(15):
        p = 1 / (1 + np.exp(-X @ w))
        w += np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + ridge, X.T @ (y - p) - ridge @ w)
    return w


def loss(z, y):
    return np.logaddexp(0, np.where(y > 0, -z, z))


def gap(x, day):
    """Mean, with a standard error that lets matches of a day vary together."""
    sums = np.bincount(day - day.min(), x - x.mean())
    return x.mean() * 1e5, math.sqrt((sums**2).sum()) / len(x) * 1e5


def lse(r, alpha):
    top = (alpha * r).max(1, keepdims=True)
    return (top[:, 0] + np.log(np.exp(alpha * r - top).mean(1))) / alpha


def bends(r, knots):
    """Per knot, how far above it the team's players are, on average: any curve of ratings, piecewise."""
    return np.stack([np.maximum(r - k, 0).mean(1) for k in knots], 1)


def features(a, b, knots):
    d = (a.mean(1) - b.mean(1)) * C
    level = (a.mean(1) + b.mean(1)) / 2000 - 1
    va, vb = a.var(1), b.var(1)
    spread = np.sqrt((va + vb) / 2) / 100
    f = {
        "average": [d],
        "best player only": [(a[:, 0] - b[:, 0]) * C],
        "worst player only": [(a[:, -1] - b[:, -1]) * C],
        "weights by rank": list(((a - b) * C).T),
        "average + variance": [d, (va - vb) * C / 1000],
        "sum of a curve of ratings": [d, *((bends(a, knots) - bends(b, knots)) * C).T],
        "average, curved": [d, d * np.abs(d), d**3],
        "average, by level and spread": [d, d * level, d * level**2, d * spread, d * spread**2],
        "players at exactly 1000": [d, (a == 1000).mean(1) - (b == 1000).mean(1), d * ((a == 1000).mean(1) + (b == 1000).mean(1))],
    }
    f["all of these"] = [x for k in ("weights by rank", "average + variance", "sum of a curve of ratings", "average, curved",
                                      "average, by level and spread", "players at exactly 1000") for x in f[k][0 if k == "weights by rank" else 1:]]
    return {k: np.c_[np.ones(len(d)), np.stack(v, 1)] for k, v in f.items()}


def main():
    size, (since, cut, until) = int(sys.argv[1]), sys.argv[2:5]
    a, b, y, _ = load(size, since, cut)
    va, vb, vy, day = load(size, cut, until)
    knots = np.quantile(a[:: max(1, len(a) // 100000)], [0.05, 0.2, 0.4, 0.6, 0.8, 0.95])
    train, val = features(a, b, knots), features(va, vb, knots)
    out, weights = {}, {}
    for k in train:
        weights[k] = fit(train[k], y)
        out[k] = val[k] @ weights[k]
    best = None
    for alpha in ALPHAS:
        X = np.c_[np.ones(len(y)), (lse(a, alpha) - lse(b, alpha)) * C]
        w = fit(X, y)
        l = loss(X @ w, y).mean()
        if best is None or l < best[0]:
            best = l, alpha, w
    out["log-sum-exp"] = best[2][0] + best[2][1] * C * (lse(va, best[1]) - lse(vb, best[1]))
    # What a flexible model finds in the same numbers on top of the average, stopped on the last tenth.
    raw = lambda a, b: np.c_[a, b, a.mean(1) - b.mean(1), a.mean(1) + b.mean(1), a.std(1), b.std(1),
                             a.var(1) - b.var(1), a - b]
    n = int(len(y) * 0.9)
    base = train["average"] @ weights["average"]
    X = raw(a, b)
    ds = lgb.Dataset(X[:n], y[:n], init_score=base[:n])
    model = lgb.train(dict(objective="binary", learning_rate=0.05, num_leaves=31, min_data_in_leaf=500, lambda_l2=10,
                           num_threads=4, verbose=-1, seed=1), ds, 1000,
                      [lgb.Dataset(X[n:], y[n:], init_score=base[n:], reference=ds)], callbacks=[lgb.early_stopping(40, verbose=False)])
    out["flexible model"] = out["average"] + model.predict(raw(va, vb), raw_score=True, num_iteration=model.best_iteration)
    z0 = np.full(len(vy), math.log(y.mean() / (1 - y.mean())))
    ref = loss(out["average"], vy)
    print(f"\n## {size}v{size}, fitted on {len(y)} matches {since} to {cut}, judged on {len(vy)} until {until}")
    for k, z in {"no ratings": z0, **out}.items():
        g, e = gap(loss(z, vy) - ref, day)
        print(f"  {k:30} {loss(z, vy).mean():.5f} {g:+8.1f} ± {e:4.1f}  right {((z > 0) == (vy > 0)).mean():.4f}")
    r = weights["weights by rank"][1:]
    print("  slope of the average", round(weights["average"][1], 2), "| weights best to worst", np.round(r / r.sum(), 3),
          f"| alpha*1000 {best[1] * 1000:g} | trees {model.best_iteration}")
    print("  level/spread", np.round(weights["average, by level and spread"][1:], 3), "| curved", np.round(weights["average, curved"][1:], 3),
          "| at 1000", np.round(weights["players at exactly 1000"][1:], 3), "share", round((va == 1000).mean(), 4))
    print("  curve: knots", np.round(knots), "slopes", np.round(np.cumsum(weights["sum of a curve of ratings"][1:]), 2))


if __name__ == "__main__":
    main()
