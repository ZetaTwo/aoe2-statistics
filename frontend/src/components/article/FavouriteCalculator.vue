<script setup lang="ts">
import { computed, ref } from 'vue'

import SizePicker from './SizePicker.vue'
import TeamRatings from './TeamRatings.vue'
import { teamChance, type TeamSize } from '@/ratings'

const size = ref<TeamSize>(2)
const first = ref([1400, 1000, 1200, 1200])
const second = ref([1200, 1150, 1200, 1200])
const countNew = ref(true)
const teams = computed(() => [first.value.slice(0, size.value), second.value.slice(0, size.value)])
const newcomer = computed(() => teams.value.flat().includes(1000))
const chance = computed(() =>
  teams.value.flat().every((r) => Number.isFinite(r) && r >= 0 && r <= 4000)
    ? teamChance(teams.value[0], teams.value[1], countNew.value)
    : undefined
)
const names = computed(() => Array.from({ length: size.value }, (_, i) => `Player ${i + 1}`))
const percent = (v: number) => `${Math.round(v * 100)}%`
</script>

<template>
  <SizePicker v-model="size" :sizes="[2, 3, 4]" />
  <form @submit.prevent>
    <TeamRatings v-model="first" title="Team A" :names="names" />
    <TeamRatings v-model="second" title="Team B" :names="names" />
  </form>
  <div aria-live="polite">
    <template v-if="chance !== undefined">
      <p class="result">Team A wins <strong>{{ percent(chance) }}</strong>, Team B <strong>{{ percent(1 - chance) }}</strong></p>
      <label v-if="newcomer" class="newcomer">
        <input v-model="countNew" type="checkbox" />
        Count a rating of exactly 1000 as 800 (most players at 1000 are new)
      </label>
    </template>
    <p v-else class="result">Enter every rating, from 0 to 4000.</p>
  </div>
</template>

<style scoped>
form {
  display: flex;
  flex-wrap: wrap;
  gap: 16px 40px;
}
.result {
  margin: 16px 0 4px;
  color: var(--text-primary);
}
.result strong {
  font-size: 1.5rem;
}
.newcomer {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-top: 4px;
  font-size: 0.9rem;
  color: var(--text-secondary);
}
</style>
