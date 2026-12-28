<script setup lang="ts">
import { computed, ref } from 'vue'

import ArticleFigure from '@/components/article/ArticleFigure.vue'
import LineChart from '@/components/article/LineChart.vue'
import RatingCalculator from '@/components/article/RatingCalculator.vue'
import RuleHistory from '@/components/article/RuleHistory.vue'
import ShareBars from '@/components/article/ShareBars.vue'
import SizePicker from '@/components/article/SizePicker.vue'
import { changes, otherRules, type Size } from '@/ratings'

const percent = (v: number) => `${Math.round(v * 100)}%`
const signed = (v: number) => (v < 0 ? '−' : '+') + Math.abs(v).toFixed(1)
const size = ref<Size>(3)
const rows = computed(() => changes[size.value])
const column = (i: number) => rows.value.map((r) => r[i])

const rules = [
  { label: 'Wider scale', value: otherRules.scale / otherRules.all },
  { label: 'Team average only', value: otherRules.team / otherRules.all },
  { label: 'Half the change', value: otherRules.k / otherRules.all },
  { label: 'All three, tuned', value: 1 }
]
</script>

<template>
  <article>
    <h1>How your rating changes after a game</h1>
    <p>
      Win, and you gain points; lose, and you drop some. But how many, and why did your teammate get more? We worked out the
      rule from the rating changes in millions of ranked Random Map games. For players past their first 20 games, it gives
      almost every 1v1 change exactly, and 98% of team game changes to within a point.
    </p>

    <h2>The rule</h2>
    <p>
      It is the Elo system from chess. Before a game, the ratings say how likely you are to win. The less expected your
      result, the more your rating moves, by up to 32 points. Between equal players, it is 16 either way.
    </p>
    <ul>
      <li><strong>In team games, you are measured mostly by yourself.</strong> Your side counts as 70% your own rating and 30% your team's average, against the average of your opponents. So teammates get different changes.</li>
      <li><strong>All team sizes share one rating.</strong> A 2v2 moves the same number as a 4v4.</li>
      <li><strong>New players move faster.</strong> The first game counts three times as much, falling evenly to normal after 20 games.</li>
      <li><strong>Length doesn't matter.</strong> Losing in ten seconds costs the same as losing in an hour.</li>
    </ul>
    <ArticleFigure title="Work out your change"><RatingCalculator /></ArticleFigure>

    <h2>Why does it work like this?</h2>
    <p>
      1v1 is simple: there is one opponent to compare you with. In a team game, who should count? The game has answered that
      in at least five ways. Here is one match under each: a 2000 and a 1000 beat two 1500s.
    </p>
    <ArticleFigure title="Points for the same match, under each rule">
      <RuleHistory />
      <template #note>
        Always with changes of up to 32 points. The first three rules are from the game's announcements and
        <a href="https://www.twestaoe.net/tools/elocalculator">T-West's calculator</a>, the last two from our data, which
        starts in October 2026.
      </template>
    </ArticleFigure>
    <p>Each announced change fixed a problem with the rule before it:</p>
    <ul>
      <li><strong>The best opponent</strong> decided too much. Here the winners gain 32 points together and the losers only lose 4, so points appear from nothing. <a href="https://www.ageofempires.com/news/rankedtg-update-5-2021/">It was replaced in May 2021.</a></li>
      <li><strong>Team against team</strong> gave everyone on a team the same. But strong players who often teamed up with weaker ones could push their rating too high. <a href="https://www.ageofempires.com/news/updates-to-ranked-team-game-elo-calculation/">It was replaced in July 2022</a>, and inflated ratings were lowered.</li>
      <li><strong>You against the opponents</strong> stopped that: the 2000 now gains little from a win they were expected to get.</li>
    </ul>
    <p>
      Since then the team has come back in, first a little and then more. We found no announcement of either step. The last
      one shows clearly in the data: it came on 3 November 2026, around 23:00 UTC.
      That same day, Age of Empires IV
      <a href="https://www.ageofempires.com/news/age-of-empires-iv-update-17-0/">announced a change</a> to how its hidden
      ratings move after team games. Perhaps the two games share a rating system and changed together, but that is only our
      guess.
    </p>

    <h2>Is it fair?</h2>
    <p>
      The rule is fair if players win as often as it expects. In 1v1 they nearly do. In team games, the better team wins
      clearly more often than expected.
    </p>
    <ArticleFigure
      title="How often the side ahead wins"
      :head="['Points ahead', 'Expected by the game', 'Really won', 'Average change per game', 'Player-games']"
      :rows="rows.map((r) => [Math.round(r[0]), percent(r[1]), percent(r[2]), signed(r[3]), r[4].toLocaleString('en-GB')])"
    >
      <SizePicker v-model="size" :sizes="[1, 2, 3, 4]" />
      <LineChart
        :label="`Win rate of the side ahead in ${size}v${size}, real and expected by the game`"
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
      team as a whole is much better. The game treats a team 100 points ahead like one player 100 points ahead.
    </p>
    <p>
      So the favourites gain points they shouldn't. Teams 100 to 200 points ahead win 76% of 2v2s, 80% of 3v3s and 78% of
      4v4s, where the game expects 68%. Their players gain about 3 points per game on average, when it should be 0.
    </p>

    <h2>Would another rule be better?</h2>
    <p>
      We replayed the team games since 4 November with other rules, chose the best on the first weeks, and checked how well
      each predicted the last two. Three changes helped:
    </p>
    <ArticleFigure
      title="Better predictions than today's rule, as a share of the best rule's gain"
      :head="['Change', 'Share of the gain']"
      :rows="rules.map((r) => [r.label, percent(r.value)])"
    >
      <ShareBars :rows="rules" />
      <template #note>
        Wider scale: 600 instead of 400. Team average only: 100% instead of 30%. Half the change: up to 16 points instead of
        32. All three: up to 24 points, a scale of 250 and team averages only. The best scale depends on the other two.
      </template>
    </ArticleFigure>
    <ul>
      <li><strong>Smaller steps.</strong> One game says little about your level, so team ratings now jump around too much.</li>
      <li><strong>Team against team.</strong> Everyone on a team would then gain or lose the same.</li>
    </ul>
    <p>
      But prediction isn't everything. Team averages only is the rule from 2021 that the game dropped, because it could
      be exploited. Our replay covers less than two months and only looks at predictions, so it can't show that problem.
      Smaller steps don't have that history, and gain the most of the three.
    </p>
    <p>
      Next: <RouterLink to="/ratings/teams">which team is the favourite?</RouterLink>
    </p>
  </article>
</template>
