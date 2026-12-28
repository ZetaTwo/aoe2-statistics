"""The early drops model: a baseline of how long games last, and each player's hidden drop rate.

Every player gets two profiles, of the lengths of their losses and of their wins, handled the same way.
Wins can't be faked by dropping, so they show how much honest play varies. See README.md.
"""

from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
BINS = 100  # of game length, finer where games are common but also fine in relative terms where they are rare
RATES = np.array([0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.07, 0.1, 0.14, 0.2, 0.28, 0.4, 0.55])  # shares of games dropped
WIDTHS = (1, 2, 4, 8, 16)  # widths of a player's drop times, in bins
LOSS, WIN = 0, 1
UNSEEN = 0.001  # assumed share of players who drop in some way the data may not show, at any time and rate from 5%
# (and a twentieth of it for wins: honest play the data may not show)
STARTS, ENDS = np.array([(a, a + w) for w in WIDTHS for a in range(BINS - w + 1)]).T
SPANS = len(STARTS)


def load(since, until, min_games, path=HERE.parent / "matches.parquet"):
    """One row per player and game, by player and then time, for players with enough games."""
    import duckdb

    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'; SET threads = 4")
    t = con.execute(f"""
        WITH side AS (
            SELECT match_id, started_at, duration_s, map, players[i] AS player, won[i] AS won,
                   rating[i] AS rating, rating[3 - i] AS opponent, civ[i] AS civ, civ[3 - i] AS opponent_civ
            FROM (SELECT *, unnest([1, 2]) AS i FROM '{path}'
                  WHERE started_at >= '{since}' AND started_at < '{until}')
        )
        SELECT player, epoch(started_at)::BIGINT AS time, duration_s AS seconds, won, rating::DOUBLE AS rating,
               opponent::DOUBLE AS opponent, coalesce(map, '') AS map, coalesce(civ, '') AS civ,
               coalesce(opponent_civ, '') AS opponent_civ
        FROM side QUALIFY count(*) OVER (PARTITION BY player) >= {min_games}
        ORDER BY player, started_at, match_id""").fetchnumpy()
    return {k: np.ma.getdata(v) for k, v in t.items()}


def index(player):
    """Players numbered from 0, for rows sorted by player."""
    ids, who = np.unique(player, return_inverse=True)
    return ids, who


