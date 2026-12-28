import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory } from 'vue-router'

import App from './App.vue'
import { pages } from './pages'
import { makeRouter } from './router'

async function open(path: string) {
  const router = makeRouter(createMemoryHistory())
  await router.push(path)
  const w = mount(App, { global: { plugins: [router] } })
  await flushPromises()
  return w
}

describe('the site', () => {
  it('links every page from the front page and the navigation', async () => {
    const w = await open('/')
    for (const p of pages) {
      expect(w.find(`nav a[href="${p.path}"]`).text()).toBe(p.name)
      expect(w.find(`main a[href="${p.path}"]`).text()).toContain(p.title)
    }
  })

  it.each(pages)('shows $path under its title', async ({ path, title, kind }) => {
    const w = await open(path)
    expect(w.find('main h1').text()).toBe(title)
    expect(document.title).toContain(title)
    // Every article shows its equations.
    expect(w.findAll('main .equation').length > 0).toBe(kind === 'Article')
    expect(w.find('nav .router-link-exact-active').attributes('href')).toBe(path)
  })

  it('says when there is no such page', async () => {
    expect((await open('/nope')).find('main h1').text()).toBe('Page not found')
  })
})
