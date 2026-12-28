# /// script
# requires-python = ">=3.12"
# dependencies = ["duckdb", "numpy", "pytz"]
# ///
"""Calibrate the early drops model on matches.parquet and write parameters.npz (about a minute).

`uv run research/early-drops/mixture/calibrate.py [SINCE UNTIL [OUTPUT]]`
"""

import sys
from pathlib import Path

import numpy as np

from model import HERE, LOSS, WIN, Model, at_least, index, load

since, until = sys.argv[1:3] if len(sys.argv) > 2 else ("2026-10-20", "2026-12-28")
output = Path(sys.argv[3]) if len(sys.argv) > 3 else HERE / "parameters.npz"

games = load(since, until, 50)
ids, who = index(games["player"])
print(f"{len(ids)} players with at least 50 games")
model = Model.fit(games, who, len(ids), print)
model.save(output)

model = Model.read(output)
losses, wins = (model.score(games, who, len(ids), side)["p"] for side in (LOSS, WIN))
print("Players at a probability of at least 0.5 / 0.9 / 0.99, judged by losses and (control) by wins:")
for rate in (0.05, 0.1, 0.2):
    a, b = ([int((at_least(p, rate) >= h).sum()) for h in (0.5, 0.9, 0.99)] for p in (losses, wins))
    print(f"  dropping at least {rate:.0%}: {a}, wins {b}")
