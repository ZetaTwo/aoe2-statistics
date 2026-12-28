# Experiment: A Model of Hidden Drop Rates

**Not in use:** [two simple rules](../README.md) find today's droppers as well, and later drops too. Kept for what it showed about when players drop.

## Question
Some players resign games on purpose, to lower their rating and meet weaker opponents. Given one player's ranked 1v1 games, how likely is it that they do? Sites show win rates for games under five minutes, so droppers are said to wait a little longer: the method must not have such a limit built in.

**Status:** calibrated on 2026-12-28. It says how likely it is that a player *drops* games, not why. Dodging a map or civ counts as much as tanking: both are unwanted, and both lower the rating.

## Use
```sh
uv run research/early-drops/mixture/score.py PROFILE_ID          # one player, from matches.parquet
uv run research/early-drops/mixture/calibrate.py                 # redo parameters.npz, about a minute
```

`../extract.sql` makes `matches.parquet` (run it like `export/arabia-1v1.sql`, see `export/README.md`). `score_player` in `score.py` takes a player's games from anywhere and needs only `parameters.npz`. It gives:

- **`p_drops_10%`**, the headline: the probability that the player drops at least 10% of their games. `p_drops_5%` is the same for 5%, and less certain.
- `expected_drop_rate`, and `rating_kept_down_by`: about how many points that costs a player who wins half of their games.
- `drop_times_s`: when they drop.
- `chance_if_random`: how surprising it would be, if drops fell on games at random, that they follow each other (`runs`), come at the same second (`tight`), or depend on the map or a civ. `looks_like_dodging` is set when map or civ is below 0.01.

## Method
1. **Bins.** Game length is cut into 100 bins from the data: narrow where games are common, and in proportion to the length where they are rare.
2. **Baseline.** How long lost and won games last, by map and smoothly by the player's median rating. Summed over a player's own games, so nothing needs slicing by player.
3. **Style.** Each player's baseline is bent by a smooth curve, for those who are better early or late. Only the shape of the lengths counts, not the win rate: Elo brings droppers back to 50%, so they win more of their other games.
4. **Hidden drop rate.** Each player may drop some share of their games (0 to 55%) in some span of time (any). Expectation-maximisation finds how common each combination is among all players.
5. **Wins as the control.** The same is done for wins, which can't be faked by dropping. Where wins have as many such bumps as losses, they are ordinary; only the rest counts as dropping. **This is what sets the time limits.**
6. **Droppers in the baseline.** The baseline of losses is fitted again, four times, weighted by how likely each player is not to drop.

Two choices are ours: the 10% in the headline, and `UNSEEN`, the assumption that 1 in 1000 players drops at times or rates the data doesn't show. Without it, a new pattern could never be found.

## Results
Calibrated on 2026-10-20 to 12-27, when the dataset is nearly complete: 18,753 players with at least 50 games.

**Dropping happens in the first minute.** 723 players (3.9%) have a probability of at least 0.9; judged by their wins, only 5 would. 77% of them drop within the first minute and 96% within two. Only 4 start after three minutes, so waiting past five minutes is not common now. The share is about the same at all ratings up to 2000, and lower above.

**The limit comes out of the data.** The share of such bumps not explained by honest play:

| Losses bunched at | 5% of games | 10% | 20% | 40% |
| --- | --- | --- | --- | --- |
| 0.1–1.0 min | 81% | 100% | 100% | 100% |
| 2.0–3.3 min | 47% | 47% | 96% | 99% |
| 4.8–6.2 min | 0% | 38% | 94% | 99% |
| 6.2–7.6 min | 0% | 7% | 80% | 97% |
| 8.3–11.1 min | 0% | 0% | 0% | 0% |

**It predicts later games.** Players scored on one period, then checked on a later one. The older period was not used for any choice or fit; it is a sample from recent histories.

