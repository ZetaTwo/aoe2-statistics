<script setup lang="ts">
import { pages } from '@/pages'
</script>

<template>
  <header>
    <nav aria-label="Statistics">
      <RouterLink to="/" class="site">AoE2 stats</RouterLink>
      <RouterLink v-for="p in pages" :key="p.path" :to="p.path">{{ p.name }}</RouterLink>
    </nav>
  </header>
  <main>
    <RouterView />
  </main>
</template>

<style scoped>
header {
  border-bottom: 1px solid var(--grid);
}
nav,
main {
  max-width: 760px;
  margin: 0 auto;
  padding: 0 16px;
}
nav {
  display: flex;
  flex-wrap: wrap;
  gap: 0 20px;
}
nav a {
  padding: 12px 0 10px;
  border-bottom: 2px solid transparent;
  color: var(--text-secondary);
  text-decoration: none;
}
nav a:hover {
  color: var(--text-primary);
}
nav a.router-link-exact-active {
  color: var(--text-primary);
  border-bottom-color: var(--above);
}
nav .site {
  font-weight: 600;
  color: var(--text-primary);
}
main {
  padding-top: 24px;
  padding-bottom: 64px;
}
</style>
