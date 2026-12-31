// Projecthoney Studio — Client Controller (Credits: ARX)
// Uses Modern Web Guidance progressive enhancements for <dialog>, closedby, commandfor, and switch controls.

import {
  initVisualsStudio,
  updateHudTelemetry,
  getActiveAccent,
  getActiveFontFamily,
  getActiveMonoFont,
} from './visuals.js';

const PAGE_TITLES = {
  live: 'Live Field & Vision',
  curves: 'AI Gather & Utility Curves',
  patterns: 'Pattern & Script Executor',
  map: 'No-Reset Map Pathfinder',
  automation: 'Planters+, Quests & Vic Hop',
  beesmas: 'Beesmas & Blooms',
  telemetry: 'Telemetry, Logs & Profiles',
};

const CURVE_BOUNDS = {
  distance_curve: { xMin: 0, xMax: 56, yMin: 0, yMax: 1.6, xLabel: 'Distance (studs)', yLabel: 'Factor' },
  cluster_curve: { xMin: 0, xMax: 10, yMin: 0, yMax: 80, xLabel: 'Nearby Tokens', yLabel: 'Bonus' },
  tether_curve: { xMin: 0, xMax: 46, yMin: 0, yMax: 150, xLabel: 'Sprinkler Dist (studs)', yLabel: 'Penalty' },
  ttl_urgency_curve: { xMin: 0, xMax: 10, yMin: 0, yMax: 1.8, xLabel: 'TTL Remaining (s)', yLabel: 'Urgency' },
};

const state = {
  meta: null,
  profiles: [],
  activeProfile: null,
  patterns: [],
  mapData: { nodes: [], edges: [] },
  lastRoute: null,
  routePickNext: 'start',
  snapshot: null,
  automation: null,
  ws: null,
  draggingIdx: -1,
  activeCurveKey: 'distance_curve',
};

const $ = (id) => document.getElementById(id);

function fmtNum(n) {
  const v = Number(n) || 0;
  if (Math.abs(v) >= 1e9) return `${(v / 1e9).toFixed(2)}B`;
  if (Math.abs(v) >= 1e6) return `${(v / 1e6).toFixed(2)}M`;
  if (Math.abs(v) >= 1e3) return `${(v / 1e3).toFixed(1)}K`;
  return String(Math.round(v));
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

async function api(url, options = {}) {
  const resp = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!resp.ok) {
    let msg = `${resp.status} ${resp.statusText}`;
    try {
      const data = await resp.json();
      if (data.detail) msg = data.detail;
    } catch {
      // ignore non-JSON error
    }
    throw new Error(msg);
  }
  return resp.json();
}

// ---------------------------------------------------------------------------
// Modern Web Guidance progressive enhancements
// ---------------------------------------------------------------------------
function setupSwitchFallbacks() {
  if (!('switch' in HTMLInputElement.prototype)) {
    document.querySelectorAll('input[type="checkbox"][switch]').forEach((el) => {
      el.setAttribute('role', 'switch');
    });
  }
}

function setupProfileDialog() {
  const dialog = $('profile-io-dialog');
  const openBtn = $('btn-open-io');
  const textarea = $('profile-io-textarea');
  const status = $('profile-io-status');

  const prepareJson = () => {
    status.textContent = '';
    if (state.activeProfile) {
      textarea.value = JSON.stringify(state.activeProfile, null, 2);
    }
  };

  // Always hydrate JSON before dialog opens
  openBtn.addEventListener('click', () => {
    prepareJson();
    // Fallback when Invoker Commands (command/commandfor) are unavailable
    if (!('commandForElement' in HTMLButtonElement.prototype)) {
      if (!dialog.open) dialog.showModal();
    }
  });

  // Reset returnValue on close so stale values never leak across opens
  dialog.addEventListener('close', () => {
    dialog.returnValue = '';
  });

  // Pointer-bounds light-dismiss fallback when <dialog closedby="any"> is unsupported
  if (!('closedBy' in HTMLDialogElement.prototype)) {
    const outside = (e) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    let pressedOutside = false;
    dialog.addEventListener('pointerdown', (e) => {
      pressedOutside = outside(e);
    });
    dialog.addEventListener('pointerup', (e) => {
      if (pressedOutside && outside(e)) dialog.close();
    });
  }

  $('btn-copy-profile-json').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(textarea.value);
      status.textContent = 'Copied profile JSON to clipboard.';
    } catch {
      textarea.select();
      status.textContent = 'Selected JSON — press Ctrl/Cmd+C to copy.';
    }
  });

  $('btn-import-profile-json').addEventListener('click', async () => {
    try {
      const parsed = JSON.parse(textarea.value);
      const res = await api('/api/profiles/import', {
        method: 'POST',
        body: JSON.stringify(parsed),
      });
      status.textContent = `Imported & activated '${res.profile.name}'.`;
      await loadProfiles();
      renderCurveEditor();
      renderWeightsAndRules();
      await loadAutomation();
    } catch (err) {
      status.textContent = `Import error: ${err.message}`;
    }
  });
}

// ---------------------------------------------------------------------------
// Navigation
// ---------------------------------------------------------------------------
function setupTabs() {
  const buttons = document.querySelectorAll('#main-nav .nav-item');
  buttons.forEach((btn) => {
    btn.addEventListener('click', () => {
      const tab = btn.dataset.tab;
      buttons.forEach((b) => b.classList.toggle('active', b === btn));
      document.querySelectorAll('.tab-panel').forEach((panel) => {
        panel.classList.toggle('active', panel.id === `tab-${tab}`);
      });
      $('page-title').textContent = PAGE_TITLES[tab] || 'Projecthoney';
      if (tab === 'curves') renderCurveEditor();
      if (tab === 'patterns') requestPatternPreview();
      if (tab === 'map') drawMapCanvas();
      if (tab === 'automation' || tab === 'beesmas') loadAutomation();
      if (tab === 'telemetry') drawHoneyChart();
    });
  });
}

// ---------------------------------------------------------------------------
// Bootstrap loaders
// ---------------------------------------------------------------------------
async function loadMeta() {
  state.meta = await api('/api/meta');
  const fieldSelect = $('live-field-select');
  fieldSelect.innerHTML = '';
  Object.values(state.meta.fields).forEach((f) => {
    const opt = document.createElement('option');
    opt.value = f.id;
    opt.textContent = `${f.name} (${f.bee_zone}+ bees)`;
    fieldSelect.appendChild(opt);
  });
  if (state.meta.credits) {
    $('credits-badge').textContent = `Credits: ${state.meta.credits}`;
  }
}

async function loadProfiles() {
  const data = await api('/api/profiles');
  state.profiles = data.profiles;
  state.activeProfile = data.profiles.find((p) => p.id === data.active_id) || data.profiles[0] || null;
  const sel = $('sidebar-preset-select');
  sel.innerHTML = '';
  state.profiles.forEach((p) => {
    const opt = document.createElement('option');
    opt.value = p.id;
    opt.textContent = p.name;
    opt.selected = p.id === data.active_id;
    sel.appendChild(opt);
  });
  if (state.activeProfile) {
    $('live-field-select').value = state.activeProfile.primary_field;
    $('pattern-select').value = state.activeProfile.pattern_name;
    $('route-bees').value = state.activeProfile.bee_count;
    $('route-bees-val').textContent = String(state.activeProfile.bee_count);
    renderWeightsAndRules();
    renderCurveEditor();
  }
}

