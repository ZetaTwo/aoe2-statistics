<script setup lang="ts">
// One match under every team rule the game has used.
import TeX from './TeX.vue'
import { ruleHistory } from '@/ratings'

const [a, b, c] = [1800, 1200, 1500]
const signed = (v: number) => (v < 0 ? '−' : '+') + Math.abs(Math.round(v))
const rows = ruleHistory.map((r) => ({
  ...r,
  changes: [r.change(a, [a, b], [c, c], 1), r.change(b, [a, b], [c, c], 1), r.change(c, [c, c], [a, b], 0)]
}))
</script>

<template>
  <table>
    <thead>
      <tr>
        <th scope="col">Rule</th>
        <th scope="col">Won ({{ a }})</th>
        <th scope="col">Won ({{ b }})</th>
        <th scope="col">Each loser ({{ c }})</th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="r in rows" :key="r.since">
        <th scope="row"><strong>{{ r.name }}</strong><span>{{ r.since }}</span><TeX class="tex" :tex="r.tex" /></th>
        <td v-for="(x, i) in r.changes" :key="i">{{ signed(x) }}</td>
      </tr>
    </tbody>
  </table>
</template>

<style scoped>
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.9rem;
}
th {
  text-align: left;
  font-weight: normal;
  color: var(--text-secondary);
}
th,
td {
  padding: 8px 0 8px 12px;
  border-bottom: 1px solid var(--grid);
}
th:first-child {
  padding-left: 0;
}
td,
thead th:not(:first-child) {
  text-align: right;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.tex {
  display: block;
}
strong {
  display: block;
  font-weight: 600;
  color: var(--text-primary);
}
</style>
