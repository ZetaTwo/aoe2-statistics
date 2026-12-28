# Predicting Team Games from Official Ratings Alone

## Question
Given only the players' official team ratings before a match, does any way of combining them predict the winner better than the average (or sum) of each team? Unlike [the team ratings pilot](../team-ratings/README.md), nothing is replayed, so gaps in the match history don't matter much.

## Method
`aggregate.py`, on the matches from `../team-ratings/extract.sql` (ranked 2v2, 3v3 and 4v4 of at least five minutes). Each formula gives a logistic regression's win probability, fitted on earlier matches and judged by log-loss on later ones:

- **Recent:** fitted on 2026-10-20 to 12-12, judged on 12-13 to 12-27 (63k, 29k and 60k matches).
- **Older:** fitted on 2023-01-01 to 2026-06-30, judged on 2026-07-01 to 10-19 (194k, 139k and 183k matches).

A flexible model (gradient-boosted trees on every player's rating) estimates how much there is to find at all.

## Results
**The average is hard to beat, except for new players.** Change in log-loss against the average, in 1e-5, ± standard error by day (lower is better; "no ratings" shows what the average itself is worth):

| Recent | 2v2 | 3v3 | 4v4 |
| --- | --- | --- | --- |
| No ratings | +2732 ± 127 | +4758 ± 206 | +3733 ± 126 |
| Best player only | +1167 ± 62 | +2558 ± 148 | +1986 ± 115 |
| Worst player only | +1113 ± 61 | +2401 ± 152 | +2709 ± 104 |
| Log-sum-exp mean, best alpha | 0 ± 4 | +3 ± 11 | −38 ± 15 |
| A weight per rank in the team | +1 ± 2 | −4 ± 2 | −30 ± 11 |
| Average and variance | +1 ± 1 | −1 ± 3 | −39 ± 15 |
| Sum of any curve of the ratings | −40 ± 9 | −34 ± 20 | −24 ± 11 |
| Average, its effect varying with level and spread | −26 ± 8 | −42 ± 17 | −36 ± 9 |
| **Average, with a correction for players at exactly 1000** | **−294 ± 29** | **−228 ± 32** | **−57 ± 13** |
| All of these | −363 ± 32 | −323 ± 34 | −123 ± 17 |
| Flexible model | −343 ± 23 | −113 ± 25 | −74 ± 22 |

| Older | 2v2 | 3v3 | 4v4 |
| --- | --- | --- | --- |
| Average, with a correction for players at exactly 1000 | −721 ± 31 | −374 ± 24 | −156 ± 17 |
| All of these | −754 ± 38 | −458 ± 28 | −240 ± 20 |
| Flexible model | −817 ± 45 | −432 ± 29 | −211 ± 19 |

- **New players are overrated.** Everyone starts at 1000. Of the players at exactly 1000, 66% were in their first team game in the data since 2026-10-20, against 2% at other ratings from 980 to 1020. They win far less than the average predicts (28 percentage points less in 2v2, 22 in 3v3, 13 in 4v4); players at 980–999 and 1001–1020 win about as often as predicted. Counting 1000 as 750 (2v2), 775 (3v3) or 825 (4v4) fits best; 800 for all does as well.
- **They are in only about 2% of matches.** Without those matches, all the formulas together gain 69 ± 12, 95 ± 17 and 65 ± 19: about 2% of what the average gains over no ratings.
- **The mix within a team hardly matters.** The best player counts slightly more in recent 4v4 (28% against 22% for the worst), but this is gone in the older matches, and in older 2v2 the weaker player counts slightly more.
- **Rating gaps mean more than Elo's formula says**, by a factor of about 1.6 in 2v2, 2.0 in 3v3 and 1.9 in 4v4. The effect also shrinks at very high and very low levels.
- **More right guesses:** with all formulas together, 59.6% instead of 59.2% (2v2), 62.2% instead of 61.9% (3v3) and 60.5% instead of 60.3% (4v4) in the recent matches.

## A practical formula
Take each team's average, counting a rating of exactly 1000 as 800, and

$$P(A) = \frac{1}{1 + 10^{(R_B - R_A) / D}}, \quad D \approx 240 \text{ (2v2)}, \; 200 \text{ (3v3)}, \; 210 \text{ (4v4)}$$

(The fits also have a small constant: team 0 in the data wins slightly under half of the matches.)

## How the game updates ratings
Worked out by `replay.py` from every rating change since 2026-10-20 (`extract.sql`: 1.6M 1v1 and 0.8M team games). The rules below explain more than 99% of the changes to within two points, and to within one point 99% in 1v1 and 96% in team games.

- **Elo with K = 32 and a scale of 400.** For team games, a player's expected result compares the opponents' average with **70% their own rating and 30% their team's average**.
- **One rating for all team sizes**, changed by games of any length.
- **New players change faster:** K starts at about 96 and falls evenly to 32 over their first 20 games.

In 1v1 this is about right: players about 134 ahead are expected to win 68% and win 70%. In team games it underrates the better team. For teams 100–200 ahead on average (131 in the mean), leaving out changes with a higher K:

| | 2v2 | 3v3 | 4v4 |
| --- | --- | --- | --- |
| Expected to win | 68% | 68% | 68% |
| Win | 76% | 80% | 78% |
| Average change for a win / loss | +10.2 / −21.5 | +10.2 / −21.4 | +10.1 / −21.4 |
| Average change per game (0 if the expectation were right) | +2.7 | +3.8 | +3.3 |

## Would another rule predict better?
`replay.py` replays the team games since 2026-10-20 with the same rule and other values for K, the scale and the mix (the team average's share in a player's own side; officially 30%). Players start at their first official rating. With the official values it ends up 1.5 points from the real ratings (median, last two weeks), and predicts as well as they do. Values chosen on 2026-11-10 to 12-12, judged on 12-13 to 12-27 (110k matches), in 1e-5 log-loss against the official rule; a refitted slope per team size makes the comparison one of information, not units:

| Best values | All | 2v2 | 3v3 | 4v4 |
| --- | --- | --- | --- | --- |
| Real official ratings | +8 ± 9 | +8 ± 12 | 0 ± 20 | +13 ± 7 |
| Scale only: 600 | −153 ± 13 | −170 ± 19 | −142 ± 32 | −141 ± 20 |
| Mix only: 100% team average | −558 ± 48 | −543 ± 64 | −652 ± 115 | −530 ± 75 |
| K only: 16 | −646 ± 38 | −424 ± 77 | −716 ± 84 | −860 ± 38 |
| **All three: K 24, scale 250, 100% team average** | **−1150 ± 42** | **−1058 ± 50** | **−1342 ± 99** | **−1159 ± 56** |

- **Team ratings do change too much per game.** Halving K alone predicts clearly better.
- **Comparing team against team predicts better** than the 70/30 mix. All players of a team then gain or lose the same.
- **The scale matters least,** and its best value depends on the others. K 16 with 150 or 200 is as good as K 24 with 250.
- **Limits:** two months from the official ratings, not a system run from the start. It judges prediction only: weighing a player's own rating may be there for other reasons, such as friends of very different levels playing together. New players' tripled K was kept in all of these.

## What it means
The official ratings' limit is what they say about each player, not how they are added up. The shadow ratings in that pilot, started from official ratings, gained about 1,200 to 1,600 over the official average, on a similar but not identical set of matches: several times more than any formula here. Things to try with the same matches: the players' number of earlier games, their 1v1 ratings, and recent form.
