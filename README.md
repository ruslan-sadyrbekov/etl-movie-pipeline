# Movie ETL with SQLite

This Python pipeline reads a CSV with `movieId`, `title` and `genres` columns. It stores movies and genres in separate tables and links them with a junction table. It extracts a four-digit year when a title ends with one and keeps the year empty otherwise.

## Run

With Python 3.13, from the repository directory, run the following. Python's standard library includes all dependencies.

```sh
python run.py
python -m unittest -v
```

The included fictional example produces 4 movies, 3 genres and 4 movie–genre links. One movie has an unknown year. Inspect `outputs/movies.db` with SQLite or open `outputs/metrics.json` for the row counts.

```sql
SELECT m.title, m.year, g.name AS genre
FROM movies AS m
LEFT JOIN movie_genres AS mg ON mg.movie_id = m.id
LEFT JOIN genres AS g ON g.id = mg.genre_id
ORDER BY m.id, g.name;
```

To use another dataset, copy its compatible CSV over `movies.csv` in a working copy and rerun. The loader checks the replacement database before swapping it into place. A failed import preserves the previous database.

A separate local run on a larger CSV produced 9,742 movies, 19 genres and 22,050 links, with 13 missing years. That dataset is excluded because redistribution rights are unclear. Only the four-row demo is reproducible from this repository alone.

## Origin

The ETL exercise originated in Ruslan Sadyrbekov's coursework. The validated loader was developed with Codex assistance in the October 2026 portfolio revision. The four fictional rows were written for this standalone demo. The December revision and regression tests were prepared with Codex assistance.
