<script setup lang="ts">
import { computed, ref } from 'vue'

import ArticleFigure from '@/components/article/ArticleFigure.vue'
import FavouriteCalculator from '@/components/article/FavouriteCalculator.vue'
import LineChart from '@/components/article/LineChart.vue'
import ShareBars from '@/components/article/ShareBars.vue'
import SizePicker from '@/components/article/SizePicker.vue'
import TeX from '@/components/article/TeX.vue'
import { gain, type Measure, NEWCOMER, newcomers, SCALE, teams, type TeamSize } from '@/ratings'

const SIZES: TeamSize[] = [2, 3, 4]
const percent = (v: number) => `${Math.round(v * 100)}%`

const measures: [Measure, string][] = [
  ['average', 'Average'],
  ['lean', 'Leaning average'],
  ['ranks', 'Weight by rank'],
  ['spread', 'With the spread'],
  ['curve', 'Curved ratings'],
  ['best', 'Best player only'],
  ['worst', 'Worst player only']
]
const tex = {
  average: String.raw`S = \bar r = \frac{1}{n} \sum_{i=1}^{n} r_i`,
  lean: String.raw`S = \frac{1}{\alpha} \ln\!\left( \frac{1}{n} \sum_{i=1}^{n} e^{\alpha r_i} \right)`,
  ranks: String.raw`S = \sum_{i=1}^{n} w_i\, r_{(i)}, \qquad r_{(1)} \ge r_{(2)} \ge \dots`,
  spread: String.raw`S = \bar r + c \cdot \frac{1}{n} \sum_{i=1}^{n} (r_i - \bar r)^2`,
  curve: String.raw`S = \frac{1}{n} \sum_{i=1}^{n} f(r_i)`,
  one: String.raw`S = \max_i r_i \qquad \text{or} \qquad S = \min_i r_i`,
  chance: String.raw`p = \frac{1}{1 + e^{-(b + w\,(S_A - S_B))}}`,
  loss: String.raw`L = -\frac{1}{N} \sum_{\text{games}} \bigl( y \ln p + (1 - y) \ln(1 - p) \bigr)`,
  gain: String.raw`\text{help} = \frac{L_\text{no ratings} - L_\text{measure}}{L_\text{no ratings} - L_\text{average}}`,
  newcomer: String.raw`r_i' = \begin{cases} ${NEWCOMER} & \text{if } r_i = 1000 \\ r_i & \text{otherwise} \end{cases}`,
  elo: String.raw`P(A) = \frac{1}{1 + 10^{(\bar r_B - \bar r_A)/400}}`,
  ours: String.raw`P(A) = \frac{1}{1 + 10^{(\bar r_B' - \bar r_A')/D}},\; D = \begin{cases} ${SCALE[2]} & \text{2v2} \\ ${SCALE[3]} & \text{3v3} \\ ${SCALE[4]} & \text{4v4} \end{cases}`
}

const measureSize = ref<TeamSize>(4)
const gains = computed(() => measures.map(([key, label]) => ({ label, value: gain(measureSize.value, key) })))

const newSize = ref<TeamSize>(2)
const fresh = computed(() => {
  const n = newcomers[newSize.value]
  return [
    { label: 'By the averages', value: n.average },
    { label: 'Counted as 800', value: n.corrected },
    { label: 'Really won', value: n.won }
  ]
})

const leadSize = ref<TeamSize>(4)
const rows = computed(() => teams[leadSize.value])
const column = (i: number) => rows.value.map((r) => r[i])
</script>

