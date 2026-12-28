# aoe2-statistics

Statistics pages built on the Age of Empires II matches that
[aoe2-api](https://github.com/ZetaTwo/aoe2-games-api) collects, served at
<https://aoe2stats.zetatwo.dev>.

Still a prototype, with no backend: a chart of civ win rates on ranked 1v1 Arabia by month, and
articles on players who keep leaving games early, on how ratings change and on which team is the
favourite. Each draws from a small export of aoe2-api's
Parquet dataset bundled into the site.

- `frontend/`: the site (Vue 3, TypeScript, Vite, pnpm), served by Caddy in production. A new page is an
  entry in `src/pages/index.ts`, which makes the navigation, front page and routes, and a component
  beside it. Articles are built from the pieces in `src/components/article/`.
- `export/`: the export's SQL (run by DuckDB) and the script that turns its output into the bundled
  `frontend/src/data/arabia-1v1.json`, and how to rerun it (`export/README.md`).
- `research/`: experiments on the same data: how teammates' ratings combine (`research/team-ratings/`),
  predicting team games from official ratings alone (`research/official-ratings/`), and finding players
  who drop games on purpose (`research/early-drops/`).

```sh
cd frontend
pnpm install
pnpm dev       # http://localhost:5173
pnpm build     # type check and production build
pnpm test
```

Every push to `main` builds `ghcr.io/zetatwo/aoe2stats-frontend` and deploys it
(`.github/workflows/deploy.yml`, [ZetaTwo/infrastructure](https://github.com/ZetaTwo/infrastructure)
tracks the newest `main-<epoch>-<sha>` tag): a dev site, with no release tags.
