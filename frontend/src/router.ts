import { createRouter, createWebHistory, type RouterHistory } from 'vue-router'

import { pages } from '@/pages'
import HomePage from '@/pages/HomePage.vue'
import NotFoundPage from '@/pages/NotFoundPage.vue'

const SITE = 'AoE2:DE Stats'

export function makeRouter(history: RouterHistory = createWebHistory()) {
  const router = createRouter({
    history,
    routes: [
      { path: '/', component: HomePage },
      ...pages.map((p) => ({ path: p.path, component: p.load, meta: { title: p.title } })),
      { path: '/:rest(.*)*', component: NotFoundPage, meta: { title: 'Page not found' } }
    ],
    scrollBehavior: (to, _from, saved) => saved ?? (to.hash ? { el: to.hash } : { top: 0 })
  })
  router.afterEach((to) => {
    document.title = to.meta.title ? `${to.meta.title} · ${SITE}` : SITE
  })
  // A deploy replaces the pages' files: load the site afresh when one from before it is gone.
  router.onError((_error, to) => {
    if (router.currentRoute.value.matched.length > 0) window.location.assign(to.fullPath)
  })
  return router
}
