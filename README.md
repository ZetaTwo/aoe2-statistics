# Age of Empires 2:DE Statistics

[![CI](https://github.com/ZetaTwo/aoe2-statistics/actions/workflows/ci.yml/badge.svg)](https://github.com/ZetaTwo/aoe2-statistics/actions/workflows/ci.yml)

Statistics pages built on the Age of Empires II matches that
aoe2-api (a private repo) collects, served at
<https://aoe2stats.zetatwo.dev>.

Still a prototype, with no backend: each page draws from a small export of aoe2-api's Parquet dataset,
bundled into the site.

| Page | Shows | Data in `frontend/src/data/` made by |
| --- | --- | --- |
| `/civs/arabia-1v1` | Civ win rates on ranked 1v1 Arabia by month | `export/` |
| `/early-drops` | How to tell players who keep leaving games early, with a calculator | `research/early-drops/article.py` |
| `/ratings/changes` | The rule behind rating changes, its history, where it is off and how far it spreads players, with a calculator | `research/official-ratings/article.py`, `steady.py` |
| `/ratings/teams` | Which team is the favourite, and whether the average is a good measure, with a calculator | `research/official-ratings/article.py` |

- `frontend/`: the site (Vue 3, TypeScript, Vite, pnpm), served by Caddy in production. A new page is an
  entry in `src/pages/index.ts`, which makes the navigation, front page and routes, and a component
  beside it. Articles are built from the pieces in `src/components/article/`.
- `export/`: the Arabia chart's SQL (run by DuckDB), the script that turns its output into JSON, and how
  to rerun it (`export/README.md`).
- `research/`: the experiments behind the articles, each with its method and results in a `README.md`:
  - `early-drops/`: finding players who drop games on purpose. `drops.py` scores one player.
  - `official-ratings/`: how the game changes ratings, and predicting team games from them.
  - `team-ratings/`: a rating system of our own for team games. Only a pilot so far.

The articles' data holds only totals and unnamed examples: no player ids on the site.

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

## License
[Apache 2.0](LICENSE)
