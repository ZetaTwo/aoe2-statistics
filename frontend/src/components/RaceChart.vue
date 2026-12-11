<script setup lang="ts">
// Civ win rates for one month as bars diverging from 50%, best first. Moving to another month
// animates each civ's bar to its new rate and rank. The x axis spans the whole dataset
// (halfRange), so it stays put while the bars move.
import { computed, onBeforeUnmount, ref, watch } from 'vue'

import { type Dataset, halfRange, monthLabel, monthRows, type Row, MIN_GAMES } from '@/stats'

const props = defineProps<{
  data: Dataset
  month: number
  /** How long a move between months animates, in ms; 0 jumps. */
  duration: number
}>()

const WIDTH = 720
const NAME_RIGHT = 104
const PLOT_LEFT = 112
const PLOT_RIGHT = 552
const VALUE_LEFT = 562
const AXIS_HEIGHT = 30
const ROW = 18
const BAR = 12

const half = halfRange(props.data)
const maxRows = Math.max(...props.data.games.map((row) => row.filter((g) => g > 0).length))
const height = AXIS_HEIGHT + maxRows * ROW + 4

const center = (PLOT_LEFT + PLOT_RIGHT) / 2
function x(rate: number): number {
  const clamped = Math.min(Math.max(rate, 0.5 - half), 0.5 + half)
  return center + ((clamped - 0.5) / half) * (PLOT_RIGHT - center)
}

const ticks = computed(() => {
  const span = half * 100
  const step = [1, 2, 5, 10].find((s) => span / s <= 4) ?? 10
  const out: number[] = []
  for (let t = 50 - Math.floor(span / step) * step; t <= 50 + span + 1e-9; t += step) out.push(t)
  return out
})

// What is drawn: each civ's rate, row position and opacity, moved towards the month's targets.
interface Shown {
  row: Row
  rate: number
  y: number
  alpha: number
}
const shown = ref<Shown[]>([])

function targets(month: number): Map<string, { row: Row; y: number }> {
  return new Map(monthRows(props.data, month).map((row, rank) => [row.civ, { row, y: rank * ROW }]))
}

let frame = 0
function animateTo(month: number) {
  cancelAnimationFrame(frame)
  const goal = targets(month)
  const from = new Map(shown.value.map((s) => [s.row.civ, s]))
  const civs = new Set([...from.keys(), ...goal.keys()])
  const tracks = [...civs].map((civ) => {
    const a = from.get(civ)
    const b = goal.get(civ)
    // A civ appearing (a new release) fades in at its place; one leaving fades out at its own.
    const row = b?.row ?? a!.row
    return {
      row,
      rate: [a?.rate ?? b!.row.rate, b?.row.rate ?? a!.rate],
      y: [a?.y ?? b!.y, b?.y ?? a!.y],
      alpha: [a?.alpha ?? 0, b ? 1 : 0]
    }
  })
  const start = performance.now()
  const step = (now: number) => {
    // The first month appears at once; only moves between months animate.
    const t = props.duration > 0 && from.size > 0 ? Math.min((now - start) / props.duration, 1) : 1
    const e = t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2
    const mix = ([p, q]: number[]) => p + (q - p) * e
    shown.value = tracks
      .map((tr) => ({ row: tr.row, rate: mix(tr.rate), y: mix(tr.y), alpha: mix(tr.alpha) }))
      .filter((s) => t < 1 || s.alpha > 0)
    if (t < 1) frame = requestAnimationFrame(step)
  }
  step(start)
}

watch(() => props.month, animateTo, { immediate: true })
onBeforeUnmount(() => cancelAnimationFrame(frame))

/** A bar from 50% to the rate, its far end rounded. */
function barPath(rate: number, y: number): string {
  const c = center
  const end = x(rate)
  const w = Math.abs(end - c)
  if (w < 0.5) return ''
  const r = Math.min(4, w, BAR / 2)
  const top = y + (ROW - BAR) / 2
  const bottom = top + BAR
  const s = end > c ? 1 : -1
  return (
    `M${c},${top}H${end - s * r}Q${end},${top} ${end},${top + r}` +
    `V${bottom - r}Q${end},${bottom} ${end - s * r},${bottom}H${c}Z`
  )
}

const percent = (rate: number) => `${(rate * 100).toFixed(1)}%`
const count = (n: number) => n.toLocaleString('en-GB')

const title = computed(() => monthLabel(props.data.months[props.month]))
</script>

<template>
  <svg
    class="race"
    :viewBox="`0 0 ${WIDTH} ${height}`"
    role="img"
    :aria-label="`Civ win rates on ranked 1v1 Arabia, ${title}`"
  >
    <g class="axis">
      <g v-for="t in ticks" :key="t">
        <line
          :x1="x(t / 100)"
          :x2="x(t / 100)"
          :y1="AXIS_HEIGHT - 6"
          :y2="height"
          :class="{ mid: t === 50 }"
        />
        <text :x="x(t / 100)" :y="AXIS_HEIGHT - 12" text-anchor="middle">{{ t }}%</text>
      </g>
    </g>
    <g :transform="`translate(0, ${AXIS_HEIGHT})`">
      <g
        v-for="s in shown"
        :key="s.row.civ"
        class="civ"
        :class="{ thin: s.row.thin }"
        :transform="`translate(0, ${s.y})`"
        :opacity="s.alpha"
      >
        <title>
          {{ s.row.civ }}, {{ title }}: won {{ percent(s.row.rate) }} of {{ count(s.row.games) }} games{{
            s.row.thin ? ` (fewer than ${MIN_GAMES}: mostly noise)` : ''
          }}
        </title>
        <rect class="hit" :x="0" :y="0" :width="WIDTH" :height="ROW" />
        <text class="name" :x="NAME_RIGHT" :y="ROW / 2" text-anchor="end" dominant-baseline="central">
          {{ s.row.civ }}
        </text>
        <path :d="barPath(s.rate, 0)" :class="s.rate >= 0.5 ? 'above' : 'below'" />
        <text class="value" :x="VALUE_LEFT" :y="ROW / 2" dominant-baseline="central">
          {{ percent(s.rate) }}<tspan class="games"> · {{ count(s.row.games) }} games</tspan>
        </text>
      </g>
    </g>
  </svg>
</template>

<style scoped>
.race {
  width: 100%;
  height: auto;
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}
.axis line {
  stroke: var(--grid);
  stroke-width: 1;
}
.axis line.mid {
  stroke: var(--text-secondary);
}
.axis text {
  fill: var(--text-secondary);
}
.name {
  fill: var(--text-primary);
}
.value {
  fill: var(--text-primary);
}
.games {
  fill: var(--text-secondary);
}
.above {
  fill: var(--above);
}
.below {
  fill: var(--below);
}
.thin path {
  opacity: 0.35;
}
.thin .name,
.thin .value {
  fill: var(--text-secondary);
}
.hit {
  fill: transparent;
}
.civ:hover .hit {
  fill: var(--hover);
}
</style>
