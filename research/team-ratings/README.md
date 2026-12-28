# Chronological Shadow-Rating Design for AoE2 Team Games

## Objective
Empirically determine how individual player skills combine into team strength across 2v2, 3v3, and 4v4 formats using ~2.5M chronological matches per format (over a 6-year span), without relying on AoE2's official team Elo, except as a baseline to compare with.

**Status:** pilot done on 2026-12-28, see [section 6](#6-pilot-results). The full run waits for the match id scan (about the end of March 2027): until then, matches before 2026-10-20 are only a sample.

---

## 1. Per-Player State
For every player $i$ encountered in the chronological match log, maintain:
- **`r[i]`**: Current shadow rating (initialized to `1000.0`, kept strictly positive)
- **`n[i]`**: Total prior shadow games played (initialized to `0`)
- **`last_ts[i]`**: Timestamp of the player's previous match (for inactivity detection)

---

## 2. The Three Core Equations (Per Match)

Process matches strictly in chronological order. For a match between Team A and Team B (each of size $k$):

### A. Combining Rule (Team Strength via Log-Sum-Exp Mean)
Aggregate individual shadow ratings into a single team rating using a tunable parameter $\alpha$, per 1000 rating points:

$$R_{\text{team}} = \frac{1000}{\alpha} \ln \left( \frac{1}{k} \sum_{i=1}^{k} e^{\alpha r_i / 1000} \right)$$

- **$\alpha = 0$** (the limit): Arithmetic average (standard AoE2 baseline)
- **$\alpha > 0$**: Carry-dominated (approaches `MAX` as $\alpha \to \infty$)
- **$\alpha < 0$**: Weakest-link dominated (approaches `MIN` as $\alpha \to -\infty$)

Not a power mean: only differences between Elo ratings mean anything, and a power mean's result depends on where ratings start (1000). For small $\alpha$ the team gains about $\alpha/2000$ times the variance of its ratings; near a rating $r$, a power mean with exponent $p$ is like $\alpha = 1000 (p - 1)/r$.

### B. Prediction Rule (Pre-Match Win Probability)
Compute the expected win probability for Team A using the standard Elo logistic curve:

$$E_A = \frac{1}{1 + 10^{(R_B - R_A) / 400}}$$

Given actual outcome $S_A \in \{1, 0\}$ (1 if Team A won, 0 if Team B won), compute the match **log-loss**:

$$\text{loss} = -\big[ S_A \ln(E_A) + (1 - S_A) \ln(1 - E_A) \big]$$

### C. Update Rule (Individual Shadow Ratings)
Adjust each player's rating using a **per-player K-factor** $K_i$ so newcomers and returning players calibrate faster without destabilizing veterans:

$$r_i \leftarrow r_i + K_i \cdot (S_A - E_A) \quad \text{(for Team A)}$$
$$r_j \leftarrow r_j + K_j \cdot ((1 - S_A) - (1 - E_A)) \quad \text{(for Team B)}$$

Run two versions of the update from the start: **equal** as above, and **weighted**, where each player's step is multiplied by $k \, \frac{\partial R_{\text{team}}}{\partial r_i}$ (which averages 1 over the team). With equal steps, the update contradicts the prediction unless $\alpha = 0$, which biases the result towards 0.

---

## 3. Handling Calibration, Turnover & Skill Drift

- **Placement K-Decay:** Use a higher $K_i$ for a player's first ~10 games, decaying smoothly to a steady-state $K_{\text{base}}$:
  $$K_i = K_{\text{base}} + K_{\text{extra}} \cdot e^{-n_i / \tau}$$
  *($K_{\text{extra}} = \frac{5}{3} K_{\text{base}}$, so it scales along; $\tau = 6$)*
- **Inactivity Bump:** If `current_ts - last_ts[i]` exceeds a threshold (e.g., 60–90 days), temporarily increase $K_i$ for the next 3–5 games to account for rust or improvement during the break. Only for the full run: in sampled months, missing matches look like breaks.
- **State Updates:** After computing the prediction and rating updates, increment `n[i] += 1` and set `last_ts[i] = current_ts` for all players in the match.

---

## 4. Evaluation & Parameter Search

- **No global burn-in:** Players enter and leave continuously over 6 years, so update ratings on **every** match.
- **Per-match log-loss filtering:**
  - *Primary metric:* Accumulate log-loss only on matches where **every player in the lobby** has $n_i \ge 10$ prior shadow games.
  - *Sanity check:* Also track total log-loss across *all* matches to ensure the placement $K$-decay improves newcomer calibration.
- **Matches used:** at least five in-game minutes long (1.7× real time on Normal speed; the initial pilot snapshot on disk used 300 real seconds = 8.5 in-game minutes), two full teams, one winner, all ratings known.
- **Grid Search:** Run the full chronological replay separately for 2v2, 3v3, and 4v4 over a grid of:
  - $\alpha$ from $-6$ to $8$ (`pilot.py` prints it as `alpha*1000`)
  - Steady-state $K_{\text{base}}$ from `6` to `256`
  - equal and weighted updates
- **Variant:** one shared rating per player across the formats.
- **Validation:** choose settings on the earlier matches and judge them on the most recent ones. Compare settings match by match, with standard errors by day.
- **Baseline:** the average of the official ratings before the match. Scale both ratings to predict best on the tuning matches first (an intercept and a slope), so that the comparison is about their information, not their units.
- **Simulation:** also replay the real schedule with made-up results of a known $\alpha$, to see whether the method finds it.
- **Output:** Plot out-of-sample log-loss vs. $\alpha$ for each format to find the optimal aggregation curve.

---

## 5. Planned Follow-Up Layers (After Baseline)
Once the optimal $(\alpha, K_{\text{base}})$ baseline is established:
1. Control for **premade stacks / team familiarity** (to separate voice-chat synergy from Elo variance). Left out for now; there is no data on parties, so they'd have to be guessed from who often plays together. It is the main other explanation for a positive $\alpha$.
2. Slice results by **map type** (open vs. closed), **rating bracket**, and **year/era**.
3. Compare against a **Glicko / TrueSkill** variance-tracking update rule.

---

## 6. Pilot Results

`extract.sql` gets the matches, `pilot.py` replays them. Tuned on 2026-11-10 to 12-12, validated on 12-13 to 12-27. All log-losses are on the validation matches; lower is better, and 0.693 is a coin toss.

**Starting everyone at 1000 doesn't work on this data.** Matchmaking has already balanced the teams by official rating, so results say little about a player's level, and ratings from scratch stay mostly noise. The same happens with simulated results, so it is the data, not the code.

| Log-loss | 2v2 | 3v3 | 4v4 |
| --- | --- | --- | --- |
| No ratings | 0.6912 | 0.6913 | 0.6929 |
| Shadow from 1000, since 2026-10-20 | 0.6863 | 0.6867 | 0.6844 |
| Official ratings, averaged | 0.6600 | 0.6368 | 0.6541 |
| **Shadow from the first official rating, since 2026-10-20** | **0.6463** | **0.6252** | **0.6384** |

The last row starts each player at 1000 + 2 × (official − 1000), at their first match in the data, and updates only from results. (Shadow rows at $\alpha = 0$.) Replaying from 2020 instead has more matches to validate on, so compare it only with its own official row:

| Log-loss, since 2020 (sampled) | 2v2 | 3v3 | 4v4 |
| --- | --- | --- | --- |
| Shadow from 1000, per format | 0.6773 | 0.6708 | 0.6746 |
| Shadow from 1000, shared across formats | 0.6677 | 0.6505 | 0.6606 |
| Shadow from the first official rating, per format | 0.6650 | 0.6560 | 0.6625 |
| Official ratings, averaged | 0.6605 | 0.6406 | 0.6544 |

**Ratings combine almost as an average, leaning slightly to the best player.** In every run that predicts reasonably well, $\alpha$ comes out at 0 to 1, mostly 0.5: two teammates 200 points above and below their average are worth about 10 to 20 points more than two equal ones. Clearly carried ($\alpha = 4$) and weakest-link ($-2$) teams both predict worse.

| Best $\alpha$ against the average, 1e-5 log-loss ± standard error | 2v2 | 3v3 | 4v4 |
| --- | --- | --- | --- |
| From official, since 2026-10-20, equal | −11 ± 7 | −17 ± 19 | −10 ± 29 |
| From official, since 2026-10-20, weighted | −26 ± 13 | +410 ± 119 | −22 ± 19 |
| From official, since 2020, equal | −26 ± 6 | −21 ± 16 | −8 ± 14 |
| From official, since 2020, weighted | −52 ± 7 | 0 ± 24 | −199 ± 59 |
| From 1000, since 2020, shared, equal | −16 ± 8 | −19 ± 12 | −26 ± 9 |

So the gain over the average is tiny. It is clear in some runs since 2020 (2v2, and 4v4 with the weighted update), but within about two standard errors in those since 2026-10-20, and never clear in 3v3. (Each row compares the best settings, so $K$ can differ too: it does for the 410 and the 199.) Simulated results show that the method works when players start at official ratings: made with $\alpha = 0$ it finds 0, and with 2 the weighted update finds 2, while the equal one finds 1 in 2v2 and 3v3.

**For the full run:** the open question is whether complete histories fix the start from 1000. If not, start from official ratings, or from 1v1 ratings, which don't depend on teammates. The shared rating did much better than one per format from 1000, so give it equal weight.
