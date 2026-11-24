import {
  state, goHome,
  ENGINE_BLOCK, BLOCK_COLOR,
  userColor, userInitials,
  getApp,
} from '../app.js';
import { renderArtistCard } from '../components/artist-card.js';
import { openPanel, closePanel } from '../components/detail-panel.js';

export function renderRecommendations() {
  const { user, data } = state;
  const recs = data.recommendations?.recommendations ?? [];
  const app  = getApp();

  app.innerHTML = `
    <div class="recs-page">
      ${renderTopbar(user)}
      <main class="recs-content" id="recs-content">
        ${recs.length
          ? `<div class="cards-grid">${recs.map((r, i) => renderArtistCard(r, i)).join('')}</div>`
          : renderNoData()}
      </main>
    </div>`;

  app.querySelector('#btn-back')?.addEventListener('click', () => goHome());

  document.getElementById('recs-content').addEventListener('click', e => {
    const card = e.target.closest('.artist-card[data-idx]');
    if (card) openPanel(recs[+card.dataset.idx]);
  });

  // Panel overlay & aside viven fuera de #app para no ser reemplazados
  if (!document.getElementById('panel-overlay')) {
    const overlay = document.createElement('div');
    overlay.id = 'panel-overlay';
    overlay.className = 'panel-overlay';
    overlay.addEventListener('click', closePanel);
    document.body.appendChild(overlay);

    const panel = document.createElement('aside');
    panel.id = 'detail-panel';
    panel.className = 'detail-panel';
    panel.setAttribute('aria-hidden', 'true');
    document.body.appendChild(panel);
  }
}

// ── Topbar ────────────────────────────────────────────────────
function renderTopbar(username) {
  const color = userColor(username);
  return `
    <header class="topbar">
      <span class="topbar-logo">MusicCircle</span>
      <span class="topbar-sep">›</span>
      <div class="topbar-user">
        <span class="avatar" style="background:${color}">${userInitials(username)}</span>
        <span>${username}</span>
      </div>
      <div class="topbar-actions">
        <button class="btn btn-ghost" id="btn-back">← Cambiar usuario</button>
      </div>
    </header>`;
}

function renderNoData() {
  return `
    <div class="no-data">
      <div class="no-data-icon">🎵</div>
      <h2>Las recomendaciones aún no se han generado</h2>
      <p>Ejecuta el script de Python para generar los datos:</p>
      <code>python scripts/generate_recommendations.py</code>
      <p style="color:var(--muted);font-size:0.82rem;margin-top:0.5rem">
        Los JSONs se guardarán en <code>output/recommendations/</code>
      </p>
    </div>`;
}
