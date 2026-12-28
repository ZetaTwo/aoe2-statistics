<script setup lang="ts" generic="S extends number">
// Picks a team size.
defineProps<{ sizes: readonly S[] }>()
const size = defineModel<S>({ required: true })
</script>

<template>
  <div class="sizes" role="group" aria-label="Game size">
    <button v-for="s in sizes" :key="s" type="button" :aria-pressed="s === size" @click="size = s">{{ s }}v{{ s }}</button>
  </div>
</template>

<style scoped>
.sizes {
  display: flex;
  gap: 4px;
  margin-bottom: 12px;
}
button {
  font: inherit;
  font-size: 0.9rem;
  padding: 5px 12px;
  border: 1px solid var(--grid);
  border-radius: 4px;
  background: none;
  color: var(--text-secondary);
  cursor: pointer;
}
button:hover {
  background: var(--hover);
}
button[aria-pressed='true'] {
  border-color: var(--above);
  color: var(--text-primary);
}
</style>
