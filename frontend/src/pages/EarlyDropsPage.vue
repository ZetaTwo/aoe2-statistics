<script setup lang="ts">
import { computed, ref } from 'vue'

import ArticleFigure from '@/components/article/ArticleFigure.vue'
import ArticleHeading from '@/components/article/ArticleHeading.vue'
import DropCalculator from '@/components/article/DropCalculator.vue'
import GameStrip from '@/components/article/GameStrip.vue'
import LengthColumns from '@/components/article/LengthColumns.vue'
import ShareBars from '@/components/article/ShareBars.vue'
import TeX from '@/components/article/TeX.vue'
import { chanceIfHonest, drops, type Example, judge } from '@/drops'

const count = (n: number) => n.toLocaleString('en-GB')
const percent = (v: number, digits = 0) => `${(v * 100).toFixed(digits)}%`
const { ordinary, suspected, strong } = drops.players
const everyone = ordinary + suspected + strong

const about: Record<string, { title: string; text: string }> = {
  ordinary: { title: 'An ordinary player', text: 'Wins and losses are mixed, and quick losses are rare. The very short wins are opponents leaving.' },
  early: {
    title: 'A player who often loses early',
    text: 'Many losses, but spread out between 10 and 25 minutes, where a lost early fight can end a game. This is not dropping.'
  },
  strong: {
    title: 'A strong case',
    text: 'A band of losses within a few seconds of the start, all through the period. The other games are mostly wins.'
  }
}
const lost = (e: Example, under: number) => e.minutes.filter((m, i) => !e.won[i] && m < under).length

const { sweep } = drops
const limit = ref(sweep.limits.indexOf(420))
const rate = ref<keyof typeof sweep.found>('0.2')
const time = (s: number) => (s < 60 ? `${s} seconds` : s === 60 ? '1 minute' : `${s / 60} minutes`)
const found = computed(() => sweep.drops.map((label, i) => ({ label, value: sweep.found[rate.value][i][limit.value] })))

const [[a1, b1], [a7, b7]] = drops.honest
const tex = {
  usual: String.raw`\text{win rate} = \frac{\text{won}}{\text{won} + \text{lost}} \quad \text{(under 5 min)}`,
  share: String.raw`\text{early losses} = \frac{k}{n} = \frac{\text{lost under the limit}}{\text{all games}}`,
  added: String.raw`k' = \text{Bin}(k,\; 1 - 2d) + \text{Bin}(n, d)`,
  found: String.raw`\text{found} = \text{share of players with } k' \ge c`,
  varies: String.raw`q \sim \text{Beta}(a, b), \qquad K \sim \text{Bin}(n, q)`,
  tail: String.raw`P(K \ge k) = \sum_{i=k}^{n} \binom{n}{i} \frac{\text{B}(i + a,\; n - i + b)}{\text{B}(a, b)}`,
  fitted: String.raw`\begin{aligned} &\text{1 minute:} && a = ${a1.toFixed(2)} && b = ${b1.toFixed(1)} \\ &\text{7 minutes:} && a = ${a7.toFixed(2)} && b = ${b7.toFixed(1)} \end{aligned}`,
  both: String.raw`p = \min\bigl(1,\; 2 \min(P_1,\, P_7)\bigr)`,
  verdict: String.raw`\begin{aligned} &p < 0.01 && \text{suspected} \\ &p < 0.00001 && \text{strong case} \end{aligned}`
}
/** A worked example. */
const example = { games: 100, lost: [4, 12] }
const each = example.lost.map((k, i) => chanceIfHonest(example.games, k, drops.honest[i][0], drops.honest[i][1]))
const worked = String.raw`p = 2 \min(${each.map((p) => p.toFixed(5)).join(',\\; ')}) \approx ${judge(example.games, example.lost).chance.toFixed(5)}`

const chances = ['More than 10%', '1–10%', '0.1–1%', '0.001–0.1%', 'Under 0.001%']
const later = drops.later.map((r, i) => ({ label: chances[i], value: r.again, detail: `${count(r.players)} players` }))
</script>

