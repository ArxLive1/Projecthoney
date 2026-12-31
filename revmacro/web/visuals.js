// Projecthoney Studio — Offline Background Visuals, 8-Font Theme Studio, Live HUD & Label CLI FX
// Baseline ported & upgraded from Projecthoney BG Playground (Credits: ARX)

export const THEMES = {
  monokai: {
    id: 'monokai',
    tag: 'Monokai',
    label: 'Fira Code',
    family: '"Fira Code", ui-monospace, monospace',
    accent: '#66d9ef',
    bg: '#000000',
    secondary: '#f92672',
    scale: 1.0,
    mono: true,
    fileSlug: 'fira-code',
  },
  hacker: {
    id: 'hacker',
    tag: 'Hacker',
    label: 'Share Tech Mono',
    family: '"Share Tech Mono", ui-monospace, monospace',
    accent: '#00ff66',
    bg: '#020804',
    secondary: '#38f89d',
    scale: 1.02,
    mono: true,
    fileSlug: 'share-tech-mono',
  },
  dev: {
    id: 'dev',
    tag: 'Dev',
    label: 'JetBrains Mono',
    family: '"JetBrains Mono", ui-monospace, monospace',
    accent: '#569cd6',
    bg: '#0b0f17',
    secondary: '#c586c0',
    scale: 0.98,
    mono: true,
    fileSlug: 'jetbrains-mono',
  },
  sans: {
    id: 'sans',
    tag: 'Sans',
    label: 'Inter',
    family: '"Inter", system-ui, -apple-system, sans-serif',
    accent: '#fbbf24',
    bg: '#090b10',
    secondary: '#f59e0b',
    scale: 1.0,
    mono: false,
    fileSlug: 'inter',
  },
  bubbly: {
    id: 'bubbly',
    tag: 'Bubbly',
    label: 'Fredoka',
    family: '"Fredoka", system-ui, sans-serif',
    accent: '#f472b6',
    bg: '#120918',
    secondary: '#c084fc',
    scale: 1.03,
    mono: false,
    fileSlug: 'fredoka',
  },
  cursive: {
    id: 'cursive',
    tag: 'Cursive',
    label: 'Pacifico',
    family: '"Pacifico", cursive',
    accent: '#f59e0b',
    bg: '#0d0a06',
    secondary: '#fb923c',
    scale: 1.06,
    mono: false,
    fileSlug: 'pacifico',
  },
  cyber: {
    id: 'cyber',
    tag: 'Cyber',
    label: 'Orbitron',
    family: '"Orbitron", system-ui, sans-serif',
    accent: '#22d3ee',
    bg: '#050712',
    secondary: '#818cf8',
    scale: 0.91,
    mono: false,
    fileSlug: 'orbitron',
  },
  pixel: {
    id: 'pixel',
    tag: 'Pixel',
    label: 'Press Start 2P',
    family: '"Press Start 2P", ui-monospace, monospace',
    accent: '#a3e635',
    bg: '#06060c',
    secondary: '#facc15',
    scale: 0.76,
    mono: true,
    fileSlug: 'press-start-2p',
  },
};

export const CATEGORIES = [
  {
    id: 'bees',
    name: 'Bee Swarm',
    defaultAnim: 'honeycomb_pulse',
    tagline: 'Honeycomb, pollen & golden bees',
    swatchA: '#fbbf24',
    swatchB: '#78350f',
    glyph: 'hex',
  },
  {
    id: 'roblox',
    name: 'Roblox',
    defaultAnim: 'noob_squad',
    tagline: 'Noobs, obby tiles & custom sprites',
    swatchA: '#3b82f6',
    swatchB: '#84cc16',
    glyph: 'block',
  },
  {
    id: 'galaxy',
    name: 'Galaxy',
    defaultAnim: 'earth_horizon',
    tagline: 'Earth horizon, Saturn & starfields',
    swatchA: '#38bdf8',
    swatchB: '#a855f7',
    glyph: 'orbit',
  },
  {
    id: 'coding',
    name: 'Coding',
    defaultAnim: 'monokai_stream',
    tagline: 'Monokai code, matrix & circuits',
    swatchA: '#00ff66',
    swatchB: '#66d9ef',
    glyph: 'code',
  },
  {
    id: 'lanterns',
    name: 'Lanterns',
    defaultAnim: 'lanterns_petals',
    tagline: 'Glowing lanterns, petals & shrine',
    swatchA: '#fb923c',
    swatchB: '#f472b6',
    glyph: 'lantern',
  },
];

export const ANIMATIONS = {
  bees: [
    { id: 'honeycomb_pulse', name: 'Honeycomb Pulse' },
    { id: 'golden_particles', name: 'Golden Particles' },
    { id: 'pollen_bees', name: 'Pollen & Bees' },
    { id: 'nectar_aurora', name: 'Nectar Aurora' },
  ],
  roblox: [
    { id: 'noob_squad', name: 'Noob Squad' },
    { id: 'obby_tiles', name: 'Obby Tiles' },
    { id: 'stud_matrix', name: 'Stud Matrix' },
    { id: 'studio_grid', name: 'Studio Grid' },
    { id: 'logo_rain', name: 'Logo Rain' },
    { id: 'custom_sprites', name: 'Custom Sprites' },
  ],
  galaxy: [
    { id: 'solar_system', name: 'Solar System' },
    { id: 'saturn_rings', name: 'Saturn Rings' },
    { id: 'earth_horizon', name: 'Earth Horizon' },
    { id: 'earth_night_30s', name: 'Earth Night 30s Fast' },
    { id: 'nebula_drift', name: 'Nebula Drift' },
    { id: 'eclipse_corona', name: 'Eclipse Corona' },
    { id: 'warp_field', name: 'Warp Field' },
  ],
  coding: [
    { id: 'monokai_stream', name: 'Monokai Stream' },
    { id: 'matrix_rain', name: 'Matrix Rain' },
    { id: 'circuit_nodes', name: 'Circuit Nodes' },
    { id: 'binary_pulse', name: 'Binary Pulse' },
  ],
  lanterns: [
    { id: 'lanterns_petals', name: 'Lanterns & Petals' },
    { id: 'river_lanterns', name: 'River Lanterns' },
    { id: 'sky_lanterns', name: 'Sky Lanterns' },
    { id: 'string_lights', name: 'String Lights' },
    { id: 'bamboo_glow', name: 'Bamboo Glow' },
    { id: 'shrine_path', name: 'Shrine Path' },
  ],
};

const CLI_COMMANDS = [
  'python run_macro.py --watch',
  'projecthoney --desktop --watch',
  'tail -f logs/macro.log',
  'pytest tests/test_vision.py',
];

const STORAGE_KEY = 'projecthoney.visuals.v1';

const DEFAULTS = {
  tab: 'bees',
  anim: 'honeycomb_pulse',
  theme: 'sans',
  accent: '#fbbf24',
  bg: '#090b10',
  autoTheme: true,
  cliFx: true,
  glow: true,
  hudVisible: true,
  motionPaused: false,
  speed: 2.0,
  intensity: 1.0,
  panelAlpha: 0.74,
  panelBlur: 12,
};

const state = {
  ...DEFAULTS,
  customSprites: [],
  backdropUrl: null,
};

