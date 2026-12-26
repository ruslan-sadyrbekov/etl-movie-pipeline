"""Integration checks with an isolated target database."""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from run import load_movies

HEADER = 'movieId,title,genres\n'


class MovieLoad(unittest.TestCase):
    def test_invalid_replacement_never_loses_existing_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dest = Path(tmp) / 'input.csv', Path(tmp) / 'movies.db'
            src.write_text(HEADER + '1,One,Drama\n', encoding='utf-8')
            load_movies(src, dest)
            previous = dest.read_bytes()
            for bad in ['', HEADER, 'title,year\nOne,2000\n', HEADER + '1,X,D\n1,Y,C\n',
                        HEADER + '1,(2001),Drama\n', HEADER + '1,X\n', HEADER + '1,X,D,C\n',
                        'movieId,title,title,genres\n1,A,B,C\n']:
                src.write_text(bad, encoding='utf-8')
                with self.subTest(csv=bad), self.assertRaises(ValueError):
                    load_movies(src, dest)
                self.assertEqual(previous, dest.read_bytes())
            with self.assertRaises(ValueError):
                load_movies(src, src)

    def test_deduplicate_genres_and_preserve_missing_year(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dest = Path(tmp) / 'input.csv', Path(tmp) / 'movies.db'
            src.write_text(
                HEADER + '1,"A, B (Part 2) (2001)", Drama |Drama|Comedy\n2,Untitled,(no genres listed)\n',
                encoding='utf-8-sig'
            )
            res = load_movies(src, dest)
            self.assertEqual(res, load_movies(src, dest))
            self.assertEqual(
                (res['movies'], res['genres'], res['movie_genres'], res['missing_years']),
                (2, 2, 2, 1)
            )
            with closing(sqlite3.connect(dest)) as conn:
                self.assertEqual(conn.execute('SELECT title, year FROM movies ORDER BY id').fetchall(),
                                 [('A, B (Part 2)', 2001), ('Untitled', None)])
                self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])


if __name__ == '__main__':
    unittest.main()