<template>
  <article>
    <h1>Who keeps leaving games early?</h1>
    <p>
      Some players leave ranked games on purpose, right at the start. Some don't like the map or the civs; others want a
      lower rating and weaker opponents. Either way, someone waited in a queue for nothing, and the player who left ends up
      rated below their real level. Can match results alone show who does this?
    </p>
    <p>
      We looked at {{ count(everyone) }} players with at least 50 ranked 1v1 games between 20 October and 27 December 2026.
      {{ count(strong) }} of them, or {{ percent(strong / everyone, 1) }}, lose early so often that chance is no explanation.
      All game lengths here are <strong>in-game time</strong> (which runs at 1.7× real time on Normal speed) — or
      <a href="#calculator">jump straight to the calculator</a>.
    </p>

    <ArticleHeading id="examples">What it looks like</ArticleHeading>
    <p>
      Here are three real players, unnamed. Each dot is a game: the higher, the longer it lasted on the in-game clock.
    </p>
    <p class="key"><i class="won"></i>Won <i class="lost"></i>Lost <span>Dashed lines: 1 and 7 minutes</span></p>
    <ArticleFigure v-for="e in drops.examples" :key="e.kind" :title="about[e.kind].title">
      <GameStrip :player="e" :label="`${about[e.kind].title}: ${e.minutes.length} games by length`" />
      <template #note>
        {{ about[e.kind].text }} Games lost in under 1 minute: {{ lost(e, 1) }} of
        {{ e.minutes.length }}. In under 7: {{ lost(e, 7) }}.
      </template>
    </ArticleFigure>

    <ArticleHeading id="first-minute">Most of it happens in the first minute</ArticleHeading>
    <p>
      The strong cases lose {{ percent(drops.lengths.strong[0]) }} of all their games in under an in-game minute. For ordinary
      players it is {{ percent(drops.lengths.ordinary[0], 1) }}. The gap is gone after about 15 minutes. Of the
      longer games, the strong cases even lose fewer: they are often the better player.
    </p>
    <ArticleFigure
      title="Games lost, by in-game length, as a share of all games"
      :head="['In-game minutes', 'Ordinary players', 'Strong cases']"
      :rows="drops.lengths.ordinary.map((v, m) => [`${m}–${m + 1}`, percent(v, 1), percent(drops.lengths.strong[m], 1)])"
    >
      <LengthColumns :first="drops.lengths.ordinary" :second="drops.lengths.strong" :names="['Ordinary players', 'Strong cases']" />
      <template #note>
        Strong cases were chosen by their losses in the first seven minutes, so having more losses there is expected — having
        nearly all of them in the first minute is not. Games of 30 minutes or longer are left out of the chart, though the
        shares are out of all games.
      </template>
    </ArticleFigure>

    <ArticleHeading id="win-rate">Why not just look at the win rate?</ArticleHeading>
    <p>
      Many sites show a player's win rate in games under five minutes. That has two problems. Most players have only a
      few such games, so losing all of them can be bad luck. And someone who knows about the five minutes can wait for six.
    </p>
    <TeX block :tex="tex.usual" />
    <p>So we count early losses as a share of <em>all</em> games instead:</p>
    <TeX block :tex="tex.share" />
    <p>
      The limit is a trade-off: a longer one is harder to
      wait out, but lets in more honest losses, which hide the drops. Try it on made-up droppers:
    </p>
    <ArticleFigure
      title="Droppers found, by when they leave"
      :head="['Limit', ...sweep.drops]"
      :rows="sweep.limits.map((s, i) => [time(s), ...sweep.found[rate].map((f) => percent(f[i]))])"
    >
      <div class="controls">
        <label class="limit">
          <span>Count losses under <strong>{{ time(sweep.limits[limit]) }}</strong></span>
          <input v-model.number="limit" type="range" min="0" :max="sweep.limits.length - 1" :aria-valuetext="time(sweep.limits[limit])" />
        </label>
        <label>
          They drop
          <select v-model="rate">
            <option value="0.05">5% of games</option>
            <option value="0.1">10% of games</option>
            <option value="0.2">20% of games</option>
          </select>
        </label>
      </div>
      <ShareBars :rows="found" />
      <template #note>
        Simulated: drops added to {{ sweep.games }} games of each of {{ count(sweep.players) }} real players who rarely lose
        early. Testing one limit on its own, the cutoff (here {{ sweep.cutoffs[limit] }} early losses) is set so that at most
        1% of them are flagged with no drops added; our two-limit rule below splits that 1% budget across both limits (0.5% each).
      </template>
    </ArticleFigure>
    <p>
      In the simulation, Elo keeps each player's overall win rate near 50%: honest players lose roughly half their games, so
      dropping a share <TeX tex="d" /> of all games replaces about <TeX tex="2d" /> of their other losses. When the whole drop
      window falls before the limit:
    </p>
    <TeX
      block
      :tex="tex.added"
      :where="[
        ['k,\\, k\'', 'early losses before and after adding drops (when a limit cuts through a drop window, only the share before the limit is added)'],
        ['d', 'the share of all games they drop: 5%, 10% or 20%'],
        ['n', `the number of games: ${sweep.games}`],
        ['\\text{Bin}(n, d)', 'how many of n games it happens in, if each has the chance d']
      ]"
    />
    <TeX block :tex="tex.found" :where="[['c', 'the cutoff']]" />
    <p>
      We use two limits: 1 minute, best for those who leave at once, and 7 minutes, for those who wait past five.
      Someone who waits longer still isn't found, but then each drop costs them more time.
    </p>

    <ArticleHeading id="threshold">How many is too many?</ArticleHeading>
    <p>
      Honest players lose some games early too, and some do so more than others. So we give each honest player their own
      chance <TeX tex="q" /> of losing a game early, and let it vary between players:
    </p>
    <TeX
      block
      :tex="tex.varies"
      :where="[
        ['q', 'the chance that a game is an early loss, for one player'],
        ['a,\\, b', 'how that chance varies between honest players'],
        ['K,\\, n', 'a player\'s early losses out of n games']
      ]"
    />
    <p>The chance that an honest player has <TeX tex="k" /> early losses or more is then:</p>
    <TeX block :tex="tex.tail" :where="[['\\text{B}', 'the beta function']]" />
    <p>
      We fitted <TeX tex="a" /> and <TeX tex="b" /> to players who rarely lose within two in-game minutes. To avoid
      circularity, we selected those players using every other game, and fitted <TeX tex="a" /> and <TeX tex="b" /> on the
      games in between:
    </p>
    <TeX block :tex="tex.fitted" />
    <p>
      That means <TeX :tex="String.raw`a / (a + b) = ${percent(a1 / (a1 + b1), 1).replace('%', '\\%')}`" /> of an average honest
      player's games are lost in under a minute, and {{ percent(a7 / (a7 + b7), 1) }} in under seven. We take the less likely
      of the two results, and double it because there were two chances to be unlucky:
    </p>
    <TeX block :tex="tex.both" :where="[['P_1,\\, P_7', 'the chance above for each limit']]" />
    <TeX block :tex="tex.verdict" />
    <p>
      For example, take {{ example.games }} games with {{ example.lost[0] }} losses in under 1 in-game minute and
      {{ example.lost[1] }} in under 7:
    </p>
    <TeX block :tex="worked" />
    <p>
      Four losses in under a minute would pass on its own, but 12 in under seven puts <TeX tex="p" /> below <TeX tex="0.01" />,
      so this player is <strong>suspected</strong>.
    </p>

    <ArticleHeading id="calculator">Try it</ArticleHeading>
    <p>
      A player is <strong>suspected</strong> if fewer than 1
      in 100 honest players would lose this many games this early, and a <strong>strong case</strong> below 1 in 100,000.
    </p>
    <ArticleFigure title="Judge a player">
      <DropCalculator />
    </ArticleFigure>

    <ArticleHeading id="repeat">Do they keep doing it?</ArticleHeading>
    <p>
      If this were bad luck, it would not last. So we judged players on their games up to 22 November, then judged them
      again on later games only. Nearly all strong cases were suspected again, and milder ones less often.
    </p>
    <ArticleFigure
      title="Players suspected in later games, by how likely their first result was if honest"
      :head="['Chance if honest (first period)', 'Players', 'Suspected in later games', 'Later win rate in 15+ min games']"
      :rows="drops.later.map((r, i) => [chances[i], count(r.players), percent(r.again), percent(r.longWon)])"
    >
      <ShareBars :rows="later" />
    </ArticleFigure>
    <p>
      The strong cases also won {{ percent(drops.later[4].longWon) }} of their later games that lasted 15 minutes or more.
      Ordinary players won {{ percent(drops.later[0].longWon) }}. Leaving early keeps their rating down, so the opponents
      they do play are often too weak.
    </p>

    <ArticleHeading id="limits">What this can't tell</ArticleHeading>
    <ul>
      <li><strong>Why a player left.</strong> Crashes and bad connections count too. This is a reason to look closer, not proof.</li>
      <li><strong>Mild cases for sure.</strong> With thousands of players checked, some honest ones will be suspected.</li>
      <li><strong>Drops after seven in-game minutes.</strong> They look too much like ordinary early losses.</li>
    </ul>
    <p>
      Next: why leaving after ten seconds lowers a rating just as much as losing after an hour — see
      <RouterLink to="/ratings/changes">how your rating changes after a game</RouterLink>.
    </p>
  </article>
</template>

<style scoped>
.key {
  font-size: 0.85rem;
}
.key span {
  margin-left: 12px;
}
i {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  margin-right: 6px;
}
i.won {
  background: var(--above);
}
i.lost {
  background: var(--below);
  margin-left: 12px;
}
.controls {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  gap: 12px 24px;
  margin-bottom: 12px;
  font-size: 0.9rem;
}
.controls select {
  font: inherit;
}
.limit {
  display: grid;
  gap: 4px;
  flex: 1;
  min-width: 240px;
}
</style>
