import { ENGINE_BLOCK, BLOCK_COLOR, ENGINE_LABELS, userColor, userInitials } from '../app.js';

function confidenceClass(score) {
  if (score >= 0.7) return 'high';
  if (score >= 0.4) return 'medium';
  return 'low';
}
function confidenceLabel(score) {
  if (score >= 0.7) return 'Alta';
  if (score >= 0.4) return 'Media';
  return 'Exploratoria';
}
function countryFlag(code) {
  if (!code || code.length !== 2) return '';
  return String.fromCodePoint(
    ...code.toUpperCase().split('').map(c => 0x1F1E6 + c.charCodeAt(0) - 65)
  );
}

export function renderArtistCard(rec, index) {
  const { artist, final_score, engines = {}, friends_who_listen = [] } = rec;
  const scorePercent = Math.round((final_score ?? 0) * 100);
  const confCls      = confidenceClass(final_score ?? 0);

  const meta = [
    artist?.country ? `${countryFlag(artist.country)} ${artist.country}` : null,
    artist?.formed_year ?? null,
  ].filter(Boolean).join(' · ');

  const genres = (artist?.genres ?? []).slice(0, 3)
    .map(g => `<span class="genre-pill">${g}</span>`).join('');

  const enginesHTML = Object.keys(engines).map(id => {
    const block = ENGINE_BLOCK[id] ?? 'computado';
    const color = BLOCK_COLOR[block] ?? 'var(--c-computado)';
    return `<span class="engine-badge"
      style="color:${color};border-color:color-mix(in srgb,${color} 30%,transparent);background:color-mix(in srgb,${color} 10%,transparent)"
      >${ENGINE_LABELS[id] ?? id}</span>`;
  }).join('');

  const friendsHTML = friends_who_listen.slice(0, 4).map(f => {
    const c = userColor(f.username);
    return `<span class="friend-chip">
      <span class="avatar" style="background:${c}">${userInitials(f.username)}</span>
    </span>`;
  }).join('');

  return `
    <article class="artist-card" data-idx="${index}">
      <div class="card-header">
        <div class="card-cover">
          ${artist?.cover_url
            ? `<img src="${artist.cover_url}" alt="${artist?.name}" loading="lazy">`
            : `<span class="card-cover-placeholder">🎵</span>`}
        </div>
        <div class="card-info">
          <div class="card-rank">#${rec.rank ?? index + 1}</div>
          <div class="card-name" title="${artist?.name ?? '—'}">${artist?.name ?? '—'}</div>
          ${meta ? `<div class="card-meta">${meta}</div>` : ''}
          ${genres ? `<div class="card-genres">${genres}</div>` : ''}
        </div>
      </div>

      <div class="card-score">
        <div class="score-bar-wrap">
          <div class="score-bar-bg">
            <div class="score-bar-fill" style="width:${scorePercent}%"></div>
          </div>
          <span class="score-value">${scorePercent}%</span>
          <span class="confidence-badge ${confCls}">${confidenceLabel(final_score ?? 0)}</span>
        </div>
      </div>

      ${enginesHTML ? `<div class="card-engines">${enginesHTML}</div>` : ''}
      ${friendsHTML ? `<div class="card-friends-row">${friendsHTML}</div>` : ''}
    </article>`;
}
