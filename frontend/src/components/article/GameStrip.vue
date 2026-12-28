<script setup lang="ts">
// One player's games in order, by length on a log scale, won and lost apart, with the rule's limits.
import { computed, ref } from 'vue'

import { drops, type Example } from '@/drops'
import { useWidth } from '@/useWidth'

const props = defineProps<{ player: Example; label: string }>()

const HEIGHT = 190
const TOP = 8
const BOTTOM = 166
const LEFT = 54
const [MIN, MAX] = [0.08, 90]
const { element, width } = useWidth()

const right = computed(() => width.value - 8)
const x = (i: number) => LEFT + 8 + (i / (props.player.minutes.length - 1)) * (right.value - LEFT - 16)
const y = (m: number) =>
  BOTTOM - (Math.log(Math.min(Math.max(m, MIN), MAX) / MIN) / Math.log(MAX / MIN)) * (BOTTOM - TOP)
const time = (m: number) => (m < 1 ? `${Math.round(m * 60)} s` : `${m < 10 ? Number(m.toFixed(1)) : Math.round(m)} min`)

const dots = computed(() =>
  props.player.minutes
    .map((m, i) => ({ i, m, won: props.player.won[i] === 1, x: x(i), y: y(m) }))
    .sort((a, b) => Number(b.won) - Number(a.won))
)
const near = ref<(typeof dots.value)[number]>()
function find(e: PointerEvent) {
  const box = (e.currentTarget as SVGElement).getBoundingClientRect()
  const [px, py] = [e.clientX - box.left, e.clientY - box.top]
  const far = (d: { x: number; y: number }) => (d.x - px) ** 2 + (d.y - py) ** 2
  const best = dots.value.reduce((a, b) => (far(b) < far(a) ? b : a))
  near.value = far(best) < 24 ** 2 ? best : undefined
}
</script>

<template>
  <div ref="element" class="strip">
    <svg :width="width" :height="HEIGHT" role="img" :aria-label="label" @pointermove="find" @pointerleave="near = undefined">
      <g class="axis">
        <template v-for="m in [10 / 60, 1, 7, 20, 60]" :key="m">
          <line :x1="LEFT" :x2="right" :y1="y(m)" :y2="y(m)" :class="{ limit: drops.limits.includes(m * 60) }" />
          <text :x="LEFT - 6" :y="y(m)" text-anchor="end" dominant-baseline="central">{{ time(m) }}</text>
        </template>
        <text :x="LEFT + 4" :y="HEIGHT - 6">First game</text>
        <text :x="right" :y="HEIGHT - 6" text-anchor="end">Last game</text>
      </g>
      <circle
        v-for="d in dots"
        :key="d.i"
        :cx="d.x"
        :cy="d.y"
        :r="near?.i === d.i ? 6 : 4"
        :class="d.won ? 'won' : 'lost'"
      />
    </svg>
    <div v-if="near" class="tip" :style="{ left: `${Math.min(near.x, width - 130)}px`, top: `${near.y + 10}px` }">
      <strong>{{ near.won ? 'Won' : 'Lost' }} after {{ time(near.m) }}</strong><br />Game {{ near.i + 1 }}
    </div>
  </div>
</template>

<style scoped>
.strip {
  position: relative;
}
svg {
  display: block;
  font-size: 12px;
}
.axis line {
  stroke: var(--grid);
}
.axis line.limit {
  stroke: var(--text-secondary);
  stroke-width: 1.5;
  stroke-dasharray: 6 4;
}
.axis text {
  fill: var(--text-secondary);
}
circle {
  stroke: var(--surface);
  stroke-width: 1;
}
.won {
  fill: var(--above);
}
.lost {
  fill: var(--below);
}
</style>
