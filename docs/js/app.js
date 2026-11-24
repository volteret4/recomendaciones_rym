// ── Constantes ────────────────────────────────────────────────
const STORAGE_KEY = 'musiccircle_user';

// Usernames exactos tal como están en la BD (y en los nombres de fichero JSON)
export const USERS = [
  'EliasJ72', 'Frikomid', 'GabredMared', 'Lonsonxd', 'Nubis84',
  'Rocky_stereo', 'alberto_gu', 'paqueradejere', 'sdecandelario',
  'BipolarMuzik', 'verygooood',
];

// Colores determinísticos por usuario
const USER_COLORS = [
  '#3b82f6','#06b6d4','#10b981','#f59e0b','#ec4899',
  '#8b5cf6','#ef4444','#14b8a6','#f97316','#84cc16','#a78bfa',
];
export function userColor(username) {
  return USER_COLORS[USERS.indexOf(username) % USER_COLORS.length] ?? '#8b5cf6';
}
export function userInitials(username) {
  return username.slice(0, 2).toUpperCase();
}

// Bloque al que pertenece cada motor (para colorear badges)
export const ENGINE_BLOCK = {
  collab_direct: 'amigos', genre_bridge: 'amigos', discovery_chain: 'amigos',
  trending_group: 'amigos', musical_twin: 'amigos', anti_bubble: 'amigos',
  sync_listen: 'amigos', deep_discography: 'amigos', taste_inheritance: 'amigos',
  group_consensus: 'amigos',
  similar_cross_group: 'similitud', similar_transitive: 'similitud',
  tag_profile_match: 'similitud', tag_top_artists: 'similitud', track_similarity: 'similitud',
  collaboration_graph: 'relaciones', influence_tree: 'relaciones',
  label_curator: 'relaciones', shared_producers: 'relaciones', member_network: 'relaciones',
  rabbit_hole: 'temporal', seasonal: 'temporal', adoption_pace: 'temporal',
  rediscovery_cycle: 'temporal', hook_speed: 'temporal', musical_lineage: 'temporal',
  discogs_styles: 'generos', rating_curator: 'generos', critical_dissonance: 'generos',
  decade_explorer: 'generos', country_affinity: 'generos',
  skip_aware: 'computado', loyalty_based: 'computado', diversity_calibrated: 'computado',
  colistening_cluster: 'computado', artist2vec: 'computado', markov_transition: 'computado',
  guilty_pleasure: 'computado', duration_energy: 'computado',
  complete_collection: 'computado', missing_link: 'computado', narrative: 'computado',
};

export const BLOCK_COLOR = {
  amigos:     'var(--c-amigos)',
  similitud:  'var(--c-similitud)',
  relaciones: 'var(--c-relaciones)',
  temporal:   'var(--c-temporal)',
  generos:    'var(--c-generos)',
  computado:  'var(--c-computado)',
};

export const ENGINE_LABELS = {
  collab_direct: 'Colaborativo', musical_twin: 'Gemelo musical',
  anti_bubble: 'Anti-burbuja', group_consensus: 'Consenso grupo',
  genre_bridge: 'Puente géneros', trending_group: 'Trending',
  deep_discography: 'Discografía', label_curator: 'Sello',
  shared_producers: 'Productor', discovery_chain: 'Cadena descubrimiento',
  taste_inheritance: 'Herencia gustos', similar_cross_group: 'Similar+grupo',
  similar_transitive: 'Similar transitivo', tag_profile_match: 'Perfil tags',
  tag_top_artists: 'Top por tag', track_similarity: 'Similar por track',
  collaboration_graph: 'Colaboraciones', influence_tree: 'Influencias',
  member_network: 'Red miembros', rabbit_hole: 'Rabbit hole',
  seasonal: 'Estacional', adoption_pace: 'Ritmo adopción',
  rediscovery_cycle: 'Re-descubrimiento', hook_speed: 'Enganche rápido',
  musical_lineage: 'Linaje musical', discogs_styles: 'Estilos Discogs',
  rating_curator: 'Ratings', critical_dissonance: 'Disonancia crítica',
  decade_explorer: 'Década', country_affinity: 'País',
  skip_aware: 'Skip-aware', loyalty_based: 'Fidelidad',
  diversity_calibrated: 'Diversidad', colistening_cluster: 'Co-escucha',
  artist2vec: 'Artist2Vec', markov_transition: 'Markov',
  guilty_pleasure: 'Guilty pleasure', duration_energy: 'Energía/duración',
  complete_collection: 'Completar colección', missing_link: 'Eslabón perdido',
  narrative: 'Narrativo',
};

