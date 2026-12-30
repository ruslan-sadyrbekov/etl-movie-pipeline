from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from run import load_movies


def read_tables(path):
    with closing(sqlite3.connect(path)) as db:
        return (
            db.execute("SELECT id, title, year FROM movies ORDER BY id").fetchall(),
            db.execute("SELECT id, name FROM genres ORDER BY id").fetchall(),
            db.execute(
                "SELECT movie_id, genre_id FROM movie_genres ORDER BY 1, 2"
            ).fetchall(),
        )


class RepeatImport(unittest.TestCase):
    def test_second_import_preserves_film_and_genre_rows(self):
        source = Path(__file__).with_name("movies.csv")
        with tempfile.TemporaryDirectory() as work:
            target = Path(work) / "films.db"
            load_movies(source, target)
            initial = read_tables(target)
            self.assertEqual(tuple(map(len, initial)), (4, 3, 4))
            load_movies(source, target)
            self.assertEqual(read_tables(target), initial)
            with closing(sqlite3.connect(target)) as db:
                rows = db.execute("""
                    SELECT m.title, count(g.genre_id)
                    FROM movies m LEFT JOIN movie_genres g ON m.id=g.movie_id
                    GROUP BY m.id ORDER BY m.id
                """).fetchall()
                self.assertEqual([x[1] for x in rows], [2, 1, 1, 0])
                self.assertEqual(rows[-1][0], "The Quiet Atlas")
                self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
