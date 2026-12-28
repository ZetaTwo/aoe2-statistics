<script setup lang="ts">
// Mathematics in TeX: within text, or as a block of its own with what its symbols mean.
import katex from 'katex'
import 'katex/dist/katex.min.css'
import { computed } from 'vue'

const props = defineProps<{ tex: string; block?: boolean; where?: [symbol: string, meaning: string][] }>()
const typeset = (tex: string, displayMode = false) => katex.renderToString(tex, { displayMode, strict: 'error' })
const html = computed(() => typeset(props.tex, props.block))
</script>

<template>
  <div v-if="block" class="equation">
    <!-- eslint-disable-next-line vue/no-v-html -->
    <div class="scroll" v-html="html"></div>
    <dl v-if="where">
      <template v-for="[symbol, meaning] in where" :key="symbol">
        <dt v-html="typeset(symbol)"></dt>
        <dd>{{ meaning }}</dd>
      </template>
    </dl>
  </div>
  <span v-else v-html="html"></span>
</template>

<style scoped>
.equation {
  margin: 16px 0 20px;
  padding-left: 16px;
  border-left: 2px solid var(--grid);
}
/* A long equation scrolls by itself on a narrow screen. */
.scroll {
  overflow-x: auto;
  overflow-y: hidden;
  padding: 4px 0;
}
.scroll :deep(.katex-display) {
  margin: 0;
  text-align: left;
}
.scroll :deep(.katex-display > .katex) {
  text-align: left;
}
:deep(.katex) {
  font-size: 1.1em;
}
dl {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 2px 14px;
  margin: 8px 0 0;
  font-size: 0.85rem;
  color: var(--text-secondary);
}
dd {
  margin: 0;
}
</style>
