import { onBeforeUnmount, onMounted, ref } from 'vue'

/** The width in px of the element with this ref, so that a chart's text keeps its size on small screens. */
export function useWidth(initial = 720) {
  const element = ref<HTMLElement>()
  const width = ref(initial)
  let observer: ResizeObserver | undefined
  onMounted(() => {
    if (!element.value || typeof ResizeObserver === 'undefined') return
    observer = new ResizeObserver(([entry]) => (width.value = Math.max(280, entry.contentRect.width)))
    observer.observe(element.value)
  })
  onBeforeUnmount(() => observer?.disconnect())
  return { element, width }
}
