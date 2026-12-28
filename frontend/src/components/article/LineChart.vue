<script setup lang="ts">
// Lines over a shared x axis, with a readout of every line at the nearest x. Colours follow the order.
import { computed, ref } from 'vue'

import { useWidth } from '@/useWidth'

const props = defineProps<{
  label: string
  x: number[]
  xLabel: string
  xTicks: number[]
  xName: (x: number) => string
  series: { name: string; values: number[] }[]
  yTicks: number[]
  format: (y: number) => string
}>()

const HEIGHT = 270
const TOP = 10
const BOTTOM = 228
const LEFT = 44
const COLOURS = ['var(--above)', 'var(--second)', 'var(--third)']
const { element, width } = useWidth()

const max = computed(() => Math.max(...props.x, ...props.xTicks))
const px = (v: number) => LEFT + (v / max.value) * (width.value - LEFT - 12)
const py = (v: number) => {
  const [low, high] = [props.yTicks[0], props.yTicks[props.yTicks.length - 1]]
  return BOTTOM - ((v - low) / (high - low)) * (BOTTOM - TOP)
}
const path = (values: number[]) => values.map((v, i) => `${i ? 'L' : 'M'}${px(props.x[i])},${py(v)}`).join('')

const near = ref<number>()
function find(e: PointerEvent) {
  const at = e.clientX - (e.currentTarget as SVGElement).getBoundingClientRect().left
  near.value = props.x.reduce((best, v, i) => (Math.abs(px(v) - at) < Math.abs(px(props.x[best]) - at) ? i : best), 0)
}
// The number of points can change with the data shown.
const shown = computed(() => (near.value !== undefined && near.value < props.x.length ? near.value : undefined))
</script>

<template>
  <div>
    <p class="legend">
      <span v-for="(s, j) in series" :key="s.name"><i :style="{ background: COLOURS[j] }"></i>{{ s.name }}</span>
    </p>
    <div ref="element" class="plot">
      <svg :width="width" :height="HEIGHT" role="img" :aria-label="label" @pointermove="find" @pointerleave="near = undefined">
        <g class="axis">
          <template v-for="t in yTicks" :key="t">
            <line :x1="LEFT" :x2="width" :y1="py(t)" :y2="py(t)" />
            <text :x="LEFT - 6" :y="py(t)" text-anchor="end" dominant-baseline="central">{{ format(t) }}</text>
          </template>
          <text v-for="t in xTicks" :key="t" :x="px(t)" :y="BOTTOM + 17" text-anchor="middle">{{ t }}</text>
          <text :x="width" :y="HEIGHT - 4" text-anchor="end">{{ xLabel }}</text>
          <line v-if="shown !== undefined" class="cross" :x1="px(x[shown])" :x2="px(x[shown])" :y1="TOP" :y2="BOTTOM" />
        </g>
        <g v-for="(s, j) in series" :key="s.name">
          <path :d="path(s.values)" :stroke="COLOURS[j]" />
          <circle v-if="shown !== undefined" :cx="px(x[shown])" :cy="py(s.values[shown])" r="5" :fill="COLOURS[j]" />
        </g>
      </svg>
      <div v-if="shown !== undefined" class="tip" :style="{ left: `${Math.min(px(x[shown]) + 10, Math.max(0, width - 250))}px`, top: '110px' }">
        {{ xName(x[shown]) }}
        <div v-for="(s, j) in series" :key="s.name">
          <i :style="{ background: COLOURS[j] }"></i><strong>{{ format(s.values[shown]) }}</strong> {{ s.name }}
        </div>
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
.axis .cross {
  stroke: var(--text-secondary);
}
.axis text {
  fill: var(--text-secondary);
}
path {
  fill: none;
  stroke-width: 2;
  stroke-linejoin: round;
  stroke-linecap: round;
}
circle {
  stroke: var(--surface);
  stroke-width: 2;
}
.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 0 16px;
  font-size: 0.85rem;
}
i {
  display: inline-block;
  width: 14px;
  height: 3px;
  border-radius: 2px;
  margin-right: 6px;
  vertical-align: middle;
}
</style>
