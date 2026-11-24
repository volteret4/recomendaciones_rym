import {
  ENGINE_BLOCK, BLOCK_COLOR,
  ENGINE_LABELS, ENGINE_DESCRIPTIONS,
  userColor, userInitials,
} from '../app.js';

export function openPanel(rec) {
  const panel   = document.getElementById('detail-panel');
  const overlay = document.getElementById('panel-overlay');
  if (!panel || !overlay) return;

  panel.innerHTML = buildPanelHTML(rec);
  panel.setAttribute('aria-hidden', 'false');
  panel.classList.add('open');
  overlay.classList.add('open');
  document.body.classList.add('panel-open');

  panel.querySelector('#panel-close')?.addEventListener('click', closePanel);
}

export function closePanel() {
  const panel   = document.getElementById('detail-panel');
  const overlay = document.getElementById('panel-overlay');
  panel?.classList.remove('open');
  overlay?.classList.remove('open');
  panel?.setAttribute('aria-hidden', 'true');
  document.body.classList.remove('panel-open');
}

// ── HTML ──────────────────────────────────────────────────────
function buildPanelHTML(rec) {
  const { artist, final_score, engines = {},
          friends_who_listen = [], recommended_album,
          explanation_short } = rec;

  const scorePercent = Math.round((final_score ?? 0) * 100);

  return `
    <div class="panel-inner">
      <button class="panel-close-btn" id="panel-close" aria-label="Cerrar">✕</button>

      <!-- Portada -->
      <div class="panel-cover">
        ${artist?.cover_url
          ? `<img src="${artist.cover_url}" alt="${artist?.name}" loading="lazy">`
          : `<div class="panel-cover-placeholder">🎵</div>`}
      </div>

      <!-- Nombre y meta -->
      <div class="panel-artist-name">${artist?.name ?? '—'}</div>
      ${renderMeta(artist)}

      <!-- Score -->
      <div class="panel-score-row">
        <div class="score-bar-bg" style="flex:1">
          <div class="score-bar-fill" style="width:${scorePercent}%"></div>
        </div>
        <span class="score-value">${scorePercent}%</span>
      </div>

      ${explanation_short ? `<p class="panel-explanation">${explanation_short}</p>` : ''}

      <!-- YouTube placeholder -->
      ${renderYouTube(artist)}

      <!-- Motores -->
      <h3 class="panel-section-title">Por qué se recomienda</h3>
      <div class="panel-engines">
        ${renderEngines(engines)}
      </div>

      <!-- Amigos -->
      ${friends_who_listen.length ? `
        <h3 class="panel-section-title">Amigos que lo escuchan</h3>
        <div class="panel-friends">
          ${renderFriends(friends_who_listen)}
        </div>` : ''}

      <!-- Álbum recomendado -->
      ${recommended_album ? `
        <h3 class="panel-section-title">Empieza por</h3>
        <div class="panel-album">
          <div class="panel-album-icon">💿</div>
          <div>
            <div class="panel-album-name">${recommended_album.name}</div>
            ${recommended_album.year ? `<div class="panel-album-year">${recommended_album.year}</div>` : ''}
          </div>
        </div>` : ''}

      <!-- Links externos -->
      ${renderLinks(artist)}
    </div>`;
}

function renderMeta(artist) {
  if (!artist) return '';
  const parts = [];
  if (artist.country) parts.push(countryFlag(artist.country) + ' ' + artist.country);
  if (artist.formed_year) parts.push(artist.formed_year);
  const genres = (artist.genres ?? []).slice(0, 4)
    .map(g => `<span class="genre-pill">${g}</span>`).join('');
  return `
    ${parts.length ? `<div class="panel-meta">${parts.join(' · ')}</div>` : ''}
    ${genres ? `<div class="panel-genres">${genres}</div>` : ''}`;
}

function renderYouTube(artist) {
  if (!artist?.name) return '';
  const query = encodeURIComponent(artist.name);
  const searchUrl = `https://www.youtube.com/results?search_query=${query}`;
  // En la fase de enriquecimiento esto será un embed real
  return `
    <div class="panel-youtube-placeholder">
      <div class="panel-youtube-icon">▶</div>
      <div>
        <div style="font-weight:600;font-size:0.9rem">${artist.name} en YouTube</div>
        <div style="font-size:0.78rem;color:var(--muted)">Disponible tras la fase de enriquecimiento</div>
      </div>
      <a class="link-btn" href="${searchUrl}" target="_blank" rel="noopener" style="margin-left:auto">Buscar</a>
    </div>`;
}

function renderEngines(engines) {
  return Object.entries(engines).map(([id, data]) => {
    const block = ENGINE_BLOCK[id] ?? 'computado';
    const color = BLOCK_COLOR[block] ?? 'var(--c-computado)';
    const label = ENGINE_LABELS[id] ?? id;
    const desc  = ENGINE_DESCRIPTIONS[id] ?? '';
    const score = data?.score != null ? Math.round(data.score * 100) : null;
    const expl  = data?.explanation ?? '';
    return `
      <div class="panel-engine-item">
        <div class="panel-engine-header">
          <span class="engine-badge"
            style="color:${color};border-color:color-mix(in srgb,${color} 30%,transparent);background:color-mix(in srgb,${color} 10%,transparent)"
            >${label}</span>
          ${score != null ? `<span class="score-value" style="font-size:0.75rem">${score}%</span>` : ''}
        </div>
        ${desc ? `<p class="panel-engine-desc">${desc}</p>` : ''}
        ${expl && expl !== desc ? `<p class="panel-engine-expl">${expl}</p>` : ''}
      </div>`;
  }).join('');
}

function renderFriends(friends) {
  return friends.slice(0, 8).map(f => {
    const color = userColor(f.username);
    return `<div class="panel-friend-chip">
      <span class="avatar" style="background:${color};width:28px;height:28px;font-size:0.65rem">${userInitials(f.username)}</span>
      <div>
        <div style="font-size:0.8rem;font-weight:600">${f.username}</div>
        ${f.scrobbles ? `<div style="font-size:0.72rem;color:var(--muted)">${f.scrobbles} scrobbles</div>` : ''}
      </div>
    </div>`;
  }).join('');
}

function renderLinks(artist) {
  if (!artist) return '';
  const links = [
    artist.spotify_url  && { href: artist.spotify_url,  label: 'Spotify'  },
    artist.youtube_url  && { href: artist.youtube_url,  label: 'YouTube'  },
    artist.lastfm_url   && { href: artist.lastfm_url,   label: 'Last.fm'  },
    artist.bandcamp_url && { href: artist.bandcamp_url, label: 'Bandcamp' },
    artist.rym_url      && { href: artist.rym_url,      label: 'RYM'      },
  ].filter(Boolean);
  if (!links.length) return '';
  return `
    <h3 class="panel-section-title">Escuchar en</h3>
    <div class="card-links">
      ${links.map(l =>
        `<a class="link-btn" href="${l.href}" target="_blank" rel="noopener">${l.label}</a>`
      ).join('')}
    </div>`;
}

function countryFlag(code) {
  if (!code || code.length !== 2) return '';
  return String.fromCodePoint(
    ...code.toUpperCase().split('').map(c => 0x1F1E6 + c.charCodeAt(0) - 65)
  );
}
