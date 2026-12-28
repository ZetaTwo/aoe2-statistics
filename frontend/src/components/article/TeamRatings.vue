<script setup lang="ts">
// The ratings of a team's players.
defineProps<{ title: string; names: string[] }>()
const ratings = defineModel<number[]>({ required: true })
const set = (i: number, value: string) => (ratings.value = ratings.value.map((r, j) => (i === j ? (value === '' ? NaN : Number(value)) : r)))
</script>

<template>
  <fieldset>
    <legend>{{ title }}</legend>
    <label v-for="(name, i) in names" :key="i">
      <span>{{ name }}</span>
      <input type="number" min="0" max="4000" :value="ratings[i]" @input="set(i, ($event.target as HTMLInputElement).value)" />
    </label>
  </fieldset>
</template>

<style scoped>
fieldset {
  border: 0;
  margin: 0;
  padding: 0;
  min-width: 0;
}
legend {
  padding: 0;
  font-weight: 600;
  font-size: 0.9rem;
}
label {
  display: grid;
  grid-template-columns: 6.5em 6.5em;
  align-items: center;
  margin-top: 6px;
  font-size: 0.9rem;
}
input {
  font: inherit;
  font-size: 1rem;
  padding: 5px 8px;
  width: 100%;
  box-sizing: border-box;
}
</style>
