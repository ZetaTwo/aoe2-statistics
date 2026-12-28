# /// script
# requires-python = ">=3.12"
# dependencies = ["duckdb", "numpy", "pytz"]
# ///
"""How likely it is that a player drops games, from their ranked 1v1 games and parameters.npz.

`uv run research/early-drops/mixture/score.py PROFILE_ID [SINCE UNTIL]` reads them from matches.parquet;
`score_player` takes them from anywhere.
"""

import json
import math
import sys

import numpy as np

from model import HERE, LOSS, Model, at_least, evidence, load


def score_player(games, model):
    """`games`: arrays of one player's games from oldest to newest: seconds, won, rating, opponent (rating),
    map, civ and opponent_civ."""
    n = len(games["seconds"])
    r = model.score(games, np.zeros(n, int), 1, LOSS)
    start, end, rate = r["from_s"][0], r["to_s"][0], float(r["rate"][0])
    drops = ~games["won"] & (games["seconds"] >= start) & (games["seconds"] < end)
    found = at_least(r["p"], 0.05)[0] >= 0.5
    out = {
        "games": n,
        "p_drops_10%": round(float(at_least(r["p"], 0.1)[0]), 3),
        "p_drops_5%": round(float(at_least(r["p"], 0.05)[0]), 3),
        "expected_drop_rate": round(rate, 3),
        # A player at 50% overall who drops this share wins this much more of the other games.
        "rating_kept_down_by": round(-400 * math.log10(1 - 2 * min(rate, 0.49))) if found else 0,
    }
    if found:
        chances = evidence(drops, games["seconds"], {k: games[k] for k in ("map", "civ", "opponent_civ")},
                           np.random.default_rng(0), 1000)
        out |= {
            "drop_times_s": [int(start), int(end) if math.isfinite(end) else None],
            "losses_there": int(drops.sum()),
            "chance_if_random": {k: round(v, 3) for k, v in chances.items()},
            "looks_like_dodging": bool(min(chances["map"], chances["civ"], chances["opponent_civ"]) < 0.01),
        }
    return out


if __name__ == "__main__":
    player = int(sys.argv[1])
    since, until = sys.argv[2:4] if len(sys.argv) > 3 else ("2026-10-20", "2100-01-01")
    everyone = load(since, until, 1)
    mine = everyone["player"] == player
    if not mine.any():
        sys.exit(f"no ranked 1v1 games of {player} from {since} to {until}")
    print(json.dumps(score_player({k: v[mine] for k, v in everyone.items()}, Model.read(HERE / "parameters.npz")), indent=2))