async function loadPatterns() {
  const data = await api('/api/patterns');
  state.patterns = data.patterns;
  const sel = $('pattern-select');
  sel.innerHTML = '';
  state.patterns.forEach((p) => {
    const opt = document.createElement('option');
    opt.value = p.id;
    opt.textContent = `${p.label} — ${p.best_for}`;
    sel.appendChild(opt);
  });
  if (state.activeProfile) sel.value = state.activeProfile.pattern_name;
}

async function loadMap() {
  state.mapData = await api('/api/map');
  const startSel = $('route-start');
  const goalSel = $('route-goal');
  startSel.innerHTML = '';
  goalSel.innerHTML = '';
  const sortedNodes = [...state.mapData.nodes].sort((a, b) => a.label.localeCompare(b.label));
  sortedNodes.forEach((n) => {
    const o1 = document.createElement('option');
    o1.value = n.id;
    o1.textContent = n.label;
    startSel.appendChild(o1);
    const o2 = document.createElement('option');
    o2.value = n.id;
    o2.textContent = n.label;
    goalSel.appendChild(o2);
  });
  startSel.value = 'Field:Pine Tree';
  goalSel.value = 'Field:Pepper';
  drawMapCanvas();
}

async function loadAutomation() {
  state.automation = await api('/api/automation');
  renderAutomation();
}

// ---------------------------------------------------------------------------
// Topbar & Sidebar controls
// ---------------------------------------------------------------------------
function setupControls() {
  const sendCtrl = async (payload) => {
    try {
      const snap = await api('/api/control', { method: 'POST', body: JSON.stringify(payload) });
      applySnapshot(snap);
    } catch (err) {
      $('status-line').textContent = `Control error: ${err.message}`;
    }
  };

  $('btn-start').addEventListener('click', () => sendCtrl({ action: 'start' }));
  $('btn-pause').addEventListener('click', () => sendCtrl({ action: 'pause' }));
  $('btn-estop').addEventListener('click', () => sendCtrl({ action: 'emergency_stop' }));
  $('btn-night').addEventListener('click', () => sendCtrl({ action: 'trigger_night' }));
  $('btn-blooms').addEventListener('click', () => sendCtrl({ action: 'trigger_blooms' }));
  $('btn-reset-stats').addEventListener('click', () => sendCtrl({ action: 'reset_stats' }));

  $('sidebar-preset-select').addEventListener('change', async (e) => {
    await sendCtrl({ action: 'switch_profile', profile_id: e.target.value });
    await loadProfiles();
    await loadAutomation();
  });

  $('adapter-select').addEventListener('change', (e) => {
    sendCtrl({ action: 'switch_adapter', adapter: e.target.value });
  });

  $('live-field-select').addEventListener('change', (e) => {
    sendCtrl({ action: 'set_field', field_name: e.target.value });
  });
}

// ---------------------------------------------------------------------------
// WebSocket live telemetry
// ---------------------------------------------------------------------------
function connectWebSocket() {
  const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
  const ws = new WebSocket(`${proto}//${location.host}/ws/telemetry`);
  state.ws = ws;

  ws.onmessage = (ev) => {
    try {
      const snap = JSON.parse(ev.data);
      applySnapshot(snap);
    } catch {
      // ignore malformed frame
    }
  };

  ws.onclose = () => {
    $('status-line').textContent = 'Telemetry disconnected — reconnecting…';
    setTimeout(connectWebSocket, 1500);
  };
}

function applySnapshot(snap) {
  state.snapshot = snap;
  updateHudTelemetry(snap);
  const chip = $('mode-chip');
  chip.dataset.state = snap.mode;
  chip.textContent = snap.mode.toUpperCase().replace('_', ' ');

  $('status-line').textContent = snap.task_detail || `${snap.active_task} in ${snap.active_field}`;
  $('kpi-hph').textContent = fmtNum(snap.hud.honey_per_hour);
  $('kpi-bag').textContent = `${snap.hud.bag_pct.toFixed(1)}%`;
  $('kpi-bag-bar').value = Math.min(100, snap.hud.bag_pct);
  $('kpi-speed').textContent = snap.hud.effective_movespeed.toFixed(1);
  $('kpi-haste').textContent = `Haste ${snap.hud.haste_stacks} · Focus ${snap.hud.focus_stacks}`;
  $('kpi-tokens').textContent = `${snap.session_kpis.tokens_collected || 0} / ${snap.session_kpis.links_collected || 0}`;
  $('kpi-vision-backend').textContent = `${snap.vision_backend} (${snap.vision_count} live)`;
  $('kpi-field').textContent = snap.active_field;
  $('kpi-task-kind').textContent = snap.active_task;
  $('live-coords').textContent = `(${snap.player_pos[0].toFixed(1)}, ${snap.player_pos[1].toFixed(1)})`;

  // Buff chips
  $('buff-melody').classList.toggle('on', snap.hud.melody_active);
  $('buff-baby').classList.toggle('on', snap.hud.baby_love_active);
  $('buff-bear').classList.toggle('on', snap.hud.bear_morph_active);
  const starOn = snap.mechanics.pop_star_active || snap.mechanics.scorch_star_active || snap.mechanics.gummy_star_active;
  $('buff-star').classList.toggle('on', starOn);
  $('buff-star').textContent = snap.mechanics.pop_star_active
    ? `Pop Star (${snap.mechanics.pop_star_count})`
    : snap.mechanics.scorch_star_active
      ? `Scorch (${snap.mechanics.scorch_star_count})`
      : snap.mechanics.gummy_star_active
        ? `Gummy (${snap.mechanics.gummy_star_count})`
        : 'Star Passive';
  $('buff-bloom').classList.toggle('on', Boolean(snap.mechanics.bloom_petal_buff_active));
  $('buff-night').classList.toggle('night-on', snap.hud.is_night);

  // Decision inspector
  if (snap.decision) {
    $('decision-action').textContent = snap.decision.action;
    $('decision-reason').textContent = snap.decision.reason;
    const rows = (snap.decision.all_scored_tokens || []).slice(0, 10);
    $('score-tbody').innerHTML = rows.map((s) => `
      <tr>
        <td>${escapeHtml(s.token_class)}${s.is_duped ? ' *' : ''}</td>
        <td class="mono">${s.base_weight.toFixed(0)}</td>
        <td class="mono">${s.distance_factor.toFixed(2)}</td>
        <td class="mono">${s.cluster_bonus.toFixed(0)}</td>
        <td class="mono">${s.ttl_urgency.toFixed(2)}</td>
        <td class="mono"><strong>${s.total_score.toFixed(1)}</strong></td>
      </tr>`).join('');
  }

  // Update logs & charts only when visible / light cost
  drawFieldCanvas(snap);
  if ($('tab-telemetry').classList.contains('active')) {
    drawHoneyChart();
    renderLogs(snap.recent_logs || []);
  } else {
    renderLogs(snap.recent_logs || []);
  }
  if ($('tab-automation').classList.contains('active') && snap.vichop_status) {
    $('vichop-status-box').textContent =
      `State: ${snap.vichop_status.state} · Server: ${snap.vichop_status.current_server} · ` +
      `Visited: ${snap.vichop_status.servers_visited} · Patrol: ${snap.vichop_status.patrol_field || '—'}`;
  }
  if ($('tab-beesmas').classList.contains('active') && snap.beesmas_status && Object.keys(snap.beesmas_status).length > 0) {
    updateBeesmasLiveCounters(snap.beesmas_status);
  }
}

