<script setup lang="ts">
import { computed, ref } from 'vue'

import ArticleFigure from '@/components/article/ArticleFigure.vue'
import ArticleHeading from '@/components/article/ArticleHeading.vue'
import LineChart from '@/components/article/LineChart.vue'
import RatingCalculator from '@/components/article/RatingCalculator.vue'
import RuleHistory from '@/components/article/RuleHistory.vue'
import ShareBars from '@/components/article/ShareBars.vue'
import SizePicker from '@/components/article/SizePicker.vue'
import TeX from '@/components/article/TeX.vue'
import { BAND, changes, K, NEW_GAMES, otherRules, steady, type Size } from '@/ratings'

const percent = (v: number) => `${Math.round(v * 100)}%`
const signed = (v: number) => (v < 0 ? '−' : '+') + Math.abs(v).toFixed(1)
const size = ref<Size>(3)
const rows = computed(() => changes[size.value])
const column = (i: number) => rows.value.map((r) => r[i])

const bands = steady[0].shares.map((_, i) => (i + 0.5) * BAND)

const tex = {
  change: String.raw`\Delta = K\,(W - E), \qquad E = \frac{1}{1 + 10^{(O - S)/400}}`,
  side: String.raw`S = 0.7\,r + 0.3\,\bar r, \qquad O = \bar o`,
  newcomer: String.raw`K = ${K}\left(1 + 2\max\!\left(0,\; 1 - \frac{n}{${NEW_GAMES}}\right)\right)`,
  fair: String.raw`\overline{\Delta} = ${K}\,(\overline{W} - \overline{E})`,
  replay: String.raw`\begin{aligned} \Delta &= K\,(W - E), \quad E = \frac{1}{1 + 10^{(\bar o - S)/D}} \\ S &= (1 - m)\,r + m\,\bar r \end{aligned}`,
  chance: String.raw`p = \frac{1}{1 + e^{-(b + w\,(\bar r_1 - \bar r_2))}}`,
  loss: String.raw`L = -\frac{1}{N} \sum_{\text{games}} \bigl( y \ln p + (1 - y) \ln(1 - p) \bigr)`,
  share: String.raw`\text{share of the gain} = \frac{L_\text{today} - L_\text{rule}}{L_\text{today} - L_\text{best}}`
}

const rules = [
  { label: 'Wider scale', value: otherRules.scale / otherRules.all },
  { label: 'Team against team', value: otherRules.team / otherRules.all },
  { label: 'Smaller steps', value: otherRules.k / otherRules.all },
  { label: 'All three, tuned', value: 1 }
]
</script>