let initialized = false;
let lastTelemetryLine = '[OK] 200 honey_field.png matched (14ms)';
let lastModeLabel = 'IDLE';
let toastTimer = null;
let morphTimer = null;
let typewriterTimer = null;
let rafId = 0;

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function normalizeHex(hex, fallback = '#fbbf24') {
  if (typeof hex !== 'string') return fallback;
  const clean = hex.trim();
  if (/^#[0-9a-fA-F]{6}$/.test(clean)) return clean.toLowerCase();
  if (/^#[0-9a-fA-F]{3}$/.test(clean)) {
    const [, r, g, b] = clean;
    return `#${r}${r}${g}${g}${b}${b}`.toLowerCase();
  }
  return fallback;
}

function hexToRgb(hex) {
  const norm = normalizeHex(hex);
  return {
    r: parseInt(norm.slice(1, 3), 16),
    g: parseInt(norm.slice(3, 5), 16),
    b: parseInt(norm.slice(5, 7), 16),
  };
}

function relativeLuminance({ r, g, b }) {
  const channel = (v) => {
    const s = v / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b);
}

function contrastForAccent(hex) {
  const lum = relativeLuminance(hexToRgb(hex));
  // Threshold tuned so cyan/green/gold/pink get dark crisp text and deep colors get white text
  return lum > 0.34 ? '#0c0f16' : '#ffffff';
}

function findAnim(id) {
  for (const [tab, list] of Object.entries(ANIMATIONS)) {
    const hit = list.find((a) => a.id === id);
    if (hit) return { ...hit, tab };
  }
  return { ...ANIMATIONS.bees[0], tab: 'bees' };
}

function roundRectPath(ctx, x, y, w, h, r) {
  const radius = Math.min(r, Math.abs(w) / 2, Math.abs(h) / 2);
  if (typeof ctx.roundRect === 'function') {
    ctx.roundRect(x, y, w, h, radius);
    return;
  }
  ctx.moveTo(x + radius, y);
  ctx.arcTo(x + w, y, x + w, y + h, radius);
  ctx.arcTo(x + w, y + h, x, y + h, radius);
  ctx.arcTo(x, y + h, x, y, radius);
  ctx.arcTo(x, y, x + w, y, radius);
  ctx.closePath();
}

function categoryGlyphSvg(glyph) {
  switch (glyph) {
    case 'hex':
      return '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><polygon points="12,2 21,7 21,17 12,22 3,17 3,7" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="3.2" fill="currentColor"/></svg>';
    case 'block':
      return '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="3" fill="none" stroke="currentColor" stroke-width="2"/><rect x="9.5" y="9.5" width="5" height="5" fill="currentColor"/></svg>';
    case 'orbit':
      return '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><circle cx="12" cy="12" r="4.5" fill="currentColor"/><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(-22 12 12)" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>';
    case 'code':
      return '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><polyline points="8 7 3 12 8 17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><polyline points="16 7 21 12 16 17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><line x1="13.5" y1="5" x2="10.5" y2="19" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
    case 'lantern':
    default:
      return '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><line x1="9" y1="4" x2="15" y2="4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><ellipse cx="12" cy="11.5" rx="5.5" ry="6.5" fill="none" stroke="currentColor" stroke-width="2"/><line x1="12" y1="18" x2="12" y2="21.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
  }
}

function savePrefs() {
  try {
    const payload = {
      tab: state.tab,
      anim: state.anim,
      theme: state.theme,
      accent: state.accent,
      bg: state.bg,
      autoTheme: state.autoTheme,
      cliFx: state.cliFx,
      glow: state.glow,
      hudVisible: state.hudVisible,
      motionPaused: state.motionPaused,
      speed: state.speed,
      intensity: state.intensity,
      panelAlpha: state.panelAlpha,
      panelBlur: state.panelBlur,
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
  } catch {
    // Ignore storage quota or disabled storage errors
  }
}

function loadPrefs() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return;
    const saved = JSON.parse(raw);
    if (saved.theme && THEMES[saved.theme]) state.theme = saved.theme;
    if (saved.anim) {
      const info = findAnim(saved.anim);
      state.tab = info.tab;
      state.anim = info.id;
    } else if (saved.tab && ANIMATIONS[saved.tab]) {
      state.tab = saved.tab;
    }
    if (typeof saved.autoTheme === 'boolean') state.autoTheme = saved.autoTheme;
    if (typeof saved.cliFx === 'boolean') state.cliFx = saved.cliFx;
    if (typeof saved.glow === 'boolean') state.glow = saved.glow;
    if (typeof saved.hudVisible === 'boolean') state.hudVisible = saved.hudVisible;
    if (typeof saved.motionPaused === 'boolean') state.motionPaused = saved.motionPaused;
    if (saved.accent) state.accent = normalizeHex(saved.accent, DEFAULTS.accent);
    if (saved.bg && /^#[0-9a-fA-F]{6}$/.test(saved.bg)) state.bg = saved.bg;
    if (Number.isFinite(Number(saved.speed))) {
      state.speed = Math.max(0.5, Math.min(6.0, Number(saved.speed)));
    }
    if (Number.isFinite(Number(saved.intensity))) {
      state.intensity = Math.max(0.2, Math.min(2.0, Number(saved.intensity)));
    }
    if (Number.isFinite(Number(saved.panelAlpha))) {
      state.panelAlpha = Math.max(0.05, Math.min(0.98, Number(saved.panelAlpha)));
    }
    if (Number.isFinite(Number(saved.panelBlur))) {
      state.panelBlur = Math.max(0, Math.min(24, Number(saved.panelBlur)));
    }
  } catch {
    // Ignore malformed saved state
  }
}

export function getActiveAccent() {
  return state.accent;
}

export function getActiveFontFamily() {
  return (THEMES[state.theme] || THEMES.sans).family;
}

export function getActiveMonoFont() {
  const t = THEMES[state.theme] || THEMES.sans;
  return t.mono ? t.family : '"Fira Code", "JetBrains Mono", ui-monospace, monospace';
}

export function getVisualState() {
  return { ...state, customSpritesCount: state.customSprites.length };
}

export function updateHudTelemetry(snap) {
  if (!snap) return;
  const field = snap.active_field || 'Field';
  const count = Number.isFinite(Number(snap.vision_count)) ? snap.vision_count : 0;
  const bagPct = Number.isFinite(Number(snap.hud?.bag_pct)) ? Number(snap.hud.bag_pct).toFixed(0) : '0';
  const mode = String(snap.mode || 'idle').toUpperCase().replace('_', ' ');
  lastModeLabel = mode;
  lastTelemetryLine = `[OK] 200 ${field} · ${count} tokens · ${bagPct}% bag (${mode})`;
  const el = document.getElementById('cli-status-line');
  if (el) el.textContent = lastTelemetryLine;
}

export function initVisualsStudio() {
  if (initialized) return;
  initialized = true;

  const root = document.documentElement;
  const canvas = document.getElementById('bg-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');

  const mediaImg = document.getElementById('media-backdrop-img');
  const mediaVideo = document.getElementById('media-backdrop-video');

  const hudBadge = document.getElementById('hud-badge');
  const hudSub = document.getElementById('hud-sub');
  const fpsPill = document.getElementById('fps-pill');
  const cliTypewriter = document.getElementById('cli-typewriter');
  const cliStatusLine = document.getElementById('cli-status-line');

  const topHudBtn = document.getElementById('btn-toggle-hud');
  const panelHudBtn = document.getElementById('toggle-hud-btn');
  const hudMotionBtn = document.getElementById('btn-pause-motion');
  const panelMotionBtn = document.getElementById('toggle-motion-btn');

  const themeCardsGrid = document.getElementById('theme-cards-grid');
  const animGrid = document.getElementById('anim-grid');
  const activeAnimMeta = document.getElementById('active-anim-meta');
  const fontPresetGrid = document.getElementById('font-preset-grid');
  const fontSelect = document.getElementById('font-select');
  const fontTagMeta = document.getElementById('font-tag-meta');
  const spriteHintRow = document.getElementById('sprite-hint-row');
  const spriteHintBtn = document.getElementById('btn-jump-sprites');
  const advancedDetails = document.getElementById('advanced-visuals-details');

  const autoThemeCheck = document.getElementById('auto-theme-check');
  const cliFxCheck = document.getElementById('cli-fx-check');
  const cliFxBtn = document.getElementById('cli-fx-btn');
  const accentPicker = document.getElementById('accent-picker');
  const swatches = document.querySelectorAll('#visuals-studio .swatch-btn');
  const copyFontCssBtn = document.getElementById('copy-font-css-btn');
  const shareLinkBtn = document.getElementById('share-link-btn');
  const resetVisualsBtn = document.getElementById('reset-visuals-btn');

  const speedSlider = document.getElementById('speed-slider');
  const speedMeta = document.getElementById('speed-meta');
  const intensitySlider = document.getElementById('intensity-slider');
  const intensityMeta = document.getElementById('intensity-meta');

  const opacitySlider = document.getElementById('opacity-slider');
  const opacityMeta = document.getElementById('opacity-meta');
  const translucentBtn = document.getElementById('translucent-btn');
  const opaqueBtn = document.getElementById('opaque-btn');
  const glowToggleBtn = document.getElementById('glow-toggle-btn');

  const spriteInput = document.getElementById('sprite-input');
  const spriteStatus = document.getElementById('sprite-status');
  const spriteClearBtn = document.getElementById('sprite-clear-btn');

  const backdropInput = document.getElementById('backdrop-input');
  const backdropStatus = document.getElementById('backdrop-status');
  const backdropResetBtn = document.getElementById('backdrop-reset-btn');

  const cliForm = document.getElementById('cli-form');
  const cliInput = document.getElementById('cli-input');
  const cliLog = document.getElementById('cli-log');
  const toast = document.getElementById('toast');

  const reducedMotionMq = window.matchMedia('(prefers-reduced-motion: reduce)');
  if (reducedMotionMq.matches) {
    state.motionPaused = true;
  }

  loadPrefs();

  let W = 0;
  let H = 0;
  let dpr = 1;
  let time = 0;
  let scene = {};
  const planetCache = new Map();
  let lastTs = performance.now();
  let frames = 0;
  let fpsTimer = 0;

  function rand(min, max) {
    return min + Math.random() * (max - min);
  }

  function showToast(msg) {
    if (!toast) return;
    toast.textContent = msg;
    toast.hidden = false;
    toast.classList.add('visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.classList.remove('visible');
      toast.hidden = true;
    }, 2400);
  }

  async function copyText(text) {
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(text);
        return true;
      }
    } catch {
      // Fallback below
    }
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      const ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return ok;
    } catch {
      return false;
    }
  }

  function triggerThemeMorph() {
    if (reducedMotionMq.matches || state.motionPaused) return;
    document.body.classList.remove('theme-morph');
    void document.body.offsetWidth;
    document.body.classList.add('theme-morph');
    clearTimeout(morphTimer);
    morphTimer = setTimeout(() => {
      document.body.classList.remove('theme-morph');
    }, 380);
  }

  function emitThemeChange() {
    window.dispatchEvent(new CustomEvent('projecthoney:themechange', { detail: getVisualState() }));
  }

  function getEarthTexture() {
    const key = 'earth_tex';
    if (planetCache.has(key)) return planetCache.get(key);
    const tw = 1024;
    const th = 512;
    const c = document.createElement('canvas');
    c.width = tw;
    c.height = th;
    const g = c.getContext('2d');

    const ocean = g.createLinearGradient(0, 0, 0, th);
    ocean.addColorStop(0, '#0b1e3d');
    ocean.addColorStop(0.35, '#0c4a6e');
    ocean.addColorStop(0.7, '#075985');
    ocean.addColorStop(1, '#020617');
    g.fillStyle = ocean;
    g.fillRect(0, 0, tw, th);

    const landmasses = [
      [160, 145, 95, 55, -0.2],
      [220, 225, 50, 72, 0.3],
      [480, 155, 115, 50, 0.1],
      [555, 250, 68, 84, -0.15],
      [750, 150, 145, 60, -0.05],
      [835, 300, 65, 38, 0.2],
    ];
    landmasses.forEach(([x, y, rx, ry, rot]) => {
      g.save();
      g.translate(x, y);
      g.rotate(rot);
      g.fillStyle = '#14532d';
      g.beginPath();
      g.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2);
      g.fill();
      g.fillStyle = '#166534';
      g.beginPath();
      g.ellipse(-rx * 0.18, -ry * 0.12, rx * 0.7, ry * 0.62, 0.2, 0, Math.PI * 2);
      g.fill();
      g.fillStyle = 'rgba(180,130,62,0.48)';
      g.beginPath();
      g.ellipse(rx * 0.22, ry * 0.08, rx * 0.38, ry * 0.3, -0.3, 0, Math.PI * 2);
      g.fill();
      g.restore();
    });

    planetCache.set(key, c);
    return c;
  }

  function drawLantern(x, y, r, rot, alpha) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(rot);
    ctx.globalAlpha = alpha;
    const glow = ctx.createRadialGradient(0, 0, r * 0.2, 0, 0, r * 2.2);
    glow.addColorStop(0, 'rgba(251,146,60,0.55)');
    glow.addColorStop(1, 'rgba(251,146,60,0)');
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(0, 0, r * 2.2, 0, Math.PI * 2);
    ctx.fill();

    const body = ctx.createRadialGradient(0, -r * 0.2, r * 0.1, 0, 0, r);
    body.addColorStop(0, '#fef08a');
    body.addColorStop(0.55, '#fb923c');
    body.addColorStop(1, '#b91c1c');
    ctx.fillStyle = body;
    ctx.beginPath();
    ctx.ellipse(0, 0, r * 0.76, r, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = '#1c1917';
    ctx.fillRect(-r * 0.34, -r * 1.05, r * 0.68, r * 0.15);
    ctx.fillRect(-r * 0.3, r * 0.9, r * 0.6, r * 0.14);
    ctx.strokeStyle = '#f59e0b';
    ctx.lineWidth = Math.max(1.2, r * 0.08);
    ctx.beginPath();
    ctx.moveTo(0, r * 1.04);
    ctx.lineTo(0, r * 1.48);
    ctx.stroke();
    ctx.restore();
  }

  function drawNoob(x, y, s, rot) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(rot);
    ctx.scale(s, s);
    ctx.fillStyle = '#84cc16';
    ctx.fillRect(-13, 15, 12, 22);
    ctx.fillRect(1, 15, 12, 22);
    ctx.fillStyle = '#2563eb';
    ctx.fillRect(-13, -13, 26, 28);
    ctx.fillStyle = '#facc15';
    ctx.fillRect(-24, -13, 10, 24);
    ctx.fillRect(14, -13, 10, 24);
    ctx.beginPath();
    roundRectPath(ctx, -10, -34, 20, 20, 4);
    ctx.fill();
    ctx.fillStyle = '#111827';
    ctx.beginPath();
    ctx.arc(-4, -26, 1.8, 0, Math.PI * 2);
    ctx.arc(4, -26, 1.8, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawLogoTile(x, y, s, rot, alpha) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(rot + 0.25);
    ctx.globalAlpha = alpha;
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    roundRectPath(ctx, -s / 2, -s / 2, s, s, s * 0.12);
    ctx.fill();
    ctx.fillStyle = '#0a0a0f';
    ctx.fillRect(-s * 0.16, -s * 0.16, s * 0.32, s * 0.32);
    ctx.restore();
  }

  function initScene(id) {
    scene = {};
    const sc = state.intensity;
    scene.stars = Array.from({ length: Math.max(80, Math.floor(140 * sc)) }, () => ({
      x: rand(0, W),
      y: rand(0, H),
      r: rand(0.6, 2.0),
      p: rand(0, Math.PI * 2),
    }));

    if (id === 'golden_particles' || id === 'pollen_bees') {
      scene.particles = Array.from({ length: Math.max(30, Math.floor(52 * sc)) }, () => ({
        x: rand(0, W),
        y: rand(0, H),
        r: rand(2, 4.5),
        vx: rand(-0.4, 0.4),
        vy: rand(-0.8, -0.2),
        p: rand(0, 6.28),
      }));
      scene.bees = Array.from({ length: Math.max(4, Math.floor(7 * sc)) }, () => ({
        x: rand(0, W),
        y: rand(0, H),
        vx: rand(0.9, 1.7) * (Math.random() < 0.5 ? 1 : -1),
        p: rand(0, 6.28),
      }));
    } else if (id === 'noob_squad' || id === 'custom_sprites') {
      scene.items = Array.from({ length: Math.max(8, Math.floor(14 * sc)) }, (_, i) => ({
        x: rand(0, W),
        y: rand(0, H),
        vx: rand(-0.5, 0.5),
        vy: rand(-0.5, 0.5),
        s: rand(0.75, 1.35),
        rot: rand(0, 6.28),
        vRot: rand(-0.015, 0.015),
        kind: i % 2,
      }));
    } else if (id === 'obby_tiles') {
      scene.blocks = Array.from({ length: Math.max(12, Math.floor(18 * sc)) }, () => ({
        x: rand(0, W),
        y: rand(0, H),
        w: rand(44, 96),
        h: rand(20, 32),
        vy: rand(0.6, 1.5),
        c: ['#ef4444', '#3b82f6', '#eab308', '#22c55e', '#a855f7'][Math.floor(rand(0, 5))],
      }));
    } else if (id === 'logo_rain') {
      scene.logos = Array.from({ length: Math.max(18, Math.floor(28 * sc)) }, () => ({
        x: rand(0, W),
        y: rand(-H, H),
        s: rand(16, 36),
        vy: rand(1.1, 2.5),
        rot: rand(0, 6.28),
        vRot: rand(-0.03, 0.03),
      }));
    } else if (id === 'solar_system') {
      scene.planets = [
        { orbit: 68, r: 5, spd: 0.9, c: '#94a3b8', a: rand(0, 6.28) },
        { orbit: 108, r: 8, spd: 0.65, c: '#f59e0b', a: rand(0, 6.28) },
        { orbit: 152, r: 9, spd: 0.48, c: '#38bdf8', a: rand(0, 6.28) },
        { orbit: 198, r: 7, spd: 0.36, c: '#ef4444', a: rand(0, 6.28) },
        { orbit: 262, r: 15, spd: 0.22, c: '#d97706', a: rand(0, 6.28) },
      ];
    } else if (id === 'earth_horizon' || id === 'earth_night_30s') {
      getEarthTexture();
      scene.scroll = 0;
      scene.sparks = Array.from({ length: Math.max(70, Math.floor(110 * sc)) }, () => ({
        x: rand(0, 1024),
        y: rand(90, 380),
        r: rand(1, 2.4),
        p: rand(0, 6.28),
      }));
      scene.clouds = Array.from({ length: 20 }, () => ({
        x: rand(0, W),
        yOff: rand(-30, 36),
        w: rand(150, 290),
        h: rand(14, 34),
        spd: rand(0.4, 1.3),
        a: rand(0.1, 0.25),
      }));
    } else if (id === 'warp_field') {
      scene.warp = Array.from({ length: Math.max(90, Math.floor(180 * sc)) }, () => ({
        x: rand(-W, W),
        y: rand(-H, H),
        z: rand(1, W),
      }));
    } else if (id === 'matrix_rain') {
      scene.drops = Array.from({ length: Math.max(20, Math.floor(W / 18)) }, () => rand(0, H / 18));
    } else if (id === 'monokai_stream') {
      scene.scrollY = 0;
      scene.lines = [
        { n: 53, t: '# Projecthoney live monitor · Credits: ARX', c: '#75715e' },
        { n: 54, t: "uppercase = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'", c: '#e6db74' },
        { n: 55, t: "if state.mode != 'idle' and fps >= 60:", c: '#f92672' },
        { n: 56, t: "    print('[OK] offline studio attached')", c: '#66d9ef' },
        { n: 57, t: '    run_scan(interval=0.25, retry=True)', c: '#fd971f' },
        { n: 58, t: '>_ tail -f logs/macro.log', c: '#66d9ef' },
        { n: 59, t: '[OK] 200 honey_field.png matched (14ms)', c: '#a6e22e' },
        { n: 60, t: '[RUN] cache hit · 0 dropped frames', c: '#ae81ff' },
      ];
    } else if (id === 'circuit_nodes') {
      scene.nodes = Array.from({ length: Math.max(20, Math.floor(34 * sc)) }, () => ({
        x: rand(0, W),
        y: rand(0, H),
        vx: rand(-0.6, 0.6),
        vy: rand(-0.6, 0.6),
      }));
    } else if (
      id.includes('lantern') ||
      id === 'shrine_path' ||
      id === 'bamboo_glow' ||
      id === 'string_lights'
    ) {
      scene.lanterns = Array.from({ length: Math.max(12, Math.floor(20 * sc)) }, () => ({
        x: rand(0, W),
        y: rand(0, H),
        r: rand(10, 22),
        vx: rand(0.2, 0.6),
        vy: -rand(0.25, 0.7),
        p: rand(0, 6.28),
      }));
      scene.petals = Array.from({ length: Math.max(22, Math.floor(36 * sc)) }, () => ({
        x: rand(0, W),
        y: rand(0, H),
        vx: rand(0.35, 1.0),
        vy: rand(0.35, 0.9),
        rot: rand(0, 6.28),
        s: rand(4, 9),
        p: rand(0, 6.28),
      }));
    }
  }

  function themeCanvasFont(px, forceMono = false) {
    const t = THEMES[state.theme] || THEMES.sans;
    const fam = forceMono ? getActiveMonoFont() : t.family;
    const adjusted = Math.max(10, Math.round(px * (t.scale || 1)));
    return `${adjusted}px ${fam}`;
  }

  const renderers = {
    honeycomb_pulse() {
      const size = 34;
      const dx = size * 1.5;
      const dy = size * Math.sqrt(3);
      ctx.strokeStyle = state.accent;
      ctx.lineWidth = 1.25;
      for (let y = -dy; y < H + dy; y += dy) {
        for (let x = -dx; x < W + dx; x += dx) {
          const ox = (Math.floor(x / dx) % 2) * (dy / 2);
          const pulse = 0.08 + 0.16 * (0.5 + 0.5 * Math.sin(time * state.speed + x * 0.01 + y * 0.01));
          ctx.globalAlpha = Math.min(0.8, pulse * state.intensity);
          ctx.beginPath();
          for (let i = 0; i < 6; i++) {
            const a = (Math.PI / 3) * i;
            const px = x + Math.cos(a) * size * 0.9;
            const py = y + ox + Math.sin(a) * size * 0.9;
            if (i === 0) ctx.moveTo(px, py);
            else ctx.lineTo(px, py);
          }
          ctx.closePath();
          ctx.stroke();
        }
      }
      ctx.globalAlpha = 1;
    },

    golden_particles() {
      for (const p of scene.particles || []) {
        p.x += (p.vx + Math.sin(time + p.p) * 0.35) * state.speed * 0.5;
        p.y += p.vy * state.speed * 0.5;
        if (p.y < -10) {
          p.y = H + 10;
          p.x = rand(0, W);
        }
        ctx.fillStyle = state.accent;
        ctx.globalAlpha = Math.min(1, 0.72 * state.intensity);
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    },

    pollen_bees() {
      renderers.golden_particles();
      for (const b of scene.bees || []) {
        b.x += b.vx * state.speed * 0.55;
        const by = b.y + Math.sin(time * 2.5 + b.p) * 26;
        if (b.x > W + 40) b.x = -40;
        if (b.x < -40) b.x = W + 40;
        ctx.save();
        ctx.translate(b.x, by);
        if (b.vx < 0) ctx.scale(-1, 1);
        ctx.fillStyle = 'rgba(255,255,255,0.6)';
        ctx.beginPath();
        ctx.ellipse(-2, -7 + Math.sin(time * 28) * 3, 7, 4, -0.4, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = '#facc15';
        ctx.beginPath();
        ctx.ellipse(0, 0, 10, 6.5, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = '#111827';
        ctx.fillRect(-3, -6, 3, 12);
        ctx.fillRect(3, -5, 2.5, 10);
        ctx.restore();
      }
    },

    nectar_aurora() {
      const t = time * 0.45 * state.speed;
      const g1 = ctx.createRadialGradient(
        W * (0.3 + Math.sin(t) * 0.12),
        H * 0.35,
        20,
        W * 0.3,
        H * 0.35,
        W * 0.48
      );
      g1.addColorStop(0, `${state.accent}55`);
      g1.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g1;
      ctx.fillRect(0, 0, W, H);
      const sec = (THEMES[state.theme] || THEMES.sans).secondary || '#f92672';
      const { r, g, b } = hexToRgb(sec);
      const g2 = ctx.createRadialGradient(
        W * (0.7 + Math.cos(t) * 0.12),
        H * 0.65,
        20,
        W * 0.7,
        H * 0.65,
        W * 0.48
      );
      g2.addColorStop(0, `rgba(${r},${g},${b},0.28)`);
      g2.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g2;
      ctx.fillRect(0, 0, W, H);
    },

    noob_squad() {
      for (const it of scene.items || []) {
        it.x += it.vx * state.speed * 0.45;
        it.y += it.vy * state.speed * 0.45;
        it.rot += it.vRot * state.speed * 0.45;
        if (it.x < -50) it.x = W + 50;
        if (it.x > W + 50) it.x = -50;
        if (it.y < -50) it.y = H + 50;
        if (it.y > H + 50) it.y = -50;
        if (it.kind === 0) drawNoob(it.x, it.y, it.s, it.rot);
        else drawLogoTile(it.x, it.y, 32 * it.s, it.rot, 0.85);
      }
    },

    obby_tiles() {
      for (const bl of scene.blocks || []) {
        bl.y += bl.vy * state.speed * 0.6;
        if (bl.y > H + 40) {
          bl.y = -40;
          bl.x = rand(0, W);
        }
        ctx.fillStyle = bl.c;
        ctx.globalAlpha = Math.min(0.85, 0.4 * state.intensity);
        ctx.beginPath();
        roundRectPath(ctx, bl.x, bl.y, bl.w, bl.h, 6);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    },

    stud_matrix() {
      const step = 44;
      const off = (time * 14 * state.speed) % step;
      ctx.strokeStyle = state.accent;
      ctx.globalAlpha = Math.min(0.8, 0.2 * state.intensity);
      for (let x = -step; x < W + step; x += step) {
        for (let y = -step; y < H + step; y += step) {
          ctx.beginPath();
          ctx.arc(x + off, y + off, 10, 0, Math.PI * 2);
          ctx.stroke();
        }
      }
      ctx.globalAlpha = 1;
    },

    studio_grid() {
      const step = 56;
      const off = (time * 18 * state.speed) % step;
      ctx.strokeStyle = state.accent;
      ctx.lineWidth = 1;
      ctx.globalAlpha = Math.min(0.75, 0.18 * state.intensity);
      for (let x = -step; x < W + step; x += step) {
        ctx.beginPath();
        ctx.moveTo(x + off, 0);
        ctx.lineTo(x + off, H);
        ctx.stroke();
      }
      for (let y = -step; y < H + step; y += step) {
        ctx.beginPath();
        ctx.moveTo(0, y + off);
        ctx.lineTo(W, y + off);
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
    },

    logo_rain() {
      for (const lg of scene.logos || []) {
        lg.y += lg.vy * state.speed * 0.55;
        lg.rot += lg.vRot * state.speed * 0.55;
        if (lg.y > H + 50) {
          lg.y = -50;
          lg.x = rand(0, W);
        }
        drawLogoTile(lg.x, lg.y, lg.s, lg.rot, Math.min(0.9, 0.55 * state.intensity));
      }
    },

    custom_sprites() {
      if (!state.customSprites.length) {
        ctx.fillStyle = 'rgba(255,255,255,0.68)';
        ctx.font = themeCanvasFont(14);
        ctx.textAlign = 'center';
        ctx.fillText('Open "Advanced Visuals & CLI FX" to upload custom PNG/JPG/WebP/GIF sprites', W / 2, H / 2);
        ctx.textAlign = 'left';
        return;
      }
      for (let i = 0; i < (scene.items || []).length; i++) {
        const it = scene.items[i];
        it.x += it.vx * state.speed * 0.45;
        it.y += it.vy * state.speed * 0.45;
        it.rot += it.vRot * state.speed * 0.45;
        if (it.x < -60) it.x = W + 60;
        if (it.x > W + 60) it.x = -60;
        if (it.y < -60) it.y = H + 60;
        if (it.y > H + 60) it.y = -60;
        const img = state.customSprites[i % state.customSprites.length].img;
        const sz = 64 * it.s;
        ctx.save();
        ctx.translate(it.x, it.y);
        ctx.rotate(it.rot);
        ctx.drawImage(img, -sz / 2, -sz / 2, sz, sz);
        ctx.restore();
      }
    },

    solar_system() {
      for (const s of scene.stars || []) {
        ctx.fillStyle = `rgba(255,255,255,${0.25 + 0.65 * (0.5 + 0.5 * Math.sin(time * 1.4 + s.p))})`;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fill();
      }
      const cx = W / 2;
      const cy = H / 2;
      const sg = ctx.createRadialGradient(cx, cy, 8, cx, cy, 80);
      sg.addColorStop(0, '#fef08a');
      sg.addColorStop(0.35, 'rgba(245,158,11,0.8)');
      sg.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = sg;
      ctx.beginPath();
      ctx.arc(cx, cy, 80, 0, Math.PI * 2);
      ctx.fill();
      for (const p of scene.planets || []) {
        p.a += p.spd * 0.008 * state.speed;
        ctx.strokeStyle = 'rgba(255,255,255,0.12)';
        ctx.beginPath();
        ctx.ellipse(cx, cy, p.orbit, p.orbit * 0.52, 0, 0, Math.PI * 2);
        ctx.stroke();
        ctx.fillStyle = p.c;
        ctx.beginPath();
        ctx.arc(cx + Math.cos(p.a) * p.orbit, cy + Math.sin(p.a) * p.orbit * 0.52, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
    },

    saturn_rings() {
      for (const s of scene.stars || []) {
        ctx.fillStyle = `rgba(255,255,255,${0.25 + 0.65 * (0.5 + 0.5 * Math.sin(time * 1.4 + s.p))})`;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fill();
      }
      const cx = W / 2;
      const cy = H / 2;
      const r = Math.min(W, H) * 0.2;
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(-0.28);
      ctx.strokeStyle = 'rgba(217,179,124,0.52)';
      ctx.lineWidth = r * 0.22;
      ctx.beginPath();
      ctx.ellipse(0, 0, r * 2.1, r * 0.55, 0, Math.PI, Math.PI * 2);
      ctx.stroke();
      const pg = ctx.createRadialGradient(-r * 0.3, -r * 0.3, r * 0.1, 0, 0, r);
      pg.addColorStop(0, '#fde68a');
      pg.addColorStop(0.55, '#d97706');
      pg.addColorStop(1, '#451a03');
      ctx.fillStyle = pg;
      ctx.beginPath();
      ctx.arc(0, 0, r, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = 'rgba(245,222,179,0.72)';
      ctx.lineWidth = r * 0.18;
      ctx.beginPath();
      ctx.ellipse(0, 0, r * 2.1, r * 0.55, 0, 0, Math.PI);
      ctx.stroke();
      ctx.restore();
    },

    earth_horizon() {
      for (const s of scene.stars || []) {
        ctx.fillStyle = `rgba(255,255,255,${0.25 + 0.65 * (0.5 + 0.5 * Math.sin(time * 1.4 + s.p))})`;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fill();
      }
      const r = Math.max(W, H) * 1.16;
      const cx = W / 2;
      const cy = H * 0.76 + r;
      const glow = ctx.createRadialGradient(cx, cy, r - 6, cx, cy, r + 76);
      glow.addColorStop(0, 'rgba(125,211,252,0.92)');
      glow.addColorStop(0.35, 'rgba(56,189,248,0.45)');
      glow.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(cx, cy, r + 76, Math.PI * 1.12, Math.PI * 1.88);
      ctx.fill();
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.clip();
      const tex = getEarthTexture();
      scene.scroll = ((scene.scroll || 0) + 0.25 * state.speed) % tex.width;
      const dw = Math.max(W * 1.25, tex.width);
      const dh = dw * 0.5;
      const ox = -((scene.scroll / tex.width) * dw);
      ctx.drawImage(tex, ox, H * 0.66, dw, dh);
      ctx.drawImage(tex, ox + dw, H * 0.66, dw, dh);
      ctx.restore();
    },

    earth_night_30s() {
      for (const s of scene.stars || []) {
        ctx.fillStyle = `rgba(226,232,240,${0.2 + 0.75 * (0.5 + 0.5 * Math.sin(time * 2 + s.p))})`;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fill();
      }
      const r = Math.min(W, H) * 0.4;
      const cx = W / 2;
      const cy = H / 2;
      const atmo = ctx.createRadialGradient(cx, cy, r * 0.92, cx, cy, r * 1.22);
      atmo.addColorStop(0, 'rgba(56,189,248,0.85)');
      atmo.addColorStop(0.4, 'rgba(14,165,233,0.32)');
      atmo.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = atmo;
      ctx.beginPath();
      ctx.arc(cx, cy, r * 1.22, 0, Math.PI * 2);
      ctx.fill();
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.clip();
      ctx.fillStyle = '#020617';
      ctx.fillRect(cx - r, cy - r, r * 2, r * 2);
      const tex = getEarthTexture();
      scene.scroll = ((scene.scroll || 0) + 2.5 * state.speed) % tex.width;
      const dw = r * 4;
      const dh = r * 2;
      const ox = cx - r - ((scene.scroll / tex.width) * dw);
      ctx.globalAlpha = 0.3;
      ctx.drawImage(tex, ox, cy - r, dw, dh);
      ctx.drawImage(tex, ox + dw, cy - r, dw, dh);
      ctx.globalAlpha = 1;
      for (const sp of scene.sparks || []) {
        const wx = ((sp.x - scene.scroll + tex.width * 2) % tex.width) / tex.width;
        const px = cx - r + wx * r * 2;
        const py = cy - r + (sp.y / 512) * r * 2;
        if ((px - cx) ** 2 + (py - cy) ** 2 < r * r * 0.95) {
          ctx.fillStyle = `rgba(253,224,71,${0.55 + 0.45 * Math.sin(time * 4 + sp.p)})`;
          ctx.beginPath();
          ctx.arc(px, py, sp.r, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.restore();
    },

    nebula_drift() {
      const g1 = ctx.createRadialGradient(W * 0.3, H * 0.4, 20, W * 0.3, H * 0.4, W * 0.45);
      g1.addColorStop(0, 'rgba(168,85,247,0.4)');
      g1.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g1;
      ctx.fillRect(0, 0, W, H);
      const g2 = ctx.createRadialGradient(W * 0.72, H * 0.62, 20, W * 0.72, H * 0.62, W * 0.42);
      g2.addColorStop(0, 'rgba(56,189,248,0.34)');
      g2.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g2;
      ctx.fillRect(0, 0, W, H);
      for (const s of scene.stars || []) {
        ctx.fillStyle = `rgba(255,255,255,${0.25 + 0.7 * (0.5 + 0.5 * Math.sin(time * 1.4 + s.p))})`;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fill();
      }
    },

    eclipse_corona() {
      const cx = W / 2;
      const cy = H / 2;
      const pulse = 1 + Math.sin(time * 1.6) * 0.05;
      const cor = ctx.createRadialGradient(cx, cy, 70, cx, cy, 210 * pulse);
      cor.addColorStop(0, 'rgba(255,255,255,0.85)');
      cor.addColorStop(0.22, 'rgba(251,146,60,0.42)');
      cor.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = cor;
      ctx.beginPath();
      ctx.arc(cx, cy, 210 * pulse, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#000000';
      ctx.beginPath();
      ctx.arc(cx, cy, 76, 0, Math.PI * 2);
      ctx.fill();
    },

    warp_field() {
      const cx = W / 2;
      const cy = H / 2;
      for (const s of scene.warp || []) {
        s.z -= 4 * state.speed;
        if (s.z <= 1) {
          s.x = rand(-W, W);
          s.y = rand(-H, H);
          s.z = W;
        }
        const k = 128 / s.z;
        const px = s.x * k + cx;
        const py = s.y * k + cy;
        ctx.fillStyle = '#fff';
        ctx.beginPath();
        ctx.arc(px, py, Math.max(0.5, (1 - s.z / W) * 3.2), 0, Math.PI * 2);
        ctx.fill();
      }
    },

    monokai_stream() {
      scene.scrollY = ((scene.scrollY || 0) + 0.5 * state.speed) % 208;
      ctx.font = themeCanvasFont(14, true);
      const lh = 26;
      ctx.globalAlpha = Math.min(1, 0.72 * state.intensity);
      for (let r = -1; r < Math.ceil(H / lh) + 2; r++) {
        const item = scene.lines[Math.abs(r) % scene.lines.length];
        const y = r * lh + (scene.scrollY % lh);
        ctx.fillStyle = '#52525b';
        ctx.fillText(String(item.n), 14, y);
        ctx.fillStyle = item.c;
        ctx.fillText(item.t, 48, y);
      }
      ctx.globalAlpha = 1;
    },

    matrix_rain() {
      ctx.fillStyle = state.accent;
      ctx.font = themeCanvasFont(15, true);
      ctx.globalAlpha = Math.min(1, 0.75 * state.intensity);
      const chars = '01アイウエオカキクケコ';
      for (let i = 0; i < (scene.drops || []).length; i++) {
        ctx.fillText(chars[Math.floor(Math.random() * chars.length)], i * 18, scene.drops[i] * 18);
        if (scene.drops[i] * 18 > H && Math.random() > 0.975) scene.drops[i] = 0;
        scene.drops[i] += 0.35 * state.speed;
      }
      ctx.globalAlpha = 1;
    },

    circuit_nodes() {
      for (const n of scene.nodes || []) {
        n.x += n.vx * state.speed * 0.4;
        n.y += n.vy * state.speed * 0.4;
        if (n.x < 0 || n.x > W) n.vx *= -1;
        if (n.y < 0 || n.y > H) n.vy *= -1;
      }
      ctx.strokeStyle = state.accent;
      for (let i = 0; i < (scene.nodes || []).length; i++) {
        for (let j = i + 1; j < scene.nodes.length; j++) {
          const d = Math.hypot(scene.nodes[i].x - scene.nodes[j].x, scene.nodes[i].y - scene.nodes[j].y);
          if (d < 130) {
            ctx.globalAlpha = Math.min(0.85, (1 - d / 130) * 0.35 * state.intensity);
            ctx.beginPath();
            ctx.moveTo(scene.nodes[i].x, scene.nodes[i].y);
            ctx.lineTo(scene.nodes[j].x, scene.nodes[j].y);
            ctx.stroke();
          }
        }
      }
      ctx.globalAlpha = 0.85;
      ctx.fillStyle = state.accent;
      for (const n of scene.nodes || []) {
        ctx.beginPath();
        ctx.arc(n.x, n.y, 2.5, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    },

    binary_pulse() {
      ctx.font = themeCanvasFont(14, true);
      for (let x = 18; x < W; x += 36) {
        for (let y = 24; y < H; y += 36) {
          ctx.fillStyle = state.accent;
          ctx.globalAlpha =
            (0.15 + 0.5 * (0.5 + 0.5 * Math.sin(time * 2 + x + y))) * Math.min(1, state.intensity);
          ctx.fillText(Math.sin(time * state.speed + x * 0.02 + y * 0.02) > 0 ? '1' : '0', x, y);
        }
      }
      ctx.globalAlpha = 1;
    },

    lanterns_petals() {
      for (const l of scene.lanterns || []) {
        l.y += l.vy * state.speed * 0.45;
        if (l.y < -l.r * 2) {
          l.y = H + l.r * 2;
          l.x = rand(0, W);
        }
        drawLantern(l.x, l.y, l.r, Math.sin(time + l.p) * 0.1, Math.min(1, 0.9 * state.intensity));
      }
      for (const p of scene.petals || []) {
        p.x += (p.vx + Math.sin(time + p.p) * 0.4) * state.speed * 0.45;
        p.y += p.vy * state.speed * 0.45;
        p.rot += 0.02 * state.speed;
        if (p.y > H + 20) {
          p.y = -20;
          p.x = rand(0, W);
        }
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rot);
        ctx.fillStyle = 'rgba(249,168,212,0.8)';
        ctx.beginPath();
        ctx.ellipse(0, 0, p.s, p.s * 0.45, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    },

    river_lanterns() {
      const h = H * 0.48;
      ctx.fillStyle = '#081224';
      ctx.fillRect(0, h, W, H - h);
      for (const l of scene.lanterns || []) {
        l.x += l.vx * state.speed * 0.45;
        if (l.x > W + 40) l.x = -40;
        const ly = Math.max(h + 24, l.y);
        drawLantern(l.x, ly, l.r, Math.sin(time + l.p) * 0.08, Math.min(1, 0.9 * state.intensity));
      }
    },

    sky_lanterns() {
      renderers.lanterns_petals();
    },

    string_lights() {
      const sag = 48 + Math.sin(time) * 8;
      ctx.strokeStyle = 'rgba(255,255,255,0.22)';
      ctx.beginPath();
      ctx.moveTo(0, H * 0.25);
      ctx.quadraticCurveTo(W / 2, H * 0.25 + sag * 2, W, H * 0.25);
      ctx.stroke();
      for (let i = 1; i <= 8; i++) {
        const t = i / 9;
        const lx = W * t;
        const ly =
          (1 - t) * (1 - t) * (H * 0.25) +
          2 * (1 - t) * t * (H * 0.25 + sag * 2) +
          t * t * (H * 0.25);
        drawLantern(lx, ly + 18, 16, Math.sin(time * 1.5 + i) * 0.12, 0.92);
      }
    },

    bamboo_glow() {
      ctx.fillStyle = '#0e241b';
      for (let x = 60; x < W; x += 120) ctx.fillRect(x, 0, 14, H);
      renderers.lanterns_petals();
    },

    shrine_path() {
      const cx = W / 2;
      const base = H * 0.78;
      ctx.fillStyle = '#18080c';
      ctx.fillRect(cx - 110, base - 190, 22, 190);
      ctx.fillRect(cx + 88, base - 190, 22, 190);
      ctx.fillRect(cx - 150, base - 165, 300, 18);
      ctx.fillRect(cx - 165, base - 208, 330, 24);
      renderers.lanterns_petals();
    },
  };

  function drawOneFrame() {
    ctx.clearRect(0, 0, W, H);
    ctx.save();
    try {
      if (renderers[state.anim]) renderers[state.anim]();
    } catch (err) {
      console.error('Background frame render error:', err);
    }
    ctx.restore();
  }

  function resizeCanvas() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = window.innerWidth;
    H = window.innerHeight;
    canvas.width = Math.floor(W * dpr);
    canvas.height = Math.floor(H * dpr);
    canvas.style.width = `${W}px`;
    canvas.style.height = `${H}px`;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    initScene(state.anim);
    drawOneFrame();
  }

  function renderThemeCards() {
    if (!themeCardsGrid) return;
    themeCardsGrid.innerHTML = '';
    CATEGORIES.forEach((cat) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `theme-card${state.tab === cat.id ? ' active' : ''}`;
      btn.dataset.tab = cat.id;
      btn.setAttribute('aria-pressed', String(state.tab === cat.id));
      btn.style.setProperty('--card-a', cat.swatchA);
      btn.style.setProperty('--card-b', cat.swatchB);
      btn.innerHTML = `
        <span class="theme-card-icon">${categoryGlyphSvg(cat.glyph)}</span>
        <span class="theme-card-copy">
          <strong>${escapeHtml(cat.name)}</strong>
          <span>${escapeHtml(cat.tagline)}</span>
        </span>
      `;
      btn.addEventListener('click', () => {
        state.tab = cat.id;
        setAnim(cat.defaultAnim);
        triggerThemeMorph();
      });
      themeCardsGrid.appendChild(btn);
    });
  }

  function renderAnimGrid() {
    if (!animGrid) return;
    animGrid.innerHTML = '';
    (ANIMATIONS[state.tab] || []).forEach((item) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `scene-chip${item.id === state.anim ? ' active' : ''}`;
      btn.dataset.animId = item.id;
      btn.setAttribute('aria-pressed', String(item.id === state.anim));
      btn.innerHTML = `<span class="anim-dot" aria-hidden="true"></span><span>${escapeHtml(item.name)}</span>`;
      btn.addEventListener('click', () => setAnim(item.id));
      animGrid.appendChild(btn);
    });
    if (spriteHintRow) {
      spriteHintRow.hidden = !(state.anim === 'custom_sprites' && state.customSprites.length === 0);
    }
  }

  function renderFontPresetGrid() {
    if (!fontPresetGrid) return;
    fontPresetGrid.innerHTML = '';
    Object.values(THEMES).forEach((t) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `font-pill${state.theme === t.id ? ' active' : ''}`;
      btn.dataset.themeId = t.id;
      btn.setAttribute('aria-pressed', String(state.theme === t.id));
      btn.style.setProperty('--pill-font', t.family);
      btn.style.setProperty('--pill-accent', t.accent);
      btn.style.setProperty('--pill-scale', String(t.scale));
      btn.innerHTML = `
        <span class="font-pill-tag">${escapeHtml(t.tag)}</span>
        <span class="font-pill-name">${escapeHtml(t.label)}</span>
      `;
      btn.addEventListener('click', () => setTheme(t.id, { animate: true }));
      fontPresetGrid.appendChild(btn);
    });
  }

  function updateHudSub() {
    if (!hudSub) return;
    const info = findAnim(state.anim);
    const theme = THEMES[state.theme] || THEMES.sans;
    hudSub.textContent = `${info.name} • ${theme.label}`;
  }

  function setAnim(id, { silent = false } = {}) {
    const info = findAnim(id);
    state.tab = info.tab;
    state.anim = info.id;
    if (activeAnimMeta) activeAnimMeta.textContent = info.id.toUpperCase();
    initScene(info.id);
    renderThemeCards();
    renderAnimGrid();
    updateHudSub();
    if (state.motionPaused) drawOneFrame();
    if (!silent) savePrefs();
    emitThemeChange();
  }

  function setAccent(hex, { persist = true } = {}) {
    const norm = normalizeHex(hex, DEFAULTS.accent);
    state.accent = norm;
    const { r, g, b } = hexToRgb(norm);
    const contrast = contrastForAccent(norm);
    root.style.setProperty('--accent', norm);
    root.style.setProperty('--accent-contrast', contrast);
    root.style.setProperty('--accent-soft', `rgba(${r}, ${g}, ${b}, 0.18)`);
    root.style.setProperty('--accent-border', `rgba(${r}, ${g}, ${b}, 0.46)`);
    root.style.setProperty('--accent-glow', `0 0 26px rgba(${r}, ${g}, ${b}, 0.22)`);
    root.style.setProperty('--cli-accent', norm);
    if (accentPicker) accentPicker.value = norm;
    swatches.forEach((s) => {
      const match = (s.dataset.color || '').toLowerCase() === norm;
      s.classList.toggle('active', match);
      s.setAttribute('aria-pressed', String(match));
    });
    if (state.motionPaused) drawOneFrame();
    if (persist) savePrefs();
    emitThemeChange();
  }

  function setTheme(key, { animate = false, forceAccent = false, persist = true } = {}) {
    const t = THEMES[key] || THEMES.sans;
    state.theme = t.id;
    root.dataset.fontTheme = t.id;
    root.style.setProperty('--font-family', t.family);
    root.style.setProperty('--font-mono-active', t.mono ? t.family : '"Fira Code", "JetBrains Mono", ui-monospace, monospace');
    root.style.setProperty('--font-scale', String(t.scale));
    if (fontSelect) fontSelect.value = t.id;
    if (fontTagMeta) fontTagMeta.textContent = t.tag.toUpperCase();

    if (state.autoTheme || forceAccent) {
      state.bg = t.bg;
      root.style.setProperty('--bg', t.bg);
      setAccent(t.accent, { persist: false });
    }

    renderFontPresetGrid();
    updateHudSub();

    // Pre-activate local @font-face glyphs before redrawing canvas & morphing labels
    if (document.fonts && typeof document.fonts.load === 'function') {
      Promise.allSettled([
        document.fonts.load(`400 16px "${t.label}"`),
        document.fonts.load(`700 16px "${t.label}"`),
      ]).then(() => {
        if (state.motionPaused) drawOneFrame();
        emitThemeChange();
      });
    }

    if (animate) triggerThemeMorph();
    if (state.motionPaused) drawOneFrame();
    if (persist) savePrefs();
    emitThemeChange();
  }

  function setOpacity(pct, blur, { persist = true } = {}) {
    const clamped = Math.max(5, Math.min(98, Math.round(pct)));
    state.panelAlpha = clamped / 100;
    const elevated = Math.min(0.98, state.panelAlpha + 0.1);
    root.style.setProperty('--panel-alpha', state.panelAlpha.toFixed(2));
    root.style.setProperty('--panel-alpha-elevated', elevated.toFixed(2));
    if (typeof blur === 'number') {
      state.panelBlur = Math.max(0, Math.min(24, blur));
      root.style.setProperty('--panel-blur', `${state.panelBlur}px`);
    }
    if (opacitySlider) opacitySlider.value = String(clamped);
    if (opacityMeta) opacityMeta.textContent = `${clamped}%`;
    if (translucentBtn && opaqueBtn) {
      translucentBtn.classList.toggle('active', clamped <= 45);
      opaqueBtn.classList.toggle('active', clamped >= 88);
    }
    if (persist) savePrefs();
  }

  function syncHudVisibility(visible, { persist = true } = {}) {
    state.hudVisible = Boolean(visible);
    if (hudBadge) hudBadge.hidden = !state.hudVisible;
    const label = state.hudVisible ? 'Hide HUD' : 'Show HUD';
    if (topHudBtn) {
      topHudBtn.textContent = label;
      topHudBtn.setAttribute('aria-pressed', String(state.hudVisible));
    }
    if (panelHudBtn) {
      panelHudBtn.textContent = label;
      panelHudBtn.setAttribute('aria-pressed', String(state.hudVisible));
    }
    if (persist) savePrefs();
  }

  function syncCliFx(on, { persist = true } = {}) {
    state.cliFx = Boolean(on);
    document.body.classList.toggle('cli-fx-off', !state.cliFx);
    if (cliFxCheck) cliFxCheck.checked = state.cliFx;
    if (cliFxBtn) {
      cliFxBtn.textContent = `Label CLI FX: ${state.cliFx ? 'ON' : 'OFF'}`;
      cliFxBtn.classList.toggle('active', state.cliFx);
      cliFxBtn.setAttribute('aria-pressed', String(state.cliFx));
    }
    if (persist) savePrefs();
  }

  function syncGlow(on, { persist = true } = {}) {
    state.glow = Boolean(on);
    document.body.classList.toggle('glow-off', !state.glow);
    if (glowToggleBtn) {
      glowToggleBtn.textContent = `Glow: ${state.glow ? 'ON' : 'OFF'}`;
      glowToggleBtn.classList.toggle('active', state.glow);
      glowToggleBtn.setAttribute('aria-pressed', String(state.glow));
    }
    if (persist) savePrefs();
  }

  function syncMotionPaused(paused, { persist = true } = {}) {
    state.motionPaused = Boolean(paused);
    document.body.classList.toggle('motion-paused', state.motionPaused);
    const label = state.motionPaused ? 'Play BG' : 'Pause BG';
    if (hudMotionBtn) hudMotionBtn.textContent = label;
    if (panelMotionBtn) panelMotionBtn.textContent = label;
    if (fpsPill && state.motionPaused) fpsPill.textContent = 'PAUSED';
    if (state.motionPaused) {
      if (rafId) {
        cancelAnimationFrame(rafId);
        rafId = 0;
      }
      drawOneFrame();
    } else if (!rafId) {
      lastTs = performance.now();
      frames = 0;
      fpsTimer = 0;
      rafId = requestAnimationFrame(loop);
    }
    if (persist) savePrefs();
  }

  function cliPrint(text, tone = 'info') {
    if (!cliLog) return;
    const row = document.createElement('div');
    const badge = document.createElement('span');
    badge.className = `cli-log-badge tone-${tone}`;
    badge.textContent = tone === 'error' ? '[ERR]' : tone === 'ok' ? '[OK]' : tone === 'set' ? '[SET]' : tone === 'cmd' ? '>_ ' : '[SYS]';
    row.appendChild(badge);
    const body = document.createElement('span');
    body.textContent = ` ${text}`;
    row.appendChild(body);
    cliLog.appendChild(row);
    while (cliLog.children.length > 60) {
      cliLog.removeChild(cliLog.firstChild);
    }
    cliLog.scrollTop = cliLog.scrollHeight;
  }

  function buildFontCss() {
    const t = THEMES[state.theme] || THEMES.sans;
    const files =
      t.id === 'share-tech-mono' || t.id === 'hacker' || t.id === 'cyber'
        ? [`./fonts/${t.fileSlug}-latin.woff2`]
        : [`./fonts/${t.fileSlug}-latin.woff2`, `./fonts/${t.fileSlug}-latin-ext.woff2`];
    return [
      `/* Projecthoney Offline Font Theme: ${t.tag} (${t.label}) */`,
      `@import url("/static/fonts.css");`,
      `/* Bundled files: ${files.join(', ')} */`,
      `:root {`,
      `  --font-family: ${t.family};`,
      `  --accent: ${state.accent};`,
      `  --bg: ${state.bg};`,
      `  --panel-alpha: ${state.panelAlpha.toFixed(2)};`,
      `  --panel-blur: ${state.panelBlur}px;`,
      `}`,
    ].join('\n');
  }

  function resetVisuals() {
    Object.assign(state, {
      ...DEFAULTS,
      customSprites: state.customSprites,
      backdropUrl: state.backdropUrl,
    });
    if (autoThemeCheck) autoThemeCheck.checked = DEFAULTS.autoTheme;
    if (speedSlider) speedSlider.value = DEFAULTS.speed.toFixed(1);
    if (speedMeta) speedMeta.textContent = `${DEFAULTS.speed.toFixed(1)}x`;
    if (intensitySlider) intensitySlider.value = DEFAULTS.intensity.toFixed(1);
    if (intensityMeta) intensityMeta.textContent = DEFAULTS.intensity.toFixed(1);
    setOpacity(Math.round(DEFAULTS.panelAlpha * 100), DEFAULTS.panelBlur, { persist: false });
    syncCliFx(DEFAULTS.cliFx, { persist: false });
    syncGlow(DEFAULTS.glow, { persist: false });
    syncHudVisibility(DEFAULTS.hudVisible, { persist: false });
    syncMotionPaused(false, { persist: false });
    setTheme(DEFAULTS.theme, { animate: true, forceAccent: true, persist: false });
    setAnim(DEFAULTS.anim, { silent: true });
    savePrefs();
    showToast('Visuals reset to default Bee Swarm Studio!');
  }

  function loadPresetFromUrl() {
    try {
      const raw = new URLSearchParams(window.location.search).get('preset');
      if (!raw) return;
      const p = JSON.parse(atob(decodeURIComponent(raw)));
      if (p.theme && THEMES[p.theme]) setTheme(p.theme, { persist: false });
      if (p.accent) setAccent(p.accent, { persist: false });
      if (p.anim) setAnim(p.anim, { silent: true });
      if (p.speed) {
        state.speed = Math.max(0.5, Math.min(6, Number(p.speed)));
        if (speedSlider) speedSlider.value = state.speed.toFixed(1);
        if (speedMeta) speedMeta.textContent = `${state.speed.toFixed(1)}x`;
      }
      if (p.intensity) {
        state.intensity = Math.max(0.2, Math.min(2, Number(p.intensity)));
        if (intensitySlider) intensitySlider.value = state.intensity.toFixed(1);
        if (intensityMeta) intensityMeta.textContent = state.intensity.toFixed(1);
      }
      showToast('Preset loaded from share link!');
    } catch (err) {
      console.error('Preset parse error:', err);
    }
  }

  // Event wiring
  if (fontSelect) {
    fontSelect.addEventListener('change', (e) => setTheme(e.target.value, { animate: true }));
  }

  if (autoThemeCheck) {
    autoThemeCheck.addEventListener('change', (e) => {
      state.autoTheme = e.target.checked;
      if (state.autoTheme) {
        setTheme(state.theme, { animate: true, forceAccent: true });
      } else {
        savePrefs();
      }
    });
  }

  if (cliFxCheck) cliFxCheck.addEventListener('change', (e) => syncCliFx(e.target.checked));
  if (cliFxBtn) cliFxBtn.addEventListener('click', () => syncCliFx(!state.cliFx));

  if (accentPicker) {
    accentPicker.addEventListener('input', (e) => setAccent(e.target.value));
  }
  swatches.forEach((s) => {
    s.addEventListener('click', () => {
      if (s.dataset.color) setAccent(s.dataset.color);
    });
  });

  if (copyFontCssBtn) {
    copyFontCssBtn.addEventListener('click', async () => {
      await copyText(buildFontCss());
      showToast(`Copied ${(THEMES[state.theme] || THEMES.sans).label} offline CSS!`);
    });
  }

  if (shareLinkBtn) {
    shareLinkBtn.addEventListener('click', async () => {
      const payload = {
        theme: state.theme,
        accent: state.accent,
        anim: state.anim,
        speed: state.speed,
        intensity: state.intensity,
      };
      const encoded = encodeURIComponent(btoa(JSON.stringify(payload)));
      const url = `${window.location.origin}${window.location.pathname}?preset=${encoded}`;
      await copyText(url);
      showToast('Shareable preset link copied!');
    });
  }

  if (resetVisualsBtn) {
    resetVisualsBtn.addEventListener('click', resetVisuals);
  }

  if (speedSlider) {
    speedSlider.addEventListener('input', (e) => {
      state.speed = parseFloat(e.target.value);
      if (speedMeta) speedMeta.textContent = `${state.speed.toFixed(1)}x`;
      root.style.setProperty('--anim-speed', state.speed.toFixed(1));
      savePrefs();
    });
  }

  if (intensitySlider) {
    intensitySlider.addEventListener('input', (e) => {
      state.intensity = parseFloat(e.target.value);
      if (intensityMeta) intensityMeta.textContent = state.intensity.toFixed(1);
      initScene(state.anim);
      if (state.motionPaused) drawOneFrame();
      savePrefs();
    });
  }

  if (opacitySlider) {
    opacitySlider.addEventListener('input', (e) => setOpacity(parseInt(e.target.value, 10)));
  }
  if (translucentBtn) {
    translucentBtn.addEventListener('click', () => setOpacity(38, 14));
  }
  if (opaqueBtn) {
    opaqueBtn.addEventListener('click', () => setOpacity(94, 0));
  }
  if (glowToggleBtn) {
    glowToggleBtn.addEventListener('click', () => syncGlow(!state.glow));
  }

  const toggleHud = () => syncHudVisibility(!state.hudVisible);
  if (topHudBtn) topHudBtn.addEventListener('click', toggleHud);
  if (panelHudBtn) panelHudBtn.addEventListener('click', toggleHud);

  const toggleMotion = () => syncMotionPaused(!state.motionPaused);
  if (hudMotionBtn) hudMotionBtn.addEventListener('click', toggleMotion);
  if (panelMotionBtn) panelMotionBtn.addEventListener('click', toggleMotion);

  if (spriteHintBtn && advancedDetails) {
    spriteHintBtn.addEventListener('click', () => {
      advancedDetails.open = true;
      spriteInput?.focus();
    });
  }

  // Custom Sprites Uploader
  if (spriteInput) {
    spriteInput.addEventListener('change', (e) => {
      const files = Array.from(e.target.files || []);
      if (!files.length) return;
      files.forEach((file) => {
        const url = URL.createObjectURL(file);
        const img = new Image();
        img.onload = () => {
          state.customSprites.push({ url, img, name: file.name });
          if (spriteStatus) spriteStatus.textContent = `${state.customSprites.length} custom sprite(s) loaded`;
          if (state.anim !== 'custom_sprites') setAnim('custom_sprites');
          else renderAnimGrid();
          showToast(`Loaded sprite: ${file.name}`);
        };
        img.src = url;
      });
    });
  }

  if (spriteClearBtn) {
    spriteClearBtn.addEventListener('click', () => {
      state.customSprites.forEach((s) => URL.revokeObjectURL(s.url));
      state.customSprites = [];
      if (spriteInput) spriteInput.value = '';
      if (spriteStatus) spriteStatus.textContent = '0 custom sprites loaded';
      renderAnimGrid();
      if (state.motionPaused) drawOneFrame();
    });
  }

  // Media Backdrop Uploader
  if (backdropInput) {
    backdropInput.addEventListener('change', (e) => {
      const file = e.target.files && e.target.files[0];
      if (!file) return;
      if (state.backdropUrl) URL.revokeObjectURL(state.backdropUrl);
      state.backdropUrl = URL.createObjectURL(file);
      if (file.type.startsWith('video/')) {
        if (mediaImg) mediaImg.style.display = 'none';
        if (mediaVideo) {
          mediaVideo.src = state.backdropUrl;
          mediaVideo.style.display = 'block';
          mediaVideo.play().catch(() => {});
        }
      } else {
        if (mediaVideo) {
          mediaVideo.pause();
          mediaVideo.style.display = 'none';
        }
        if (mediaImg) {
          mediaImg.src = state.backdropUrl;
          mediaImg.style.display = 'block';
        }
      }
      if (backdropStatus) backdropStatus.textContent = file.name;
      showToast(`Backdrop set: ${file.name}`);
    });
  }

  if (backdropResetBtn) {
    backdropResetBtn.addEventListener('click', () => {
      if (state.backdropUrl) URL.revokeObjectURL(state.backdropUrl);
      state.backdropUrl = null;
      if (mediaVideo) {
        mediaVideo.pause();
        mediaVideo.removeAttribute('src');
        mediaVideo.style.display = 'none';
      }
      if (mediaImg) {
        mediaImg.removeAttribute('src');
        mediaImg.style.display = 'none';
      }
      if (backdropInput) backdropInput.value = '';
      if (backdropStatus) backdropStatus.textContent = 'No backdrop uploaded';
    });
  }

  // Interactive SH:BASH Command Prompter (strictly text-escaped)
  if (cliForm && cliInput) {
    cliForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const raw = cliInput.value.trim();
      cliInput.value = '';
      if (!raw) return;
      cliPrint(raw, 'cmd');
      const [cmd, arg] = raw.toLowerCase().split(/\s+/);

      if (cmd === 'help') {
        cliPrint('Commands: help, anim <id>, theme <id>, speed <0.5-6>, intensity <0.2-2>, opacity <5-98>, hud on|off, clifx on|off, glow on|off, copy, reset, clear', 'sys');
      } else if (cmd === 'clear') {
        if (cliLog) cliLog.innerHTML = '';
      } else if (cmd === 'copy') {
        await copyText(buildFontCss());
        cliPrint('Offline Font CSS copied.', 'ok');
        showToast('Offline Font CSS copied!');
      } else if (cmd === 'reset') {
        resetVisuals();
        cliPrint('Visuals reset to defaults.', 'ok');
      } else if (cmd === 'theme' && arg) {
        if (THEMES[arg]) {
          setTheme(arg, { animate: true });
          cliPrint(`theme=${arg} (${THEMES[arg].label})`, 'set');
        } else {
          cliPrint(`unknown theme: ${arg} (try monokai|hacker|dev|sans|bubbly|cursive|cyber|pixel)`, 'error');
        }
      } else if (cmd === 'speed' && arg) {
        const v = Math.max(0.5, Math.min(6.0, parseFloat(arg) || 2.0));
        state.speed = v;
        if (speedSlider) speedSlider.value = v.toFixed(1);
        if (speedMeta) speedMeta.textContent = `${v.toFixed(1)}x`;
        savePrefs();
        cliPrint(`speed=${v.toFixed(1)}x`, 'set');
      } else if (cmd === 'intensity' && arg) {
        const v = Math.max(0.2, Math.min(2.0, parseFloat(arg) || 1.0));
        state.intensity = v;
        if (intensitySlider) intensitySlider.value = v.toFixed(1);
        if (intensityMeta) intensityMeta.textContent = v.toFixed(1);
        initScene(state.anim);
        savePrefs();
        cliPrint(`intensity=${v.toFixed(1)}`, 'set');
      } else if (cmd === 'opacity' && arg) {
        const v = Math.max(5, Math.min(98, parseInt(arg, 10) || 74));
        setOpacity(v);
        cliPrint(`opacity=${v}%`, 'set');
      } else if (cmd === 'hud' && (arg === 'on' || arg === 'off')) {
        syncHudVisibility(arg === 'on');
        cliPrint(`hud=${arg}`, 'set');
      } else if (cmd === 'clifx' && (arg === 'on' || arg === 'off')) {
        syncCliFx(arg === 'on');
        cliPrint(`clifx=${arg}`, 'set');
      } else if (cmd === 'glow' && (arg === 'on' || arg === 'off')) {
        syncGlow(arg === 'on');
        cliPrint(`glow=${arg}`, 'set');
      } else if (cmd === 'anim' && arg) {
        const aliases = {
          saturn: 'saturn_rings',
          earth: 'earth_horizon',
          night: 'earth_night_30s',
          solar: 'solar_system',
          nebula: 'nebula_drift',
          eclipse: 'eclipse_corona',
          warp: 'warp_field',
          matrix: 'matrix_rain',
          monokai: 'monokai_stream',
          bees: 'pollen_bees',
          honey: 'honeycomb_pulse',
          lanterns: 'lanterns_petals',
          river: 'river_lanterns',
          sky: 'sky_lanterns',
          shrine: 'shrine_path',
          bamboo: 'bamboo_glow',
          noob: 'noob_squad',
          obby: 'obby_tiles',
        };
        const target = aliases[arg] || arg;
        const found = findAnim(target);
        if (found.id === target) {
          setAnim(target);
          cliPrint(`anim=${state.anim}`, 'set');
        } else {
          cliPrint(`unknown anim: ${arg}`, 'error');
        }
      } else {
        cliPrint(`unknown command: ${cmd} (type 'help')`, 'error');
      }
    });
  }

  // Live HUD Command Typewriter
  let twIdx = 0;
  let twChar = CLI_COMMANDS[0].length;
  let twDir = -1;
  typewriterTimer = setInterval(() => {
    if (state.motionPaused || reducedMotionMq.matches || !state.hudVisible) return;
    const line = CLI_COMMANDS[twIdx % CLI_COMMANDS.length];
    twChar += twDir;
    if (twChar >= line.length + 12) twDir = -1;
    if (twChar <= 0) {
      twDir = 1;
      twIdx = (twIdx + 1) % CLI_COMMANDS.length;
    }
    if (cliTypewriter) {
      cliTypewriter.textContent = line.slice(0, Math.min(line.length, Math.max(0, twChar)));
    }
    if (cliStatusLine) {
      cliStatusLine.textContent = lastTelemetryLine;
    }
  }, 85);

  function loop(now) {
    if (state.motionPaused) {
      rafId = 0;
      return;
    }
    const dt = Math.min(0.05, Math.max(0, (now - lastTs) / 1000));
    lastTs = now;
    time += dt;
    frames += 1;
    fpsTimer += dt;
    if (fpsTimer >= 0.5) {
      const fps = Math.round(frames / fpsTimer);
      if (fpsPill) fpsPill.textContent = `${fps} FPS · ${lastModeLabel}`;
      frames = 0;
      fpsTimer = 0;
    }
    drawOneFrame();
    rafId = requestAnimationFrame(loop);
  }

  // Bootstrap initial UI & canvas
  if (autoThemeCheck) autoThemeCheck.checked = state.autoTheme;
  if (speedSlider) speedSlider.value = state.speed.toFixed(1);
  if (speedMeta) speedMeta.textContent = `${state.speed.toFixed(1)}x`;
  if (intensitySlider) intensitySlider.value = state.intensity.toFixed(1);
  if (intensityMeta) intensityMeta.textContent = state.intensity.toFixed(1);
  root.style.setProperty('--anim-speed', state.speed.toFixed(1));

  setOpacity(Math.round(state.panelAlpha * 100), state.panelBlur, { persist: false });
  syncCliFx(state.cliFx, { persist: false });
  syncGlow(state.glow, { persist: false });
  syncHudVisibility(state.hudVisible, { persist: false });
  setTheme(state.theme, { animate: false, forceAccent: false, persist: false });
  if (!state.autoTheme) {
    setAccent(state.accent, { persist: false });
    root.style.setProperty('--bg', state.bg);
  }

  window.addEventListener('resize', resizeCanvas);
  resizeCanvas();
  setAnim(state.anim, { silent: true });
  loadPresetFromUrl();
  syncMotionPaused(state.motionPaused, { persist: false });
  if (!state.motionPaused) {
    lastTs = performance.now();
    rafId = requestAnimationFrame(loop);
  }

  // Cleanup timer if page unloads
  window.addEventListener('pagehide', () => {
    clearInterval(typewriterTimer);
    if (rafId) cancelAnimationFrame(rafId);
  });
}
