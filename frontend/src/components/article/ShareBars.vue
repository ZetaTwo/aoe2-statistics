<script setup lang="ts">
// Horizontal bars of shares from 0 to 100% (scaled down if any exceeds 100%), each with its label and value.
import { computed } from 'vue'

const props = defineProps<{ rows: { label: string; value: number; detail?: string }[]; digits?: number }>()
const top = computed(() => Math.max(1, ...props.rows.map((r) => r.value)))
const percent = (v: number) => `${(v * 100).toFixed(props.digits ?? 0)}%`
</script>

<template>
  <ul>
    <li v-for="r in rows" :key="r.label" :title="r.detail">
      <span class="label">{{ r.label }}</span>
      <span class="track">
        <span class="bar" :style="{ width: `${(r.value / top) * 100}%` }"></span>
        <span class="value">{{ percent(r.value) }}</span>
      </span>
    </li>
  </ul>
</template>

<style scoped>
ul {
  list-style: none;
  margin: 0;
  padding: 0;
  font-size: 0.9rem;
}
li {
  display: grid;
  grid-template-columns: 9.5em 1fr;
  gap: 12px;
  align-items: center;
  padding: 5px 0;
}
li:hover {
  background: var(--hover);
}
.label {
  text-align: right;
  color: var(--text-secondary);
}
.track {
  display: flex;
  align-items: center;
  padding-right: 3.5em;
  border-left: 1px solid var(--grid);
}
.bar {
  height: 16px;
  flex-shrink: 0;
  border-radius: 0 4px 4px 0;
  background: var(--above);
  transition: width 0.2s;
}
.value {
  margin-left: 6px;
  width: 0;
  font-variant-numeric: tabular-nums;
}
@media (prefers-reduced-motion: reduce) {
  .bar {
    transition: none;
  }
}
</style>
