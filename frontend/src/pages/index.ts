// Every analysis on the site. The navigation, the front page and the routes are made from this list,
// so a new page is an entry here and a component beside it.
import type { Component } from 'vue'

export interface Page {
  path: string
  /** Short, for the navigation. */
  name: string
  title: string
  description: string
  kind: 'Chart' | 'Article'
  load: () => Promise<{ default: Component }>
}

export const pages: Page[] = [
  {
    path: '/civs/arabia-1v1',
    name: 'Civs on Arabia',
    title: 'Civ win rates on ranked 1v1 Arabia, by month',
    description: 'Watch every civ rise and fall in ranked 1v1 since 2020, month by month.',
    kind: 'Chart',
    load: () => import('./ArabiaPage.vue')
  },
  {
    path: '/early-drops',
    name: 'Early drops',
    title: 'Who keeps leaving games early?',
    description:
      'Some players quit ranked games within seconds, again and again. How to tell them from players who just lose early, with examples and a calculator.',
    kind: 'Article',
    load: () => import('./EarlyDropsPage.vue')
  },
  {
    path: '/ratings/changes',
    name: 'Rating changes',
    title: 'How your rating changes after a game',
    description: 'The rule behind the points you win and lose in 1v1 and team games, where it goes wrong, and a calculator.',
    kind: 'Article',
    load: () => import('./RatingChangesPage.vue')
  },
  {
    path: '/ratings/teams',
    name: 'Team favourites',
    title: 'Which team is the favourite?',
    description: 'Averaging the ratings is the obvious way to measure a team. Is it a good one, and what are the alternatives?',
    kind: 'Article',
    load: () => import('./TeamFavouritesPage.vue')
  }
]
