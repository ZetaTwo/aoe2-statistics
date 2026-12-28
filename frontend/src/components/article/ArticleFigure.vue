<script setup lang="ts">
// A chart in an article: its title, the chart, a note and the same numbers as a table.
defineProps<{ title: string; head?: string[]; rows?: (string | number)[][] }>()
</script>

<template>
  <figure>
    <figcaption>{{ title }}</figcaption>
    <slot />
    <p v-if="$slots.note" class="note"><slot name="note" /></p>
    <details v-if="rows">
      <summary>Show as a table</summary>
      <div class="scroll">
        <table>
          <thead>
            <tr><th v-for="h in head" :key="h">{{ h }}</th></tr>
          </thead>
          <tbody>
            <tr v-for="(r, i) in rows" :key="i"><td v-for="(c, j) in r" :key="j">{{ c }}</td></tr>
          </tbody>
        </table>
      </div>
    </details>
  </figure>
</template>

<style scoped>
figure {
  margin: 24px 0 28px;
}
figcaption {
  font-weight: 600;
  margin-bottom: 8px;
}
.note,
details {
  font-size: 0.85rem;
  color: var(--text-secondary);
  margin: 8px 0 0;
}
.scroll {
  overflow-x: auto;
}
table {
  border-collapse: collapse;
  margin-top: 8px;
  font-variant-numeric: tabular-nums;
}
th,
td {
  text-align: right;
  padding: 2px 12px 2px 0;
}
th:first-child,
td:first-child {
  text-align: left;
}
</style>
