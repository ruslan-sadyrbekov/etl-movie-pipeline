# Movie ETL with SQLite

I used SQLite to explore how films and genres fit together. A film can have several genres, so I linked the two tables through `movie_genres`.

## Run with Python 3.13

Only the Python standard library is needed.

~~~sh
python run.py
python -m unittest -v
~~~

The [sample CSV](movies.csv) contains four fictional films, three genres and four film–genre links. I extract the year only when the title ends in a four-digit year in parentheses. One sample film has no year, so its year stays NULL.

## Check the import

Open `outputs/metrics.json` for row counts or run this query against `outputs/movies.db`. I used left joins to keep films with no listed genre.

~~~sql
SELECT m.title, m.year, g.name AS genre
FROM movies AS m
LEFT JOIN movie_genres AS mg ON mg.movie_id = m.id
LEFT JOIN genres AS g ON g.id = mg.genre_id
ORDER BY m.id, g.name;
~~~

To try another dataset, replace `movies.csv` in a working copy. Keep the columns `movieId`, `title` and `genres`. Separate genres with `|`. The loader checks a temporary database before replacing the previous one. An invalid import, such as a duplicate movie ID, leaves the previous database intact.

A separate local run imported 9,742 films, 19 genres and 22,050 film–genre links. Thirteen films had no known release year. I haven't included that CSV because redistribution rights are unclear. The four-row demo runs on its own.

## Why I keep the empty genre

After a second import the four sample films still have three genres and four film–genre links. An inner join drops *The Quiet Atlas*. A left join keeps that film with zero assigned genres. [The regression test](test_repeat.py) compares the actual rows after both imports and checks the foreign keys.

Run the same checks as the repository workflow with `python -m unittest discover -v`. The loader uses only the Python standard library.
