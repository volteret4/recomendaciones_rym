#!/usr/bin/env python3
"""
One-shot: reestructura columnas de imágenes en artists.

Antes: img_url (rutas locales o URLs lastfm), img_urls (JSON con objetos/strings)
Después: img_lastfm, img_spotify, img_discogs  +  img_url = mejor URL disponible

Uso:
    python scripts/migrate_image_columns.py
    python scripts/migrate_image_columns.py --db /ruta/alternativa.db
    python scripts/migrate_image_columns.py --dry-run
"""
import argparse
import json
import sqlite3
from pathlib import Path

ROOT           = Path(__file__).resolve().parent.parent
DEFAULT_TARGET = ROOT / 'lastfm_cache_rym_new_normalized.db'


def connect(path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL')
    return conn


def is_local_path(url: str) -> bool:
    return url.startswith('/') or url.startswith('~') or ':\\' in url


def is_lastfm_url(url: str) -> bool:
    return 'lastfm' in url or 'freetls.fastly.net' in url


def pick_spotify_url(urls: list[str]) -> str | None:
    """De una lista de URLs Spotify elige la de mayor resolución (640px = 'e5eb' en la ruta)."""
    spotify = [u for u in urls if 'scdn.co' in u]
    if not spotify:
        return None
    # Spotify sirve 3 tamaños; el prefijo del ID en la URL es distinto por tamaño.
    # El orden en la lista original suele ser grande→pequeño; nos quedamos con el primero.
    return spotify[0]


def parse_img_urls(raw: str) -> tuple[str | None, str | None]:
    """
    Parsea img_urls JSON y devuelve (spotify_url, discogs_url).
    Soporta dos formatos:
      - [{"url": "...", "source": "discogs|unknown", ...}, ...]
      - ["https://i.scdn.co/...", ...]
    """
    if not raw:
        return None, None
    try:
        data = json.loads(raw)
    except Exception:
        return None, None

    spotify_candidates = []
    discogs_url = None

    for item in data:
        if isinstance(item, dict):
            url = item.get('url', '')
            src = item.get('source', '')
            if not url or is_local_path(url):
                continue
            if src == 'discogs' or 'discogs.com' in url:
                if discogs_url is None:
                    discogs_url = url
            elif 'scdn.co' in url:
                spotify_candidates.append(url)
        elif isinstance(item, str):
            if 'scdn.co' in item:
                spotify_candidates.append(item)
            elif 'discogs.com' in item and discogs_url is None:
                discogs_url = item

    return pick_spotify_url(spotify_candidates), discogs_url


def migrate(db_path: Path, dry_run: bool):
    print(f'DB: {db_path}')
    conn = connect(db_path)

    # ── 1. Añadir columnas nuevas si no existen ───────────────────────────────
    existing = {r[1] for r in conn.execute("PRAGMA table_info(artists)")}
    for col in ('img_lastfm', 'img_spotify', 'img_discogs'):
        if col not in existing:
            print(f'  + columna artists.{col}')
            if not dry_run:
                conn.execute(f'ALTER TABLE artists ADD COLUMN {col} TEXT')
    if not dry_run:
        conn.commit()

    # ── 2. Procesar cada artista ──────────────────────────────────────────────
    rows = conn.execute('SELECT id, img_url, img_urls FROM artists').fetchall()

    stats = {'lastfm': 0, 'spotify': 0, 'discogs': 0, 'img_url_cleared': 0}

    updates = []   # (img_lastfm, img_spotify, img_discogs, img_url, id)

    for r in rows:
        artist_id = r['id']
        current_img_url  = r['img_url']
        current_img_urls = r['img_urls']

        img_lastfm  = None
        img_spotify = None
        img_discogs = None

        # Extraer de img_urls JSON
        if current_img_urls:
            img_spotify, img_discogs = parse_img_urls(current_img_urls)

        # img_url: si es URL lastfm → img_lastfm; si es local → ignorar
        if current_img_url:
            if is_lastfm_url(current_img_url) and not is_local_path(current_img_url):
                img_lastfm = current_img_url
            # Si es ruta local no la guardamos en ningún sitio

        if img_lastfm:
            stats['lastfm'] += 1
        if img_spotify:
            stats['spotify'] += 1
        if img_discogs:
            stats['discogs'] += 1

        # img_url canónica: mejor disponible (lastfm > spotify > discogs)
        best = img_lastfm or img_spotify or img_discogs

        updates.append((img_lastfm, img_spotify, img_discogs, best, artist_id))

    if dry_run:
        print(f'  [dry-run] Se procesarían {len(updates)} artistas')
        print(f'  img_lastfm  : {stats["lastfm"]}')
        print(f'  img_spotify : {stats["spotify"]}')
        print(f'  img_discogs : {stats["discogs"]}')
        conn.close()
        return

    # ── 3. Aplicar updates en lote ────────────────────────────────────────────
    conn.executemany('''
        UPDATE artists
        SET img_lastfm  = COALESCE(img_lastfm,  ?),
            img_spotify = COALESCE(img_spotify, ?),
            img_discogs = COALESCE(img_discogs, ?),
            img_url     = ?,
            img_urls    = NULL
        WHERE id = ?
    ''', updates)
    conn.commit()

    # ── 4. Estadísticas finales ───────────────────────────────────────────────
    print(f'  Artistas procesados : {len(updates)}')
    print(f'  img_lastfm poblado  : {stats["lastfm"]}')
    print(f'  img_spotify poblado : {stats["spotify"]}')
    print(f'  img_discogs poblado : {stats["discogs"]}')

    # Verificación
    for col in ('img_lastfm', 'img_spotify', 'img_discogs', 'img_url'):
        n = conn.execute(
            f'SELECT COUNT(*) FROM artists WHERE {col} IS NOT NULL'
        ).fetchone()[0]
        print(f'  {col:<15} no-NULL: {n}')

    conn.close()
    print('✓ Migración de imágenes completada')


def main():
    parser = argparse.ArgumentParser(description='Migra columnas de imagen en artists')
    parser.add_argument('--db', default=str(DEFAULT_TARGET))
    parser.add_argument('--dry-run', action='store_true',
                        help='Solo muestra stats sin modificar la BD')
    args = parser.parse_args()

    migrate(Path(args.db), args.dry_run)


if __name__ == '__main__':
    main()
