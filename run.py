import csv
import json
import re
import sqlite3
import tempfile
from pathlib import Path
from contextlib import closing

BASE = Path(__file__).resolve().parent


def read_rows(source):
    with open(source, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        fields = reader.fieldnames or []
        required = {'movieId', 'title', 'genres'}
        if len(set(fields)) != len(fields) or not required <= set(fields):
            raise ValueError('CSV requires distinct movieId, title and genres columns.')
        rows = list(reader)
    if not rows:
        raise ValueError('Refusing to replace the database with an empty import.')
    return rows


def split_genres(value):
    genres = set()
    for part in value.split('|'):
        genre = part.strip()
        if genre and genre != '(no genres listed)':
            genres.add(genre)
    return sorted(genres)


def parse_movies(rows):
    movies = []
    associations = []
    seen = set()
    genres = set()
    for i, row in enumerate(rows, start=2):
        if None in row or None in row.values():
            raise ValueError(f'Unexpected CSV field count in record {i}')
        movie_id = int(row['movieId'])
        if movie_id in seen:
            raise ValueError(f'Duplicate movie ID: {movie_id}')
        seen.add(movie_id)
        raw = row['title'].strip()
        if not raw:
            raise ValueError('Empty movie title')
        match = re.match('^(.*?)\\s*\\((\\d{4})\\)\\s*$', raw)
        title = raw
        year = None
        if match:
            title = match[1]
            year = int(match[2])
        if not title.strip():
            raise ValueError(f'Empty movie title in record {i}')
        movies.append((movie_id, title, year))
        for genre in split_genres(row['genres']):
            genres.add(genre)
            associations.append((movie_id, genre))
    return (movies, sorted(genres), associations)

def write_database(path, movies, genres, associations):
    genre_ids = {name: i for i, name in enumerate(genres, start=1)}
    links = [(movie_id, genre_ids[name]) for movie_id, name in associations]

    with closing(sqlite3.connect(path)) as conn:
        conn.execute('PRAGMA foreign_keys = ON')
        conn.executescript('''
            CREATE TABLE movies (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                year INTEGER
            );
            CREATE TABLE genres (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL UNIQUE
            );
            CREATE TABLE movie_genres (
                movie_id INTEGER REFERENCES movies(id),
                genre_id INTEGER REFERENCES genres(id),
                PRIMARY KEY (movie_id, genre_id)
            );
        ''')
        conn.executemany('INSERT INTO movies VALUES (?, ?, ?)', movies)
        conn.executemany('INSERT INTO genres VALUES (?, ?)', enumerate(genres, start=1))
        conn.executemany('INSERT INTO movie_genres VALUES (?, ?)', links)
        if conn.execute('PRAGMA foreign_key_check').fetchall():
            raise ValueError('Broken foreign keys')
        if conn.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('Invalid database')
        conn.commit()


def load_movies(source, destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if Path(source).resolve() == destination.resolve():
        raise ValueError('Choose a database path different from the source CSV.')

    rows = read_rows(source)
    movies, genres, associations = parse_movies(rows)

    # Keep the last working database until the new one passes both checks.
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        new_db = Path(folder) / 'movies.db'
        write_database(new_db, movies, genres, associations)
        new_db.replace(destination)

    return {
        'movies': len(movies),
        'genres': len(genres),
        'movie_genres': len(associations),
        'missing_years': sum(year is None for _, _, year in movies),
        'integrity_check': 'ok'
    }


if __name__ == '__main__':
    out = BASE / 'outputs'
    result = load_movies(BASE / 'movies.csv', out / 'movies.db')
    (out / 'metrics.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result))
