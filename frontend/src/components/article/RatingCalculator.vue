<script setup lang="ts">
import { computed, ref } from 'vue'

import SizePicker from './SizePicker.vue'
import TeamRatings from './TeamRatings.vue'
import { NEW_GAMES, ratingChange, type Size } from '@/ratings'

const size = ref<Size>(2)
const mine = ref([1200, 1000, 1100, 1100])
const theirs = ref([1100, 1100, 1100, 1100])
const isNew = ref(false)
const played = ref(5)

const ratingsValid = computed(() =>
  [...mine.value.slice(0, size.value), ...theirs.value.slice(0, size.value)].every((r) => Number.isFinite(r) && r >= 0 && r <= 4000)
)
const playedValid = computed(() => !isNew.value || (Number.isInteger(played.value) && played.value >= 0 && played.value < NEW_GAMES))
const result = computed(() =>
  ratingsValid.value && playedValid.value
    ? ratingChange(mine.value.slice(0, size.value), theirs.value.slice(0, size.value), isNew.value ? played.value : NEW_GAMES)
    : undefined
)
const number = (name: string) => Array.from({ length: size.value }, (_, i) => `${name} ${i + 1}`)
const signed = (v: number) => (v < 0 ? '−' : '+') + Math.abs(Math.round(v))
</script>

<template>
  <SizePicker v-model="size" :sizes="[1, 2, 3, 4]" />
  <form @submit.prevent>
    <TeamRatings v-model="mine" title="Your team" :names="['You', ...number('Teammate').slice(0, size - 1)]" />
    <TeamRatings v-model="theirs" title="Opponents" :names="number('Opponent')" />
    <div class="new">
      <label><input v-model="isNew" type="checkbox" /> I'm new, with fewer than {{ NEW_GAMES }} games</label>
      <label v-if="isNew">Games played so far <input v-model.number="played" type="number" min="0" :max="NEW_GAMES - 1" /></label>
    </div>
  </form>
  <div aria-live="polite">
    <template v-if="result">
      <p class="result"><strong>{{ signed(result.win) }}</strong> for a win, <strong>{{ signed(result.loss) }}</strong> for a loss</p>
      <p>The game expects you to win {{ Math.round(result.expected * 100) }}% of the time. Real changes can be a point off{{ isNew ? ', or a few for new players' : '' }}.</p>
    </template>
    <p v-else-if="!ratingsValid" class="result">Enter every rating, from 0 to 4000.</p>
    <p v-else class="result">Enter whole games played so far, from 0 to {{ NEW_GAMES - 1 }}.</p>
  </div>
</template>

<style scoped>
form {
  display: flex;
  flex-wrap: wrap;
  gap: 16px 40px;
}
.new {
  flex-basis: 100%;
  display: grid;
  gap: 6px;
  font-size: 0.9rem;
}
.new input[type='number'] {
  font: inherit;
  width: 5em;
  padding: 4px 8px;
}
.result {
  margin: 16px 0 4px;
  color: var(--text-primary);
}
.result strong {
  font-size: 1.5rem;
}
</style>