<template>
  <article>
    <h1>Which team is the favourite?</h1>
    <p>
      To say how strong a team is, the obvious way is to average its players' ratings. That is simple, but is it a good
      measure? Two 1200s and a 1500 with a 900 have the same average, and may not be equally strong. We looked at what
      else could be used, and tested it on hundreds of thousands of ranked team games.
    </p>

    <h2>What are the alternatives?</h2>
    <p>
      A measure turns the ratings of a team's players into one number, its strength <TeX tex="S" />. For the average, that is:
    </p>
    <TeX block :tex="tex.average" :where="[['r_i', 'the rating of player i'], ['n', 'the number of players in the team']]" />
    <p>We also tried:</p>
    <ul>
      <li><strong>Leaning average:</strong> pulled towards the best or the worst player, by as much as fits best.
        <TeX block :tex="tex.lean" :where="[['\\alpha', 'above 0 leans towards the best player, below 0 towards the worst']]" />
      </li>
      <li><strong>Weight by rank:</strong> the best player, the second best and so on each count a different amount.
        <TeX block :tex="tex.ranks" :where="[['r_{(i)}', 'the rating of the i-th best player'], ['w_i', 'how much that player counts']]" />
      </li>
      <li><strong>With the spread:</strong> the average, plus a bonus or penalty for uneven teams.
        <TeX block :tex="tex.spread" :where="[['c', 'above 0 is a bonus, below 0 a penalty']]" />
      </li>
      <li><strong>Curved ratings:</strong> 100 points can matter more at one level than at another.
        <TeX block :tex="tex.curve" :where="[['f', 'a line that can bend at six ratings']]" />
      </li>
      <li><strong>One player only:</strong> the best or the worst, as the two extremes.
        <TeX block :tex="tex.one" />
      </li>
    </ul>

    <h2>The average is hard to beat</h2>
    <p>
      A good measure predicts who wins. So we turned the difference in strength between the teams into a chance
      <TeX tex="p" /> that team A wins:
    </p>
    <TeX block :tex="tex.chance" :where="[['b,\\, w', 'fitted for each measure and team size, together with its own numbers above']]" />
    <p>Then we measured how far that was from what happened in later games (the log-loss, lower is better):</p>
    <TeX block :tex="tex.loss" :where="[['y', '1 if team A won, 0 if not'], ['N', 'the number of games']]" />
    <p>
      The chart compares how much each measure lowers it. No ratings means the same <TeX tex="p" /> for every game.
    </p>
    <TeX block :tex="tex.gain" />
    <ArticleFigure
      title="How much each measure helps to predict the winner, against the average"
      :head="['Measure', ...SIZES.map((s) => `${s}v${s}`)]"
      :rows="measures.map(([key, label]) => [label, ...SIZES.map((s) => `${(gain(s, key) * 100).toFixed(1)}%`)])"
    >
      <SizePicker v-model="measureSize" :sizes="SIZES" />
      <ShareBars :rows="gains" />
      <template #note>
        On games from 13 to 27 December 2026. Each measure was fitted on earlier games.
      </template>
    </ArticleFigure>
    <p>
      The alternatives that use every player end up within 2% of the average. So how the ratings are spread within a team
      hardly matters: a 1500 and a 900 are worth about as much as two 1200s. Looking at one player only throws away 40 to
      75% of what the ratings tell.
    </p>
    <p>The average does have two weak spots, though, and both can be fixed.</p>

    <h2>Weak spot 1: new players</h2>
    <p>
      Everyone starts at 1000, and most new players aren't that good yet. Of the players at exactly 1000, two in three were
      in their first team game in our data. Teams with one win far less than their average suggests, most of all in 2v2.
    </p>
    <ArticleFigure
      title="Win rate of teams with a player at exactly 1000"
      :head="['Size', 'By the averages', 'Counted as 800', 'Really won', 'Teams']"
      :rows="SIZES.map((s) => [`${s}v${s}`, percent(newcomers[s].average), percent(newcomers[s].corrected), percent(newcomers[s].won), newcomers[s].teams.toLocaleString('en-GB')])"
    >
      <SizePicker v-model="newSize" :sizes="SIZES" />
      <ShareBars :rows="fresh" />
      <template #note>Games where only one team has such a player: about 2% of all.</template>
    </ArticleFigure>
    <p>Counting such a player as 800 fixes most of it. No other single correction we tried helped more.</p>
    <TeX block :tex="tex.newcomer" />

    <h2>Weak spot 2: what a lead is worth</h2>
    <p>
      An average still has to be turned into a chance of winning. The usual Elo formula, made for one player against
      another, thinks too little of the better team. In a 4v4, being 100
      points ahead on average wins about 75% of games, not the 64% the formula gives.
    </p>
    <TeX block :tex="tex.elo" />
    <p>A smaller number than 400 makes the same lead worth more. These fit best, with new players counted as above:</p>
    <TeX block :tex="tex.ours" :where="[[`\\bar r'`, 'the average of a team, with 1000 counted as 800']]" />
    <ArticleFigure
      title="How often the team ahead wins"
      :head="['Points ahead', 'Really won', 'Our formula', 'Usual Elo formula', 'Matches']"
      :rows="rows.map((r) => [Math.round(r[0]), percent(r[1]), percent(r[2]), percent(r[3]), r[4].toLocaleString('en-GB')])"
    >
      <SizePicker v-model="leadSize" :sizes="SIZES" />
      <LineChart
        :label="`Win rate of the team ahead in ${leadSize}v${leadSize}: real, by our formula and by Elo's`"
        :x="column(0)"
        x-label="Points ahead on average"
        :x-ticks="[0, 50, 100, 150, 200]"
        :x-name="(x) => `${Math.round(x)} points ahead`"
        :series="[
          { name: 'Really won', values: column(1) },
          { name: 'Our formula', values: column(2) },
          { name: 'Usual Elo formula', values: column(3) }
        ]"
        :y-ticks="[0.5, 0.6, 0.7, 0.8, 0.9]"
        :format="percent"
      />
      <template #note>Games of at least five minutes since 20 October 2026.</template>
    </ArticleFigure>

    <h2>Try it</h2>
    <ArticleFigure title="Who is the favourite?"><FavouriteCalculator /></ArticleFigure>

    <h2>What this can't tell</h2>
    <ul>
      <li><strong>Who wins a close game.</strong> Matchmaking makes teams even, so the favourite only wins about 60% of all games.</li>
      <li><strong>Who plays together.</strong> Friends on voice chat may do better than their ratings; our data doesn't show who they are.</li>
      <li><strong>Everything about a player.</strong> The limit is what the ratings know, not how you add them up.</li>
    </ul>
    <p>
      The game itself uses a different mix: see <RouterLink to="/ratings/changes">how your rating changes after a game</RouterLink>.
    </p>
  </article>
</template>