<template>
  <article>
    <h1>How your rating changes after a game</h1>
    <p>
      Win, and you gain points; lose, and you drop some. But how many, and why did your teammate get more? We worked out the
      rule from the rating changes in millions of ranked Random Map games. For players past their first 20 games, it gives
      almost every 1v1 change exactly, and 98% of team game changes to within a point —
      <a href="#calculator">work out your own change below</a>.
    </p>

    <ArticleHeading id="rule">The rule</ArticleHeading>
    <p>
      It is the Elo system from chess. Before a game, the ratings say how likely you are to win. The less expected your
      result, the more your rating moves, by up to 32 points. Between equal players, it is 16 either way.
    </p>
    <TeX
      block
      :tex="tex.change"
      :where="[
        ['\\Delta', 'the change in your rating, rounded to whole points'],
        ['K', `the most it can change: ${K}, or more for new players`],
        ['W', '1 if you win, 0 if you lose'],
        ['E', 'how likely the game thinks you are to win'],
        ['S,\\, O', 'your effective rating and the opponents\' rating']
      ]"
    />
    <p>In 1v1, <TeX tex="S" /> and <TeX tex="O" /> are simply the two players' ratings. The rest works like this:</p>
    <ul>
      <li><strong>In team games, you are measured mostly by yourself.</strong> Your effective rating <TeX tex="S" /> is 70% your own rating and 30% your team's average, compared against the average of your opponents. So teammates get different changes.
        <TeX block :tex="tex.side" :where="[['r', 'your own rating'], ['\\bar r', 'the average of your team, with you in it'], ['\\bar o', 'the average of the opponents']]" />
      </li>
      <li><strong>All team sizes share one rating.</strong> A 2v2 moves the same number as a 4v4.</li>
      <li><strong>New players move faster.</strong> The first game counts three times as much, falling evenly to normal after 20 games.
        <TeX block :tex="tex.newcomer" :where="[['n', 'the games you have played before this one']]" />
        This is close, not exact: new players' real changes are often a few points off.
      </li>
      <li><strong>Length doesn't matter.</strong> Losing after ten in-game seconds costs the same as losing after an hour — which is why <RouterLink to="/early-drops">leaving games early</RouterLink> pushes a rating down.</li>
    </ul>
    <ArticleFigure id="calculator" title="Work out your change"><RatingCalculator /></ArticleFigure>

    <ArticleHeading id="history">Why does it work like this?</ArticleHeading>
    <p>
      1v1 is simple: there is one opponent to compare you with. In a team game, who should count? The game has answered that
      in at least five ways. All use the same equation for the change, with different definitions
      of <TeX tex="S" /> and <TeX tex="O" />. Here is one match under each: an 1800 and a 1200 beat two 1500s.
    </p>
    <ArticleFigure title="Points for the same match, under each rule">
      <RuleHistory />
      <template #note>
        Always with <TeX :tex="`K = ${K}`" />. <TeX tex="\max o" /> is the best opponent's rating. The first three rules are from the game's announcements and
        <a href="https://www.twestaoe.net/tools/elocalculator">T-West's calculator</a>, the last two from our data, which
        starts in October 2026.
      </template>
    </ArticleFigure>
    <p>Each announced change fixed a problem with the rule before it:</p>
    <ul>
      <li><strong>The best opponent</strong> decided too much. Here the winners gain 32 points together and the losers only lose 10, so points appear from nothing. <a href="https://www.ageofempires.com/news/rankedtg-update-5-2021/">It was replaced in May 2021.</a></li>
      <li><strong>Team against team</strong> gave everyone on a team the same. But strong players who often teamed up with weaker ones could push their rating too high. <a href="https://www.ageofempires.com/news/updates-to-ranked-team-game-elo-calculation/">It was replaced in July 2022</a>, and inflated ratings were lowered.</li>
      <li><strong>You against the opponents</strong> stopped that: the 1800 now gains little from a win they were expected to get.</li>
    </ul>
    <p>
      Since then the team has come back in, first a little and then more. We found no announcement of either step. The last
      one shows clearly in the data: it came on 3 November 2026, around 23:00 UTC.
      That same day, Age of Empires IV
      <a href="https://www.ageofempires.com/news/age-of-empires-iv-update-17-0/">announced a change</a> to how its hidden
      ratings move after team games. Perhaps the two games share a rating system and changed together, but that is only our
      guess.
    </p>

    <ArticleHeading id="expected-results">Does it expect the right results?</ArticleHeading>
    <p>
      If the rule is right about who is likely to win, players win as often as it expects. In 1v1 they nearly do. In team games, the better team wins
      clearly more often than expected. The difference decides what a player gains or loses in the long run:
    </p>
    <TeX block :tex="tex.fair" :where="[['\\overline{\\Delta}', 'the average change per game'], ['\\overline{W}', 'the share of games won'], ['\\overline{E}', 'the average of what the game expected']]" />
    <ArticleFigure
      title="How often the higher-rated team (or player) wins"
      :head="['Points ahead', 'Really won', 'Expected by the game', 'Average change per game', 'Player-games']"
      :rows="rows.map((r) => [Math.round(r[0]), percent(r[2]), percent(r[1]), signed(r[3]), r[4].toLocaleString('en-GB')])"
    >
      <SizePicker v-model="size" :sizes="[1, 2, 3, 4]" />
      <LineChart
        :label="`Win rate of the higher-rated team or player in ${size}v${size}, real and expected by the game`"
        :x="column(0)"
        x-label="Points ahead of the opponents, on average"
        :x-ticks="[0, 100, 200, 300]"
        :x-name="(x) => `${Math.round(x)} points ahead`"
        :series="[
          { name: 'Really won', values: column(2) },
          { name: 'Expected by the game', values: column(1) }
        ]"
        :y-ticks="[0.5, 0.6, 0.7, 0.8, 0.9, 1]"
        :format="percent"
      />
      <template #note>Games since 4 November 2026, without the larger changes of new players. The lines end where games get rare.</template>
    </ArticleFigure>
    <p>
      A likely reason is that several players' leads add up. If everyone on your team is a bit better than their opponent, the
      team as a whole is much better. The game treats a team 100 points ahead on average like one player 100 points ahead.
    </p>
    <p>
      So in uneven team games, the favoured team gains points on average and the underdog loses them — pushing consistently
      strong players higher and weak ones lower. Teams 100 to 200 points ahead win 76% of 2v2s, 80% of 3v3s and 78% of
      4v4s, where the game expects 68%. Their players gain about 3 points per game on average, where a
      rule that expects the right results would give 0. For 3v3, that is <TeX :tex="String.raw`${K} \times (0.796 - 0.679) \approx 3.7`" />.
    </p>

    <ArticleHeading id="spread">How far apart would each rule spread players?</ArticleHeading>
    <p>
      A rule also decides how far apart ratings end up. Play long enough under one rule, and the spread settles where the
      pull outwards and the pull back cancel out. We simulated players under four of the five rules until that happened.
      The oldest rule is left out, as it never settles: whenever teammates have different ratings, it adds points from
      nothing, so ratings rise forever.
    </p>
    <ArticleFigure
      title="Team ratings once they settle, under each rule (simulated)"
      :head="['Rule', 'Spread (standard deviation)', 'Lowest 10% below', 'Top 10% above', 'Top 1% above']"
      :rows="steady.map((s) => [s.name, ...s.facts])"
    >
      <LineChart
        label="Simulated distribution of team ratings under four rules, and the real one before 3 November 2026"
        :x="bands"
        x-label="Team rating"
        :x-ticks="[0, 500, 1000, 1500, 2000, 2500, 3000]"
        :x-name="(x) => `Rated ${x - BAND / 2} to ${x + BAND / 2 - 1}`"
        :series="steady.map((s) => ({ name: s.name, values: s.shares, dashed: s.dashed }))"
        :y-ticks="[0, 0.02, 0.04, 0.06, 0.08]"
        :height="400"
        :format="(v) => `${(v * 100).toFixed(v && v < 0.0995 ? 1 : 0)}%`"
      />
      <template #note>
        Share of players in each {{ BAND }}-point band. The dashed line is real: players with at least ten team games in the
        two weeks before the rule changed on 3 November 2026. The simulated players' skills are chosen so that the 10% rule
        gives that same spread, so those two lines match by design. The average is held fixed, and new and leaving players
        are left out.
      </template>
    </ArticleFigure>
    <p>
      The rules that mostly measure you by yourself end up close together. You are judged on your whole lead over the
      opponents, but you are only one part of your team's strength, and that pulls ratings together. Team against team
      doesn't have that pull, and spreads players almost twice as far: the top 1% would start around {{ steady[3].facts[3] }}
      instead of {{ steady[1].facts[3] }}. A second estimate, from real matches instead of simulated ones, agrees: about 1.8
      times the spread of the 10% rule, against 1.9 here.
    </p>
    <p>
      Today's 30% rule should slowly widen ratings by about 10%. Most of that is still to come: matchmaking puts you with and
      against players near your own rating, so each game does little to stretch the whole scale. In the first eight weeks,
      the spread of regular players grew by about 3%, though we can't tell how much of that is due to the rule.
    </p>

    <ArticleHeading id="other-rules">Would another rule be better?</ArticleHeading>
    <p>
      We replayed the team games since 4 November with other rules, chose the best on the first weeks, and checked how well
      each predicted the last two (on games of at least five in-game minutes, at 1.7× Normal speed). The rules have three settings:
    </p>
    <TeX
      block
      :tex="tex.replay"
      :where="[
        ['K', `the size of the steps, now ${K}`],
        ['D', 'the scale: how many points make a side ten times as likely to win as to lose, now 400'],
        ['m', 'how much the team counts, now 0.3']
      ]"
    />
    <p>
      To judge a rule, we turn its ratings into a chance <TeX tex="p" /> that the first team wins, and score it by log-loss — a
      measure that rewards confident right predictions and heavily penalises confident wrong ones (lower is better):
    </p>
    <TeX
      block
      :tex="tex.chance"
      :where="[
        ['\\bar r_1,\\, \\bar r_2', 'the average ratings of the two teams, under the rule being judged'],
        ['b,\\, w', 'fitted on the first weeks, for each rule and team size']
      ]"
    />
    <TeX block :tex="tex.loss" :where="[['y', '1 if the first team won, 0 if not'], ['N', 'the number of games']]" />
    <p>
      Three individual changes helped. The chart shows each one's gain over today's rule, as a share of what tuning all three
      at once achieves:
    </p>
    <TeX block :tex="tex.share" />
    <ArticleFigure
      title="Better predictions than today's rule, as a share of the best rule's gain"
      :head="['Change', 'Share of the gain']"
      :rows="rules.map((r) => [r.label, percent(r.value)])"
    >
      <ShareBars :rows="rules" />
      <template #note>
        Wider scale: <TeX tex="D = 600" />. Team against team: <TeX tex="m = 1" />. Smaller steps: <TeX tex="K = 16" />.
        All three: <TeX tex="K = 24" />, <TeX tex="D = 250" /> and <TeX tex="m = 1" />.
      </template>
    </ArticleFigure>
    <ul>
      <li><strong>Smaller steps (<TeX tex="K = 16" />).</strong> One team game says little about your own level, so with <TeX :tex="`K = ${K}`" /> team ratings jump around too much.</li>
      <li><strong>Team against team (<TeX tex="m = 1" />).</strong> Comparing team averages instead of individual ratings predicts better; everyone on a team then gains or loses the same.</li>
      <li><strong>Wider scale on its own (<TeX tex="D = 600" />).</strong> With <TeX :tex="`K = ${K}`" /> held fixed, widening <TeX tex="D" /> indirectly dampens oversized rating swings; once <TeX tex="K" /> itself is lowered (<TeX tex="K = 24" />), the best scale drops to <TeX tex="D = 250" />, closer to what a team lead is really worth.</li>
    </ul>
    <p>
      But prediction isn't everything. Team against team is the rule from 2021 that the game dropped, because it could
      be exploited. Our replay covers less than two months and only looks at predictions, so it can't show that problem.
      Smaller steps don't have that history, and gain the most of the three.
    </p>
    <p>
      Next: <RouterLink to="/ratings/teams">which team is the favourite?</RouterLink>
    </p>
  </article>
</template>