// ---------------------------------------------------------------------------
// Canvas 1: Live Field & Vision Viewport
// ---------------------------------------------------------------------------
function drawFieldCanvas(snap) {
  const canvas = $('field-canvas');
  const ctx = canvas.getContext('2d');
  const W = canvas.width;
  const H = canvas.height;
  const pad = 34;

  const finfo = state.meta?.fields?.[snap.active_field] || { blue_ratio: 0.4, red_ratio: 0.2, white_ratio: 0.4 };
  const isNight = snap.hud.is_night;

  // Background
  ctx.fillStyle = isNight ? '#11131a' : '#1f2621';
  ctx.fillRect(0, 0, W, H);

  // Field rectangle
  const fx = pad;
  const fy = pad;
  const fw = W - pad * 2;
  const fh = H - pad * 2;
  const rBase = Math.round((isNight ? 18 : 30) + 22 * finfo.red_ratio);
  const gBase = Math.round(isNight ? 28 : 56);
  const bBase = Math.round((isNight ? 32 : 34) + 26 * finfo.blue_ratio);
  ctx.fillStyle = `rgb(${rBase},${gBase},${bBase})`;
  ctx.fillRect(fx, fy, fw, fh);
  ctx.strokeStyle = 'rgba(255,255,255,0.16)';
  ctx.lineWidth = 1.5;
  ctx.strokeRect(fx, fy, fw, fh);

  const toPx = (wx, wz) => [
    fx + (wx / Math.max(10, snap.field_width) + 0.5) * fw,
    fy + (wz / Math.max(10, snap.field_depth) + 0.5) * fh,
  ];

  // Sprinkler hub + tether ring
  const [sx, sy] = toPx(snap.sprinkler_pos[0], snap.sprinkler_pos[1]);
  const tetherPx = (24 / Math.max(10, snap.field_width)) * fw;
  ctx.beginPath();
  ctx.setLineDash([5, 5]);
  ctx.strokeStyle = 'rgba(16,224,212,0.35)';
  ctx.lineWidth = 1.25;
  ctx.arc(sx, sy, tetherPx, 0, Math.PI * 2);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = '#10e0d4';
  ctx.fillRect(sx - 6, sy - 6, 12, 12);

  // Vector marks
  (snap.mechanics.marks || []).forEach((m) => {
    const [mx, my] = toPx(m.x, m.z);
    const mr = (m.radius / Math.max(10, snap.field_width)) * fw;
    ctx.beginPath();
    ctx.arc(mx, my, mr, 0, Math.PI * 2);
    ctx.fillStyle = m.kind === 'pollen_mark' ? 'rgba(245,232,110,0.12)' : 'rgba(250,178,52,0.12)';
    ctx.fill();
    ctx.strokeStyle = m.kind === 'pollen_mark' ? 'rgba(245,232,110,0.7)' : 'rgba(250,178,52,0.7)';
    ctx.lineWidth = 1.5;
    ctx.stroke();
  });

  // Triangulate polygon
  const tri = snap.mechanics.triangulate_vertices || [];
  if (tri.length === 3) {
    ctx.beginPath();
    tri.forEach(([tx, tz], i) => {
      const [px, py] = toPx(tx, tz);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.closePath();
    ctx.fillStyle = 'rgba(142,240,210,0.14)';
    ctx.fill();
    ctx.strokeStyle = '#8ef0d2';
    ctx.lineWidth = 2;
    ctx.stroke();
  }

  // Balloons
  (snap.mechanics.balloons || []).forEach((b) => {
    const [bx, by] = toPx(b.x, b.z);
    ctx.beginPath();
    ctx.arc(bx, by, 14, 0, Math.PI * 2);
    ctx.strokeStyle = '#62daff';
    ctx.lineWidth = 2;
    ctx.stroke();
  });

  // Beesmas Blooms
  (snap.mechanics.blooms || []).forEach((bl) => {
    const [bx, by] = toPx(bl.x, bl.z);
    ctx.beginPath();
    ctx.arc(bx, by, 13, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(64,242,96,0.18)';
    ctx.fill();
    ctx.strokeStyle = '#40f260';
    ctx.lineWidth = 2.2;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(bx, by, 4.5, 0, Math.PI * 2);
    ctx.fillStyle = '#40f260';
    ctx.fill();

    const maxHp = Math.max(1, Number(bl.max_hp) || 100);
    const hpFrac = Math.max(0, Math.min(1, (Number(bl.hp) || 0) / maxHp));
    ctx.fillStyle = '#111';
    ctx.fillRect(bx - 16, by - 21, 32, 4);
    ctx.fillStyle = '#40f260';
    ctx.fillRect(bx - 16, by - 21, 32 * hpFrac, 4);

    ctx.fillStyle = 'rgba(242,255,244,0.92)';
    ctx.font = `10px ${getActiveMonoFont()}`;
    ctx.textAlign = 'center';
    const rarityLabel = bl.rarity ? ` ${bl.rarity}` : '';
    ctx.fillText(`L${bl.level || 1}${rarityLabel}`, bx, by - 24);
  });

  // Player trail
  if ((snap.trail || []).length > 1) {
    ctx.beginPath();
    snap.trail.forEach(([tx, tz], i) => {
      const [px, py] = toPx(tx, tz);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.strokeStyle = 'rgba(242,177,52,0.45)';
    ctx.lineWidth = 2;
    ctx.stroke();
  }

  // Tracked tokens with TTL arcs & scores
  const scoreMap = new Map();
  (snap.decision?.all_scored_tokens || []).forEach((s) => {
    if (s.track_id != null) scoreMap.set(s.track_id, s.total_score);
  });

  (snap.tokens || []).forEach((t) => {
    const [tx, ty] = toPx(t.x, t.z);
    const meta = state.meta?.tokens?.[t.token_class];
    const rgb = meta ? `rgb(${meta.rgb.join(',')})` : '#ddd';
    const baseTtl = meta?.base_ttl_sec || 7.5;
    const frac = Math.max(0, Math.min(1, t.estimated_ttl_sec / baseTtl));

    if (t.is_hazard) {
      ctx.fillStyle = rgb;
      ctx.beginPath();
      ctx.moveTo(tx, ty - 11);
      ctx.lineTo(tx - 9, ty + 8);
      ctx.lineTo(tx + 9, ty + 8);
      ctx.closePath();
      ctx.fill();
    } else {
      // TTL ring
      ctx.beginPath();
      ctx.arc(tx, ty, 12, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * frac);
      ctx.strokeStyle = frac < 0.25 ? '#e85d50' : 'rgba(255,255,255,0.45)';
      ctx.lineWidth = 2;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(tx, ty, 8, 0, Math.PI * 2);
      ctx.fillStyle = rgb;
      ctx.fill();
    }

    const sc = scoreMap.get(t.track_id);
    if (sc != null) {
      ctx.fillStyle = 'rgba(255,255,255,0.88)';
      ctx.font = `10px ${getActiveMonoFont()}`;
      ctx.textAlign = 'center';
      ctx.fillText(Math.round(sc), tx, ty - 15);
    }
  });

  // Precise targets
  (snap.mechanics.precise_targets || []).forEach((p) => {
    const [px, py] = toPx(p.x, p.z);
    ctx.beginPath();
    ctx.arc(px, py, 12, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(255,56,118,0.28)';
    ctx.fill();
    ctx.strokeStyle = '#ff3876';
    ctx.lineWidth = 2.5;
    ctx.stroke();
  });

  // Vicious Bee boss
  if (snap.mechanics.vicious_boss) {
    const v = snap.mechanics.vicious_boss;
    const [vx, vy] = toPx(v.x, v.z);
    ctx.fillStyle = '#9c1bc7';
    ctx.fillRect(vx - 11, vy - 11, 22, 22);
    ctx.fillStyle = '#111';
    ctx.fillRect(vx - 18, vy - 20, 36, 5);
    ctx.fillStyle = '#e85d50';
    ctx.fillRect(vx - 18, vy - 20, 36 * Math.max(0, v.hp / v.max_hp), 5);
  }

  // Winning movement vector
  const [plx, ply] = toPx(snap.player_pos[0], snap.player_pos[1]);
  if (snap.decision) {
    const [gx, gy] = toPx(snap.decision.target_pos[0], snap.decision.target_pos[1]);
    ctx.beginPath();
    ctx.moveTo(plx, ply);
    ctx.lineTo(gx, gy);
    ctx.strokeStyle = '#f5c842';
    ctx.lineWidth = 2.5;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(gx, gy, 5, 0, Math.PI * 2);
    ctx.fillStyle = '#f5c842';
    ctx.fill();
  }

  // Player dot
  ctx.beginPath();
  ctx.arc(plx, ply, 7, 0, Math.PI * 2);
  ctx.fillStyle = '#161412';
  ctx.fill();
  ctx.strokeStyle = '#ffffff';
  ctx.lineWidth = 2;
  ctx.stroke();
}

// ---------------------------------------------------------------------------
// Tab 2: Interactive Utility Curve Editor, Weights, Rules, Benchmark
// ---------------------------------------------------------------------------
function setupCurveEditor() {
  const sel = $('curve-select');
  sel.addEventListener('change', () => {
    state.activeCurveKey = sel.value;
    renderCurveEditor();
  });

  const canvas = $('curve-canvas');
  const pad = 42;

  const getCoords = (e) => {
    const r = canvas.getBoundingClientRect();
    const scaleX = canvas.width / r.width;
    const scaleY = canvas.height / r.height;
    return [(e.clientX - r.left) * scaleX, (e.clientY - r.top) * scaleY];
  };

  canvas.addEventListener('pointerdown', (e) => {
    if (!state.activeProfile) return;
    const curve = state.activeProfile[state.activeCurveKey];
    const b = CURVE_BOUNDS[state.activeCurveKey];
    const [mx, my] = getCoords(e);
    const W = canvas.width - pad * 2;
    const H = canvas.height - pad * 2;
    let best = -1;
    let bestD = 18;
    curve.points.forEach((p, idx) => {
      const px = pad + ((p.x - b.xMin) / (b.xMax - b.xMin)) * W;
      const py = pad + H - ((p.y - b.yMin) / (b.yMax - b.yMin)) * H;
      const d = Math.hypot(mx - px, my - py);
      if (d < bestD) {
        bestD = d;
        best = idx;
      }
    });
    state.draggingIdx = best;
    if (best !== -1) canvas.setPointerCapture(e.pointerId);
  });

  canvas.addEventListener('pointermove', (e) => {
    if (state.draggingIdx === -1 || !state.activeProfile) return;
    const curve = state.activeProfile[state.activeCurveKey];
    const b = CURVE_BOUNDS[state.activeCurveKey];
    const [mx, my] = getCoords(e);
    const W = canvas.width - pad * 2;
    const H = canvas.height - pad * 2;
    const nx = b.xMin + Math.max(0, Math.min(1, (mx - pad) / W)) * (b.xMax - b.xMin);
    const ny = b.yMin + Math.max(0, Math.min(1, 1 - (my - pad) / H)) * (b.yMax - b.yMin);
    const pt = curve.points[state.draggingIdx];
    pt.x = Number(nx.toFixed(1));
    pt.y = Number(ny.toFixed(2));
    $('curve-readout').textContent = `x: ${pt.x}, y: ${pt.y}`;
    renderCurveEditor();
  });

  const endDrag = () => {
    state.draggingIdx = -1;
  };
  canvas.addEventListener('pointerup', endDrag);
  canvas.addEventListener('pointercancel', endDrag);

  $('btn-save-profile').addEventListener('click', async () => {
    if (!state.activeProfile) return;
    const saved = await api(`/api/profiles/${state.activeProfile.id}`, {
      method: 'PUT',
      body: JSON.stringify(state.activeProfile),
    });
    state.activeProfile = saved;
    $('curve-readout').textContent = `Saved '${saved.id}'`;
  });

  $('btn-run-benchmark').addEventListener('click', async () => {
    if (!state.activeProfile) return;
    $('benchmark-summary').textContent = 'Running 5-scenario simulation benchmark…';
    try {
      const res = await api('/api/benchmark', {
        method: 'POST',
        body: JSON.stringify({ profile_id: state.activeProfile.id, duration_sec: 45 }),
      });
      $('benchmark-summary').textContent =
        `${res.profile_name}: ${res.overall_honey_gain_pct >= 0 ? '+' : ''}${res.overall_honey_gain_pct}% honey gain ` +
        `(${res.overall_high_value_gain_pct >= 0 ? '+' : ''}${res.overall_high_value_gain_pct}% high-value tokens) vs pattern-only.`;
      $('benchmark-tbody').innerHTML = res.scenarios.map((s) => `
        <tr>
          <td>${escapeHtml(s.label)}</td>
          <td class="mono">${fmtNum(s.ai.honey_total)}</td>
          <td class="mono">${fmtNum(s.pattern_only.honey_total)}</td>
          <td class="mono">${s.ai.high_value_got} vs ${s.pattern_only.high_value_got}</td>
          <td class="mono"><strong>${s.honey_gain_pct >= 0 ? '+' : ''}${s.honey_gain_pct}%</strong></td>
        </tr>`).join('');
    } catch (err) {
      $('benchmark-summary').textContent = `Benchmark error: ${err.message}`;
    }
  });
}

function renderCurveEditor() {
  if (!state.activeProfile) return;
  const canvas = $('curve-canvas');
  const ctx = canvas.getContext('2d');
  const pad = 42;
  const W = canvas.width;
  const H = canvas.height;
  const pw = W - pad * 2;
  const ph = H - pad * 2;
  const b = CURVE_BOUNDS[state.activeCurveKey];
  const pts = [...state.activeProfile[state.activeCurveKey].points].sort((a, c) => a.x - c.x);

  const accent = getActiveAccent();
  ctx.fillStyle = '#090c12';
  ctx.fillRect(0, 0, W, H);

  // Subtle axes
  ctx.strokeStyle = 'rgba(255,255,255,0.18)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(pad, pad);
  ctx.lineTo(pad, H - pad);
  ctx.lineTo(W - pad, H - pad);
  ctx.stroke();

  ctx.fillStyle = '#b0a99c';
  ctx.font = `11px ${getActiveMonoFont()}`;
  ctx.fillText(b.xLabel, W / 2 - 40, H - 12);
  ctx.fillText(b.yLabel, 6, pad - 12);
  ctx.fillText(String(b.yMax), 8, pad + 4);
  ctx.fillText(String(b.yMin), 12, H - pad);

  // Line
  ctx.beginPath();
  pts.forEach((p, idx) => {
    const px = pad + ((p.x - b.xMin) / (b.xMax - b.xMin)) * pw;
    const py = pad + ph - ((p.y - b.yMin) / (b.yMax - b.yMin)) * ph;
    if (idx === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  });
  ctx.strokeStyle = accent;
  ctx.lineWidth = 2.5;
  ctx.stroke();

  // Handles
  pts.forEach((p) => {
    const px = pad + ((p.x - b.xMin) / (b.xMax - b.xMin)) * pw;
    const py = pad + ph - ((p.y - b.yMin) / (b.yMax - b.yMin)) * ph;
    ctx.beginPath();
    ctx.arc(px, py, 7, 0, Math.PI * 2);
    ctx.fillStyle = '#141923';
    ctx.fill();
    ctx.strokeStyle = accent;
    ctx.lineWidth = 2.5;
    ctx.stroke();
  });
}

function renderWeightsAndRules() {
  if (!state.activeProfile || !state.meta) return;
  const grid = $('weights-grid');
  const keys = Object.keys(state.activeProfile.token_weights).slice(0, 12);
  grid.innerHTML = keys.map((k) => {
    const val = Math.round(state.activeProfile.token_weights[k]);
    const label = state.meta.tokens[k]?.label || k;
    return `
      <label class="weight-item" for="wt-${k}">
        <span class="weight-item-top"><span>${escapeHtml(label)}</span><span class="mono" id="wt-val-${k}">${val}</span></span>
        <input type="range" id="wt-${k}" min="0" max="180" step="2" value="${val}" data-token="${k}">
      </label>`;
  }).join('');
  grid.querySelectorAll('input[type="range"]').forEach((el) => {
    el.addEventListener('input', (e) => {
      const tk = e.target.dataset.token;
      state.activeProfile.token_weights[tk] = Number(e.target.value);
      $(`wt-val-${tk}`).textContent = e.target.value;
    });
  });

  const rulesBox = $('rules-list');
  rulesBox.innerHTML = (state.activeProfile.rules || []).map((r, i) => `
    <div class="rule-row">
      <div>
        <strong>${escapeHtml(r.name)}</strong>
        <p>${escapeHtml(r.description || r.effect_type)}</p>
      </div>
      <input type="checkbox" switch id="rule-sw-${i}" data-rule-idx="${i}" ${r.enabled ? 'checked' : ''} aria-label="Toggle rule ${escapeHtml(r.name)}">
    </div>`).join('');
  rulesBox.querySelectorAll('input[type="checkbox"]').forEach((el) => {
    el.addEventListener('change', (e) => {
      const idx = Number(e.target.dataset.ruleIdx);
      state.activeProfile.rules[idx].enabled = e.target.checked;
    });
  });
}

// ---------------------------------------------------------------------------
// Tab 3: Pattern & Script Executor
// ---------------------------------------------------------------------------
const EXECUTOR_TEMPLATES = {
  pine_box: `# Pine Tree corner-anchored sweep (Blue Hive)
for i in range(3):
    move('wa', 6)
    anchor()
    move('d', 14)
    move('s', 11)
    move('a', 14)
    move('w', 11)`,
  precise_hold: `# Tight Scorch/Mark hold around sprinkler (Red Hive)
for i in range(4):
    move('w', 5)
    move('d', 5)
    move('s', 5)
    move('a', 5)
    wait(0.2)
    anchor()`,
  triangulate_star: `# Sweeping star for Mark Surge & Triangulate (White Hive)
for i in range(2):
    move('ne', 12)
    move('sw', 12)
    move('nw', 12)
    move('se', 12)
    anchor()`,
  corner_drift: `# Diagonal corner drift reset loop
for i in range(3):
    move('nw', 10)
    anchor()
    move('d', 15)
    move('sw', 12)
    move('d', 15)`,
};

function setupPatternLab() {
  $('pattern-size').addEventListener('input', (e) => {
    $('pattern-size-val').textContent = Number(e.target.value).toFixed(2);
  });
  $('pattern-haste').addEventListener('input', (e) => {
    $('pattern-haste-val').textContent = e.target.value;
  });
  $('btn-preview-pattern').addEventListener('click', requestPatternPreview);
  $('pattern-select').addEventListener('change', requestPatternPreview);

  $('executor-template-select').addEventListener('change', (e) => {
    const key = e.target.value;
    $('pattern-dsl').value = EXECUTOR_TEMPLATES[key] || '';
    if (key) requestPatternPreview();
  });

  $('btn-execute-pattern').addEventListener('click', async () => {
    const script = $('pattern-dsl').value.trim();
    if (!script) {
      $('pattern-dsl-status').textContent = 'Enter a script or choose a Quick Script Preset before executing.';
      return;
    }
    try {
      const res = await api('/api/patterns/execute', {
        method: 'POST',
        body: JSON.stringify({
          script,
          start_macro: true,
          base_movespeed: state.activeProfile?.base_movespeed || 28,
          haste_stacks: Number($('pattern-haste').value),
          bear_morph: $('pattern-bear').checked,
        }),
      });
      $('pattern-dsl-status').textContent = `Executing live in macro (${res.step_count} steps · mode: ${res.mode}).`;
      $('pattern-timing').textContent = `1x: ${res.base_time_sec}s · Comp: ${res.compensated_time_sec}s @ ${res.effective_speed} sp/s`;
      drawPatternCanvas(res);
    } catch (err) {
      $('pattern-dsl-status').textContent = `Execution error: ${err.message}`;
    }
  });

  $('btn-clear-custom-pattern').addEventListener('click', async () => {
    try {
      const res = await api('/api/patterns/clear_custom', { method: 'POST' });
      $('pattern-dsl-status').textContent = `Reverted to built-in pattern '${res.pattern_name}'.`;
      requestPatternPreview();
    } catch (err) {
      $('pattern-dsl-status').textContent = `Revert error: ${err.message}`;
    }
  });
}

async function requestPatternPreview() {
  const custom = $('pattern-dsl').value.trim();
  const payload = {
    pattern_name: $('pattern-select').value || 'e_lol',
    params: {
      size: Number($('pattern-size').value),
      reps: Number($('pattern-reps').value),
      invert_lr: $('pattern-invert').checked,
    },
    base_movespeed: state.activeProfile?.base_movespeed || 28,
    haste_stacks: Number($('pattern-haste').value),
    bear_morph: $('pattern-bear').checked,
    custom_script: custom || null,
  };
  try {
    const res = await api('/api/patterns/preview', { method: 'POST', body: JSON.stringify(payload) });
    $('pattern-dsl-status').textContent = custom
      ? `Custom AST script validated (${res.step_count} steps).`
      : `Previewing '${res.pattern_name}' (${res.step_count} steps).`;
    $('pattern-timing').textContent = `1x: ${res.base_time_sec}s · Comp: ${res.compensated_time_sec}s @ ${res.effective_speed} sp/s`;
    drawPatternCanvas(res);
  } catch (err) {
    $('pattern-dsl-status').textContent = `Validation error: ${err.message}`;
  }
}

function drawPatternCanvas(data) {
  const canvas = $('pattern-canvas');
  const ctx = canvas.getContext('2d');
  const W = canvas.width;
  const H = canvas.height;
  ctx.fillStyle = '#181d1a';
  ctx.fillRect(0, 0, W, H);

  const allPts = [...data.compensated_path, ...data.uncompensated_path];
  let maxExtent = 18;
  allPts.forEach((p) => {
    maxExtent = Math.max(maxExtent, Math.abs(p.x) + 4, Math.abs(p.z) + 4);
  });
  const scale = Math.min((W - 60) / (maxExtent * 2), (H - 60) / (maxExtent * 2));
  const cx = W / 2;
  const cy = H / 2;

  const drawPath = (pts, color, width, dash = []) => {
    ctx.beginPath();
    ctx.setLineDash(dash);
    pts.forEach((p, i) => {
      const px = cx + p.x * scale;
      const py = cy + p.z * scale;
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.stroke();
    ctx.setLineDash([]);
  };

  drawPath(data.uncompensated_path, '#e0564b', 1.75, [5, 5]);
  drawPath(data.compensated_path, '#f2b134', 2.6);

  // Anchor check markers
  data.compensated_path.forEach((p) => {
    if (!p.anchor) return;
    ctx.beginPath();
    ctx.arc(cx + p.x * scale, cy + p.z * scale, 4.5, 0, Math.PI * 2);
    ctx.fillStyle = '#46c496';
    ctx.fill();
  });

  // Origin sprinkler
  ctx.fillStyle = '#10e0d4';
  ctx.fillRect(cx - 5, cy - 5, 10, 10);
}

// ---------------------------------------------------------------------------
// Tab 4: No-Reset Map Pathfinder
// ---------------------------------------------------------------------------
function setupMapRouter() {
  $('route-bees').addEventListener('input', (e) => {
    $('route-bees-val').textContent = e.target.value;
  });
  $('btn-find-route').addEventListener('click', findRoute);

  $('map-canvas').addEventListener('click', (e) => {
    const canvas = $('map-canvas');
    const r = canvas.getBoundingClientRect();
    const mx = (e.clientX - r.left) * (canvas.width / r.width);
    const my = (e.clientY - r.top) * (canvas.height / r.height);
    const hit = findNearestMapNode(mx, my);
    if (!hit) return;
    if (state.routePickNext === 'start') {
      $('route-start').value = hit.id;
      state.routePickNext = 'goal';
    } else {
      $('route-goal').value = hit.id;
      state.routePickNext = 'start';
      findRoute();
    }
    drawMapCanvas();
  });
}

function mapNodeToPx(n) {
  const canvas = $('map-canvas');
  const px = 60 + ((n.x + 170) / 380) * (canvas.width - 120);
  const py = 50 + ((n.z + 160) / 270) * (canvas.height - 100);
  return [px, py];
}

function findNearestMapNode(mx, my) {
  let best = null;
  let bestD = 18;
  state.mapData.nodes.forEach((n) => {
    const [px, py] = mapNodeToPx(n);
    const d = Math.hypot(mx - px, my - py);
    if (d < bestD) {
      bestD = d;
      best = n;
    }
  });
  return best;
}

async function findRoute() {
  const payload = {
    start_node: $('route-start').value,
    goal_node: $('route-goal').value,
    bee_count: Number($('route-bees').value),
    allow_cannons: $('route-cannons').checked,
  };
  try {
    const res = await api('/api/map/route', { method: 'POST', body: JSON.stringify(payload) });
    state.lastRoute = res;
    if (!res.found) {
      $('route-summary').textContent = res.reason;
      $('route-steps').innerHTML = '';
    } else {
      $('route-summary').textContent =
        `Direct A* Route: ${res.total_sec}s (no reset!) · Reset baseline: ${res.reset_baseline_sec}s · Saved ${res.time_saved_sec}s`;
      $('route-steps').innerHTML = (res.steps || []).map((s) =>
        `<li><strong>${escapeHtml(s.method)}</strong> (${s.travel_sec}s): ${escapeHtml(s.instructions)}</li>`
      ).join('');
    }
    drawMapCanvas();
  } catch (err) {
    $('route-summary').textContent = `Route error: ${err.message}`;
  }
}

function drawMapCanvas() {
  const canvas = $('map-canvas');
  const ctx = canvas.getContext('2d');
  const W = canvas.width;
  const H = canvas.height;
  ctx.fillStyle = '#181c1a';
  ctx.fillRect(0, 0, W, H);

  const byId = new Map(state.mapData.nodes.map((n) => [n.id, n]));

  // All edges
  state.mapData.edges.forEach((e) => {
    const a = byId.get(e.src);
    const b = byId.get(e.dst);
    if (!a || !b) return;
    const [ax, ay] = mapNodeToPx(a);
    const [bx, by] = mapNodeToPx(b);
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    ctx.lineTo(bx, by);
    ctx.strokeStyle = e.method === 'cannon_glide'
      ? 'rgba(242,177,52,0.28)'
      : 'rgba(255,255,255,0.12)';
    ctx.lineWidth = 1;
    ctx.stroke();
  });

  // Highlighted A* route
  if (state.lastRoute?.found && state.lastRoute.nodes?.length > 1) {
    ctx.beginPath();
    state.lastRoute.nodes.forEach((nid, i) => {
      const n = byId.get(nid);
      if (!n) return;
      const [px, py] = mapNodeToPx(n);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.strokeStyle = '#f5c842';
    ctx.lineWidth = 3.5;
    ctx.stroke();
  }

  // Nodes
  state.mapData.nodes.forEach((n) => {
    const [px, py] = mapNodeToPx(n);
    const r = n.kind === 'field' ? 9 : n.kind === 'hive' ? 11 : n.kind === 'beesmas' ? 6.5 : 6;
    if (n.kind === 'beesmas') {
      ctx.beginPath();
      ctx.moveTo(px, py - r);
      ctx.lineTo(px + r, py);
      ctx.lineTo(px, py + r);
      ctx.lineTo(px - r, py);
      ctx.closePath();
    } else {
      ctx.beginPath();
      ctx.arc(px, py, r, 0, Math.PI * 2);
    }
    ctx.fillStyle = n.color;
    ctx.fill();
    ctx.strokeStyle = '#141311';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    if (n.kind === 'field' || n.kind === 'hive' || n.kind === 'cannon') {
      ctx.fillStyle = 'rgba(242,236,225,0.88)';
      ctx.font = `10px ${getActiveFontFamily()}`;
      ctx.textAlign = 'center';
      ctx.fillText(n.label.replace(' Field', '').replace(' Patch', ''), px, py - r - 4);
    } else if (n.kind === 'beesmas') {
      const shortLbl = n.label.replace(/^[^']+'s\s+/, '').replace('Blue HQ ', '').replace('Honeyday ', '');
      ctx.fillStyle = 'rgba(186,242,216,0.9)';
      ctx.font = `9px ${getActiveFontFamily()}`;
      ctx.textAlign = 'center';
      ctx.fillText(shortLbl, px, py + r + 10);
    }
  });
}

// ---------------------------------------------------------------------------
// Tab 5: Smart Planters+, Quests, Dispensers, Vic Hop
// ---------------------------------------------------------------------------
function setupAutomationControls() {
  const postToggle = async (body) => {
    state.automation = await api('/api/automation/toggle', { method: 'POST', body: JSON.stringify(body) });
    renderAutomation();
  };

  $('btn-harvest-planters').addEventListener('click', () =>
    postToggle({ section: 'planters', action: 'harvest_now' }));
  $('btn-claim-dispensers').addEventListener('click', () =>
    postToggle({ section: 'dispensers', action: 'claim_ready' }));
  $('btn-hop-server').addEventListener('click', () =>
    postToggle({ section: 'vichop', action: 'hop_server' }));
  $('vichop-enabled').addEventListener('change', (e) =>
    postToggle({ section: 'vichop', enabled: e.target.checked }));
  $('vichop-mode').addEventListener('change', (e) =>
    postToggle({ section: 'vichop', mode: e.target.value }));
  $('quests-bug-toggle').addEventListener('change', (e) =>
    postToggle({ section: 'quests', enabled: e.target.checked }));

  $('btn-recommend-planters').addEventListener('click', async () => {
    const targets = {};
    document.querySelectorAll('#nectar-controls input[type="range"]').forEach((el) => {
      targets[el.dataset.nectar] = Number(el.value);
    });
    const res = await api('/api/automation/planters/recommend', {
      method: 'POST',
      body: JSON.stringify({ target_nectars: targets }),
    });
    $('planter-recs').textContent = 'AI Recommendations: ' + res.recommendations
      .map((r) => `${r.planter_name} → ${r.field_name} (${r.nectar}, score ${r.score})`)
      .join(' · ');
  });
}

function renderAutomation() {
  if (!state.automation) return;
  const slotsBox = $('planter-slots');
  slotsBox.innerHTML = (state.automation.planters.slots || []).map((s) => `
    <div class="slot-box">
      <strong>Slot ${s.slot + 1}: ${escapeHtml(s.planter_name || 'Empty')}</strong>
      <span>${escapeHtml(s.field_name || '—')} (${escapeHtml(s.nectar || '—')})</span>
      <span class="mono muted">${escapeHtml(s.status)}${s.status === 'growing' ? ` · ${s.remaining_min}m` : ''}</span>
      <button type="button" class="btn btn-subtle" data-missing-slot="${s.slot}">Simulate Missing</button>
    </div>`).join('');
  slotsBox.querySelectorAll('[data-missing-slot]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      state.automation = await api('/api/automation/toggle', {
        method: 'POST',
        body: JSON.stringify({ section: 'planters', action: 'mark_missing', slot: Number(btn.dataset.missingSlot) }),
      });
      renderAutomation();
    });
  });

  const nList = $('nectar-controls');
  const targets = state.automation.planter_config.target_nectars || {};
  nList.innerHTML = (state.automation.planters.nectar_types || []).map((nt) => {
    const cur = Math.round(state.automation.planters.nectars[nt] || 0);
    const tgt = Math.round(targets[nt] ?? 80);
    return `
      <div class="nectar-row">
        <span style="text-transform:capitalize">${escapeHtml(nt)} (${cur}%)</span>
        <input type="range" min="0" max="100" value="${tgt}" data-nectar="${nt}" aria-label="Target ${escapeHtml(nt)} nectar">
        <span class="mono" id="nectar-tgt-${nt}">${tgt}%</span>
      </div>`;
  }).join('');
  nList.querySelectorAll('input[type="range"]').forEach((el) => {
    el.addEventListener('input', (e) => {
      $(`nectar-tgt-${e.target.dataset.nectar}`).textContent = `${e.target.value}%`;
    });
  });

  $('vichop-enabled').checked = Boolean(state.automation.vichop.enabled);
  $('vichop-mode').value = state.automation.vichop.mode;
  $('vichop-status-box').textContent =
    `State: ${state.automation.vichop.state} · Server: ${state.automation.vichop.current_server} · ` +
    `Visited: ${state.automation.vichop.servers_visited} · Patrol: ${state.automation.vichop.patrol_field || '—'}`;

  $('dispenser-tbody').innerHTML = (state.automation.dispensers || []).map((d) => `
    <tr>
      <td>${escapeHtml(d.name)}</td>
      <td>${escapeHtml(d.reward)}</td>
      <td class="mono">${d.ready ? 'READY' : `${d.cooldown_min}m`}</td>
    </tr>`).join('');

  $('quests-bug-toggle').checked = Boolean(state.automation.quests.bug_runs_enabled);
  $('quest-grid').innerHTML = (state.automation.quests.givers || []).map((g) => `
    <div class="quest-item">
      <strong>${escapeHtml(g.name)}</strong>
      <div class="muted">${escapeHtml(g.focus)}</div>
      ${g.active_quest ? `<div class="mono" style="margin-top:0.35rem">${escapeHtml(g.active_quest.title)} (${g.active_quest.progress}/${g.active_quest.goal})</div>` : ''}
    </div>`).join('');

  renderBeesmas();
}

// ---------------------------------------------------------------------------
// Tab 5B: Beesmas 2026 & Blooms
// ---------------------------------------------------------------------------
function setupBeesmasControls() {
  const postBeesmas = async (body, statusMsg = '') => {
    try {
      state.automation = await api('/api/automation/toggle', {
        method: 'POST',
        body: JSON.stringify({ section: 'beesmas', ...body }),
      });
      renderBeesmas();
      if (statusMsg) {
        $('beesmas-action-status').textContent = statusMsg;
      }
    } catch (err) {
      $('beesmas-action-status').textContent = `Beesmas error: ${err.message}`;
    }
  };

  $('beesmas-enabled').addEventListener('change', (e) =>
    postBeesmas({ enabled: e.target.checked }, e.target.checked ? 'Beesmas mode enabled.' : 'Beesmas mode paused.'));
  $('beesmas-menu-layout').addEventListener('change', (e) =>
    postBeesmas({ menu_layout_mode: e.target.value }, `Menu layout set to ${e.target.value}.`));
  $('beesmas-pinned-quests').addEventListener('change', (e) =>
    postBeesmas({ pinned_quests_hud: e.target.checked }, 'Updated Pinned Quests HUD guard.'));
  $('beesmas-prioritize-blooms').addEventListener('change', (e) =>
    postBeesmas({ prioritize_blooms: e.target.checked }, 'Updated Bloom & Petal priority.'));
  $('beesmas-auto-shaker').addEventListener('change', (e) =>
    postBeesmas({ auto_bloom_shaker: e.target.checked }, 'Updated Auto-Bloom Shaker setting.'));
  $('beesmas-shaker-slot').addEventListener('change', (e) => {
    const slot = Math.max(1, Math.min(7, Number(e.target.value) || 4));
    e.target.value = String(slot);
    postBeesmas({ bloom_shaker_slot: slot }, `Bloom Shaker hotbar slot set to ${slot}.`);
  });
  $('beesmas-festive-priority').addEventListener('change', (e) =>
    postBeesmas({ festive_gift_priority: e.target.checked }, 'Updated Festive Gift & Gingerbread priority.'));
  $('beesmas-bee-bear').addEventListener('change', (e) =>
    postBeesmas({ bee_bear_quests: e.target.checked }, 'Updated Bee Bear quests setting.'));
  $('beesmas-snowbear').addEventListener('change', (e) =>
    postBeesmas({ snowbear_assist: e.target.checked }, 'Updated Snowbear Assist setting.'));
  $('beesmas-snowflake-buff').addEventListener('change', (e) =>
    postBeesmas({ auto_snowflake_buff: e.target.checked }, 'Updated Auto-Snowflake Buff setting.'));

  $('btn-use-shaker').addEventListener('click', () =>
    postBeesmas({ action: 'use_bloom_shaker' }, 'Triggered Bloom Shaker (spawned 3 Blooms in simulator).'));
  $('btn-claim-beesmas').addEventListener('click', async () => {
    try {
      state.automation = await api('/api/automation/toggle', {
        method: 'POST',
        body: JSON.stringify({ section: 'beesmas', action: 'claim_ready' }),
      });
      renderBeesmas();
      const count = (state.automation.events || []).length;
      $('beesmas-action-status').textContent = count > 0
        ? `Claimed ${count} ready Beesmas station(s).`
        : 'No Beesmas stations are currently ready.';
    } catch (err) {
      $('beesmas-action-status').textContent = `Claim error: ${err.message}`;
    }
  });
}

function updateBeesmasLiveCounters(bm) {
  const c = bm.counters || {};
  $('bm-kpi-blooms').textContent = fmtNum(c.blooms_popped || 0);
  $('bm-kpi-gbb').textContent = fmtNum(c.gingerbread_claimed || 0);
  $('bm-kpi-snowflakes').textContent = fmtNum(c.snowflakes_collected || 0);
  $('bm-kpi-claimed').textContent = fmtNum(c.stations_claimed || 0);
  const cd = Math.ceil(Number(bm.bloom_shaker_cooldown_sec) || 0);
  $('beesmas-shaker-status').textContent = bm.bloom_shaker_ready || cd <= 0
    ? 'Shaker READY'
    : `Shaker CD ${cd}s`;
}

function renderBeesmas() {
  const bm = state.automation?.beesmas;
  if (!bm) return;

  $('beesmas-enabled').checked = Boolean(bm.enabled);
  $('beesmas-menu-layout').value = bm.menu_layout_mode || 'auto';
  $('beesmas-pinned-quests').checked = Boolean(bm.pinned_quests_hud);
  $('beesmas-prioritize-blooms').checked = Boolean(bm.prioritize_blooms);
  $('beesmas-auto-shaker').checked = Boolean(bm.auto_bloom_shaker);
  $('beesmas-shaker-slot').value = String(bm.bloom_shaker_slot || 4);
  $('beesmas-festive-priority').checked = Boolean(bm.festive_gift_priority);
  $('beesmas-bee-bear').checked = Boolean(bm.bee_bear_quests);
  $('beesmas-snowbear').checked = Boolean(bm.snowbear_assist);
  $('beesmas-snowflake-buff').checked = Boolean(bm.auto_snowflake_buff);
  updateBeesmasLiveCounters(bm);

  const tbody = $('beesmas-stations-tbody');
  tbody.innerHTML = (bm.stations || []).map((s) => `
    <tr>
      <td>
        <input type="checkbox" switch data-station-id="${escapeHtml(s.id)}" ${s.enabled ? 'checked' : ''} aria-label="Toggle ${escapeHtml(s.name)}">
      </td>
      <th scope="row">${escapeHtml(s.name)}${s.min_bees > 0 ? ` <span class="muted">(${s.min_bees}+)</span>` : ''}</th>
      <td>${escapeHtml(s.host_npc || '—')}</td>
      <td class="reward-cell">${escapeHtml(s.reward || '—')}</td>
      <td><span class="status-badge${s.ready ? ' ready' : ''}">${s.ready ? 'READY' : `${Math.ceil(s.cooldown_min)}m`}</span></td>
    </tr>`).join('');

  if (!('switch' in HTMLInputElement.prototype)) {
    tbody.querySelectorAll('input[type="checkbox"][switch]').forEach((el) => {
      el.setAttribute('role', 'switch');
    });
  }

  tbody.querySelectorAll('[data-station-id]').forEach((el) => {
    el.addEventListener('change', async (e) => {
      const sid = e.target.dataset.stationId;
      try {
        state.automation = await api('/api/automation/toggle', {
          method: 'POST',
          body: JSON.stringify({
            section: 'beesmas',
            action: 'toggle_station',
            station_id: sid,
            enabled: e.target.checked,
          }),
        });
        renderBeesmas();
      } catch (err) {
        $('beesmas-action-status').textContent = `Toggle error: ${err.message}`;
      }
    });
  });
}

// ---------------------------------------------------------------------------
// Tab 6: Honey Chart, Webhook Preview, Logs
// ---------------------------------------------------------------------------
function updateApiKeyStatusNote(configured) {
  const note = $('apikey-privacy-note');
  if (!note) return;
  note.textContent = configured
    ? 'API key saved securely in local git-ignored .env (0600, •••••••• hidden).'
    : 'No API key stored in local .env (macro runs 100% offline without cloud keys).';
}

function setupTelemetryControls() {
  $('log-filter').addEventListener('input', () => {
    if (state.snapshot) renderLogs(state.snapshot.recent_logs || []);
  });
  $('btn-test-webhook').addEventListener('click', async () => {
    const input = $('webhook-url-input');
    const entered = input.value.trim();
    const res = await api('/api/webhook/test', {
      method: 'POST',
      body: JSON.stringify({ webhook_url: entered }),
    });
    if (entered) {
      input.value = '';
    }
    if (res.webhook_configured) {
      $('webhook-privacy-note').textContent = 'Webhook saved securely in local .projecthoney_secrets.json or .env (•••••••• hidden).';
    }
    $('webhook-preview').textContent = JSON.stringify(res, null, 2);
  });

  const apiKeyForm = $('apikey-form');
  if (apiKeyForm) {
    apiKeyForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const input = $('apikey-input');
      const saveBtn = $('btn-save-apikey');
      const entered = input.value.trim();
      if (!entered) {
        input.focus();
        return;
      }
      saveBtn.disabled = true;
      try {
        const res = await api('/api/secrets/apikey', {
          method: 'POST',
          body: JSON.stringify({ api_key: entered }),
        });
        input.value = '';
        updateApiKeyStatusNote(Boolean(res.api_key_configured));
      } finally {
        saveBtn.disabled = false;
      }
    });
    $('btn-clear-apikey')?.addEventListener('click', async () => {
      const res = await api('/api/secrets/apikey', {
        method: 'POST',
        body: JSON.stringify({ api_key: '' }),
      });
      $('apikey-input').value = '';
      updateApiKeyStatusNote(Boolean(res.api_key_configured));
    });
  }
}

function drawHoneyChart() {
  const canvas = $('honey-chart');
  const ctx = canvas.getContext('2d');
  const W = canvas.width;
  const H = canvas.height;
  const accent = getActiveAccent();
  ctx.fillStyle = '#090c12';
  ctx.fillRect(0, 0, W, H);

  const hist = state.snapshot?.honey_history || [];
  if (hist.length < 2) {
    ctx.fillStyle = '#b0a99c';
    ctx.font = `12px ${getActiveFontFamily()}`;
    ctx.fillText('Run the macro for a few seconds to populate Honey/hr history.', 24, H / 2);
    return;
  }

  const maxH = Math.max(1, ...hist.map((p) => p.honey_per_hour));
  const pad = 28;
  ctx.beginPath();
  hist.forEach((p, i) => {
    const x = pad + (i / (hist.length - 1)) * (W - pad * 2);
    const y = H - pad - (p.honey_per_hour / maxH) * (H - pad * 2);
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.strokeStyle = accent;
  ctx.lineWidth = 2.5;
  ctx.stroke();

  ctx.fillStyle = '#b0a99c';
  ctx.font = `11px ${getActiveMonoFont()}`;
  ctx.fillText(`Peak ${fmtNum(maxH)}/hr`, pad, 18);
}

function renderLogs(logs) {
  const q = $('log-filter').value.trim().toLowerCase();
  const filtered = q
    ? logs.filter((l) => l.message.toLowerCase().includes(q) || l.category.toLowerCase().includes(q))
    : logs;
  $('log-list').innerHTML = [...filtered].reverse().slice(0, 40).map((l) => `
    <div class="log-row" data-level="${escapeHtml(l.level)}">
      <span class="muted">[${escapeHtml(l.category)}]</span>
      <span>${escapeHtml(l.message)}</span>
    </div>`).join('');
}

// ---------------------------------------------------------------------------
// Init
// ---------------------------------------------------------------------------
async function init() {
  initVisualsStudio();
  setupSwitchFallbacks();
  window.addEventListener('projecthoney:themechange', () => {
    if (state.snapshot) drawFieldCanvas(state.snapshot);
    renderCurveEditor();
    drawMapCanvas();
    drawHoneyChart();
  });
  setupTabs();
  setupProfileDialog();
  setupControls();
  setupCurveEditor();
  setupPatternLab();
  setupMapRouter();
  setupAutomationControls();
  setupBeesmasControls();
  setupTelemetryControls();

  await loadMeta();
  await loadProfiles();
  await loadPatterns();
  await loadMap();
  await loadAutomation();
  const statusInfo = await api('/api/status');
  updateApiKeyStatusNote(Boolean(statusInfo.api_key_configured));
  if (statusInfo.webhook_configured && $('webhook-privacy-note')) {
    $('webhook-privacy-note').textContent = 'Webhook configured securely in local .projecthoney_secrets.json or .env (•••••••• hidden).';
  }
  const initSnap = await api('/api/control', { method: 'POST', body: JSON.stringify({ action: 'step_once' }) });
  applySnapshot(initSnap);
  connectWebSocket();
}

init().catch((err) => {
  $('status-line').textContent = `Startup failed: ${err.message}`;
});
