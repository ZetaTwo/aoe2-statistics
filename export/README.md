# Data export

The site bundles one export from aoe2-api's production database,
`frontend/src/data/arabia-1v1.json`: civ win rates on ranked 1v1 Random Map, Arabia, per month. To
redo it (about ten minutes; run it on the primary, since the replica cancels long queries that
conflict with replication):

```sh
ssh root@node1.zetatwo.dev \
  'k3s kubectl -n postgres exec -i pg-1 -c postgres -- psql -d aoe2_api_production -At -F, -v ON_ERROR_STOP=1 -f -' \
  < export/arabia-1v1.sql > arabia.csv
node export/to-json.mjs "$(date -u +%F)" < arabia.csv > frontend/src/data/arabia-1v1.json
```

`pg-1` is the primary's usual name; `k3s kubectl -n postgres get cluster pg` shows the current one.

The API's civ ids (`match_players.civ_id`) are not the game's own, and changed meaning at four
releases: `civ-eras.mjs` maps them to names, and explains how the mapping was derived. A new civ
or a new renumbering makes `to-json.mjs` fail on the unknown id rather than guess.
