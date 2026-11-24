"""
Motores de cadenas de descubrimiento temporal (Bloque A):
  - discovery_chain   (Motor 03)
  - taste_inheritance (Motor 09)
  - sync_listen       (Motor 07)
"""
import math
from collections import defaultdict
from .base import RecommendationEngine, EngineResult


class DiscoveryChainEngine(RecommendationEngine):
    """
    Motor 03 — Cadena de Descubrimiento.
    Varios amigos descubrieron este artista poco después de empezar
    con otro que tú ya escuchas — indica que es el "siguiente paso" natural.
    """
    engine_id   = 'discovery_chain'
    engine_name = 'Cadena de Descubrimiento'
    WINDOW_SECS = 90 * 86400   # 90 días tras descubrir el seed

    def generate(self) -> list[EngineResult]:
        first_listens = self.ctx.get('user_first_listens', {})
        if not first_listens:
            return []

        candidates = self.candidates()
        # Semillas: top 50 artistas del target (para acotar la búsqueda)
        top_seeds = sorted(
            self.target_artist_counts.items(), key=lambda x: x[1], reverse=True
        )[:50]
        seed_ids = {aid for aid, _ in top_seeds}

        chain_scores: dict[int, list[tuple[float, str, int]]] = defaultdict(list)

        for friend, sim in self.other_users():
            if sim < 0.05:
                continue
            friend_first = first_listens.get(friend, {})
            if not friend_first:
                continue

            # Construir índice temporal del amigo: sorted list de (ts, artist_id)
            friend_sorted = sorted(friend_first.items(), key=lambda x: x[1])

            for seed_id in seed_ids:
                seed_ts = friend_first.get(seed_id)
                if seed_ts is None:
                    continue

                window_end = seed_ts + self.WINDOW_SECS
                for next_id, next_ts in friend_sorted:
                    if next_ts <= seed_ts:
                        continue
                    if next_ts > window_end:
                        break
                    if next_id == seed_id or next_id not in candidates:
                        continue
                    proximity = 1.0 - (next_ts - seed_ts) / self.WINDOW_SECS
                    chain_scores[next_id].append((sim * proximity, friend, seed_id))

        return self._build_results(chain_scores)

    def _build_results(self, chain_scores: dict) -> list[EngineResult]:
        results = []
        for artist_id, entries in chain_scores.items():
            total_score = sum(s for s, _, _ in entries)
            best_score, best_friend, seed_id = max(entries, key=lambda x: x[0])
            seed_name = self._artist_name(seed_id)
            n = len(set(f for _, f, _ in entries))
            results.append(EngineResult(
                artist_id=artist_id,
                score=total_score,
                explanation=(
                    f"{best_friend} descubrió este artista poco después de "
                    f"empezar con {seed_name}, que tú también escuchas."
                ),
                metadata={'chain_friend': best_friend, 'seed_artist': seed_name, 'n_friends': n},
            ))
        return results

    def _artist_name(self, artist_id: int) -> str:
        if 'artist_name_cache' not in self.ctx:
            self.ctx['artist_name_cache'] = {}
        cache = self.ctx['artist_name_cache']
        if artist_id not in cache:
            row = self.conn.execute('SELECT name FROM artists WHERE id = ?', (artist_id,)).fetchone()
            cache[artist_id] = row['name'] if row else '?'
        return cache[artist_id]


