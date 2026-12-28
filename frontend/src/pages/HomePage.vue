<script setup lang="ts">
import { pages } from '@/pages'
</script>

<template>
  <div>
    <h1>Statistics from ranked Age of Empires II</h1>
    <p>Charts and articles made from millions of ranked Age of Empires II: Definitive Edition matches.</p>
    <ul>
      <li v-for="p in pages" :key="p.path">
        <RouterLink :to="p.path">
          <span class="kind">{{ p.kind }}</span>
          <h2>{{ p.title }}</h2>
          <p>{{ p.description }}</p>
        </RouterLink>
      </li>
    </ul>
  </div>
</template>

<style scoped>
ul {
  list-style: none;
  margin: 24px 0 0;
  padding: 0;
  border-top: 1px solid var(--grid);
}
li {
  border-bottom: 1px solid var(--grid);
}
li a {
  display: block;
  padding: 16px 0;
  color: inherit;
  text-decoration: none;
}
.kind {
  font-size: 0.85rem;
  color: var(--text-secondary);
}
h2 {
  margin: 2px 0 4px;
}
a:hover h2 {
  text-decoration: underline;
}
li p {
  margin: 0;
}
</style>