def typical_rating(rating, who, players):
    """Each player's median rating: a tanking streak moves it less than the current one."""
    order = np.lexsort((rating, who))
    n = np.bincount(who, minlength=players)
    first = np.cumsum(n) - n
    r = rating[order]
    return (r[first + (n - 1) // 2] + r[first + n // 2]) / 2


def cut(seconds):
    """Edges of the bins: quantiles of game length mixed half and half with log-uniform lengths."""
    x = np.arange(1, int(np.quantile(seconds, 0.9999)) + 1)
    games = np.searchsorted(np.sort(seconds), x) / len(seconds)
    even = np.clip(np.log(x / 5) / np.log(x[-1] / 5), 0, 1)
    edges = np.unique(x[np.searchsorted((games + even) / 2, np.arange(1, BINS) / BINS)])
    assert len(edges) == BINS - 1
    return edges


def bend(share):
    """Linear and quadratic in the rank of game length: the directions a personal style can bend in."""
    rank = (share.cumsum() - share / 2) * 2 - 1
    return np.column_stack([rank, rank**2 - 1 / 3])


class Baseline:
    """How long games last, for losers and winners apart, by map and smoothly by rating."""

    def __init__(self, edges, knots, maps, shape):
        self.edges, self.knots, self.maps, self.shape = edges, knots, list(maps), shape
        self.map_no = {m: i for i, m in enumerate(self.maps)}
        if shape is not None:
            self.bend = bend(shape[-1].mean((0, 1)))

    @classmethod
    def fit(cls, g, who, typical, keep, maps=18, shrink=3000):
        edges = cut(g["seconds"])
        r = typical[who]
        knots = np.quantile(r, np.r_[0.01, np.arange(0.1, 1, 0.1), 0.95, 0.99, 0.999])
        names, counts = np.unique(g["map"], return_counts=True)
        names = names[np.argsort(-counts)][:maps]
        self = cls(edges, knots, names, None)
        rows = keep[who]
        b, m = self.bins(g["seconds"])[rows], self.map_index(g["map"])[rows]
        lo, f = self.place(r[rows])
        w = g["won"][rows].astype(int)
        count = np.zeros((len(names) + 1, len(knots), 2, BINS))
        for k, weight in ((lo, 1 - f), (lo + 1, f)):
            np.add.at(count, (m, k, w, b), weight)
        whole = count.sum(0) + 0.5
        whole /= whole.sum(-1, keepdims=True)
        by_map = count.sum(1) + 200 * count.sum((0, 1)) / count.sum((0, 1)).sum(-1, keepdims=True)
        by_map /= by_map.sum(-1, keepdims=True)
        average = count.sum((0, 1)) / count.sum((0, 1)).sum(-1, keepdims=True)
        prior = whole[None] * (by_map / average)[:, None]
        prior /= prior.sum(-1, keepdims=True)
        shape = count + shrink * prior
        self.shape = shape / shape.sum(-1, keepdims=True)
        self.shape[-1] = whole  # maps without a baseline of their own
        self.bend = bend(whole.mean((0, 1)))
        return self

    def bins(self, seconds):
        return np.searchsorted(self.edges, seconds, side="right")

    def map_index(self, names):
        u, inv = np.unique(names, return_inverse=True)
        return np.array([self.map_no.get(x, len(self.maps)) for x in u])[inv]

    def place(self, rating):
        r = np.clip(rating, self.knots[0], self.knots[-1])
        lo = np.clip(np.searchsorted(self.knots, r, side="right") - 1, 0, len(self.knots) - 2)
        return lo, (r - self.knots[lo]) / (self.knots[lo + 1] - self.knots[lo])

    def expected(self, g, who, typical):
        """Expected losses and wins of each player per length bin."""
        players = len(typical)
        m = self.map_index(g["map"])
        lose = 1 / (1 + 10 ** ((g["rating"] - g["opponent"]) / 400))
        lo, f = self.place(typical)
        out = np.empty((players, 2, BINS))
        for side, p in ((LOSS, lose), (WIN, 1 - lose)):
            on_map = np.zeros((players, len(self.maps) + 1))
            np.add.at(on_map, (who, m), p)
            for a in range(0, players, 2000):
                s = slice(a, a + 2000)
                shape = (self.shape[:, lo[s], side] * (1 - f[s])[None, :, None]
                         + self.shape[:, lo[s] + 1, side] * f[s][None, :, None])
                out[s, side] = np.einsum("pm,mpb->pb", on_map[s], shape)
        return out


def count(who, b, won, players):
    out = np.zeros((players, 2, BINS))
    np.add.at(out, (who, won.astype(int), b), 1)
    return out


def style(observed, ref, bend, chunk=2000):
    """Each profile's usual lengths: ref bent by a smooth personal curve, fitted beside the best bump."""
    if len(observed) > chunk:
        return np.concatenate([style(observed[a:a + chunk], ref[a:a + chunk], bend) for a in range(0, len(observed), chunk)])
    total, players = observed.sum(1), len(observed)

    def fit(X, ridge):
        t = np.zeros((players, X.shape[2]))
        for step in range(13):
            q = ref * np.exp(np.clip(np.einsum("pbi,pi->pb", X, t), -12, 12))
            q /= q.sum(1, keepdims=True)
            mean = np.einsum("pb,pbi->pi", q, X)
            hess = total[:, None, None] * (np.einsum("pbi,pbj->pij", q[:, :, None] * X, X)
                                           - mean[:, :, None] * mean[:, None, :]) + np.diag(ridge + 1e-6)
            if step == 12:
                return t, q, mean, hess
            grad = np.einsum("pb,pbi->pi", observed, X) - total[:, None] * mean - ridge * t
            t += np.clip(np.linalg.solve(hess, grad[:, :, None])[:, :, 0], -1, 1)

    X = np.broadcast_to(bend, (players, BINS, 2))
    _, q, mean, hess = fit(X, np.array([4.0, 4.0]))
    share = spans(q)
    cross = np.stack([spans(q * bend[:, i]) - share * mean[:, [i]] for i in (0, 1)], 2) * total[:, None, None]
    var = total[:, None] * share * (1 - share) - np.einsum("pij,pjk,pik->pi", cross, np.linalg.inv(hess), cross)
    best = ((spans(observed) - total[:, None] * share) / np.sqrt(np.maximum(var, 0.5))).argmax(1)
    k = np.arange(BINS)
    inside = ((k >= STARTS[best][:, None]) & (k < ENDS[best][:, None])).astype(float)
    t = fit(np.concatenate([X, inside[:, :, None]], 2), np.array([4, 4, 0.1]))[0]
    q = ref * np.exp(np.clip(t[:, :2] @ bend.T, -12, 12))
    return q / q.sum(1, keepdims=True)


def spans(x):
    """Sums over every span of bins."""
    c = np.concatenate([np.zeros((len(x), 1)), x.cumsum(1)], 1)
    return c[:, ENDS] - c[:, STARTS]


def log_likelihood(observed, usual, games):
    """Of every profile, for every drop rate and span of drop times, relative to no drops at all."""
    total = observed.sum(1)
    out = np.empty((len(observed), len(RATES) - 1, SPANS), np.float32)
    for r, rate in enumerate(RATES[1:]):
        part = np.minimum(rate * games / np.maximum(total, 1), 0.98)[:, None]  # dropped share of the losses
        at = 0
        for w in WIDTHS:
            inside = observed * np.log((1 - part) + part / (w * usual))
            c = np.concatenate([np.zeros((len(inside), 1)), (inside - observed * np.log(1 - part)).cumsum(1)], 1)
            n = BINS - w + 1
            out[:, r, at:at + n] = c[:, w:] - c[:, :-w] + (total[:, None] * np.log(1 - part))
            at += n
    return np.concatenate([np.zeros((len(observed), 1), np.float32), out.reshape(len(observed), -1)], 1)


def mix(ll, steps=300, start=None):
    """How common each drop rate and span is, by expectation-maximisation."""
    top = ll.max(1, keepdims=True)
    like = np.exp(ll - top)
    w = np.full(like.shape[1], 1 / like.shape[1], np.float32) if start is None else start.astype(np.float32)
    for _ in range(steps):
        w = w * ((1 / (like @ w)) @ like) / len(like)
    return w


def smooth(w):
    """Mixture weights averaged over similar drop times, widths and rates, as (rates without 0, spans)."""
    m = w[1:].reshape(len(RATES) - 1, SPANS)
    middle, width = (STARTS + ENDS) / 2, np.log2(ENDS - STARTS)
    near = np.exp(-(((middle[:, None] - middle) / 3) ** 2) / 2 - ((width[:, None] - width) / 0.5) ** 2 / 2)
    rate = np.log(RATES[1:])
    alike = np.exp(-(((rate[:, None] - rate) / 0.15) ** 2) / 2)
    return alike @ m @ near


class Model:
    """Calibrated parameters: the baseline, how common each kind of drop is, and how much of it wins explain."""

    def __init__(self, base, level, weight, foul):
        self.base, self.level, self.weight, self.foul = base, level, weight, foul

    @classmethod
    def fit(cls, g, who, players, log=lambda s: None):
        typical = typical_rating(g["rating"], who, players)
        games = np.bincount(who, minlength=players)
        base = Baseline.fit(g, who, typical, np.ones(players, bool))
        expected = base.expected(g, who, typical)
        seen = count(who, base.bins(g["seconds"]), g["won"], players)
        ref = expected[:, WIN] / expected[:, WIN].sum(1, keepdims=True)
        usual = style(seen[:, WIN], ref, base.bend)
        wins = mix(log_likelihood(seen[:, WIN], usual, games), 200)
        log("wins")
        # Droppers inflate the baseline of losses, so fit it again on the players who don't seem to drop.
        level, weight = np.ones(BINS), None
        unseen = np.zeros((len(RATES) - 1, SPANS))
        unseen[RATES[1:] >= 0.05] = 1
        unseen = np.r_[0, UNSEEN * unseen.ravel() / unseen.sum()]
        for turn in range(4):
            ref = expected[:, LOSS] * level
            usual = style(seen[:, LOSS], ref / ref.sum(1, keepdims=True), base.bend)
            ll = log_likelihood(seen[:, LOSS], usual, games)
            weight = (1 - UNSEEN) * mix(ll, 200 if turn == 0 else 80, weight) + unseen
            foul = np.maximum(1 - smooth(wins + unseen / 20) / (smooth(weight) + 1e-12), 0)
            # Dropping more at the same time is never less suspicious.
            much = RATES[1:] >= 0.05
            foul[much] = np.maximum.accumulate(foul[much])
            self = cls(base, level.copy(), weight, foul)
            honest = 1 - self.posterior(ll)[:, RATES[1:] >= 0.02].sum((1, 2))
            log(f"losses, round {turn}: {(1 - honest).mean():.1%} drop at least 2%")
            level = level * ((honest @ seen[:, LOSS]) + 1) / ((honest * seen[:, LOSS].sum(1)) @ usual)
        return self

    def posterior(self, ll):
        """Probability of every drop rate and span that honest play doesn't explain: (profiles, rates, spans)."""
        like = np.exp(ll - ll.max(1, keepdims=True)) * self.weight
        like /= like.sum(1, keepdims=True)
        return like[:, 1:].reshape(len(ll), len(RATES) - 1, SPANS) * self.foul

    def score(self, g, who, players, side=LOSS, chunk=3000):
        """For every player: probability of dropping at least each rate, expected rate, and the likeliest span."""
        typical = typical_rating(g["rating"], who, players)
        games = np.bincount(who, minlength=players)
        expected = self.base.expected(g, who, typical)[:, LOSS] * self.level
        seen = count(who, self.base.bins(g["seconds"]), g["won"], players)[:, side]
        out = {k: [] for k in ("p", "rate", "start", "end")}
        for a in range(0, players, chunk):
            s = slice(a, a + chunk)
            usual = style(seen[s], expected[s] / expected[s].sum(1, keepdims=True), self.base.bend)
            post = self.posterior(log_likelihood(seen[s], usual, games[s]))
            by_rate = post.sum(2)
            out["p"].append(by_rate[:, ::-1].cumsum(1)[:, ::-1])
            out["rate"].append(by_rate @ RATES[1:])
            best = post.sum(1).argmax(1)
            out["start"].append(STARTS[best])
            out["end"].append(ENDS[best])
        out = {k: np.concatenate(v) for k, v in out.items()}
        limits = np.r_[0, self.base.edges, np.inf]
        out["from_s"], out["to_s"] = limits[out["start"]], limits[out["end"]]
        return out

    def save(self, path=HERE / "parameters.npz"):
        b = self.base
        np.savez_compressed(path, edges=b.edges, knots=b.knots, maps=np.array(b.maps, dtype=str),
                            shape=b.shape.astype(np.float32), level=self.level.astype(np.float32),
                            weight=self.weight.astype(np.float32), foul=self.foul.astype(np.float32))

    @classmethod
    def read(cls, path=HERE / "parameters.npz"):
        z = np.load(path)
        base = Baseline(z["edges"], z["knots"], z["maps"], z["shape"].astype(float))
        return cls(base, z["level"].astype(float), z["weight"], z["foul"])


def at_least(p, rate):
    """Column of `p` from Model.score for a drop rate of at least `rate`."""
    return p[:, int(np.searchsorted(RATES[1:], rate))]


def evidence(drop, seconds, groups, rng, shuffles=500):
    """For one player's games in order: chances, if the drops fell on games at random, of drops following
    each other this often (`runs`) and of depending this much on each of `groups` (such as the map).

    `tight` is the chance of this many pairs of drops within 5 seconds, if drop times were smoother."""
    drop = drop.astype(float)
    k = int(drop.sum())
    if k < 4 or k == len(drop):
        return {name: 1.0 for name in ("runs", "tight", *groups)}
    orders = np.concatenate([drop[None], rng.permuted(np.tile(drop, (shuffles, 1)), axis=1)])
    out = {}

    def chance(x):
        return (1 + (x[1:] >= x[0] - 1e-9).sum()) / (1 + shuffles)

    out["runs"] = chance((orders[:, 1:] * orders[:, :-1]).sum(1))
    # Times against the same ones moved by up to 20 seconds.
    t = seconds[drop > 0].astype(float)
    moved = np.concatenate([t[None], np.abs(t + rng.uniform(-20, 20, (shuffles, k)))])
    moved.sort(1)
    out["tight"] = chance(sum((moved[:, i:] - moved[:, :-i] <= 5).sum(1) for i in range(1, min(k, 6))))
    for name, values in groups.items():
        _, kind = np.unique(values, return_inverse=True)
        one = np.eye(kind.max() + 1)[kind]
        out[name] = chance(((orders @ one) ** 2 / one.sum(0)).sum(1))
    return out