export const ENGINE_DESCRIPTIONS = {
  collab_direct:       'Artistas que escuchan tus amigos pero tú no, ponderado por similitud de gustos e intensidad de escucha.',
  musical_twin:        'Todo lo que escucha tu gemelo musical: el usuario del grupo con gustos más similares a los tuyos.',
  anti_bubble:         'Artistas únicos de un solo miembro del grupo que encajan con tu perfil de géneros.',
  group_consensus:     'Artistas escuchados por la mayoría del grupo que aún no has descubierto.',
  genre_bridge:        'Géneros que un amigo escucha mucho y tú apenas tocas — un puente hacia música adyacente.',
  trending_group:      'Artistas con un spike de escuchas reciente en el grupo respecto a su media histórica.',
  deep_discography:    'Álbumes de artistas que ya escuchas, muy escuchados por tus amigos pero que tú no has explorado.',
  label_curator:       'Otros artistas del mismo sello discográfico que ya escuchas.',
  shared_producers:    'Artistas producidos por el mismo productor de álbumes que ya te gustan.',
  discovery_chain:     'Varios amigos descubrieron este artista poco después de empezar con otro que tú ya escuchas.',
  taste_inheritance:   'Lo que tus amigos descubrieron después de su fase con un artista que tú escuchas ahora.',
  similar_cross_group: 'Artistas similares según LastFM, además validados por alguien del grupo.',
  similar_transitive:  'Dos saltos de similitud (A→B→C), validado por el grupo.',
  tag_profile_match:   'Artistas cuyos tags de LastFM encajan con tu perfil de géneros.',
  tag_top_artists:     'Artistas top de los tags que más escuchas según LastFM.',
  track_similarity:    'Artistas similares a tus tracks más escuchados.',
  collaboration_graph: 'Han colaborado directamente con artistas que ya escuchas.',
  influence_tree:      'Influencias directas de tus artistas favoritos, o artistas que ellos influenciaron.',
  member_network:      'Proyectos paralelos y solistas de miembros de bandas que ya escuchas.',
  rabbit_hole:         'Rabbit hole de un amigo: descubrió varios artistas de este género en muy poco tiempo.',
  seasonal:            'El grupo tiende a escuchar más a este artista en esta época del año.',
  adoption_pace:       'Si eres early adopter, lo más nicho; si eres follower, lo que los early adopters descubrieron hace meses.',
  rediscovery_cycle:   'Un amigo lo dejó y volvió a él varias veces — señal de gusto profundo.',
  hook_speed:          'Artistas que engancharon rápido a amigos compatibles (muchos scrobbles en la primera semana).',
  musical_lineage:     'Siguiente paso en la cadena de descubrimiento de un amigo: tú ya escuchas los primeros eslabones.',
  discogs_styles:      'Estilos de Discogs (taxonomía más granular) que coinciden con tu perfil.',
  rating_curator:      'Bien valorado por la crítica en géneros que coinciden con tus gustos.',
  critical_dissonance: 'Gran diferencia entre puntuación de crítica y del público — hidden gem o guilty pleasure.',
  decade_explorer:     'Artistas de las décadas que más escuchas.',
  country_affinity:    'Artistas del mismo país de origen que tus escuchas habituales.',
  skip_aware:          'Perfil recalculado descartando tracks probablemente saltados.',
  loyalty_based:       'Géneros con alta fidelidad — lo que escuchas de forma constante, no por modas.',
  diversity_calibrated:'Recomendaciones calibradas según tu índice de diversidad musical.',
  colistening_cluster: 'Artistas del mismo cluster de co-escucha: aparecen juntos en las mismas sesiones.',
  artist2vec:          'Embeddings de artistas: cercanos en el espacio vectorial entrenado con sesiones de escucha.',
  markov_transition:   'Cadenas de Markov: el grupo suele escuchar este artista justo después de los que tú escuchas.',
  guilty_pleasure:     'Escuchado en horarios inusuales o sesiones aisladas — posible gusto oculto de un amigo.',
  duration_energy:     'Perfil de duración de tracks similar al tuyo (proxy de energía y estilo).',
  complete_collection: 'Escuchas 4 de 5 artistas clave de una escena — este completa el set.',
  missing_link:        'Puente entre tus gustos y los de un amigo: mezcla géneros de ambos mundos.',
  narrative:           'Explicación narrativa combinando razones de múltiples motores.',
};

// ── Estado global ─────────────────────────────────────────────
export const state = {
  user: null,
  data: { recommendations: null, profile: null },
};

// ── Storage ───────────────────────────────────────────────────
export function getStoredUser() {
  return localStorage.getItem(STORAGE_KEY);
}
export function clearStoredUser() {
  localStorage.removeItem(STORAGE_KEY);
}

// ── Helpers ───────────────────────────────────────────────────
export function getApp() {
  return document.getElementById('app');
}

async function fetchJSON(url) {
  try {
    const res = await fetch(url);
    return res.ok ? res.json() : null;
  } catch {
    return null;
  }
}

// ── Navegación ────────────────────────────────────────────────
export async function selectUser(username) {
  state.user = username;
  localStorage.setItem(STORAGE_KEY, username);

  getApp().innerHTML = `
    <div class="loading">
      <div class="spinner"></div>
      <p>Cargando recomendaciones para <strong>${username}</strong>…</p>
    </div>`;

  const [recommendations, profile] = await Promise.all([
    fetchJSON(`data/recommendations/${username}.json`),
    fetchJSON(`data/profiles/${username}.json`),
  ]);
  state.data = { recommendations, profile };

  const { renderRecommendations } = await import('./views/recommendations.js');
  renderRecommendations();
}

export async function goHome() {
  state.user = null;
  state.data = { recommendations: null, profile: null };
  const { renderHome } = await import('./views/home.js');
  renderHome();
}

// ── Init ──────────────────────────────────────────────────────
(async () => {
  const stored = getStoredUser();
  if (stored && USERS.includes(stored)) {
    await selectUser(stored);
  } else {
    const { renderHome } = await import('./views/home.js');
    renderHome();
  }
})();
