# Finding Players Who Drop Games

## Question
Some players leave or resign games early on purpose, to dodge a map or civ, or to lower their rating and meet weaker opponents. Both are unwanted and both lower the rating, so they count the same here. Given one player's ranked 1v1 games, how likely is it that they do this?

## Method
Count the games a player **loses** early, as a share of **all** their games, with two limits in **in-game time** (1.7× real time on Normal speed):

- **under 1 minute:** leaving at once;
- **under 7 minutes:** also catches those who wait past the five in-game minutes many sites use.

Honest players lose some games early too, and vary in how often. For each limit, that is described by a beta-binomial distribution (two numbers, in `honest.json`), so the cutoff fits any number of games. A player is **suspected** if an honest player would get there less than 1% of the time (0.5% per limit), and the case is **strong** below 1 in 100,000.

| Games | Suspected from, under 1 min | or under 7 min |
| --- | --- | --- |
| 30 | 3 losses | 5 |
| 50 | 4 | 7 |
| 100 | 5 | 11 |
| 200 | 9 | 20 |

There are no labelled cases, so honest players are chosen by the data: those who lost at most 3% of every other game within two in-game minutes. The games in between, which didn't decide the choice, are what is fitted.

## Use
```sh
uv run research/early-drops/drops.py score PROFILE_ID   # one player
uv run research/early-drops/drops.py list 20            # the most suspicious players
uv run research/early-drops/drops.py calibrate          # redo honest.json
uv run research/early-drops/drops.py validate           # the results below
uv run research/early-drops/article.py                  # redo the data of the site's article
```

These read `matches.parquet`, made by `extract.sql` (run it like `export/arabia-1v1.sql`, see `export/README.md`), from 2026-10-20 to 12-27 unless given other dates. `score_player` needs only the lengths and results of a player's games, and `honest.json`.

## Results
**False alarms are as intended:** 0.92% of honest players on the calibrated period, and 0.84% on games of 2024-01 to 2025-06, which were not used to calibrate. Among those with 100 or more games to judge by it is 2 to 3%.

**Suspected players keep doing it.** Judged on one period, then looked up in a later one:

| Chance if honest | 2026-10-20 to 11-22, then to 12-27: players | Suspected in later games | Later win rate in 15+ min games | 2024-01 to 2025-06, then to 2026-10-19: players | Suspected in later games | Later win rate in 15+ min games |
| --- | --- | --- | --- | --- | --- | --- |
| above 10% | 6395 | 2% | 49% | 827 | 7% | 55% |
| 1–10% | 607 | 21% | 53% | 89 | 37% | 60% |
| 0.1–1% | 188 | 54% | 57% | 38 | 68% | 63% |
| 0.001–0.1% | 178 | 78% | 61% | 46 | 87% | 70% |
| below 0.001% (strong) | 328 | 93% | 72% | 115 | 97% | 79% |

**Made-up droppers found**, among honest players of the calibrated period:

| Games | 5% dropped, under 1 min / at 1–7 min | 10% | 20% |
| --- | --- | --- | --- |
| 30 | 21% / 5% | 61% / 25% | 96% / 77% |
| 50 | 29% / 7% | 79% / 33% | 99% / 92% |
| 100 | 62% / 12% | 98% / 56% | 100% / 99% |

## Why these rules
- **Share of all games, not win rate.** The usual win rate under five minutes is much worse: most players have few such games, so a bad one is often chance.
- **The exact limit hardly matters for today's droppers.** Any from 1 to 8 minutes works about as well, as nearly all of them leave within a minute. A longer limit is harder to wait out, but lets in more honest losses: at 10 minutes, a fifth of the games must be dropped before most are found. One minute is added for its power with those who leave at once.
- **A model of hidden drop rates** ([`mixture/`](mixture/README.md)), with no limits built in, did no better on real players.

## Limits
- **Not proof of intent.** Bad connections and crashes count too. Look at replays before accusing anyone.
- **Dropping after seven minutes isn't found.** It can hardly be told from ordinary early losses.
- **Expect about 1 honest player in 100 to be suspected.** With many players checked, prefer strong cases.
- **Map and rating are not taken into account,** though early losses are somewhat more common on some maps and at higher ratings.
- **At least 30 games.**

## Next
Check the replays of some strong cases, and calibrate again when the match id scan is done (about the end of March 2027).