| Probability | 2026-10-20 to 11-22, then to 12-27: players | Predicted drop rate | Later | Later at least 10% | 2024-01 to 2025-06, then to 2026-10-19: players | Predicted | Later | Later at least 10% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| below 0.1 | 5605 | 2.0% | 1.1% | 4% | 770 | 2.0% | 0.8% | 4% |
| 0.5–0.7 | 137 | 8.4% | 7.7% | 34% | 20 | 9.0% | 11.6% | 55% |
| 0.7–0.9 | 76 | 11.1% | 9.2% | 43% | 21 | 11.9% | 11.6% | 52% |
| 0.9–0.99 | 63 | 13.6% | 11.8% | 48% | 24 | 16.0% | 18.2% | 79% |
| above 0.99 | 268 | 25.5% | 22.3% | 82% | 81 | 23.8% | 21.8% | 86% |

("Later" is losses in the same span beyond those of honest players. Few later games and changed habits lower the last column too.) In the older period 165 players reach 0.9, and 2 by their wins.

**Against the five-minute rule.** Made-up drops added to honest players, whose win rate then recovers. Found by the model (`p_drops_5%` at least 0.9) / by significantly more losses than wins under five minutes (p < 0.01):

| Games, dropped | 5–40 s | 2–4 min | 5–6 min | 8–9 min |
| --- | --- | --- | --- | --- |
| 100, 10% | 65% / 30% | 0% / 29% | 0% / 0% | 0% / 0% |
| 100, 20% | 100% / 87% | 8% / 88% | 25% / 0% | 0% / 0% |
| 300, 10% | 90% / 81% | 0% / 80% | 0% / 2% | 0% / 1% |
| 300, 20% | 100% / 99% | 7% / 99% | 85% / 0% | 0% / 0% |

No drops added: at most 0.1% for the model, and 0.8% (100 games) to 4.2% (300) for the rule. At 2–4 minutes the model usually stops between 0.5 and 0.9 (95 to 100% at 20% dropped), as wins bunch there too. The bins and the control were adjusted after seeing earlier versions of this table, so it is somewhat optimistic.

**A simpler rule does as well for today's droppers.** The table above favours the model, as the rule's false alarms weren't matched. Flagging as many players with each method as the model does at 0.9, on the same two periods as above:

| Flagged by | Would be flagged by their wins | Later lose at least 10% of games within 5 min |
| --- | --- | --- |
| The model | 35 / 2 | 90% / 99% |
| Win rate under 5 min (at least 5 such games) | 1345 / 96 | 75% / 89% |
| Significance of that win rate | 139 / 9 | 89% / 96% |
| **Losses under 5 min as a share of all games** | **12 / 0** | **93% / 100%** |

(502 players flagged of 10,656, and 165 of 1,567. The last column suits the rules, which use the same five minutes.) The last rule finds 84 to 86% of the same players as the model. With made-up drops and 1% false alarms each, it is as good at 5–40 s, better at 2–4 min (100 games, 10% dropped: 87% against 14%), and finds nothing after 5 min, where the model finds 56 to 99% at 5–6 min and 30 to 76% at 8–9 min if 20% of 100 to 300 games are dropped. (Those honest players were chosen partly by having few losses under 5 min, which helps this rule.)

**Most of it looks like dodging.** For 65% of the 723, drops depend on the map or a civ (p < 0.01), which is the case for only a few percent of ordinary players' quick wins. Drops of another 10% follow each other without such a pattern, as tanking would. The remaining 25% show neither. This is only for information: the score doesn't depend on it.

**Dodgers are no less stealthy than the rest.** Nearly all of both groups drop within a minute: the median player's typical drop comes after 13 seconds for those who look like dodgers and 14 for the others, and it is under a minute for 97% of both.

## Limits
- **Not proof of intent.** Bad connections, crashes and leaving for other reasons count as drops too. Look at replays before accusing anyone.
- **No labelled cases.** The probability rests on wins being a fair control for losses.
- **Middling probabilities are rough.** Use 0.9 and above.
- **Drops after about five minutes** are only found at around 20% of 200 games or more, and their probability depends on `UNSEEN`, as there are hardly any in the data. From about eight minutes, they can't be told from ordinary losses.
- **`runs` and `tight` are weak evidence:** they are below 0.01 for 10 and 12% of ordinary players' quick wins.
- **At least 50 games**, better 200.

## Next
Check replays of some players at the top (activity, and the state of the game at resignation), and calibrate again when the match id scan is done (about the end of March 2027).
