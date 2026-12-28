<script setup lang="ts">
import { computed, ref } from 'vue'

import ArticleFigure from '@/components/article/ArticleFigure.vue'
import DropCalculator from '@/components/article/DropCalculator.vue'
import GameStrip from '@/components/article/GameStrip.vue'
import LengthColumns from '@/components/article/LengthColumns.vue'
import ShareBars from '@/components/article/ShareBars.vue'
import { drops, type Example } from '@/drops'

const count = (n: number) => n.toLocaleString('en-GB')
const percent = (v: number, digits = 0) => `${(v * 100).toFixed(digits)}%`
const { ordinary, suspected, strong } = drops.players
const everyone = ordinary + suspected + strong

const about: Record<string, { title: string; text: string }> = {
  ordinary: { title: 'An ordinary player', text: 'Wins and losses are mixed, and quick losses are rare. The very short wins are opponents leaving.' },
  early: {
    title: 'A player who often loses early',
    text: 'Many losses, but spread out between 7 and 15 minutes, where a lost early fight can end a game. This is not dropping.'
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
    </p>

    <h2>What it looks like</h2>
    <p>
      Here are three real players, unnamed. Each dot is a game: the higher, the longer it lasted.
    </p>
    <p class="key"><i class="won"></i>Won <i class="lost"></i>Lost <span>Dashed lines: 1 and 7 minutes</span></p>
    <ArticleFigure v-for="e in drops.examples" :key="e.kind" :title="about[e.kind].title">
      <GameStrip :player="e" :label="`${about[e.kind].title}: ${e.minutes.length} games by length`" />
      <template #note>
        {{ about[e.kind].text }} Games lost in under 1 minute: {{ lost(e, 1) }} of
        {{ e.minutes.length }}. In under 7: {{ lost(e, 7) }}.
      </template>
    </ArticleFigure>

    <h2>Most of it happens in the first minute</h2>
    <p>
      The strong cases lose {{ percent(drops.lengths.strong[0]) }} of all their games in under a minute. For ordinary
      players it is {{ percent(drops.lengths.ordinary[0], 1) }}. The gap is gone after about ten minutes. Of the
      longer games, the strong cases even lose fewer: they are often the better player.
    </p>
    <ArticleFigure
      title="Games lost, by length, as a share of all games"
      :head="['Minutes', 'Ordinary players', 'Strong cases']"
      :rows="drops.lengths.ordinary.map((v, m) => [`${m}–${m + 1}`, percent(v, 1), percent(drops.lengths.strong[m], 1)])"
    >
      <LengthColumns :first="drops.lengths.ordinary" :second="drops.lengths.strong" :names="['Ordinary players', 'Strong cases']" />
      <template #note>
        Strong cases were chosen by their losses in the first seven minutes, so a difference there is expected. Its shape
        is not.
      </template>
    </ArticleFigure>

    <h2>Why not just look at the win rate?</h2>
    <p>
      Many sites show a player's win rate in games under five minutes. That has two problems. Most players have only a
      few such games, so losing all of them can be bad luck. And someone who knows about the five minutes can wait for six.
    </p>
    <p>
      So we count early losses as a share of <em>all</em> games instead. The limit is a trade-off: a longer one is harder to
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
        early. The cutoff, here {{ sweep.cutoffs[limit] }} early losses, is set so that about 1% of them are flagged with no
        drops added.
      </template>
    </ArticleFigure>
    <p>
      We use two limits: 1 minute, best for those who leave at once, and 7 minutes, for those who wait past five.
      Someone who waits longer still isn't found, but then each drop costs them more time.
    </p>

    <h2>Try it</h2>
    <p>
      Honest players lose some games early too, and how many varies. A player is <strong>suspected</strong> if fewer than 1
      in 100 honest players would lose this many games this early, and a <strong>strong case</strong> below 1 in 100,000.
    </p>
    <ArticleFigure title="Judge a player">
      <DropCalculator />
    </ArticleFigure>

    <h2>Do they keep doing it?</h2>
    <p>
      If this were bad luck, it would not last. So we judged players on their games up to 22 November, then judged them
      again on later games only. Nearly all strong cases were suspected again, and milder ones less often.
    </p>
    <ArticleFigure
      title="Suspected again in later games, by how likely the first result was for an honest player"
      :head="['Chance if honest', 'Players', 'Suspected again', 'Later win rate in 15+ min games']"
      :rows="drops.later.map((r, i) => [chances[i], count(r.players), percent(r.again), percent(r.longWon)])"
    >
      <ShareBars :rows="later" />
    </ArticleFigure>
    <p>
      The strong cases also won {{ percent(drops.later[4].longWon) }} of their later games that lasted 15 minutes or more.
      Ordinary players won {{ percent(drops.later[0].longWon) }}. Leaving early keeps their rating down, so the opponents
      they do play are often too weak.
    </p>

    <h2>What this can't tell</h2>
    <ul>
      <li><strong>Why a player left.</strong> Crashes and bad connections count too. This is a reason to look closer, not proof.</li>
      <li><strong>Mild cases for sure.</strong> With thousands of players checked, some honest ones will be suspected.</li>
      <li><strong>Drops after seven minutes.</strong> They look too much like ordinary early losses.</li>
    </ul>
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
