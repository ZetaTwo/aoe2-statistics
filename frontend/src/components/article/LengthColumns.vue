<script setup lang="ts">
// Two groups' losses by the minute the game ended in, as shares of all their games.
import { computed, ref } from 'vue'

import { useWidth } from '@/useWidth'

const props = defineProps<{ first: number[]; second: number[]; names: [string, string] }>()

const HEIGHT = 240
const TOP = 18
const BOTTOM = 204
const LEFT = 38
const { element, width } = useWidth()

const top = computed(() => Math.ceil(Math.max(...props.first, ...props.second) * 20) / 20)
const slot = computed(() => (width.value - LEFT) / props.first.length)
const bar = computed(() => Math.min(10, (slot.value - 4) / 2))
const y = (v: number) => BOTTOM - (v / top.value) * (BOTTOM - TOP)
const ticks = computed(() => Array.from({ length: Math.round(top.value * 20) + 1 }, (_, i) => i / 20))
const percent = (v: number) => `${(v * 100).toFixed(1)}%`
function column(minute: number, side: 0 | 1, value: number) {
  const left = LEFT + slot.value * (minute + 0.5) + (side ? 1 : -1 - bar.value)
  const height = BOTTOM - y(value)
  const r = Math.min(4, height, bar.value / 2)
  return `M${left},${BOTTOM}v${r - height}q0,${-r} ${r},${-r}h${bar.value - 2 * r}q${r},0 ${r},${r}v${height - r}Z`
}
const hovered = ref<number>()
</script>

<template>
  <div>
    <p class="legend">
      <span><i class="a"></i>{{ names[0] }}</span>
      <span><i class="b"></i>{{ names[1] }}</span>
    </p>
    <div ref="element" class="plot">
      <svg :width="width" :height="HEIGHT" role="img" :aria-label="`Losses by game length: ${names.join(' and ')}`" @pointerleave="hovered = undefined">
        <g class="axis">
          <template v-for="t in ticks" :key="t">
            <line :x1="LEFT" :x2="width" :y1="y(t)" :y2="y(t)" />
            <text :x="LEFT - 6" :y="y(t)" text-anchor="end" dominant-baseline="central">{{ Math.round(t * 100) }}%</text>
          </template>
          <text v-for="m in [0, 5, 10, 15, 20, 25]" :key="m" :x="LEFT + slot * m" :y="BOTTOM + 16">{{ m }}</text>
          <text :x="width" :y="HEIGHT - 4" text-anchor="end">Game length, in-game minutes</text>
        </g>
        <g v-for="(_, m) in first" :key="m" @pointerenter="hovered = m">
          <rect :x="LEFT + slot * m" :y="TOP" :width="slot" :height="BOTTOM - TOP" :class="['hit', { on: hovered === m }]" />
          <path class="a" :d="column(m, 0, first[m])" />
          <path class="b" :d="column(m, 1, second[m])" />
        </g>
      </svg>
      <div v-if="hovered !== undefined" class="tip" :style="{ left: `${Math.min(LEFT + slot * (hovered + 1), width - 190)}px`, top: '30px' }">
        Lost after {{ hovered }}–{{ hovered + 1 }} min<br />
        <i class="a"></i><strong>{{ percent(first[hovered]) }}</strong> {{ names[0] }}<br />
        <i class="b"></i><strong>{{ percent(second[hovered]) }}</strong> {{ names[1] }}
      </div>
    </div>
  </div>
</template>

<style scoped>
.plot {
  position: relative;
}
svg {
  display: block;
  font-size: 12px;
}
.axis line {
  stroke: var(--grid);
}
.axis text {
  fill: var(--text-secondary);
}
.hit {
  fill: transparent;
}
.hit.on {
  fill: var(--hover);
}
.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 0 16px;
  font-size: 0.85rem;
}
i {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 2px;
  margin-right: 6px;
}
path.a {
  fill: var(--above);
}
path.b {
  fill: var(--below);
}
i.a {
  background: var(--above);
}
i.b {
  background: var(--below);
}
</style>