class TasteInheritanceEngine(RecommendationEngine):
    """
    Motor 09 — Herencia de Gustos.
    Lo que tus amigos descubrieron después de su "fase" con un artista
    que tú escuchas ahora — el siguiente paso natural en su evolución musical.
    """
    engine_id   = 'taste_inheritance'
    engine_name = 'Herencia de Gustos'
    INHERIT_MIN_SECS = 30 * 86400   # mín 30 días después del seed
    INHERIT_MAX_SECS = 180 * 86400  # máx 6 meses después del seed

    def generate(self) -> list[EngineResult]:
        first_listens = self.ctx.get('user_first_listens', {})
        if not first_listens:
            return []

        candidates = self.candidates()
        top_seeds = sorted(
            self.target_artist_counts.items(), key=lambda x: x[1], reverse=True
        )[:40]
        seed_ids = {aid for aid, _ in top_seeds}
        seed_counts = dict(top_seeds)

        inherited: dict[int, list[tuple[float, str, int]]] = defaultdict(list)

        for friend, sim in self.other_users():
            if sim < 0.05:
                continue
            friend_counts = self.ctx['user_artists'].get(friend, {})
            friend_first  = first_listens.get(friend, {})
            if not friend_first:
                continue

            for seed_id in seed_ids:
                seed_ts = friend_first.get(seed_id)
                if seed_ts is None:
                    continue

                inherit_start = seed_ts + self.INHERIT_MIN_SECS
                inherit_end   = seed_ts + self.INHERIT_MAX_SECS

                for next_id, next_ts in friend_first.items():
                    if next_id == seed_id or next_id not in candidates:
                        continue
                    if inherit_start <= next_ts <= inherit_end:
                        engagement = math.log1p(friend_counts.get(next_id, 0))
                        score = sim * engagement * math.log1p(seed_counts[seed_id])
                        inherited[next_id].append((score, friend, seed_id))

        results = []
        for artist_id, entries in inherited.items():
            total_score = sum(s for s, _, _ in entries)
            best_score, best_friend, seed_id = max(entries, key=lambda x: x[0])
            seed_name = self._artist_name(seed_id)
            n = len(set(f for _, f, _ in entries))
            results.append(EngineResult(
                artist_id=artist_id,
                score=total_score,
                explanation=(
                    f"Después de su fase con {seed_name}, {best_friend} descubrió "
                    f"este artista — y tú también escuchas {seed_name}."
                ),
                metadata={'friend': best_friend, 'seed_artist': seed_name, 'n_friends': n},
            ))
        return results

    def _artist_name(self, artist_id: int) -> str:
        if 'artist_name_cache' not in self.ctx:
            self.ctx['artist_name_cache'] = {}
        cache = self.ctx['artist_name_cache']
        if artist_id not in cache:
            row = self.conn.execute('SELECT name FROM artists WHERE id = ?', (artist_id,)).fetchone()
            cache[artist_id] = row['name'] if row else '?'
        return cache[artist_id]


class SyncListenEngine(RecommendationEngine):
    """
    Motor 07 — Escucha Sincronizada.
    Artistas que varios miembros del grupo descubrieron en la misma ventana
    temporal — indica tendencia genuina compartida, no coincidencia.
    """
    engine_id   = 'sync_listen'
    engine_name = 'Escucha Sincronizada'
    SYNC_WINDOW_SECS = 60 * 86400  # 60 días = descubrimiento sincronizado
    MIN_SYNC_USERS   = 3

    def generate(self) -> list[EngineResult]:
        first_listens = self.ctx.get('user_first_listens', {})
        if not first_listens:
            return []

        candidates = self.candidates()

        # Recopilar timestamps de descubrimiento de cada artista candidato por cada amigo
        artist_discoveries: dict[int, list[tuple[str, int]]] = defaultdict(list)
        for username, fl_dict in first_listens.items():
            if username == self.target_username:
                continue
            for artist_id, ts in fl_dict.items():
                if artist_id in candidates:
                    artist_discoveries[artist_id].append((username, ts))

        sim_map = dict(self.other_users())
        results = []

        for artist_id, discoveries in artist_discoveries.items():
            if len(discoveries) < self.MIN_SYNC_USERS:
                continue

            # Ventana deslizante para encontrar el mayor grupo sincronizado
            discoveries.sort(key=lambda x: x[1])
            best_users: list[str] = []
            for i, (_, ts_i) in enumerate(discoveries):
                window = [u for u, ts in discoveries[i:] if ts - ts_i <= self.SYNC_WINDOW_SECS]
                if len(window) > len(best_users):
                    best_users = window

            if len(best_users) < self.MIN_SYNC_USERS:
                continue

            sync_sim = sum(sim_map.get(u, 0.0) for u in best_users)
            score = math.log1p(len(best_users)) * (sync_sim / len(best_users))

            names_str = ', '.join(best_users[:3]) + ('…' if len(best_users) > 3 else '')
            results.append(EngineResult(
                artist_id=artist_id,
                score=score,
                explanation=(
                    f"{len(best_users)} amigos ({names_str}) descubrieron este "
                    f"artista al mismo tiempo — tendencia compartida del grupo."
                ),
                metadata={'sync_users': best_users, 'sync_count': len(best_users)},
            ))

        return results
