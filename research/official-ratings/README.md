# Predicting Team Games from Official Ratings Alone

## Question
Given only the players' official team ratings before a match, does any way of combining them predict the winner better than the average (or sum) of each team? Unlike [the team ratings pilot](../team-ratings/README.md), nothing is replayed, so gaps in the match history don't matter much.

The site has two articles on this, `/ratings/changes` and `/ratings/teams`. `article.py` and `steady.py` export their data; the gains of the rules, from the tables below, are in `frontend/src/ratings.ts`.

## Method
`aggregate.py`, on ranked 2v2, 3v3 and 4v4 of at least five in-game minutes (1.7× real time on Normal speed; from `changes.parquet` since 2026-10-20, and `../team-ratings/extract.sql` earlier). Each formula gives a logistic regression's win probability, fitted on earlier matches and judged by log-loss on later ones:

- **Recent:** fitted on 2026-10-20 to 12-12, judged on 12-13 to 12-27 (65k, 30k and 62k matches).
- **Older:** fitted on 2023-01-01 to 2026-06-30, judged on 2026-07-01 to 10-19 (194k, 139k and 183k matches).

A flexible model (gradient-boosted trees on every player's rating) estimates how much there is to find at all.

## Results
**The average is hard to beat, except for new players.** Change in log-loss against the average, in 1e-5, ± standard error by day (lower is better; "no ratings" shows what the average itself is worth):

| Recent | 2v2 | 3v3 | 4v4 |
| --- | --- | --- | --- |
| No ratings | +2668 ± 120 | +4570 ± 199 | +3519 ± 103 |
| Best player only | +1178 ± 58 | +2430 ± 142 | +1808 ± 98 |
| Worst player only | +1044 ± 60 | +2330 ± 137 | +2582 ± 100 |
| Log-sum-exp mean, best alpha | +16 ± 8 | −1 ± 10 | −44 ± 14 |
| A weight per rank in the team | 0 ± 3 | −3 ± 2 | −37 ± 11 |
| Average and variance | +1 ± 2 | −2 ± 3 | −46 ± 15 |
| Sum of any curve of the ratings | −37 ± 9 | −33 ± 19 | −27 ± 13 |
| Average, its effect varying with level and spread | −23 ± 8 | −44 ± 17 | −35 ± 11 |
| **Average, with a correction for players at exactly 1000** | **−284 ± 29** | **−218 ± 30** | **−48 ± 12** |
| All of these | −354 ± 30 | −315 ± 32 | −122 ± 21 |
| Flexible model | −335 ± 19 | −105 ± 23 | −80 ± 19 |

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
Worked out by `replay.py` from every rating change since 2026-10-20 (`extract.sql`: 1.6M 1v1 and 0.8M team games). How exactly the rules below give the changes is under "What the rules miss".

- **Elo with K = 32 and a scale of 400.** For team games, a player's expected result compares the opponents' average with **70% their own rating and 30% their team's average**.
- **One rating for all team sizes**, changed by games of any length.
- **New players change faster:** K starts at about 96 and falls evenly to 32 over their first 20 games.

**The team rule changed on 3 November 2026, around 23:00 UTC.** Before that, the team's average counted for about 10% instead of 30%. The 30% rule gives about 70% of 4v4 changes exactly before that, and 91% since. `replay.py` and the figures below therefore start on 2026-11-04.

**Official announcements.** They confirm the order of T-West's three rules (below), and why they were replaced:

- Until [May 2021](https://www.ageofempires.com/news/rankedtg-update-5-2021/): own rating against the best opponent. Teams with a wide spread got far too many or too few points.
- From then: average against average, the same change for the whole team. High-rated players who teamed up with low-rated ones could inflate their rating.
- From [July 2022](https://www.ageofempires.com/news/updates-to-ranked-team-game-elo-calculation/): own rating against the opponents' average, with a one-time correction of the inflated ratings.

So the rule that predicts best below, 100% team average, is one the game has dropped. The replay only measures prediction and can't show that inflation.

We found no announcement of the 10% or the 30% team share for AoE II. But [AoE IV's update 17.0](https://www.ageofempires.com/news/age-of-empires-iv-update-17-0/) changed how its hidden team ratings are adjusted, and was posted on 3 November 2026 at 15:00 site time, which is 23:00 UTC if that is Pacific time. That is the hour of the change here, so the games may share this system; it is not confirmed. That note describes changes no longer being split evenly within a team, and faster moves for players who often queue together. Whether players queued together isn't in our data, and could be part of what the rules miss.

**What the rules miss.** Compared to the exact point, for players with at least 21 earlier games in the data:

- **1v1: 99.97% exact**, counting that a rating can't fall below 0. The remaining misses are nearly all new players. Their change is close to the normal change, rounded to whole points first, times 3 falling to 1.1; that gives 75% of theirs exactly, against 41% without the first rounding. It is also larger when the ratings are further apart, for a reason we don't know.
- **Team games: 90–91% exact** since the change, and 98–99% to within one point. Rounding the averages down gives 91–92%. The rest are at most two points off, more often for players far from their team's average. The same own rating, team total, opponents' total and result gave different changes in 7–9% of repeated cases, so the game uses something more than these.

**Against [T-West's calculator](https://www.twestaoe.net/tools/elocalculator).** It has the same K, scale and rounding, and three team rules the game has used: own rating against the best opponent, average against average, and own rating against the opponents' average. None is today's: over the whole period they give 8%, 29% and 57% of 4v4 changes exactly (the 70/30 rule: 88%). The third, its current one, is close to the rule before 3 November (about 80% exact; with 10% team average, 91%).

In 1v1 this is about right: players about 134 ahead are expected to win 68% and win 70%. In team games it underrates the better team. For teams 100–200 ahead on average (131 in the mean), leaving out changes with a higher K:

| | 2v2 | 3v3 | 4v4 |
| --- | --- | --- | --- |
| Expected to win | 68% | 68% | 68% |
| Win | 76% | 80% | 78% |
| Average change for a win / loss | +10.2 / −21.5 | +10.2 / −21.4 | +10.1 / −21.4 |
| Average change per game (0 if the expectation were right) | +2.6 | +3.7 | +3.2 |

## Would another rule predict better?
`replay.py` replays the team games since 2026-11-04 with the same rule and other values for K, the scale and the mix (the team average's share in a player's own side; officially 30%). Players start at their first official rating. With the official values it ends up 1.4 points from the real ratings (median, last two weeks), and predicts as well as they do. Values chosen on 2026-11-10 to 12-12, judged on 12-13 to 12-27 (107k matches of at least five in-game minutes), in 1e-5 log-loss against the official rule; a refitted slope per team size makes the comparison one of information, not units:

| Best values | All | 2v2 | 3v3 | 4v4 |
| --- | --- | --- | --- | --- |
| Real official ratings | −4 ± 7 | −4 ± 10 | −24 ± 19 | +4 ± 8 |
| Scale only: 600 | −140 ± 13 | −172 ± 20 | −114 ± 26 | −117 ± 21 |
| Mix only: 100% team average | −467 ± 45 | −495 ± 70 | −531 ± 95 | −406 ± 73 |
| K only: 16 | −565 ± 43 | −363 ± 89 | −572 ± 100 | −788 ± 46 |
| **All three: K 24, scale 250, 100% team average** | **−1011 ± 42** | **−957 ± 52** | **−1165 ± 85** | **−997 ± 58** |

- **Team ratings do change too much per game.** Halving K alone predicts clearly better.
- **Comparing team against team predicts better** than the 70/30 mix. All players of a team then gain or lose the same.
- **The scale matters least,** and its best value depends on the others. K 16 with 150 or 200 is as good as K 24 with 250.
- **Limits:** under two months from the official ratings, not a system run from the start. It judges prediction only, and the game dropped 100% team average for another reason (above). New players' tripled K was kept in all of these.

## Where would ratings settle?
`steady.py` estimates the spread of team ratings once each team rule has run long enough, in two ways:

- **Simulated:** 4,800 made-up players in endless 2v2, 3v3 and 4v4, mixed as in the data and matched by rating as closely. Their skills have the shape of the real ratings, and a spread chosen so that the 10% rule gives the real spread just before it was replaced (31.5k players with at least 10 team games in the two weeks before 2026-11-03 23:00). Starts 20% too narrow and too wide end within 1% of each other.
- **From real matches:** the factor on all ratings at which a rule would stop changing their variance, given the real matches and results before the change (449k player-games).

| Rule | Spread, simulated | 10% / 90% / 99% of players below | Against the 10% rule | The same, from real matches |
| --- | --- | --- | --- | --- |
| Real, before the change | 288 | 720 / 1463 / 1791 | | |
| Own rating against opponents' average | 277 | 734 / 1448 / 1758 | 0.96 | 0.97 |
| 10% team average | 289 (fitted) | 719 / 1463 / 1790 | 1 | 1 |
| 30% team average | 317 | 682 / 1501 / 1859 | 1.10 | 1.08 |
| Team average | 557 | 381 / 1836 / 2533 | 1.93 | 1.81 |

- **Why fit to the 10% rule:** on the matches before the change, its factor is 1.02, so ratings had about settled under it. (Own rating: 0.99, too close to tell apart. The 30% rule: 1.10.)
- **The 30% rule works slowly.** The spread of such regular players went from 288 to 296 by 2026-12-27. Other causes aren't ruled out.
- **Own rating against the best opponent never settles:** it adds points whenever a team's players differ.
- **Limits:** the average is held at the real one; there are no new or leaving players, and nobody picks teammates to gain points. Skills are assumed to add up as an average, equally in all sizes. It gives the distribution, not where a given player would be.

## What it means
The official ratings' limit is what they say about each player, not how they are added up. The shadow ratings in that pilot, started from official ratings, gained about 1,200 to 1,600 over the official average, on a similar but not identical set of matches: several times more than any formula here. Things to try with the same matches: the players' number of earlier games, their 1v1 ratings, and recent form.
