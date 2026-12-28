# Data export

The site bundles one export from aoe2-api's dataset, `frontend/src/data/arabia-1v1.json`: civ win
rates on ranked 1v1 Random Map, Arabia, per month. The dataset is Parquet files in aoe2-api's
production bucket, updated daily (`DATASET.md` in that repo, which is private); DuckDB reads the ones it needs from
there, so the database isn't involved. To redo the export, with a key that can read the bucket in
`AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`:

```sh
uvx --from duckdb-cli duckdb -no-agent -bail -csv -noheader < export/arabia-1v1.sql > arabia.csv
node export/to-json.mjs "$(date -u +%F)" < arabia.csv > frontend/src/data/arabia-1v1.json
```

`DATASET=<directory>` reads a local copy of the bucket's `dataset/` instead, without a key.

The dataset has each civ's name in lowercase, worked out from the API's civ ids, whose meaning changed
over time (`CIVS.md` in the aoe2-api repo). A new civ is missing here until it has a name there.
