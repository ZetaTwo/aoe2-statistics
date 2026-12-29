<script setup lang="ts">
// A section's heading in an article, with a link to itself that shows on hover.
defineProps<{ id: string }>()
</script>

<template>
  <h2 :id="id"><slot /><a :href="`#${id}`" aria-label="Link to this section">#</a></h2>
</template>

<style scoped>
/* Out of the flow, so that it never wraps the heading. */
a {
  position: absolute;
  padding: 0 0.3em;
  color: var(--text-secondary);
  font-weight: 400;
  text-decoration: none;
  opacity: 0;
}
h2:hover a,
a:focus-visible {
  opacity: 1;
}
a:hover {
  color: var(--above);
}
/* Touch screens can't hover. */
@media (hover: none) {
  a {
    opacity: 0.6;
  }
}
</style>
