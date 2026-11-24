#!/usr/bin/env python3
"""
One-shot migration: musthear + musica_local → lastfm_cache_rym_new_normalized.db

Rellena SOLO campos NULL (COALESCE). Nunca sobreescribe datos existentes.
También crea y puebla la tabla artist_similarities.

Uso:
    python scripts/migrate_sibling_dbs.py \
        --musthear   /ruta/a/musthear.db \
        --musica-local /ruta/a/musica_local.db

    # Solo una de las dos:
    python scripts/migrate_sibling_dbs.py --musthear /ruta/a/musthear.db
"""
import argparse
import json
import re
import sqlite3
import unicodedata
from pathlib import Path

ROOT           = Path(__file__).resolve().parent.parent
DEFAULT_TARGET = ROOT / 'lastfm_cache_rym_new_normalized.db'


# ── Utilidades ────────────────────────────────────────────────

def norm(name: str) -> str:
    """Normaliza nombre para fuzzy-match (minúsculas, sin acentos, sin puntuación)."""
    if not name:
        return ''
    s = name.lower()
    s = unicodedata.normalize('NFD', s)
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    s = re.sub(r'[^\w\s]', ' ', s)
    return ' '.join(s.split())


def connect(path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA foreign_keys=OFF')
    conn.execute('PRAGMA cache_size=-32768')
    return conn


def col(row: sqlite3.Row, name: str, default=None):
    """Acceso seguro a columna de sqlite3.Row."""
    try:
        return row[name]
    except (IndexError, KeyError):
        return default


def parse_list(raw) -> list:
    """Parsea JSON array o string separado por comas → lista."""
    if raw is None:
        return []
    if isinstance(raw, list):
        return raw
    s = str(raw).strip()
    if s.startswith('['):
        try:
            return json.loads(s)
        except Exception:
            pass
    return [x.strip() for x in s.split(',') if x.strip()]


def coalesce_update(conn, table, pk_col, pk_val, fields: dict):
    """UPDATE con COALESCE para todas las columnas de fields."""
    if not fields:
        return
    sets   = ', '.join(f'{c} = COALESCE({c}, ?)' for c in fields)
    params = list(fields.values()) + [pk_val]
    conn.execute(f'UPDATE {table} SET {sets} WHERE {pk_col} = ?', params)


# ── Mapas de IDs del target ───────────────────────────────────

def artist_maps(conn) -> tuple[dict, dict]:
    """Devuelve (mbid→id, norm_name→id)."""
    mbid, name = {}, {}
    for r in conn.execute('SELECT id, name, mbid FROM artists'):
        if r['mbid']:
            mbid[r['mbid']] = r['id']
        name[norm(r['name'])] = r['id']
    return mbid, name


def album_maps(conn) -> tuple[dict, dict]:
    """Devuelve (mbid→id, (norm_name, artist_id)→id)."""
    mbid, name = {}, {}
    for r in conn.execute('SELECT id, name, artist_id, mbid FROM albums'):
        if r['mbid']:
            mbid[r['mbid']] = r['id']
        name[(norm(r['name']), r['artist_id'])] = r['id']
    return mbid, name


def genre_map(conn) -> dict:
    """norm_name→genre_id."""
    return {norm(r['name']): r['id']
            for r in conn.execute('SELECT id, name FROM genres')}


def get_or_create_genre(conn, gmap: dict, name: str) -> int | None:
    key = norm(name)
    if not key:
        return None
    if key not in gmap:
        conn.execute('INSERT OR IGNORE INTO genres(name, source) VALUES(?, ?)',
                     (key, 'migration'))
        row = conn.execute('SELECT id FROM genres WHERE name = ?', (key,)).fetchone()
        if row:
            gmap[key] = row['id']
    return gmap.get(key)


def resolve_album(src_conn, src_album_id: int,
                  t_album_mbid: dict, t_album_name: dict,
                  artist_id_map: dict) -> int | None:
    """Dado un album_id del src, devuelve el album_id en target o None."""
    row = src_conn.execute(
        'SELECT mbid, name, artist_id FROM albums WHERE id = ?', (src_album_id,)
    ).fetchone()
    if not row:
        return None
    tid_artist = artist_id_map.get(row['artist_id'])
    if not tid_artist:
        return None
    return (t_album_mbid.get(col(row, 'mbid'))
            or t_album_name.get((norm(row['name']), tid_artist)))


# ── Crear tabla artist_similarities ───────────────────────────

def create_similarities_table(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS artist_similarities (
            artist_id         INTEGER NOT NULL REFERENCES artists(id),
            similar_artist_id INTEGER NOT NULL REFERENCES artists(id),
            score             REAL    NOT NULL DEFAULT 0.5,
            source            TEXT    NOT NULL DEFAULT 'lastfm',
            PRIMARY KEY (artist_id, similar_artist_id)
        )
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_artsim_artist
        ON artist_similarities(artist_id)
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_artsim_similar
        ON artist_similarities(similar_artist_id)
    ''')
    conn.commit()
    print('✓ Tabla artist_similarities OK')


# ── Migración desde musthear ──────────────────────────────────

def migrate_musthear(target, src_path: Path) -> list[tuple[int, list]]:
    """
    Migra artists, albums, album_metadata, album_genres desde musthear.
    Devuelve lista de (target_artist_id, similar_names_list) para artist_similarities.
    """
    print(f'\n━━ musthear: {src_path}')
    src = connect(src_path)

    t_art_mbid, t_art_name = artist_maps(target)
    t_alb_mbid, t_alb_name = album_maps(target)
    gmap = genre_map(target)

    art_id_map: dict[int, int] = {}   # src_id → target_id
    similar_pending: list[tuple[int, list]] = []

    # ── Artistas
    n_art = 0
    for r in src.execute('SELECT * FROM artists'):
        mbid = col(r, 'mbid')
        tid  = (t_art_mbid.get(mbid) if mbid else None) or t_art_name.get(norm(r['name']))
        if not tid:
            continue
        art_id_map[r['id']] = tid

        fields = {}
        for c in ('formed_year', 'country', 'img_url', 'img_urls', 'listeners', 'playcount',
                  'bio', 'begin_date', 'end_date', 'artist_type', 'disambiguation',
                  'aliases', 'member_of', 'lastfm_url', 'spotify_url', 'youtube_url',
                  'bandcamp_url', 'rateyourmusic_url', 'wikipedia_url', 'musicbrainz_url'):
            v = col(r, c)
            if v is not None:
                fields[c] = v

        if fields:
            coalesce_update(target, 'artists', 'id', tid, fields)
            n_art += 1

        sim_raw = col(r, 'similar_artists')
        if sim_raw:
            similar_pending.append((tid, parse_list(sim_raw)))

    target.commit()
    print(f'  Artistas actualizados : {n_art}')

    # ── Álbumes
    n_alb = 0
    for r in src.execute('SELECT * FROM albums'):
        tid_art = art_id_map.get(r['artist_id'])
        if not tid_art:
            continue
        mbid = col(r, 'mbid')
        tid  = (t_alb_mbid.get(mbid) if mbid else None) \
               or t_alb_name.get((norm(r['name']), tid_art))
        if not tid:
            continue

        fields = {}
        for c in ('year', 'label', 'cover_url', 'album_type', 'release_group_mbid',
                  'scaruffi_rating', 'scaruffi_note',
                  'aoty_user_score', 'aoty_critic_score', 'metacritic_score',
                  'total_tracks', 'originalyear'):
            v = col(r, c)
            if v is not None:
                fields[c] = v

        if fields:
            coalesce_update(target, 'albums', 'id', tid, fields)
            n_alb += 1

    target.commit()
    print(f'  Álbumes actualizados  : {n_alb}')

    # ── album_metadata
    n_meta = 0
    for r in src.execute('SELECT * FROM album_metadata'):
        tid = resolve_album(src, r['album_id'], t_alb_mbid, t_alb_name, art_id_map)
        if not tid:
            continue
        target.execute('INSERT OR IGNORE INTO album_metadata(album_id) VALUES(?)', (tid,))
        fields = {}
        for c in ('producers', 'engineers', 'credits',
                  'desc_lfm_album', 'desc_lfm_artist',
                  'desc_mb_album', 'desc_mb_artist', 'wikipedia_content'):
            v = col(r, c)
            if v is not None:
                fields[c] = v
        if fields:
            coalesce_update(target, 'album_metadata', 'album_id', tid, fields)
            n_meta += 1

    target.commit()
    print(f'  album_metadata act.   : {n_meta}')

    # ── album_genres
    src_genres = {r['id']: r['name']
                  for r in src.execute('SELECT id, name FROM genres')}
    n_gen = 0
    for r in src.execute('SELECT album_id, genre_id, weight FROM album_genres'):
        genre_name = src_genres.get(r['genre_id'])
        if not genre_name:
            continue
        tid = resolve_album(src, r['album_id'], t_alb_mbid, t_alb_name, art_id_map)
        if not tid:
            continue
        gid = get_or_create_genre(target, gmap, genre_name)
        if gid:
            target.execute(
                'INSERT OR IGNORE INTO album_genres(album_id, genre_id, weight) VALUES(?,?,?)',
                (tid, gid, r['weight'])
            )
            n_gen += 1

    target.commit()
    print(f'  album_genres insert.  : {n_gen}')

    # ── artist_genres desde tags
    n_artgen = 0
    for r in src.execute('SELECT id, tags FROM artists WHERE tags IS NOT NULL'):
        tid = art_id_map.get(r['id'])
        if not tid:
            continue
        for tag in parse_list(r['tags'])[:10]:
            name = tag.get('name', tag) if isinstance(tag, dict) else str(tag)
            gid  = get_or_create_genre(target, gmap, name)
            if gid:
                target.execute(
                    'INSERT OR IGNORE INTO artist_genres(artist_id, genre_id, weight) VALUES(?,?,?)',
                    (tid, gid, 1.0)
                )
                n_artgen += 1

    target.commit()
    print(f'  artist_genres insert. : {n_artgen}')

    src.close()
    return similar_pending


# ── Migración desde musica_local ──────────────────────────────

def migrate_musica_local(target, src_path: Path) -> list[tuple[int, list]]:
    print(f'\n━━ musica_local: {src_path}')
    src = connect(src_path)

    t_art_mbid, t_art_name = artist_maps(target)
    t_alb_mbid, t_alb_name = album_maps(target)
    gmap = genre_map(target)

    art_id_map: dict[int, int] = {}
    similar_pending: list[tuple[int, list]] = []

    # ── Artistas
    n_art = 0
    for r in src.execute('SELECT * FROM artists'):
        mbid = col(r, 'mbid')
        tid  = (t_art_mbid.get(mbid) if mbid else None) or t_art_name.get(norm(r['name']))
        if not tid:
            continue
        art_id_map[r['id']] = tid

        fields = {}
        # formed_year directo
        fy = col(r, 'formed_year')
        if fy:
            fields['formed_year'] = fy
        # country: columna 'origin' en musica_local
        for src_col, dst_col in (('origin', 'country'), ('img', 'img_url')):
            v = col(r, src_col)
            if v:
                fields[dst_col] = v

        if fields:
            coalesce_update(target, 'artists', 'id', tid, fields)
            n_art += 1

        # Tags → artist_genres
        for tag in parse_list(col(r, 'tags'))[:10]:
            name = tag.get('name', tag) if isinstance(tag, dict) else str(tag)
            gid  = get_or_create_genre(target, gmap, name)
            if gid:
                target.execute(
                    'INSERT OR IGNORE INTO artist_genres(artist_id, genre_id, weight) VALUES(?,?,?)',
                    (tid, gid, 1.0)
                )

        sim_raw = col(r, 'similar_artists')
        if sim_raw:
            similar_pending.append((tid, parse_list(sim_raw)))

    target.commit()
    print(f'  Artistas actualizados : {n_art}')

    # ── Álbumes: year, label, producers directamente en albums
    n_alb = 0
    for r in src.execute('SELECT * FROM albums'):
        tid_art = art_id_map.get(r['artist_id'])
        if not tid_art:
            continue
        mbid = col(r, 'musicbrainz_albumid') or col(r, 'mbid')
        tid  = (t_alb_mbid.get(mbid) if mbid else None) \
               or t_alb_name.get((norm(r['name']), tid_art))
        if not tid:
            continue

        fields = {}
        # year puede ser TEXT en musica_local
        for src_col, dst_col in (('year', 'year'), ('originalyear', 'originalyear')):
            v = col(r, src_col)
            if v:
                try:
                    fields[dst_col] = int(str(v)[:4])
                except Exception:
                    pass
        for c in ('label',):
            v = col(r, c)
            if v:
                fields[c] = v

        if fields:
            coalesce_update(target, 'albums', 'id', tid, fields)
            n_alb += 1

        # producers/engineers → album_metadata
        prods = col(r, 'producers')
        engs  = col(r, 'engineers')
        if prods or engs:
            target.execute('INSERT OR IGNORE INTO album_metadata(album_id) VALUES(?)', (tid,))
            if prods:
                target.execute(
                    'UPDATE album_metadata SET producers = COALESCE(producers, ?) WHERE album_id = ?',
                    (prods, tid)
                )
            if engs:
                target.execute(
                    'UPDATE album_metadata SET engineers = COALESCE(engineers, ?) WHERE album_id = ?',
                    (engs, tid)
                )

        # genre → album_genres
        for g in parse_list(col(r, 'genre')):
            name = g.get('name', g) if isinstance(g, dict) else str(g)
            gid  = get_or_create_genre(target, gmap, name)
            if gid:
                target.execute(
                    'INSERT OR IGNORE INTO album_genres(album_id, genre_id, weight) VALUES(?,?,?)',
                    (tid, gid, 1.0)
                )

    target.commit()
    print(f'  Álbumes actualizados  : {n_alb}')

    # ── album_metacritic → metacritic_score
    n_mc = 0
    try:
        for r in src.execute('''
            SELECT am.metascore, al.mbid AS musicbrainz_albumid, al.name, al.artist_id
            FROM album_metacritic am
            JOIN albums al ON al.id = am.album_id
            WHERE am.metascore IS NOT NULL
        '''):
            tid_art = art_id_map.get(r['artist_id'])
            if not tid_art:
                continue
            mbid = col(r, 'musicbrainz_albumid')
            tid  = (t_alb_mbid.get(mbid) if mbid else None) \
                   or t_alb_name.get((norm(r['name']), tid_art))
            if not tid:
                continue
            target.execute(
                'UPDATE albums SET metacritic_score = COALESCE(metacritic_score, ?) WHERE id = ?',
                (r['metascore'], tid)
            )
            n_mc += 1
    except Exception as e:
        print(f'  [aviso] album_metacritic: {e}')
    target.commit()
    print(f'  metacritic_score act. : {n_mc}')

    # ── album_aoty → aoty_*_score
    n_aoty = 0
    try:
        for r in src.execute('''
            SELECT aa.critic_score, aa.user_score, al.mbid AS musicbrainz_albumid, al.name, al.artist_id
            FROM album_aoty aa
            JOIN albums al ON al.id = aa.album_id
            WHERE aa.critic_score IS NOT NULL OR aa.user_score IS NOT NULL
        '''):
            tid_art = art_id_map.get(r['artist_id'])
            if not tid_art:
                continue
            mbid = col(r, 'musicbrainz_albumid')
            tid  = (t_alb_mbid.get(mbid) if mbid else None) \
                   or t_alb_name.get((norm(r['name']), tid_art))
            if not tid:
                continue
            if col(r, 'critic_score') is not None:
                target.execute(
                    'UPDATE albums SET aoty_critic_score = COALESCE(aoty_critic_score, ?) WHERE id = ?',
                    (r['critic_score'], tid)
                )
            if col(r, 'user_score') is not None:
                target.execute(
                    'UPDATE albums SET aoty_user_score = COALESCE(aoty_user_score, ?) WHERE id = ?',
                    (r['user_score'], tid)
                )
            n_aoty += 1
    except Exception as e:
        print(f'  [aviso] album_aoty: {e}')
    target.commit()
    print(f'  aoty_scores act.      : {n_aoty}')

    src.close()
    return similar_pending


# ── Poblar artist_similarities ────────────────────────────────

def populate_similarities(target, all_similar: list[tuple[int, list]]):
    print('\n━━ Poblando artist_similarities…')
    _, name_map = artist_maps(target)

    inserted = skipped = 0
    for artist_id, entries in all_similar:
        for entry in entries:
            if isinstance(entry, dict):
                name  = entry.get('name', '')
                score = float(entry.get('match', 0.5))
            else:
                name  = str(entry)
                score = 0.5

            sim_id = name_map.get(norm(name))
            if not sim_id or sim_id == artist_id:
                skipped += 1
                continue

            target.execute('''
                INSERT OR IGNORE INTO artist_similarities
                    (artist_id, similar_artist_id, score, source)
                VALUES (?, ?, ?, 'lastfm')
            ''', (artist_id, sim_id, min(max(score, 0.0), 1.0)))
            inserted += 1

    target.commit()
    print(f'  Pares insertados      : {inserted}')
    print(f'  No resueltos (sin ID) : {skipped}')


# ── Main ──────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description='Migración one-shot: musthear/musica_local → normalized DB'
    )
    parser.add_argument('--target',       default=str(DEFAULT_TARGET),
                        help=f'BD destino (default: {DEFAULT_TARGET})')
    parser.add_argument('--musthear',     default=None,
                        help='Ruta a musthear.db')
    parser.add_argument('--musica-local', default=None, dest='musica_local',
                        help='Ruta a musica_local.db')
    args = parser.parse_args()

    if not args.musthear and not args.musica_local:
        parser.error('Especifica al menos --musthear o --musica-local')

    target = connect(args.target)
    print(f'Target: {args.target}')

    # 1. Crear tabla artist_similarities
    create_similarities_table(target)

    # 2. Migrar fuentes
    all_similar: list[tuple[int, list]] = []

    if args.musthear:
        p = Path(args.musthear)
        if not p.exists():
            print(f'[ERROR] No existe: {p}')
        else:
            all_similar += migrate_musthear(target, p)

    if args.musica_local:
        p = Path(args.musica_local)
        if not p.exists():
            print(f'[ERROR] No existe: {p}')
        else:
            all_similar += migrate_musica_local(target, p)

    # 3. Poblar artist_similarities
    if all_similar:
        populate_similarities(target, all_similar)

    # 4. Stats finales
    print('\n━━ Resumen final')
    for table in ('artists', 'albums', 'album_metadata', 'album_genres',
                  'artist_genres', 'artist_similarities'):
        try:
            n = target.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
            print(f'  {table:<25} {n:>7} filas')
        except Exception:
            pass

    target.close()
    print('\n✓ Migración completada')


if __name__ == '__main__':
    main()
