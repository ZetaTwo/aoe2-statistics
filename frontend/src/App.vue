<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue'

import RaceChart from '@/components/RaceChart.vue'
import raw from '@/data/arabia-1v1.json'
import { type Dataset, MIN_GAMES, monthLabel, monthRows, summary } from '@/stats'

const data: Dataset = raw
const facts = summary(data)
const last = data.months.length - 1

const month = ref(last)
const speed = ref(1)
const playing = ref(false)
const reducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false

/** One month per second at 1×; the move takes most of it, then the month holds briefly. */
const stepMs = computed(() => 1000 / speed.value)
const duration = computed(() => (reducedMotion ? 0 : stepMs.value * 0.8))

let timer = 0
function tick() {
  if (month.value >= last) return stop()
  month.value += 1
  timer = window.setTimeout(tick, stepMs.value)
}
function play() {
  if (month.value >= last) month.value = 0
  playing.value = true
  timer = window.setTimeout(tick, stepMs.value)
}
function stop() {
  playing.value = false
  clearTimeout(timer)
}
onBeforeUnmount(stop)

const rows = computed(() => monthRows(data, month.value))
const count = (n: number) => n.toLocaleString('en-GB')
</script>

<template>
  <main>
    <h1>Civ win rates on ranked 1v1 Arabia, by month</h1>
    <p>
      A proof of concept of what our Age of Empires II match collection can show: every civ's win rate in
      ranked 1v1 Random Map games on Arabia, month by month, from {{ monthLabel(facts.firstMonth) }} to
      {{ monthLabel(facts.lastMonth) }}. Press play to watch the civs rise and fall, or drag the slider to
      a month. Hover a bar for its numbers.
    </p>
    <p>
      The data is {{ count(facts.matches) }} matches, exported on {{ data.exportedAt }}. Mirror matches
      (both players on the same civ) are left out, since they are always one win and one loss. The matches
      come from players' recent match histories as the game's API serves them, so they are a sample of
      the games played, not all of them, and the sample is much thinner in older months: about
      {{ count(facts.early.perMonth) }} matches a month in {{ facts.early.year }}, against
      {{ count(facts.late.perMonth) }} in {{ facts.late.year }}. With few games a win rate is mostly
      noise, so civs with fewer than {{ MIN_GAMES }} games in a month are faded. The axis covers every
      month at once, so it stays put while the bars move.
    </p>

    <div class="controls">
      <button type="button" @click="playing ? stop() : play()">{{ playing ? 'Pause' : 'Play' }}</button>
      <label class="slider">
        <span class="month">{{ monthLabel(data.months[month]) }}</span>
        <input
          v-model.number="month"
          type="range"
          min="0"
          :max="last"
          aria-label="Month"
          @input="stop"
        />
      </label>
      <label>
        Speed
        <select v-model.number="speed">
          <option :value="0.5">0.5×</option>
          <option :value="1">1×</option>
          <option :value="2">2×</option>
          <option :value="4">4×</option>
        </select>
      </label>
    </div>
    <p class="legend">
      <span class="swatch above"></span> won more than half their games
      <span class="swatch below"></span> won fewer than half
      <span class="swatch above faded"></span> fewer than {{ MIN_GAMES }} games that month
    </p>

    <RaceChart :data="data" :month="month" :duration="duration" />

    <details>
      <summary>{{ monthLabel(data.months[month]) }} as a table</summary>
      <table>
        <thead>
          <tr><th>Civ</th><th>Win rate</th><th>Games</th><th>Wins</th></tr>
        </thead>
        <tbody>
          <tr v-for="r in rows" :key="r.civ" :class="{ thin: r.thin }">
            <td>{{ r.civ }}</td>
            <td>{{ (r.rate * 100).toFixed(1) }}%</td>
            <td>{{ count(r.games) }}</td>
            <td>{{ count(r.wins) }}</td>
          </tr>
        </tbody>
      </table>
    </details>
  </main>
</template>

<style scoped>
main {
  max-width: 760px;
  margin: 0 auto;
  padding: 24px 16px 48px;
}
h1 {
  font-size: 1.5rem;
  margin: 0 0 12px;
}
p {
  color: var(--text-secondary);
  margin: 0 0 12px;
}
.controls {
  display: flex;
  align-items: center;
  gap: 16px;
  margin: 20px 0 8px;
  flex-wrap: wrap;
}
.controls button {
  min-width: 72px;
  padding: 6px 12px;
  font: inherit;
}
.slider {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 260px;
}
.slider input {
  flex: 1;
}
.month {
  font-weight: 600;
  min-width: 9.5em;
  font-variant-numeric: tabular-nums;
}
.legend {
  font-size: 0.85rem;
}
.swatch {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 2px;
  margin: 0 4px 0 8px;
}
.swatch:first-child {
  margin-left: 0;
}
.swatch.above {
  background: var(--above);
}
.swatch.below {
  background: var(--below);
}
.swatch.faded {
  opacity: 0.35;
}
details {
  margin-top: 16px;
}
table {
  border-collapse: collapse;
  margin-top: 8px;
  font-variant-numeric: tabular-nums;
}
th,
td {
  text-align: right;
  padding: 2px 12px;
}
th:first-child,
td:first-child {
  text-align: left;
}
tr.thin td {
  color: var(--text-secondary);
}
</style>
