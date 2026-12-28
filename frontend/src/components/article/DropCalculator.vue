<script setup lang="ts">
import { computed, ref } from 'vue'

import { cutoff, judge } from '@/drops'

const games = ref(100)
const instant = ref(3)
const early = ref(8)

const valid = computed(
  () =>
    [games.value, instant.value, early.value].every((v) => Number.isInteger(v) && v >= 0) &&
    games.value >= 30 && games.value <= 10_000 && early.value <= games.value && instant.value <= early.value
)
const result = computed(() => (valid.value ? judge(games.value, [instant.value, early.value]) : undefined))
const words = { ordinary: 'Ordinary', suspected: 'Suspected', strong: 'Strong case' }
const often = computed(() => {
  const c = result.value!.chance
  if (c > 0.5) return 'Most honest players have about this many early losses, or more.'
  if (c < 1e-6) return 'Fewer than 1 in a million honest players would lose this many games this early.'
  return `About 1 in ${Number((1 / c).toPrecision(2)).toLocaleString('en-GB')} honest players would lose this many games this early.`
})
</script>

<template>
  <form @submit.prevent>
    <label>Ranked 1v1 games <input v-model.number="games" type="number" min="30" max="10000" /></label>
    <label>Lost in under 1 minute <input v-model.number="instant" type="number" min="0" :max="early" /></label>
    <label>Lost in under 7 minutes <input v-model.number="early" type="number" min="0" :max="games" /></label>
  </form>
  <div class="result" aria-live="polite">
    <template v-if="result">
      <strong>{{ words[result.verdict] }}</strong>
      <p>
        {{ often }} With {{ games.toLocaleString('en-GB') }} games, a player is suspected from {{ cutoff(games, 0) }} losses in under 1 minute or
        {{ cutoff(games, 1) }} in under 7.
      </p>
    </template>
    <p v-else>
      Enter 30 to 10,000 games. Losses in under 7 minutes include those in under 1, so they can't be fewer.
    </p>
  </div>
</template>

<style scoped>
form {
  display: flex;
  flex-wrap: wrap;
  gap: 12px 24px;
}
label {
  display: grid;
  gap: 4px;
  font-size: 0.9rem;
}
input {
  font: inherit;
  font-size: 1rem;
  padding: 6px 8px;
  width: 9em;
  box-sizing: border-box;
}
.result {
  margin-top: 16px;
  min-height: 6em;
}
.result strong {
  font-size: 1.5rem;
}
</style>
