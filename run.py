"""Validated, repeatable CSV-to-SQLite load; no network or external service."""
from pathlib import Path
import csv, re, sqlite3, json, tempfile, os
BASE=Path(__file__).resolve().parent

def load_movies(source, destination):
    destination=Path(destination); destination.parent.mkdir(parents=True,exist_ok=True)
    if Path(source).resolve() == destination.resolve():
        raise ValueError('Choose a database path different from the source CSV.')
    with open(source, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        fields = reader.fieldnames or []
        if len(set(fields)) != len(fields) or not {'movieId','title','genres'} <= set(fields):
            raise ValueError('CSV requires distinct movieId, title and genres columns.')
        rows = list(reader)
    if not rows:
        raise ValueError('Refusing to replace the database with an empty import.')
    movies=[]; associations=[]; seen=set(); genres=set()
    for i, row in enumerate(rows, start=2):
        if None in row or None in row.values():
            raise ValueError(f'Unexpected CSV field count in record {i}')
        movie_id=int(row['movieId'])
        if movie_id in seen: raise ValueError(f'Duplicate movie ID: {movie_id}')
        seen.add(movie_id);raw=row['title'].strip()
        if not raw:raise ValueError('Empty movie title')
        match=re.match(r'^(.*?)\s*\((\d{4})\)\s*$',raw)
        title,year=(match[1],int(match[2])) if match else (raw,None)
        if not title.strip():
            raise ValueError(f'Empty movie title in record {i}')
        movies.append((movie_id,title,year))
        for genre in sorted({s.strip() for s in row['genres'].split('|')}-{'','(no genres listed)'}):
            genres.add(genre); associations.append((movie_id,genre))
    mapping={g:i for i,g in enumerate(sorted(genres),1)}
    fd,tmp=tempfile.mkstemp(suffix='.db',dir=destination.parent);os.close(fd)
    con=None
    try:
        with sqlite3.connect(tmp) as con:
            con.execute('PRAGMA foreign_keys=ON')
            con.executescript('''CREATE TABLE movies(id INTEGER PRIMARY KEY,title TEXT NOT NULL,year INTEGER);
CREATE TABLE genres(id INTEGER PRIMARY KEY,name TEXT NOT NULL UNIQUE);
CREATE TABLE movie_genres(movie_id INTEGER REFERENCES movies(id),genre_id INTEGER REFERENCES genres(id),PRIMARY KEY(movie_id,genre_id));''')
            con.executemany('INSERT INTO movies VALUES(?,?,?)',movies)
            con.executemany('INSERT INTO genres VALUES(?,?)',[(i,g) for g,i in mapping.items()])
            con.executemany('INSERT INTO movie_genres VALUES(?,?)',[(m,mapping[g]) for m,g in associations])
            if con.execute('PRAGMA foreign_key_check').fetchall():raise ValueError('Broken foreign keys')
            if con.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Invalid database')
        con.close()
        os.replace(tmp,destination)
    finally:
        if con is not None:con.close()
        if os.path.exists(tmp):os.unlink(tmp)
    return {'movies':len(movies),'genres':len(genres),'movie_genres':len(associations),'missing_years':sum(y is None for _,_,y in movies),'integrity_check':'ok'}

if __name__=='__main__':
    out=BASE/'outputs'; result=load_movies(BASE/'movies.csv',out/'movies.db')
    (out/'metrics.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result))
