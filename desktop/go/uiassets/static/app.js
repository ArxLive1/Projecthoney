// Projecthoney Desktop — Frontend Control Logic (v0.9.0-alpha)
// Created & Credited to ARX
// SPDX-License-Identifier: MIT

(() => {
  'use strict';

  const APP_VERSION = '0.9.0-alpha';

  const KEYBIND_DEFS = [
    { key: 'emergency_stop', label: 'Emergency Stop' },
    { key: 'toggle_pause', label: 'Toggle Pause' },
    { key: 'toggle_overlay', label: 'Toggle Overlay' },
    { key: 'move_forward', label: 'Move Forward' },
    { key: 'move_left', label: 'Move Left' },
    { key: 'move_backward', label: 'Move Backward' },
    { key: 'move_right', label: 'Move Right' },
    { key: 'jump', label: 'Jump' },
    { key: 'interact', label: 'Interact' },
    { key: 'camera_left', label: 'Camera Left' },
    { key: 'camera_right', label: 'Camera Right' },
  ];

  const REGION_ORDER = [
    'active_capture',
    'field_play_area',
    'top_hud_bars',
    'hotbar_slots',
  ];

  const REGION_COLORS = {
    active_capture: '#a69b8a',
    field_play_area: '#e6a937',
    top_hud_bars: '#46c496',
    hotbar_slots: '#5b9bd5',
  };

  const STATE_META = {
    idle: { label: 'Idle', symbol: '●' },
    running: { label: 'Running', symbol: '▶' },
    paused: { label: 'Paused', symbol: '⏸' },
    paused_focus_loss: { label: 'Paused (Focus Loss)', symbol: '⚠' },
    emergency_stopped: { label: 'Emergency Stopped', symbol: '■' },
  };

  const BSS_FIELDS = [
    'Sunflower', 'Dandelion', 'Mushroom', 'Blue Flower', 'Clover',
    'Spider', 'Strawberry', 'Bamboo', 'Pineapple', 'Stump',
    'Cactus', 'Pumpkin', 'Pine Tree', 'Rose', 'Mountain Top',
    'Pepper', 'Coconut',
  ];

  const PLANTER_TYPES = [
    'Paper', 'Ticket', 'Plastic', 'Candy', 'Red Clay', 'Blue Clay',
    'Tacky', 'Pesticide', 'Heat-Treated', 'Hydroponic', 'Petal',
    'Planter of Plenty', 'Festive', 'Sticker', 'Gummy', 'Classic',
  ];

  const NECTAR_TYPES = [
    'comforting', 'motivating', 'satisfying', 'refreshing', 'invigorating',
  ];

  const TASK_DEFS = {
    planters: { label: 'Planters', desc: 'Smart Planters+ v2 (16 planters, 3 slots)' },
    beesmas: { label: 'Beesmas & Blooms', desc: '9 holiday stations & Field Blooms' },
    quests: { label: 'Quests', desc: 'Strict 100% turn-in & sticker guard' },
    dispensers: { label: 'Dispensers', desc: '7 free dispensers & Wealth Clock' },
    bug_runs: { label: 'Bug Runs', desc: 'Optional mob & bug run cycle' },
    gather: { label: 'Gather', desc: 'AI Gather & haste-compensated field play' },
  };
  const DEFAULT_TASK_ORDER = ['planters', 'beesmas', 'quests', 'dispensers', 'bug_runs', 'gather'];

  const QUEST_GIVERS = [
    'Polar Bear', 'Black Bear', 'Bucko Bee', 'Riley Bee',
    'Brown Bear', 'Spirit Bear', 'Bee Bear',
  ];

  const BEESMAS_STATIONS = [
    { id: 'stockings', label: "Brown Bear's Stockings", cooldown: '60m', minBees: 0 },
    { id: 'wreath', label: "Honey Bee's Honey Wreath", cooldown: '30m', minBees: 0 },
    { id: 'feast', label: "Polar Bear's Beesmas Feast", cooldown: '90m', minBees: 15 },
    { id: 'gingerbread_house', label: "Mother Bear's Gingerbread House", cooldown: '120m', minBees: 0 },
    { id: 'snow_machine', label: 'Blue HQ Snow Machine', cooldown: '120m', minBees: 5 },
    { id: 'candles', label: "Riley Bee's Honeyday Candles", cooldown: '240m', minBees: 5 },
    { id: 'samovar', label: "Dapper Bear's Samovar", cooldown: '360m', minBees: 10 },
    { id: 'lid_art', label: "Onett's Lid Art", cooldown: '240m', minBees: 25 },
    { id: 'gummy_beacon', label: "Gummy Bear's Gummy Beacon", cooldown: '240m', minBees: 20 },
  ];

  const DISPENSER_DEFS = [
    { id: 'wealth_clock', label: 'Wealth Clock' },
    { id: 'blueberry', label: 'Blueberry' },
    { id: 'strawberry', label: 'Strawberry' },
    { id: 'coconut', label: 'Coconut' },
    { id: 'royal_jelly', label: 'Royal Jelly' },
    { id: 'treat', label: 'Treat' },
    { id: 'glue', label: 'Glue' },
  ];

  const HIVE_AI_PRESETS = {
    blue: {
      presetId: 'blue_pine_meta',
      field: 'Pine Tree',
      target_priority: ['token_link', 'pollen_bubble', 'ability_token', 'beesmas_snowflake', 'rare_drop', 'hazard'],
      precise_target_hold: false,
      bubble_mark_chain: true,
    },
    red: {
      presetId: 'red_scorch_precise',
      field: 'Pepper',
      target_priority: ['precise_target', 'token_link', 'flame_fuel', 'ability_token', 'rare_drop', 'hazard'],
      precise_target_hold: true,
      bubble_mark_chain: true,
    },
    white: {
      presetId: 'white_gummy_vector',
      field: 'Spider',
      target_priority: ['token_link', 'triangulate_mark', 'ability_token', 'rare_drop', 'beesmas_snowflake', 'hazard'],
      precise_target_hold: true,
      bubble_mark_chain: true,
    },
    mixed: {
      presetId: 'mixed_progression',
      field: 'Mountain Top',
      target_priority: ['token_link', 'ability_token', 'rare_drop', 'beesmas_snowflake', 'pollen_bubble', 'hazard'],
      precise_target_hold: true,
      bubble_mark_chain: true,
    },
  };

  const TOKEN_CATEGORY_DEFS = [
    { key: 'token_link', label: 'Token Link' },
    { key: 'bubbles', label: 'Bubbles & Frogs' },
    { key: 'precise_targets', label: 'Precise & Targets' },
    { key: 'flames', label: 'Flames & Scorch' },
    { key: 'marks', label: 'Marks & Triangulate' },
    { key: 'abilities', label: 'Abilities' },
    { key: 'blooms_snowflakes', label: 'Blooms & Snowflakes' },
    { key: 'rare_loot', label: 'Rare Loot' },
  ];

  const HOTBAR_TOY_DEFS = [
    { key: 'snowflake', label: 'Snowflake', slot: 2, interval_sec: 180 },
    { key: 'micro_converter', label: 'Micro-Converter', slot: 3, interval_sec: 600 },
    { key: 'coconut', label: 'Coconut', slot: 4, interval_sec: 120 },
    { key: 'gumdrops', label: 'Gumdrops', slot: 5, interval_sec: 90 },
    { key: 'whirligig', label: 'Whirligig', slot: 6, interval_sec: 300 },
  ];

  const BUILTIN_PRESET_IDS = new Set([
    'blue_pine_meta',
    'red_scorch_precise',
    'white_gummy_vector',
    'mixed_progression',
  ]);

  const DEFAULT_TOKEN_CATS = {
    token_link: true,
    bubbles: true,
    precise_targets: true,
    flames: true,
    marks: true,
    abilities: true,
    blooms_snowflakes: true,
    rare_loot: true,
  };

  const DEFAULT_HOTBAR_TOYS = {
    snowflake: { enabled: false, slot: 2, interval_sec: 180 },
    micro_converter: { enabled: false, slot: 3, interval_sec: 600 },
    coconut: { enabled: false, slot: 4, interval_sec: 120 },
    gumdrops: { enabled: false, slot: 5, interval_sec: 90 },
    whirligig: { enabled: false, slot: 6, interval_sec: 300 },
  };

  const FALLBACK_CONFIG = {
    app: {
      name: 'Projecthoney Desktop',
      version: APP_VERSION,
      credits: 'ARX',
      host: '127.0.0.1',
      port: 8787,
      open_gui_on_start: true,
      always_on_top: false,
      compact_mode: true,
      minimize_on_start: true,
      window_width: 720,
      window_height: 500,
    },
    keybinds: {
      emergency_stop: 'F3',
      toggle_pause: 'F1',
      toggle_overlay: 'F2',
      move_forward: 'W',
      move_left: 'A',
      move_backward: 'S',
      move_right: 'D',
      jump: 'Space',
      interact: 'E',
      camera_left: ',',
      camera_right: '.',
    },
    safety: {
      pause_on_focus_loss: true,
      auto_resume_on_focus: true,
      release_inputs_on_pause: true,
      current_session_only: true,
      shift_lock_guard: true,
      close_menus_before_travel: true,
      disconnect_grace_sec: 90,
      roblox_window_titles: ['Roblox'],
      roblox_process_names: ['RobloxPlayerBeta.exe', 'Windows10Universal.exe'],
    },
    vision: {
      confidence_threshold: 0.40,
      iou_threshold: 0.45,
      target_fps: 30,
      model_path: 'models/yolov8n_bss.onnx',
      hybrid_cv_fallback: true,
      overlay_enabled: true,
      overlay_opacity: 0.88,
      live_preview_enabled: true,
      capture_source: 'roblox',
      capture_mode: 'auto',
      hud_calibration_overlay: true,
    },
    screen_regions: {
      active_capture: { label: 'Full Roblox Client Area', enabled: true, x: 0.0, y: 0.0, w: 1.0, h: 1.0 },
      field_play_area: { label: 'Field & Token Detection Zone', enabled: true, x: 0.06, y: 0.14, w: 0.88, h: 0.74 },
      top_hud_bars: { label: 'Pollen & Health HUD Strip', enabled: true, x: 0.20, y: 0.01, w: 0.60, h: 0.09 },
      hotbar_slots: { label: 'Bottom Action Hotbar', enabled: true, x: 0.25, y: 0.89, w: 0.50, h: 0.10 },
    },
    automation: {
      field: 'Pine Tree',
      hive_slot: 1,
      convert_return_mode: 'cannon',
      gather_secs: 5,
      bee_count: 45,
      pattern: 'ai_gather',
      hive_color: 'blue',
      pattern_width: 5,
      move_speed: 28.0,
      haste_compensation: true,
      custom_pattern_dsl: '',
      mouse_hold_gather: true,
      left_click_mode: 'hold_reengage',
      seek_detected_tokens: true,
      auto_sprinkler: true,
      sprinkler_slot: 1,
      sprinkler_type: 'auto',
      drift_compensation: true,
      field_anchor: 'center',
      max_drift_studs: 18,
      eco_mode: false,
      loot_mode: false,
      duped_token_priority: true,
      precise_target_hold: true,
      bubble_mark_chain: true,
      hazard_dodge: true,
      auto_convert_bag: true,
      backpack_convert_pct: 95,
      token_category_toggles: { ...DEFAULT_TOKEN_CATS },
      hotbar_toys: deepClone(DEFAULT_HOTBAR_TOYS),
      target_priority: [
        'token_link',
        'ability_token',
        'rare_drop',
        'beesmas_snowflake',
        'pollen_bubble',
        'hazard',
      ],
    },
    presets: {
      active: 'blue_pine_meta',
      saved: {
        blue_pine_meta: {
          name: 'Blue Hive — Pine Tree Meta',
          hive_color: 'blue',
          field: 'Pine Tree',
          pattern: 'ai_gather',
          pattern_width: 5,
          move_speed: 31.0,
          bee_count: 50,
          updated_at: '2026-12-29T00:00:00Z',
        },
        red_scorch_precise: {
          name: 'Red Hive — Scorch-Saw & Precise',
          hive_color: 'red',
          field: 'Pepper',
          pattern: 'ai_gather',
          pattern_width: 5,
          move_speed: 33.0,
          bee_count: 50,
          updated_at: '2026-12-29T00:00:00Z',
        },
        white_gummy_vector: {
          name: 'White Hive — Gummyballer & Vector',
          hive_color: 'white',
          field: 'Spider',
          pattern: 'ai_gather',
          pattern_width: 5,
          move_speed: 32.0,
          bee_count: 50,
          updated_at: '2026-12-29T00:00:00Z',
        },
        mixed_progression: {
          name: 'Mixed Hive — All-Round Progression',
          hive_color: 'mixed',
          field: 'Mountain Top',
          pattern: 'ai_gather',
          pattern_width: 5,
          move_speed: 28.0,
          bee_count: 35,
          updated_at: '2026-12-29T00:00:00Z',
        },
      },
    },
    gameplay: {
      task_priority: DEFAULT_TASK_ORDER.slice(),
      planters: {
        enabled: true,
        max_slots: 3,
        allow_paper: true,
        allow_ticket: true,
        loot_mode: 'full_grown',
        nectar_priority: NECTAR_TYPES.slice(),
      },
      quests: {
        enabled: true,
        strict_100_percent: true,
        pause_on_sticker_prompt: true,
        skip_givers: [],
      },
      beesmas: {
        enabled: true,
        menu_layout_mode: 'auto',
        pinned_quests_hud: true,
        blooms_enabled: true,
        auto_bloom_shaker: true,
        shaker_slot: 2,
        stations: BEESMAS_STATIONS.map((s) => s.id),
      },
      dispensers: {
        enabled: true,
        bug_runs: false,
        items: DISPENSER_DEFS.map((d) => d.id),
      },
      tools: {
        auto_jelly_enabled: false,
        auto_jelly_target: 'Mythic',
        auto_jelly_pause_on_combo: true,
        auto_feed_enabled: false,
        auto_feed_treat: 'Treat',
        auto_feed_amount: 50,
        auto_feed_grid_view: true,
        auto_buy_treats_enabled: false,
        auto_buy_treats_amount: 1000,
        auto_buy_treats_walk: true,
        auto_buy_treats_feed_after: false,
        memory_match_enabled: true,
      },
    },
    updates: {
      channel: 'alpha',
      check_on_startup: true,
      auto_wiki_sync: false,
    },
    ui: {
      theme_preset: 'obsidian_amber',
      animated_background: 'none',
      bg_dim_opacity: 0.85,
      custom_accent: '#f59e0b',
      auto_theme_accent: true,
      font_vibe: 'clean_sans',
      anim_speed: 1.0,
      anim_intensity: 1.0,
      card_opacity: 0.88,
      translucent_cards: true,
      glow_effects: true,
      eco_pause_on_focus: true,
    },
    remote_dashboard: {
      enabled: false,
      bind_host: '127.0.0.1',
      port: 8790,
    },
  };

  let currentConfig = deepClone(FALLBACK_CONFIG);
  let latestStatus = null;
  let latestAuthStatus = { configured: false, unlocked: true, username: '', lock_on_startup: true, storage_path: '' };
  let latestDiagnostics = null;
  let latestDiagBundle = null;
  let autoSaveTimer = null;
  let autoSaveInFlight = false;
  let autoSavePendingSource = null;
  let latestUpdateInfo = null;
  let latestWikiSync = null;
  let latestRemoteDash = null;
  let dismissedUpdateVersion = '';
  try { dismissedUpdateVersion = localStorage.getItem('ph_dismissed_upd') || ''; } catch { /* ignore */ }
  let lastDoctorSig = '';
  let settingsDirty = false;
  let visionDirty = false;
  let gatherDirty = false;
  let timersDirty = false;
  let capturingKey = null;
  let ws = null;
  let wsRetryMs = 1000;
  let wsReconnectTimer = null;
  let pollTimer = null;
  let shutdownRequested = false;
  let planterSlotDraft = [
    { slot: 0, planter: 'Hydroponic', field: 'Pine Tree', nectar: 'comforting', status: 'idle' },
    { slot: 1, planter: 'Paper', field: 'Blue Flower', nectar: 'refreshing', status: 'idle' },
    { slot: 2, planter: 'Ticket', field: 'Sunflower', nectar: 'satisfying', status: 'idle' },
  ];

  const THEME_SET = new Set(['obsidian_amber', 'midnight_blue', 'crimson_scorch', 'gummy_nebula', 'emerald_clover']);
  const FONT_VIBE_SET = new Set(['clean_sans', 'coder_mono', 'hacker_term', 'cyber_display', 'playful_round', 'retro_arcade']);
  const ANIM_LIST = [
    { id: 'liquid_gold_silk', cat: 'studio', label: 'Liquid Gold Silk' },
    { id: 'glass_bokeh', cat: 'studio', label: 'Glass Bokeh Lounge' },
    { id: 'honeycomb_pulse', cat: 'bee', label: 'Honeycomb Pulse' },
    { id: 'golden_particles', cat: 'bee', label: 'Golden Pollen' },
    { id: 'pollen_bees', cat: 'bee', label: 'Pollen & Busy Bees' },
    { id: 'hive_mind_neural', cat: 'bee', label: 'Hive Mind Neural' },
    { id: 'saturn_orrery', cat: 'galaxy', label: 'Saturn Orrery' },
    { id: 'earth_horizon', cat: 'galaxy', label: 'Earth Horizon Orbit' },
    { id: 'nebula_star_shower', cat: 'galaxy', label: 'Nebula & Star Shower' },
    { id: 'sky_lanterns', cat: 'cozy', label: 'Sky & River Lanterns' },
    { id: 'sakura_twilight', cat: 'cozy', label: 'Sakura Twilight' },
    { id: 'rain_on_glass', cat: 'cozy', label: 'Midnight Rain on Glass' },
    { id: 'coder_stream', cat: 'coding', label: 'Monokai/Matrix Stream' },
    { id: 'circuit_nodes', cat: 'coding', label: 'PCB Circuit Pulse' },
    { id: 'roblox_obby_studs', cat: 'roblox', label: 'Obby Studs & Pads' },
    { id: 'custom_sprites', cat: 'roblox', label: 'Custom Floating Sprites' },
  ];
  const ANIM_SET = new Set(['none', ...ANIM_LIST.map((a) => a.id)]);
  const ANIM_CAT_MAP = new Map(ANIM_LIST.map((a) => [a.id, a.cat]));
  const THEME_PALETTES = {
    obsidian_amber: { bg: '#0f0e0c', bg2: '#1c1610', accent: '#f59e0b', accent2: '#ffd475', cool: '#6b9bd2' },
    midnight_blue: { bg: '#080d17', bg2: '#101d33', accent: '#5aa6ff', accent2: '#a8d5ff', cool: '#4ee0c8' },
    crimson_scorch: { bg: '#13080a', bg2: '#271014', accent: '#ff5c5c', accent2: '#ffb07c', cool: '#c084fc' },
    gummy_nebula: { bg: '#0f0816', bg2: '#1e102b', accent: '#c084fc', accent2: '#ff8cd8', cool: '#5eead4' },
    emerald_clover: { bg: '#07130d', bg2: '#0f261b', accent: '#3dd598', accent2: '#9ef0c8', cool: '#60a5fa' },
  };
  const BG_ALLOWED_IMG_MIMES = new Set(['image/gif', 'image/webp', 'image/png', 'image/jpeg']);
  const BG_ALLOWED_VID_MIMES = new Set(['video/webm', 'video/mp4']);
  const BG_MAX_BYTES = 8 * 1024 * 1024;
  const SPRITE_MAX_COUNT = 4;
  const SPRITE_MAX_BYTES = 512 * 1024;

  function isNativeMode() {
    return Boolean(
      window.__PH_NATIVE_APP ||
      typeof window.__phBridgeCall === 'function' ||
      (window.chrome && window.chrome.webview && typeof window.chrome.webview.postMessage === 'function')
    );
  }
  const hasNativeSwitch = 'switch' in HTMLInputElement.prototype;
  const hasNativeFocusGroup = Object.hasOwn(HTMLElement.prototype, 'focusGroup');
  const hasInvokerCommands = Object.hasOwn(HTMLButtonElement.prototype, 'commandForElement');
  const reducedMotionMq = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  let prefersReducedMotion = Boolean(reducedMotionMq && reducedMotionMq.matches);

  function deepClone(obj) {
    return JSON.parse(JSON.stringify(obj));
  }

  function byId(id) {
    return document.getElementById(id);
  }

  function clamp(val, min, max) {
    const n = Number(val);
    if (!Number.isFinite(n)) return min;
    return Math.min(max, Math.max(min, n));
  }

  const MAX_AUTO_BUY_AMOUNT = 1000000000000000n;
  const SHORTHAND_POWERS = {
    '': 0,
    k: 3, thousand: 3,
    m: 6, mil: 6, million: 6,
    b: 9, bil: 9, billion: 9,
    t: 12, tril: 12, trillion: 12,
    qa: 15, q: 15, quad: 15, quadrillion: 15,
  };

  function parseShorthandAmount(raw) {
    if (raw === null || raw === undefined || typeof raw === 'boolean') return null;
    const text = String(raw).trim();
    if (!text || text.startsWith('-')) return null;
    const match = text.match(/^\s*\+?((?:\d{1,3}(?:,\d{3})+|\d+(?:_\d+)*)(?:\.\d*)?|\.\d+)(?:[eE]([+-]?\d+))?\s*([a-zA-Z]*)\s*$/);
    if (!match) return null;
    let numPart = match[1];
    if (numPart.includes(',') && !/^\d{1,3}(?:,\d{3})+(?:\.\d+)?$/.test(numPart)) return null;
    numPart = numPart.replace(/[,_]/g, '');
    const expPart = match[2] ? parseInt(match[2], 10) : 0;
    const suffix = (match[3] || '').toLowerCase();
    if (!(suffix in SHORTHAND_POWERS)) return null;
    const totalPow = expPart + SHORTHAND_POWERS[suffix];
    const [intDigits = '0', fracDigits = ''] = numPart.split('.');
    const combined = (intDigits + fracDigits).replace(/^0+/, '') || '0';
    if (combined === '0') return null;
    const netPow = totalPow - fracDigits.length;
    let result;
    if (netPow >= 0) {
      if (combined.length + netPow > 18) return null;
      result = BigInt(combined) * (10n ** BigInt(netPow));
    } else {
      const cut = -netPow;
      if (cut > combined.length) return null;
      const tail = combined.slice(combined.length - cut);
      if (/[^0]/.test(tail)) return null;
      const head = combined.slice(0, combined.length - cut) || '0';
      result = BigInt(head);
    }
    if (result < 1n || result > MAX_AUTO_BUY_AMOUNT) return null;
    return Number(result);
  }

  function clearChildren(el) {
    if (!el) return;
    while (el.firstChild) {
      el.removeChild(el.firstChild);
    }
  }

  function setText(id, value) {
    const el = byId(id);
    if (el) el.textContent = String(value);
  }

  function makeEl(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined) el.textContent = String(text);
    return el;
  }

  function populateSelectOptions(selectEl, options, selectedValue) {
    if (!selectEl) return;
    clearChildren(selectEl);
    options.forEach((opt) => {
      const o = document.createElement('option');
      if (typeof opt === 'string') {
        o.value = opt;
        o.textContent = opt;
      } else {
        o.value = opt.value;
        o.textContent = opt.label;
      }
      if (selectedValue !== undefined && o.value === selectedValue) {
        o.selected = true;
      }
      selectEl.appendChild(o);
    });
  }

  function sanitizeTaskPriority(list) {
    const arr = Array.isArray(list) ? list : [];
    const seen = new Set();
    const out = [];
    arr.forEach((raw) => {
      const id = String(raw || '').trim().toLowerCase();
      if (Object.hasOwn(TASK_DEFS, id) && !seen.has(id)) {
        seen.add(id);
        out.push(id);
      }
    });
    DEFAULT_TASK_ORDER.forEach((id) => {
      if (!seen.has(id)) out.push(id);
    });
    return out;
  }

  function setRangeProgress(slider) {
    if (!slider || CSS.supports('accent-color', 'auto')) return;
    const min = Number(slider.min || 0);
    const max = Number(slider.max || 100);
    const val = Number(slider.value || 0);
    const pct = max > min ? ((val - min) / (max - min)) * 100 : 0;
    slider.style.setProperty('--progress', `${pct.toFixed(1)}%`);
  }

  function syncSwitchVisual(input) {
    if (!input) return;
    const on = Boolean(input.checked);
    if (!hasNativeSwitch) {
      input.setAttribute('aria-checked', String(on));
    }
    const row = input.closest('.switch-row');
    if (row) row.dataset.on = String(on);
    const hdrLbl = input.closest('.hdr-ontop-label');
    if (hdrLbl) hdrLbl.dataset.on = String(on);
    const toy = input.closest('.toy-card');
    if (toy) toy.dataset.on = String(on);
    const ctrl = input.parentElement && input.parentElement.classList.contains('switch-ctrl')
      ? input.parentElement
      : null;
    const pill = ctrl ? ctrl.querySelector('.switch-state-pill') : null;
    if (pill) {
      pill.dataset.on = String(on);
      pill.textContent = on ? 'ON' : 'OFF';
    }
  }

  function bindSwitchA11y(input) {
    if (!input) return;
    if (input.dataset.swBound === '1') {
      syncSwitchVisual(input);
      return;
    }
    input.dataset.swBound = '1';
    if (!hasNativeSwitch) {
      input.setAttribute('role', 'switch');
    }
    const parent = input.parentElement;
    if (parent && !parent.classList.contains('switch-ctrl')) {
      const wrap = document.createElement('span');
      wrap.className = 'switch-ctrl';
      const pill = document.createElement('span');
      pill.className = 'switch-state-pill';
      pill.setAttribute('aria-hidden', 'true');
      parent.insertBefore(wrap, input);
      wrap.appendChild(pill);
      wrap.appendChild(input);
    }
    syncSwitchVisual(input);
    input.addEventListener('change', () => syncSwitchVisual(input));
  }

  function syncSwitchFallback() {
    if (!hasNativeSwitch) {
      document.documentElement.classList.add('no-native-switch');
    }
    document.querySelectorAll('input[type="checkbox"][switch]').forEach(bindSwitchA11y);
  }

  function setSwitchChecked(el, checked) {
    if (!el) return;
    el.checked = Boolean(checked);
    bindSwitchA11y(el);
  }

  function showBanner(id, message, kind = 'ok') {
    const el = byId(id);
    if (!el) return;
    el.textContent = message;
    el.dataset.kind = kind;
    el.hidden = false;
  }

  function hideBanner(id) {
    const el = byId(id);
    if (!el) return;
    el.hidden = true;
    el.textContent = '';
  }

  function setDirtyFlag(group, dirty) {
    if (group === 'settings') {
      settingsDirty = dirty;
      const el = byId('settings-dirty-flag');
      if (el) el.hidden = !dirty;
    } else if (group === 'gather') {
      gatherDirty = dirty;
      const el = byId('gather-dirty-flag');
      if (el) el.hidden = !dirty;
    } else if (group === 'timers') {
      timersDirty = dirty;
      const el = byId('timers-dirty-flag');
      if (el) el.hidden = !dirty;
    } else if (group === 'vision') {
      visionDirty = dirty;
    }
  }

  // ---- Accessible Tabs (focusgroup + hidden="until-found" + beforematch) ----
  const tablist = document.querySelector('.tablist');
  const tabs = Array.from(document.querySelectorAll('.tablist [role="tab"]'));
  const panels = Array.from(document.querySelectorAll('.panels-stage > [role="tabpanel"]'));

  function selectTab(targetTab, { focus = false, scroll = true } = {}) {
    if (!targetTab) return;
    const targetPanelId = targetTab.dataset.panel;

    tabs.forEach((tab) => {
      const active = tab === targetTab;
      tab.setAttribute('aria-selected', String(active));
      tab.toggleAttribute('focusgroupstart', active);
      if (!hasNativeFocusGroup) {
        tab.tabIndex = active ? 0 : -1;
      }
    });

    panels.forEach((panel) => {
      if (panel.id === targetPanelId) {
        panel.removeAttribute('hidden');
      } else {
        panel.setAttribute('hidden', 'until-found');
      }
    });

    if (focus) targetTab.focus();
    if (scroll) {
      targetTab.scrollIntoView({
        block: 'nearest',
        inline: 'nearest',
        container: 'nearest',
        behavior: prefersReducedMotion ? 'auto' : 'smooth',
      });
    }
    if (targetPanelId === 'panel-vision') {
      drawVisionCanvas();
    } else if (targetPanelId === 'panel-troubleshooting' && !latestDiagnostics) {
      runDiagnosticsCheck();
    }
  }

  function initTabs() {
    tabs.forEach((tab, idx) => {
      if (!hasNativeFocusGroup) tab.tabIndex = idx === 0 ? 0 : -1;
      tab.addEventListener('click', () => selectTab(tab, { focus: false, scroll: true }));
      if (!hasNativeFocusGroup) {
        tab.addEventListener('keydown', (e) => {
          let nextIdx = -1;
          if (e.key === 'ArrowRight') nextIdx = (idx + 1) % tabs.length;
          else if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + tabs.length) % tabs.length;
          else if (e.key === 'Home') nextIdx = 0;
          else if (e.key === 'End') nextIdx = tabs.length - 1;
          if (nextIdx >= 0) {
            e.preventDefault();
            selectTab(tabs[nextIdx], { focus: true, scroll: true });
          }
        });
      }
    });

    panels.forEach((panel) => {
      panel.addEventListener('beforematch', () => {
        const owner = tabs.find((t) => t.dataset.panel === panel.id);
        if (owner) selectTab(owner, { focus: false, scroll: true });
      });
    });

    if (tablist && !CSS.supports('animation-timeline', 'scroll()') && tabs.length >= 2) {
      const first = tabs[0];
      const last = tabs[tabs.length - 1];
      const observer = new IntersectionObserver(
        (entries) => {
          entries.forEach(({ target, intersectionRatio }) => {
            tablist.classList.toggle(target === first ? 'more-start' : 'more-end', intersectionRatio < 1);
          });
        },
        { root: tablist, threshold: 1, rootMargin: '1px' }
      );
      observer.observe(first);
      observer.observe(last);
    }
  }

  // ---- Troubleshooting Accordion ----
  function syncAccordionButton(accordion) {
    const btn = byId('btn-toggle-all');
    if (!btn || !accordion) return;
    const items = accordion.querySelectorAll(':scope > details');
    const allOpen = items.length > 0 && Array.prototype.every.call(items, (d) => d.open);
    btn.setAttribute('aria-expanded', String(allOpen));
  }

  function toggleAllAccordion(accordion, btn) {
    const expand = btn.getAttribute('aria-expanded') !== 'true';
    accordion.querySelectorAll(':scope > details').forEach((d) => { d.open = expand; });
    syncAccordionButton(accordion);
  }

  function initAccordion() {
    const accordion = byId('troubleshooting-accordion');
    const btn = byId('btn-toggle-all');
    if (!accordion || !btn) return;
    document.addEventListener(
      'command',
      (event) => {
        if (event.command !== '--toggle-all' || event.target !== accordion) return;
        toggleAllAccordion(accordion, event.source || btn);
      },
      { capture: true }
    );
    if (!hasInvokerCommands) {
      btn.addEventListener('click', () => toggleAllAccordion(accordion, btn));
    }
    accordion.addEventListener(
      'toggle',
      (event) => {
        if (event.target.matches('#troubleshooting-accordion > details')) {
          syncAccordionButton(accordion);
        }
      },
      { capture: true }
    );
    syncAccordionButton(accordion);
  }

  // ---- Native <dialog> Modals ----
  function initShutdownDialog() {
    const openBtn = byId('btn-open-shutdown');
    const dialog = byId('shutdown-dialog');
    if (!openBtn || !dialog) return;
    if (!hasInvokerCommands) {
      openBtn.addEventListener('click', () => {
        if (typeof dialog.showModal === 'function') dialog.showModal();
      });
    }
    dialog.addEventListener('close', () => {
      const choice = dialog.returnValue;
      dialog.returnValue = '';
      if (choice === 'confirm') performShutdown();
    });
  }

  function openPresetJsonDialog() {
    const dialog = byId('preset-json-dialog');
    if (!dialog || typeof dialog.showModal !== 'function') return;
    const selectedId = byId('preset-select')?.value || currentConfig.presets.active;
    const entry = (currentConfig.presets.saved || {})[selectedId];
    const ta = byId('preset-json-textarea');
    const idInput = byId('preset-import-id');
    hideBanner('preset-json-feedback');
    if (ta) {
      ta.value = JSON.stringify(entry ? { id: selectedId, preset: entry } : {}, null, 2);
    }
    if (idInput) {
      idInput.value = '';
    }
    dialog.showModal();
  }

  // ---- IPC / HTTP Helper ----
  function callWebViewRPC(url, method, bodyStr) {
    return new Promise((resolve, reject) => {
      try {
        var RPC = window._rpc = (window._rpc || { nextSeq: 1 });
        var seq = RPC.nextSeq++;
        RPC[seq] = { resolve, reject };
        window.chrome.webview.postMessage(JSON.stringify({ id: seq, method: '__phBridgeCall', params: [url, method, bodyStr] }));
      } catch (err) {
        reject(err);
      }
    });
  }

  async function apiFetch(url, options = {}) {
    const method = options.method || 'GET';
    const bodyStr =
      typeof options.body === 'string'
        ? options.body
        : options.body
          ? JSON.stringify(options.body)
          : '';
    const hasWebView = Boolean(window.chrome && window.chrome.webview && typeof window.chrome.webview.postMessage === 'function');
    if (typeof window.__phBridgeCall === 'function' || hasWebView) {
      const raw = typeof window.__phBridgeCall === 'function'
        ? await window.__phBridgeCall(url, method, bodyStr)
        : await callWebViewRPC(url, method, bodyStr);
      const data = typeof raw === 'string' ? (raw ? JSON.parse(raw) : null) : raw;
      if (data && data.ok === false && data.error) {
        if (data.locked) fetchAuthStatus();
        throw new Error(data.error);
      }
      return data;
    }
    if (isNativeMode()) {
      throw new Error('Native desktop bridge is unavailable.');
    }

    const opts = {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    };
    const res = await fetch(url, opts);
    let data = null;
    try {
      data = await res.json();
    } catch {
      data = null;
    }
    if (!res.ok) {
      if (res.status === 423) fetchAuthStatus();
      const errMsg = (data && (data.error || data.message)) || `HTTP ${res.status}`;
      throw new Error(errMsg);
    }
    return data;
  }

  async function sendControl(payload) {
    try {
      await apiFetch('/api/control', { method: 'POST', body: JSON.stringify(payload) });
      refreshStatusOnce();
    } catch (err) {
      appendLocalLog('error', `Control action failed: ${err.message}`);
    }
  }

  async function sendGameplayAction(action, payload = {}) {
    const res = await apiFetch('/api/gameplay/action', {
      method: 'POST',
      body: JSON.stringify({ action, payload }),
    });
    if (res && typeof res === 'object') {
      if (res.state !== undefined) renderStatus(res);
      else if (res.status && res.status.state !== undefined) renderStatus(res.status);
    }
    return res;
  }

  async function triggerEmergencyStop() {
    try {
      await apiFetch('/api/emergency-stop', { method: 'POST', body: '{}' });
      refreshStatusOnce();
    } catch (err) {
      appendLocalLog('error', `Emergency stop request failed: ${err.message}`);
    }
  }

  async function performShutdown() {
    shutdownRequested = true;
    stopPolling();
    if (wsReconnectTimer) {
      clearTimeout(wsReconnectTimer);
      wsReconnectTimer = null;
    }
    try {
      await apiFetch('/api/control', { method: 'POST', body: JSON.stringify({ action: 'shutdown' }) });
      setConnectionState('offline', 'Shut down');
      setText(
        'dash-state-reason',
        isNativeMode()
          ? 'Projecthoney Desktop is closing. All inputs released.'
          : 'Desktop app is shutting down. You may close this tab.'
      );
      showBanner('settings-feedback', 'Shutdown signal sent. All held inputs released.', 'ok');
    } catch (err) {
      shutdownRequested = false;
      showBanner('settings-feedback', `Shutdown failed: ${err.message}`, 'error');
    }
  }

  async function locateWindowNow() {
    try {
      const info = await apiFetch('/api/window/locate', { method: 'GET' });
      if (latestStatus) latestStatus.window = info;
      else latestStatus = { window: info };
      renderWindowInfo(info);
    } catch (err) {
      appendLocalLog('error', `Window locate failed: ${err.message}`);
    }
  }

  // ---- Config Merge / Fetch / Save ----
  function mergeConfig(incoming) {
    const base = deepClone(FALLBACK_CONFIG);
    if (!incoming || typeof incoming !== 'object') return base;
    if (incoming.app) Object.assign(base.app, incoming.app);
    if (incoming.keybinds) Object.assign(base.keybinds, incoming.keybinds);
    if (incoming.safety) Object.assign(base.safety, incoming.safety);
    if (incoming.vision) Object.assign(base.vision, incoming.vision);
    if (incoming.automation && typeof incoming.automation === 'object') {
      const a = incoming.automation;
      Object.assign(base.automation, a);
      base.automation.token_category_toggles = {
        ...DEFAULT_TOKEN_CATS,
        ...(a.token_category_toggles && typeof a.token_category_toggles === 'object' ? a.token_category_toggles : {}),
      };
      const toys = deepClone(DEFAULT_HOTBAR_TOYS);
      if (a.hotbar_toys && typeof a.hotbar_toys === 'object') {
        Object.keys(toys).forEach((k) => {
          if (a.hotbar_toys[k] && typeof a.hotbar_toys[k] === 'object') {
            Object.assign(toys[k], a.hotbar_toys[k]);
          }
        });
      }
      base.automation.hotbar_toys = toys;
    }
    if (incoming.updates) Object.assign(base.updates, incoming.updates);
    if (incoming.ui) Object.assign(base.ui, incoming.ui);
    if (incoming.remote_dashboard) Object.assign(base.remote_dashboard, incoming.remote_dashboard);
    if (incoming.presets && typeof incoming.presets === 'object') {
      if (incoming.presets.active) base.presets.active = incoming.presets.active;
      if (incoming.presets.saved && typeof incoming.presets.saved === 'object') {
        base.presets.saved = { ...base.presets.saved, ...incoming.presets.saved };
      }
    }
    if (incoming.gameplay && typeof incoming.gameplay === 'object') {
      const g = incoming.gameplay;
      if (Array.isArray(g.task_priority)) base.gameplay.task_priority = sanitizeTaskPriority(g.task_priority);
      if (g.planters) Object.assign(base.gameplay.planters, g.planters);
      if (g.quests) Object.assign(base.gameplay.quests, g.quests);
      if (g.beesmas) Object.assign(base.gameplay.beesmas, g.beesmas);
      if (g.dispensers) Object.assign(base.gameplay.dispensers, g.dispensers);
      if (g.tools) Object.assign(base.gameplay.tools, g.tools);
    }
    if (incoming.screen_regions && typeof incoming.screen_regions === 'object') {
      Object.keys(incoming.screen_regions).forEach((key) => {
        base.screen_regions[key] = {
          ...(base.screen_regions[key] || { label: key, enabled: true, x: 0, y: 0, w: 1, h: 1 }),
          ...incoming.screen_regions[key],
        };
      });
    }
    base.gameplay.task_priority = sanitizeTaskPriority(base.gameplay.task_priority);
    return base;
  }

  async function fetchConfig() {
    try {
      const cfg = await apiFetch('/api/config', { method: 'GET' });
      if (cfg && typeof cfg === 'object') {
        currentConfig = mergeConfig(cfg);
        populateConfigForms(currentConfig);
        drawVisionCanvas();
      }
    } catch (err) {
      appendLocalLog('warn', `Could not load config.json: ${err.message}`);
    }
  }

  function isAuthLocked() {
    return Boolean(latestAuthStatus && latestAuthStatus.configured && !latestAuthStatus.unlocked);
  }

  function hasInvalidNumberInForms() {
    const inputs = document.querySelectorAll('#panel-gather input[type="number"], #panel-timers input[type="number"], #panel-vision input[type="number"], #settings-form input[type="number"]');
    for (const el of inputs) {
      if (el.disabled) continue;
      if (el.value === '' || !Number.isFinite(Number(el.value)) || !el.checkValidity()) return true;
    }
    return false;
  }

  function scheduleAutoSaveConfig(source = 'settings') {
    if (isAuthLocked() || capturingKey) return;
    if (autoSaveTimer) clearTimeout(autoSaveTimer);
    autoSavePendingSource = source;
    autoSaveTimer = setTimeout(async () => {
      autoSaveTimer = null;
      if (isAuthLocked() || capturingKey || hasInvalidNumberInForms()) return;
      if (autoSaveInFlight) {
        scheduleAutoSaveConfig(autoSavePendingSource || source);
        return;
      }
      const src = autoSavePendingSource || source;
      autoSavePendingSource = null;
      autoSaveInFlight = true;
      try {
        await saveConfigObject(collectFullConfig(), src);
      } catch (err) {
        appendLocalLog('warn', `Auto-save failed: ${err.message}`);
      } finally {
        autoSaveInFlight = false;
      }
    }, 300);
  }

  function detectInternalKeybindConflicts(kb) {
    const map = new Map();
    const binds = kb && typeof kb === 'object' ? kb : {};
    KEYBIND_DEFS.forEach(({ key, label }) => {
      const raw = String(binds[key] || '').trim();
      if (!raw) return;
      const norm = raw.toLowerCase();
      if (!map.has(norm)) map.set(norm, { display: raw, labels: [] });
      map.get(norm).labels.push(label);
    });
    const out = [];
    map.forEach(({ display, labels }) => {
      if (labels.length > 1) out.push(`Duplicate ${display}: ${labels.join(' & ')}`);
    });
    return out;
  }

  function renderKeybindConflicts(externalConflicts) {
    const ext = Array.isArray(externalConflicts)
      ? externalConflicts
      : (Array.isArray(latestStatus?.hotkey_conflicts) ? latestStatus.hotkey_conflicts : []);
    const all = [...detectInternalKeybindConflicts(currentConfig.keybinds), ...ext.filter(Boolean).map(String)];
    const banner = byId('keybind-conflict-banner');
    if (banner) {
      if (all.length === 0) {
        banner.hidden = true;
        banner.textContent = '';
      } else {
        banner.dataset.kind = 'warn';
        banner.textContent = `Keybind notice: ${all.join(' · ')}`;
        banner.hidden = false;
      }
    }
    const pill = byId('hdr-keybind-warn');
    if (pill) {
      if (all.length === 0) {
        pill.hidden = true;
      } else {
        pill.hidden = false;
        pill.textContent = all.length === 1 ? '1 Keybind Conflict' : `${all.length} Keybind Conflicts`;
        pill.title = all.join(' · ');
      }
    }
  }

  async function saveConfigObject(cfg, source = 'settings') {
    if (autoSaveTimer) { clearTimeout(autoSaveTimer); autoSaveTimer = null; }
    const res = await apiFetch('/api/config', { method: 'POST', body: JSON.stringify(cfg) });
    currentConfig = mergeConfig(res && res.config ? res.config : cfg);
    setDirtyFlag('settings', false);
    setDirtyFlag('vision', false);
    setDirtyFlag('gather', false);
    setDirtyFlag('timers', false);
    populateConfigForms(currentConfig);
    drawVisionCanvas();
    if (source === 'vision') {
      setText('vision-save-msg', 'Saved to config.json');
      setTimeout(() => setText('vision-save-msg', ''), 2500);
    } else if (source === 'gather') {
      showBanner('gather-feedback', 'Saved Gather & Presets configuration to config.json.', 'ok');
    } else if (source === 'timers') {
      showBanner('timers-feedback', 'Saved Timers & Beesmas configuration to config.json.', 'ok');
    } else if (source === 'dashboard') {
      appendLocalLog('ok', 'Quick switch saved to config.json.');
    } else {
      showBanner('settings-feedback', 'Saved configuration to config.json.', 'ok');
    }
  }

  async function resetConfigDefaults() {
    try {
      const res = await apiFetch('/api/config/reset', { method: 'POST', body: '{}' });
      currentConfig = mergeConfig(res && res.config ? res.config : FALLBACK_CONFIG);
      setDirtyFlag('settings', false);
      setDirtyFlag('vision', false);
      setDirtyFlag('gather', false);
      setDirtyFlag('timers', false);
      populateConfigForms(currentConfig);
      drawVisionCanvas();
      showBanner('settings-feedback', 'Reset config.json to default settings.', 'ok');
    } catch (err) {
      showBanner('settings-feedback', `Reset failed: ${err.message}`, 'error');
    }
  }

  // ---- Dynamic Builders: Keybinds, Regions, Presets, Priority Queue, Planters, Quests, Stations, Dispensers ----
  function buildKeybindGrid() {
    const grid = byId('keybind-grid');
    if (!grid) return;
    clearChildren(grid);
    KEYBIND_DEFS.forEach(({ key, label }) => {
      const row = makeEl('div', 'keybind-row');
      const lbl = makeEl('span', 'keybind-label', label);
      const btn = makeEl('button', 'keybind-btn', currentConfig.keybinds[key] || '');
      btn.type = 'button';
      btn.dataset.keybind = key;
      btn.setAttribute('aria-label', `Change ${label} keybind`);
      btn.addEventListener('click', () => startKeyCapture(key, btn));
      row.appendChild(lbl);
      row.appendChild(btn);
      grid.appendChild(row);
    });
  }

  function formatCapturedKey(event) {
    const k = event.key;
    if (k === ' ') return 'Space';
    if (k === 'ArrowUp') return 'Up';
    if (k === 'ArrowDown') return 'Down';
    if (k === 'ArrowLeft') return 'Left';
    if (k === 'ArrowRight') return 'Right';
    if (k.length === 1) return k.toUpperCase();
    return k;
  }

  function stopKeyCapture() {
    if (!capturingKey) return;
    const { key, btn } = capturingKey;
    btn.classList.remove('capturing');
    btn.textContent = currentConfig.keybinds[key] || '';
    capturingKey = null;
  }

  function startKeyCapture(key, btn) {
    if (capturingKey && capturingKey.key === key) {
      stopKeyCapture();
      return;
    }
    stopKeyCapture();
    capturingKey = { key, btn };
    btn.classList.add('capturing');
    btn.textContent = 'Press key…';
    showBanner('settings-feedback', `Listening for "${key}" keybind. Press Esc to cancel.`, 'ok');
  }

  window.addEventListener(
    'keydown',
    (event) => {
      if (!capturingKey) return;
      event.preventDefault();
      event.stopPropagation();
      event.stopImmediatePropagation();
      if (event.key === 'Escape') {
        const canceledKey = capturingKey.key;
        stopKeyCapture();
        showBanner('settings-feedback', `Keybind capture cancelled for "${canceledKey}".`, 'ok');
        return;
      }
      if (event.key === 'Shift' || event.key === 'Control' || event.key === 'Alt' || event.key === 'Meta') return;
      const mapped = formatCapturedKey(event);
      const { key, btn } = capturingKey;
      currentConfig.keybinds[key] = mapped;
      btn.classList.remove('capturing');
      btn.textContent = mapped;
      capturingKey = null;
      setDirtyFlag('settings', true);
      syncHotkeyBadges();
      renderKeybindConflicts();
      scheduleAutoSaveConfig('settings');
      showBanner('settings-feedback', `Updated "${key}" to ${mapped}. Auto-saving to config.json…`, 'ok');
    },
    { capture: true }
  );

  function buildRegionsTable() {
    const tbody = byId('regions-tbody');
    if (!tbody) return;
    clearChildren(tbody);
    const keys = Array.from(new Set([...REGION_ORDER, ...Object.keys(currentConfig.screen_regions || {})]));
    keys.forEach((key) => {
      const r = currentConfig.screen_regions[key] || { label: key, enabled: true, x: 0, y: 0, w: 1, h: 1 };
      const tr = document.createElement('tr');
      tr.dataset.regionKey = key;

      const tdName = document.createElement('td');
      const meta = makeEl('div', 'region-meta');
      meta.appendChild(makeEl('span', 'region-key', key));
      meta.appendChild(makeEl('span', 'muted', r.label || key));
      tdName.appendChild(meta);

      const tdEn = document.createElement('td');
      const enInput = document.createElement('input');
      enInput.type = 'checkbox';
      enInput.setAttribute('switch', '');
      enInput.setAttribute('aria-label', `Enable ${key}`);
      enInput.dataset.field = 'enabled';
      enInput.checked = Boolean(r.enabled);
      bindSwitchA11y(enInput);
      enInput.addEventListener('change', () => {
        setDirtyFlag('settings', true);
        drawVisionCanvas();
      });
      tdEn.appendChild(enInput);

      tr.appendChild(tdName);
      tr.appendChild(tdEn);

      ['x', 'y', 'w', 'h'].forEach((coord) => {
        const td = document.createElement('td');
        const num = document.createElement('input');
        num.type = 'number';
        num.min = '0';
        num.max = '1';
        num.step = '0.01';
        num.dataset.field = coord;
        num.setAttribute('aria-label', `${key} ${coord}`);
        num.value = Number(r[coord] ?? 0).toFixed(2);
        num.addEventListener('input', () => {
          setDirtyFlag('settings', true);
          drawVisionCanvas();
        });
        td.appendChild(num);
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
  }

  function renderPresetSelector() {
    const sel = byId('preset-select');
    if (!sel) return;
    const prev = sel.value;
    const saved = currentConfig.presets.saved || {};
    const ids = Object.keys(saved);
    const chosen = saved[prev] ? prev : (saved[currentConfig.presets.active] ? currentConfig.presets.active : ids[0]);
    const options = ids.map((id) => ({
      value: id,
      label: `${saved[id].name || id} (${BUILTIN_PRESET_IDS.has(id) ? 'built-in' : 'custom'})`,
    }));
    populateSelectOptions(sel, options, chosen);
    setText('preset-active-pill', currentConfig.presets.active || '—');
    updatePresetPreview(chosen);
  }

  function updatePresetPreview(id) {
    const entry = (currentConfig.presets.saved || {})[id];
    const delBtn = byId('btn-preset-delete');
    if (delBtn) delBtn.disabled = !entry || BUILTIN_PRESET_IDS.has(id);
    if (!entry) {
      setText('preset-meta-color', '—');
      setText('preset-meta-field', '—');
      setText('preset-meta-pattern', '—');
      setText('preset-meta-speed-bees', '—');
      return;
    }
    setText('preset-meta-color', entry.hive_color || 'mixed');
    setText('preset-meta-field', entry.field || '—');
    setText('preset-meta-pattern', entry.pattern || '—');
    setText('preset-meta-speed-bees', `${Number(entry.move_speed || 28).toFixed(1)} · ${entry.bee_count ?? 45}`);
  }

  // ---- Reorderable Task Priority Queue (moveBefore + append fallback + scoped view transition) ----
  function moveDomNodes(container, orderedNodes) {
    const move = Object.hasOwn(Element.prototype, 'moveBefore')
      ? (node) => container.moveBefore(node, null)
      : (node) => container.append(node);
    for (const node of orderedNodes) move(node);
  }

  function syncPriorityMetadata(list) {
    const items = Array.from(list.querySelectorAll('.priority-item'));
    items.forEach((li, idx) => {
      const rank = li.querySelector('.priority-rank');
      if (rank) rank.textContent = String(idx + 1);
      const upBtn = li.querySelector('.btn-prio-up');
      const downBtn = li.querySelector('.btn-prio-down');
      if (upBtn) upBtn.disabled = idx === 0;
      if (downBtn) downBtn.disabled = idx === items.length - 1;
    });
  }

  function reorderPriorityItem(taskId, delta, triggerBtn) {
    const list = byId('task-priority-list');
    if (!list) return;
    const nodes = Array.from(list.querySelectorAll('.priority-item'));
    const idx = nodes.findIndex((n) => n.dataset.taskId === taskId);
    const nextIdx = idx + delta;
    if (idx < 0 || nextIdx < 0 || nextIdx >= nodes.length) return;

    const reordered = nodes.slice();
    const [moved] = reordered.splice(idx, 1);
    reordered.splice(nextIdx, 0, moved);

    const applyUpdate = () => {
      moveDomNodes(list, reordered);
      syncPriorityMetadata(list);
      currentConfig.gameplay.task_priority = reordered.map((n) => n.dataset.taskId);
      setDirtyFlag('timers', true);
      if (triggerBtn && !triggerBtn.disabled) {
        triggerBtn.focus();
      } else if (moved) {
        const alt = moved.querySelector(delta < 0 ? '.btn-prio-down' : '.btn-prio-up');
        if (alt && !alt.disabled) alt.focus();
      }
    };

    if (!prefersReducedMotion && typeof list.startViewTransition === 'function') {
      list.startViewTransition(applyUpdate);
    } else if (!prefersReducedMotion && typeof document.startViewTransition === 'function') {
      document.startViewTransition(applyUpdate);
    } else {
      applyUpdate();
    }

    const label = (TASK_DEFS[taskId] && TASK_DEFS[taskId].label) || taskId;
    setText('priority-status', `Moved ${label} to position ${nextIdx + 1} of ${reordered.length}.`);
  }

  function buildPriorityList() {
    const list = byId('task-priority-list');
    if (!list) return;
    clearChildren(list);
    const order = sanitizeTaskPriority(currentConfig.gameplay.task_priority);
    order.forEach((id, idx) => {
      const def = TASK_DEFS[id];
      const li = document.createElement('li');
      li.className = 'priority-item';
      li.dataset.taskId = id;

      const main = makeEl('div', 'priority-item-main');
      main.appendChild(makeEl('span', 'priority-rank', String(idx + 1)));
      const copy = document.createElement('div');
      copy.appendChild(makeEl('div', 'keybind-label', def.label));
      copy.appendChild(makeEl('div', 'muted', def.desc));
      main.appendChild(copy);

      const controls = makeEl('div', 'priority-controls');
      const upBtn = makeEl('button', 'btn btn-sm btn-prio-up', 'Up');
      upBtn.type = 'button';
      upBtn.setAttribute('aria-label', `Move ${def.label} up`);
      upBtn.addEventListener('click', () => reorderPriorityItem(id, -1, upBtn));

      const downBtn = makeEl('button', 'btn btn-sm btn-prio-down', 'Down');
      downBtn.type = 'button';
      downBtn.setAttribute('aria-label', `Move ${def.label} down`);
      downBtn.addEventListener('click', () => reorderPriorityItem(id, 1, downBtn));

      controls.appendChild(upBtn);
      controls.appendChild(downBtn);
      li.appendChild(main);
      li.appendChild(controls);
      list.appendChild(li);
    });
    syncPriorityMetadata(list);
  }

  function buildPlantersTable(liveSlots) {
    const tbody = byId('planters-tbody');
    if (!tbody) return;
    const rowsData = Array.isArray(liveSlots) && liveSlots.length > 0 ? liveSlots : planterSlotDraft;
    planterSlotDraft = rowsData.slice(0, 3).map((s, i) => ({
      slot: s.slot ?? i,
      planter: s.planter || PLANTER_TYPES[i] || 'Plastic',
      field: s.field || BSS_FIELDS[i] || 'Pine Tree',
      nectar: s.nectar || NECTAR_TYPES[i] || 'comforting',
      status: s.status || 'idle',
      eta_sec: s.eta_sec ?? null,
    }));
    while (planterSlotDraft.length < 3) {
      const idx = planterSlotDraft.length;
      planterSlotDraft.push({ slot: idx, planter: PLANTER_TYPES[idx], field: BSS_FIELDS[idx], nectar: NECTAR_TYPES[idx], status: 'idle' });
    }

    clearChildren(tbody);
    planterSlotDraft.forEach((s, idx) => {
      const tr = document.createElement('tr');
      tr.dataset.slot = String(idx);

      const tdSlot = document.createElement('td');
      tdSlot.className = 'mono';
      tdSlot.textContent = `Slot ${idx + 1}`;

      const tdPlanter = document.createElement('td');
      const selP = document.createElement('select');
      selP.dataset.role = 'planter';
      selP.setAttribute('aria-label', `Slot ${idx + 1} planter`);
      populateSelectOptions(selP, PLANTER_TYPES, s.planter);
      selP.addEventListener('change', () => { planterSlotDraft[idx].planter = selP.value; });
      tdPlanter.appendChild(selP);

      const tdField = document.createElement('td');
      const selF = document.createElement('select');
      selF.dataset.role = 'field';
      selF.setAttribute('aria-label', `Slot ${idx + 1} field`);
      populateSelectOptions(selF, BSS_FIELDS, s.field);
      selF.addEventListener('change', () => { planterSlotDraft[idx].field = selF.value; });
      tdField.appendChild(selF);

      const tdNectar = document.createElement('td');
      tdNectar.className = 'mono';
      tdNectar.textContent = s.nectar || '—';

      const tdStatus = document.createElement('td');
      const pill = makeEl('span', 'pill mono', formatPlanterStatus(s));
      pill.dataset.ok = s.status === 'ready' ? 'true' : (s.status === 'growing' ? 'warn' : 'false');
      tdStatus.appendChild(pill);

      const tdAct = document.createElement('td');
      const wrap = makeEl('div', 'row-actions');
      const btnPlace = makeEl('button', 'btn btn-sm', 'Place');
      btnPlace.type = 'button';
      btnPlace.addEventListener('click', async () => {
        try {
          await sendGameplayAction('place_planter', {
            slot: idx,
            planter: selP.value,
            field: selF.value,
          });
          showBanner('timers-feedback', `Requested Place ${selP.value} on ${selF.value} (Slot ${idx + 1}).`, 'ok');
        } catch (err) {
          showBanner('timers-feedback', `Place failed: ${err.message}`, 'error');
        }
      });
      const btnHarvest = makeEl('button', 'btn btn-sm btn-primary', 'Harvest');
      btnHarvest.type = 'button';
      btnHarvest.addEventListener('click', async () => {
        try {
          await sendGameplayAction('harvest_planter', { slot: idx });
          showBanner('timers-feedback', `Requested Harvest for Planter Slot ${idx + 1}.`, 'ok');
        } catch (err) {
          showBanner('timers-feedback', `Harvest failed: ${err.message}`, 'error');
        }
      });
      wrap.appendChild(btnPlace);
      wrap.appendChild(btnHarvest);
      tdAct.appendChild(wrap);

      tr.appendChild(tdSlot);
      tr.appendChild(tdPlanter);
      tr.appendChild(tdField);
      tr.appendChild(tdNectar);
      tr.appendChild(tdStatus);
      tr.appendChild(tdAct);
      tbody.appendChild(tr);
    });
  }

  function formatPlanterStatus(s) {
    const st = String(s.status || 'idle');
    if (typeof s.eta_sec === 'number' && s.eta_sec > 0) {
      return `${st} (${Math.ceil(s.eta_sec / 60)}m)`;
    }
    return st;
  }

  function buildQuestGiversGrid() {
    const grid = byId('quest-givers-grid');
    if (!grid) return;
    clearChildren(grid);
    const skipSet = new Set(currentConfig.gameplay.quests.skip_givers || []);
    QUEST_GIVERS.forEach((giver) => {
      const card = makeEl('div', 'compact-check-item');
      const lbl = document.createElement('label');
      const input = document.createElement('input');
      input.type = 'checkbox';
      input.dataset.giver = giver;
      input.checked = skipSet.has(giver);
      input.addEventListener('change', () => setDirtyFlag('timers', true));
      lbl.appendChild(input);
      lbl.appendChild(makeEl('span', '', giver));
      const badge = makeEl('span', 'pill mono', skipSet.has(giver) ? 'Skip' : 'Active');
      badge.dataset.giverBadge = giver;
      badge.dataset.ok = skipSet.has(giver) ? 'warn' : 'true';
      input.addEventListener('change', () => {
        badge.textContent = input.checked ? 'Skip' : 'Active';
        badge.dataset.ok = input.checked ? 'warn' : 'true';
      });
      card.appendChild(lbl);
      card.appendChild(badge);
      grid.appendChild(card);
    });
  }

  function buildStationsTable() {
    const tbody = byId('stations-tbody');
    if (!tbody) return;
    clearChildren(tbody);
    const enabledSet = new Set(currentConfig.gameplay.beesmas.stations || []);
    BEESMAS_STATIONS.forEach((st) => {
      const tr = document.createElement('tr');
      tr.dataset.stationId = st.id;

      const tdName = document.createElement('td');
      tdName.textContent = st.label;

      const tdEn = document.createElement('td');
      const sw = document.createElement('input');
      sw.type = 'checkbox';
      sw.setAttribute('switch', '');
      sw.dataset.stationToggle = st.id;
      sw.setAttribute('aria-label', `Enable ${st.label}`);
      sw.checked = enabledSet.has(st.id);
      bindSwitchA11y(sw);
      sw.addEventListener('change', () => setDirtyFlag('timers', true));
      tdEn.appendChild(sw);

      const tdCd = makeEl('td', 'mono', st.cooldown);
      const tdBees = makeEl('td', 'mono', `${st.minBees}+`);
      const tdStatus = document.createElement('td');
      const pill = makeEl('span', 'pill mono', 'READY');
      pill.dataset.stationStatus = st.id;
      pill.dataset.ok = 'true';
      tdStatus.appendChild(pill);

      const tdAct = document.createElement('td');
      const btn = makeEl('button', 'btn btn-sm', 'Claim / Reset');
      btn.type = 'button';
      btn.addEventListener('click', async () => {
        try {
          await sendGameplayAction('claim_station', { station: st.id });
          showBanner('timers-feedback', `Claim / cooldown reset sent for ${st.label}.`, 'ok');
        } catch (err) {
          showBanner('timers-feedback', `Station action failed: ${err.message}`, 'error');
        }
      });
      tdAct.appendChild(btn);

      tr.appendChild(tdName);
      tr.appendChild(tdEn);
      tr.appendChild(tdCd);
      tr.appendChild(tdBees);
      tr.appendChild(tdStatus);
      tr.appendChild(tdAct);
      tbody.appendChild(tr);
    });
  }

  function buildDispensersGrid() {
    const grid = byId('dispensers-grid');
    if (!grid) return;
    clearChildren(grid);
    const activeSet = new Set(currentConfig.gameplay.dispensers.items || []);
    DISPENSER_DEFS.forEach((d) => {
      const card = makeEl('div', 'compact-check-item');
      const lbl = document.createElement('label');
      const input = document.createElement('input');
      input.type = 'checkbox';
      input.dataset.dispenser = d.id;
      input.checked = activeSet.has(d.id);
      input.addEventListener('change', () => setDirtyFlag('timers', true));
      lbl.appendChild(input);
      lbl.appendChild(makeEl('span', '', d.label));
      const badge = makeEl('span', 'pill mono', 'READY');
      badge.dataset.dispBadge = d.id;
      badge.dataset.ok = 'true';
      card.appendChild(lbl);
      card.appendChild(badge);
      grid.appendChild(card);
    });
  }

  function syncHiveCards(hiveColor) {
    const color = String(hiveColor || 'blue').toLowerCase();
    document.querySelectorAll('#hive-ai-cards .hive-card').forEach((btn) => {
      const active = btn.dataset.hive === color;
      btn.dataset.active = String(active);
      btn.setAttribute('aria-pressed', String(active));
    });
  }

  function buildTokenCategoriesGrid() {
    const grid = byId('token-categories-grid');
    if (!grid) return;
    clearChildren(grid);
    const toggles = { ...DEFAULT_TOKEN_CATS, ...(currentConfig.automation.token_category_toggles || {}) };
    TOKEN_CATEGORY_DEFS.forEach(({ key, label }) => {
      const lbl = document.createElement('label');
      lbl.className = 'switch-row';
      lbl.htmlFor = `tok-cat-${key}`;
      const span = document.createElement('span');
      span.textContent = label;
      const input = document.createElement('input');
      input.type = 'checkbox';
      input.id = `tok-cat-${key}`;
      input.setAttribute('switch', '');
      input.dataset.tokCat = key;
      input.checked = Boolean(toggles[key]);
      lbl.appendChild(span);
      lbl.appendChild(input);
      grid.appendChild(lbl);
      bindSwitchA11y(input);
    });
  }

  function buildHotbarToysGrid() {
    const grid = byId('hotbar-toys-grid');
    if (!grid) return;
    clearChildren(grid);
    const toys = currentConfig.automation.hotbar_toys || DEFAULT_HOTBAR_TOYS;
    HOTBAR_TOY_DEFS.forEach((def) => {
      const cfg = { ...def, ...(toys[def.key] || {}) };
      const card = makeEl('div', 'toy-card');
      card.dataset.toyKey = def.key;
      card.dataset.on = String(Boolean(cfg.enabled));

      const head = makeEl('div', 'toy-card-head');
      const title = document.createElement('label');
      title.htmlFor = `toy-en-${def.key}`;
      title.textContent = def.label;
      const sw = document.createElement('input');
      sw.type = 'checkbox';
      sw.id = `toy-en-${def.key}`;
      sw.setAttribute('switch', '');
      sw.dataset.toyRole = 'enabled';
      sw.setAttribute('aria-label', `Enable ${def.label} auto-use`);
      sw.checked = Boolean(cfg.enabled);
      head.appendChild(title);
      head.appendChild(sw);

      const fields = makeEl('div', 'toy-fields');
      const slotLbl = document.createElement('label');
      slotLbl.htmlFor = `toy-slot-${def.key}`;
      slotLbl.appendChild(makeEl('span', '', 'Slot (1–7)'));
      const slotIn = document.createElement('input');
      slotIn.type = 'number';
      slotIn.id = `toy-slot-${def.key}`;
      slotIn.min = '1';
      slotIn.max = '7';
      slotIn.step = '1';
      slotIn.dataset.toyRole = 'slot';
      slotIn.value = String(clamp(cfg.slot ?? def.slot, 1, 7));
      slotLbl.appendChild(slotIn);

      const intLbl = document.createElement('label');
      intLbl.htmlFor = `toy-int-${def.key}`;
      intLbl.appendChild(makeEl('span', '', 'Every (sec)'));
      const intIn = document.createElement('input');
      intIn.type = 'number';
      intIn.id = `toy-int-${def.key}`;
      intIn.min = '10';
      intIn.max = '3600';
      intIn.step = '5';
      intIn.dataset.toyRole = 'interval';
      intIn.value = String(clamp(cfg.interval_sec ?? def.interval_sec, 10, 3600));
      intLbl.appendChild(intIn);

      fields.appendChild(slotLbl);
      fields.appendChild(intLbl);
      card.appendChild(head);
      card.appendChild(fields);
      grid.appendChild(card);
      bindSwitchA11y(sw);
    });
  }

  // ---- Populate & Collect Forms ----
  function syncHotkeyBadges() {
    const kb = currentConfig.keybinds || {};
    const estop = kb.emergency_stop || 'F3';
    setText('estop-key-badge', estop);
    setText('dash-f3-hint', estop);
    setText('dash-f1-hint', kb.toggle_pause || 'F1');
    setText('dash-f2-hint', kb.toggle_overlay || 'F2');
  }

  // ---- Appearance Studio & Low-Memory 16-Preset Canvas Engine ----
  const ANIM_FRAME_MS = 33.3, MAX_ANIM_DPR = 1.5, STAMP_CACHE_MAX = 4;
  const stampCache = new Map();
  let animRafId = null, animLastFrameTs = 0, animSimTime = 0, animFrameCount = 0;
  let animWidth = 0, animHeight = 0, animDpr = 1, animSeedKey = '', animData = null;
  let motionPaused = false, activeAnimCat = 'all';
  let activeBgBlobUrl = '', currentMediaKind = 'none', activeSpriteBlobUrls = [], spriteImages = [];
  let activeAnimCfg = { theme: 'obsidian_amber', anim: 'none', speed: 1, intensity: 1, autoAccent: true, customAccent: '#f59e0b', ecoPause: true };

  const normalizeHex = (v, fb = '#f59e0b') => { const s = String(v || '').trim(); return /^#[0-9a-fA-F]{6}$/.test(s) ? s.toLowerCase() : fb; };
  const hexToRgb = (h) => { const x = normalizeHex(h); return [parseInt(x.slice(1, 3), 16), parseInt(x.slice(3, 5), 16), parseInt(x.slice(5, 7), 16)]; };
  const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
  const mixRgb = (a, b, t) => { const k = clamp(t, 0, 1); return [Math.round(a[0] + (b[0] - a[0]) * k), Math.round(a[1] + (b[1] - a[1]) * k), Math.round(a[2] + (b[2] - a[2]) * k)]; };
  const wrap = (v, m) => ((v % m) + m) % m;

  function buildPalette(theme, autoAccent, customAccent) {
    const base = THEME_PALETTES[theme] || THEME_PALETTES.obsidian_amber;
    const accentHex = autoAccent ? base.accent : normalizeHex(customAccent, base.accent);
    const accentRgb = hexToRgb(accentHex);
    const accent2Rgb = autoAccent ? hexToRgb(base.accent2) : mixRgb(accentRgb, [255, 250, 235], 0.45);
    return { key: `${theme}|${accentHex}`, bg: base.bg, bg2: base.bg2, bgRgb: hexToRgb(base.bg), bg2Rgb: hexToRgb(base.bg2), accentHex, accentRgb, accent2Rgb, coolRgb: hexToRgb(base.cool) };
  }
  let activePalette = buildPalette('obsidian_amber', true, '#f59e0b');

  function mulberry32(seed) {
    let a = seed >>> 0;
    return () => { a = (a + 0x6d2b79f5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }

  function getStamp(key, size, buildFn) {
    if (stampCache.has(key)) { const h = stampCache.get(key); stampCache.delete(key); stampCache.set(key, h); return h; }
    const off = document.createElement('canvas'); off.width = off.height = size;
    const o = off.getContext('2d'); if (o) buildFn(o, size);
    stampCache.set(key, off);
    while (stampCache.size > STAMP_CACHE_MAX) stampCache.delete(stampCache.keys().next().value);
    return off;
  }
  const getGlowStamp = (tag, rgb) => getStamp(`g:${tag}:${rgb}`, 128, (o, s) => {
    const c = s / 2, g = o.createRadialGradient(c, c, 0, c, c, c);
    g.addColorStop(0, rgba(rgb, 0.92)); g.addColorStop(0.28, rgba(rgb, 0.42));
    g.addColorStop(0.62, rgba(rgb, 0.11)); g.addColorStop(1, rgba(rgb, 0));
    o.fillStyle = g; o.fillRect(0, 0, s, s);
  });
  const getBokehStamp = (tag, rgb) => getStamp(`b:${tag}:${rgb}`, 128, (o, s) => {
    const c = s / 2, r = c - 4, g = o.createRadialGradient(c - r * 0.15, c - r * 0.15, r * 0.1, c, c, r);
    g.addColorStop(0, rgba(rgb, 0.16)); g.addColorStop(0.75, rgba(rgb, 0.24));
    g.addColorStop(0.94, rgba(mixRgb(rgb, [255, 255, 255], 0.45), 0.38)); g.addColorStop(1, rgba(rgb, 0));
    o.fillStyle = g; o.beginPath(); o.arc(c, c, r, 0, 6.2832); o.fill();
    o.strokeStyle = rgba(mixRgb(rgb, [255, 255, 255], 0.65), 0.32); o.lineWidth = 2;
    o.beginPath(); o.arc(c, c, r - 3, -2.5, -0.7); o.stroke();
  });

  const isEcoPaused = () => Boolean(activeAnimCfg.ecoPause && latestStatus?.state === 'running' && latestStatus?.window?.is_focused);
  const isReducedMotion = () => prefersReducedMotion;
  const shouldRunVideo = () => currentMediaKind === 'video' && !document.hidden && !motionPaused && !isEcoPaused() && !prefersReducedMotion;
  const shouldAnimateCanvas = () => activeAnimCfg.anim !== 'none' && !document.hidden && !motionPaused && !isEcoPaused() && !prefersReducedMotion;

  window.__phAnimDebug = () => ({
    anim: activeAnimCfg.anim, active: animRafId !== null, frames: animFrameCount, cacheSize: stampCache.size,
    motionPaused, ecoPaused: isEcoPaused(), reducedMotion: isReducedMotion(),
    spriteCount: spriteImages.length, hasMedia: currentMediaKind !== 'none',
  });

  function ensureAnimCanvasSize(canvas) {
    const dpr = Math.min(window.devicePixelRatio || 1, MAX_ANIM_DPR);
    const w = Math.max(1, Math.round(canvas.clientWidth || window.innerWidth || 1280));
    const h = Math.max(1, Math.round(canvas.clientHeight || window.innerHeight || 720));
    const tw = Math.round(w * dpr), th = Math.round(h * dpr);
    if (canvas.width !== tw || canvas.height !== th || animWidth !== w || animHeight !== h || animDpr !== dpr) {
      canvas.width = tw; canvas.height = th; animWidth = w; animHeight = h; animDpr = dpr;
      stampCache.clear(); animSeedKey = '';
    }
    return { w, h, dpr };
  }

  function seedAnimScene(anim, w, h, intensity) {
    const key = `${anim}|${w}x${h}|${Math.round(intensity * 10)}`;
    if (key === animSeedKey && animData) return animData;
    animSeedKey = key;
    const d = clamp(intensity, 0.25, 2), rnd = mulberry32(anim.split('').reduce((a, c) => a * 31 + c.charCodeAt(0), 17) ^ (w * 7 + h * 13));
    const mk = (n, fn) => Array.from({ length: n }, fn);
    if (anim === 'glass_bokeh') animData = mk(Math.max(10, Math.round(18 * d)), (_, i) => ({ x: rnd() * w, y: rnd() * h, r: 34 + rnd() * 88, vx: (rnd() - 0.5) * 14, vy: -4 - rnd() * 10, p: rnd() * 6.2832, t: i % 3, a: 0.22 + rnd() * 0.32 }));
    else if (anim === 'golden_particles') animData = mk(Math.max(24, Math.round(68 * d)), (_, i) => ({ x: rnd() * w, y: rnd() * h, r: 1.4 + rnd() * 3.6, vy: 10 + rnd() * 24, sw: 10 + rnd() * 26, fr: 0.5 + rnd() * 0.9, p: rnd() * 6.2832, h: i % 5 === 0, w: rnd() > 0.28 }));
    else if (anim === 'pollen_bees') animData = {
      flowers: mk(Math.max(6, Math.round(10 * d)), (_, i) => ({ x: (0.08 + rnd() * 0.84) * w, y: (0.12 + rnd() * 0.76) * h, r: 8 + rnd() * 10, t: i % 3, p: rnd() * 6.2832 })),
      bees: mk(Math.max(4, Math.round(7 * d)), (_, i) => ({ cx: (0.18 + rnd() * 0.64) * w, cy: (0.18 + rnd() * 0.64) * h, rx: Math.min(w, 900) * (0.12 + rnd() * 0.14), ry: Math.min(h, 600) * (0.08 + rnd() * 0.13), s: 0.42 + rnd() * 0.36, p: rnd() * 6.2832 + i * 0.9, sc: 0.82 + rnd() * 0.45 })),
    };
    else if (anim === 'hive_mind_neural') {
      const cols = Math.max(5, Math.round(w / 180)), rows = Math.max(3, Math.round(h / 150)), nodes = [], edges = [];
      for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) nodes.push({
        x: clamp(((c + 0.5) / cols) * w + (r % 2) * (w / cols) * 0.45 + (rnd() - 0.5) * 44 - (w / cols) * 0.18, 36, w - 36),
        y: clamp(((r + 0.5) / rows) * h + (rnd() - 0.5) * 38, 36, h - 36), p: rnd() * 6.2832, hub: rnd() > 0.72,
      });
      const md = Math.hypot(w / cols, h / rows) * 1.25;
      for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) if (Math.hypot(nodes[i].x - nodes[j].x, nodes[i].y - nodes[j].y) < md) edges.push({ a: i, b: j, p: rnd(), s: 0.25 + rnd() * 0.32 });
      animData = { nodes, edges };
    } else if (anim === 'saturn_orrery' || anim === 'earth_horizon' || anim === 'nebula_star_shower') animData = {
      stars: mk(Math.max(35, Math.round((anim === 'nebula_star_shower' ? 110 : 80) * d)), (_, i) => ({ x: rnd() * w, y: anim === 'earth_horizon' ? rnd() * h * 0.76 : rnd() * h, r: 0.7 + rnd() * 1.9, p: rnd() * 6.2832, tw: 1 + rnd() * 2.4, h: i % 14 === 0 })),
      meteors: mk(4, (_, i) => ({ x0: (0.12 + rnd() * 0.68) * w, y0: (0.06 + rnd() * 0.30) * h, len: 100 + rnd() * 88, per: 5.5 + rnd() * 3.5, off: i < 2 ? 0.38 + i * 0.44 : rnd() * 6 })),
      lights: mk(48, () => ({ a: -0.95 + rnd() * 0.78, o: rnd() * 0.08, s: 1.1 + rnd() * 1.6, al: 0.45 + rnd() * 0.55 })),
    };
    else if (anim === 'sky_lanterns') animData = mk(Math.max(10, Math.round(18 * d)), () => ({ x: (0.05 + rnd() * 0.9) * w, y: rnd() * h * 0.78, s: 0.52 + rnd() * 0.85, vy: 8 + rnd() * 16, sw: 8 + rnd() * 18, p: rnd() * 6.2832 }));
    else if (anim === 'sakura_twilight') animData = mk(Math.max(20, Math.round(42 * d)), () => ({ x: rnd() * w, y: rnd() * h, s: 0.6 + rnd() * 0.95, vx: 14 + rnd() * 22, vy: 16 + rnd() * 24, r: rnd() * 6.2832, sp: (rnd() - 0.5) * 1.8, p: rnd() * 6.2832 }));
    else if (anim === 'rain_on_glass') animData = {
      city: mk(Math.max(10, Math.round(16 * d)), (_, i) => ({ x: rnd() * w, y: h * (0.48 + rnd() * 0.46), r: 22 + rnd() * 52, t: i % 3 })),
      streaks: mk(Math.max(24, Math.round(54 * d)), () => ({ x: rnd() * (w + 160) - 80, y: rnd() * h, l: 26 + rnd() * 44, s: 260 + rnd() * 210, a: 0.14 + rnd() * 0.22 })),
      drops: mk(Math.max(12, Math.round(24 * d)), () => ({ x: rnd() * w, y: rnd() * h, r: 2.2 + rnd() * 3.8, s: 14 + rnd() * 34, p: rnd() * 6.2832 })),
    };
    else if (anim === 'coder_stream') {
      const cw = 34, tk = ['const', 'async', '0xF5', '=>', 'fn()', 'let', '[]', '{}', 'OK', 'AI', '101', '010', 'bee', 'cfg', 'log', 'hex', 'run', 'api'];
      animData = mk(Math.max(12, Math.ceil(w / cw)), (_, i) => ({ x: i * cw + 10, y: rnd() * h, l: 6 + Math.floor(rnd() * 8), s: 32 + rnd() * 58, t: i % 3, w: mk(14, () => tk[Math.floor(rnd() * tk.length)]) }));
    } else if (anim === 'circuit_nodes') {
      const st = 48, traces = [];
      for (let i = 0, n = Math.max(12, Math.round(22 * d)); i < n; i++) {
        let cx = Math.round((0.04 + rnd() * 0.92) * w / st) * st, cy = Math.round((0.06 + rnd() * 0.88) * h / st) * st;
        const pts = [{ x: cx, y: cy }], lens = [];
        for (let k = 0, sg = 2 + Math.floor(rnd() * 3); k < sg; k++) {
          const dr = Math.floor(rnd() * 3), ln = (1 + Math.floor(rnd() * 3)) * st;
          if (dr === 0) cx += (rnd() > 0.5 ? 1 : -1) * ln; else if (dr === 1) cy += (rnd() > 0.5 ? 1 : -1) * ln;
          else { cx += (rnd() > 0.5 ? 1 : -1) * st; cy += (rnd() > 0.5 ? 1 : -1) * st; }
          pts.push({ x: (cx = clamp(cx, 16, w - 16)), y: (cy = clamp(cy, 16, h - 16)) });
        }
        let tot = 0;
        for (let k = 1; k < pts.length; k++) { const l = Math.hypot(pts[k].x - pts[k - 1].x, pts[k].y - pts[k - 1].y); lens.push(l); tot += l; }
        if (tot > 24) traces.push({ pts, lens, tot, p: rnd(), s: 0.16 + rnd() * 0.24, alt: i % 2 === 0 });
      }
      animData = traces;
    } else if (anim === 'roblox_obby_studs') { const n = Math.max(8, Math.round(14 * d)); animData = mk(n, (_, i) => ({ x: (0.06 + ((i + 0.5) / n) * 0.88 + (rnd() - 0.5) * 0.06) * w, y: (0.14 + rnd() * 0.72) * h, s: 32 + rnd() * 28, h: 14 + rnd() * 14, p: rnd() * 6.2832, am: 6 + rnd() * 12, t: i % 4 })); }
    else if (anim === 'custom_sprites') animData = mk(Math.max(6, Math.round(10 * d)), (_, i) => ({ x: (0.08 + rnd() * 0.84) * w, y: (0.12 + rnd() * 0.76) * h, s: 46 + rnd() * 34, vx: (rnd() - 0.5) * 16, am: 8 + rnd() * 14, p: rnd() * 6.2832, ti: (rnd() - 0.5) * 0.24, i }));
    else animData = [];
    return animData;
  }

  function paintBase(ctx, w, h, c1, c2) {
    if (currentMediaKind !== 'none') { ctx.clearRect(0, 0, w, h); return; }
    const g = ctx.createLinearGradient(0, 0, w * 0.35, h);
    g.addColorStop(0, c1); g.addColorStop(1, c2); ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
  }

  function polyHex(ctx, cx, cy, r, rot = 0) {
    ctx.beginPath();
    for (let i = 0; i < 6; i++) { const a = 1.0472 * i + rot; i ? ctx.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r) : ctx.moveTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r); }
    ctx.closePath();
  }

  function drawStickerVector(ctx, idx, sz) {
    const r = sz * 0.42, k = idx % 4;
    ctx.save(); ctx.fillStyle = 'rgba(255,255,255,0.92)'; ctx.beginPath();
    if (k === 0) {
      ctx.ellipse(0, 0, r * 1.08, r * 0.82, 0, 0, 6.2832); ctx.fill();
      ctx.fillStyle = '#fbbf24'; ctx.beginPath(); ctx.ellipse(0, 0, r * 0.92, r * 0.66, 0, 0, 6.2832); ctx.fill();
      ctx.fillStyle = '#291e14'; ctx.fillRect(-r * 0.32, -r * 0.62, r * 0.26, r * 1.24); ctx.fillRect(r * 0.14, -r * 0.58, r * 0.24, r * 1.16);
      ctx.fillStyle = 'rgba(224,242,254,0.88)'; ctx.beginPath(); ctx.ellipse(-r * 0.12, -r * 0.52, r * 0.34, r * 0.2, -0.35, 0, 6.2832); ctx.fill();
      ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(r * 0.56, -r * 0.12, r * 0.13, 0, 6.2832); ctx.fill();
      ctx.fillStyle = '#18120c'; ctx.beginPath(); ctx.arc(r * 0.59, -r * 0.12, r * 0.06, 0, 6.2832); ctx.fill();
    } else if (k === 1) {
      polyHex(ctx, 0, 0, r, -0.5236); ctx.fill();
      ctx.fillStyle = '#f59e0b'; polyHex(ctx, 0, 0, r * 0.84, -0.5236); ctx.fill();
      ctx.fillStyle = '#fef08a'; ctx.beginPath(); ctx.moveTo(0, -r * 0.65); ctx.lineTo(r * 0.45, -r * 0.25); ctx.lineTo(0, 0); ctx.lineTo(-r * 0.45, -r * 0.25); ctx.closePath(); ctx.fill();
    } else if (k === 2) {
      const star = (s1, s2) => { ctx.beginPath(); for (let i = 0; i < 10; i++) { const rr = i % 2 ? s2 : s1, a = 0.6283 * i - 1.5708; i ? ctx.lineTo(Math.cos(a) * rr, Math.sin(a) * rr) : ctx.moveTo(Math.cos(a) * rr, Math.sin(a) * rr); } ctx.closePath(); ctx.fill(); };
      star(r * 1.04, r * 0.52); ctx.fillStyle = '#fde047'; star(r * 0.86, r * 0.42);
    } else {
      for (let i = 0; i < 5; i++) { const a = 1.2566 * i - 1.5708; ctx.beginPath(); ctx.arc(Math.cos(a) * r * 0.46, Math.sin(a) * r * 0.46, r * 0.46, 0, 6.2832); ctx.fill(); }
      ctx.fillStyle = '#f9a8d4'; for (let i = 0; i < 5; i++) { const a = 1.2566 * i - 1.5708; ctx.beginPath(); ctx.arc(Math.cos(a) * r * 0.44, Math.sin(a) * r * 0.44, r * 0.34, 0, 6.2832); ctx.fill(); }
      ctx.fillStyle = '#fef08a'; ctx.beginPath(); ctx.arc(0, 0, r * 0.28, 0, 6.2832); ctx.fill();
    }
    ctx.restore();
  }

  function renderAnimFrame(t) {
    const canvas = byId('app-bg-canvas'); if (!canvas) return;
    const ctx = canvas.getContext('2d'); if (!ctx) return;
    const anim = activeAnimCfg.anim, { w, h, dpr } = ensureAnimCanvasSize(canvas);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (anim === 'none') { ctx.clearRect(0, 0, w, h); return; }

    const pal = activePalette, acc = pal.accentRgb, acc2 = pal.accent2Rgb, cool = pal.coolRgb;
    const data = seedAnimScene(anim, w, h, activeAnimCfg.intensity);
    const running = latestStatus?.state === 'running';
    const dot = (x, y, r, f) => { ctx.fillStyle = f; ctx.beginPath(); ctx.arc(x, y, r, 0, 6.2832); ctx.fill(); };
    const ln = (x1, y1, x2, y2, s, lw = 1) => { ctx.strokeStyle = s; ctx.lineWidth = lw; ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); };
    animFrameCount += 1;

    if (anim === 'liquid_gold_silk') {
      paintBase(ctx, w, h, pal.bg, pal.bg2);
      ctx.globalAlpha = 0.22; ctx.drawImage(getGlowStamp('sk', acc2), w * (0.28 + Math.sin(t * 0.28) * 0.14) - 220, h * 0.12 - 180, 440, 360); ctx.globalAlpha = 1;
      for (let l = 0; l < 5; l++) {
        const yb = h * (0.26 + l * 0.15), am = 26 + l * 9, fr = 0.0042 + l * 0.0007, ph = t * (0.38 + l * 0.09) + l * 1.4;
        ctx.beginPath(); ctx.moveTo(0, h);
        for (let x = 0; x <= w; x += 28) ctx.lineTo(x, yb + Math.sin(x * fr + ph) * am + Math.cos(x * fr * 1.8 - ph * 0.7) * am * 0.42);
        ctx.lineTo(w, h); ctx.closePath();
        const c1 = l % 2 ? acc2 : acc, g = ctx.createLinearGradient(0, yb - am, w, yb + am + 140);
        g.addColorStop(0, rgba(c1, 0.2 + l * 0.03)); g.addColorStop(0.55, rgba(mixRgb(c1, pal.bg2Rgb, 0.65), 0.16)); g.addColorStop(1, rgba(pal.bgRgb, 0.08));
        ctx.fillStyle = g; ctx.fill(); ctx.strokeStyle = rgba(mixRgb(acc2, [255, 255, 255], 0.35), 0.26 - l * 0.03); ctx.lineWidth = 1.4; ctx.stroke();
      }
    } else if (anim === 'glass_bokeh') {
      paintBase(ctx, w, h, pal.bg, pal.bg2);
      const st = [getBokehStamp('a', acc), getBokehStamp('b', acc2), getBokehStamp('c', cool)];
      for (const p of data) {
        const x = wrap(p.x + p.vx * t + Math.sin(t * 0.35 + p.p) * 18, w + p.r * 2) - p.r;
        const y = wrap(p.y + p.vy * t, h + p.r * 2) - p.r, s = p.r * (0.94 + Math.sin(t * 0.6 + p.p) * 0.06);
        ctx.globalAlpha = p.a; ctx.drawImage(st[p.t], x - s, y - s, s * 2, s * 2);
      }
      ctx.globalAlpha = 1;
    } else if (anim === 'honeycomb_pulse') {
      paintBase(ctx, w, h, pal.bg, pal.bg2);
      const r = 34, dx = r * 1.5, dy = r * 1.732, mr = Math.max(w, h) * 0.38;
      const w1x = (0.38 + Math.sin(t * 0.42 + 0.6) * 0.32) * w, w1y = (0.42 + Math.cos(t * 0.31 + 1.1) * 0.28) * h;
      const w2x = (0.68 + Math.cos(t * 0.29 + 1.7) * 0.26) * w, w2y = (0.58 + Math.sin(t * 0.36 + 0.9) * 0.26) * h;
      ctx.lineWidth = 1.1;
      for (let col = -1; col <= Math.ceil(w / dx) + 1; col++) {
        const cx = col * dx, oy = (Math.abs(col) % 2) * (dy / 2);
        for (let row = -1; row <= Math.ceil(h / dy) + 1; row++) {
          const cy = row * dy + oy, d1 = Math.hypot(cx - w1x, cy - w1y), d2 = Math.hypot(cx - w2x, cy - w2y);
          const p = Math.min(1, (Math.max(0, 1 - d1 / mr) * 0.78 + Math.max(0, 1 - d2 / (mr * 0.9)) * 0.58) * (0.68 + 0.32 * Math.sin(t * 1.4 - d1 * 0.015)));
          polyHex(ctx, cx, cy, r - 3); ctx.fillStyle = rgba(acc, 0.03 + p * 0.21); ctx.fill();
          ctx.strokeStyle = rgba(p > 0.3 ? acc2 : acc, 0.14 + p * 0.42); ctx.stroke();
          if (p > 0.28) { polyHex(ctx, cx, cy, r - 11); ctx.strokeStyle = rgba(acc2, p * 0.24); ctx.stroke(); }
        }
      }
    } else if (anim === 'golden_particles') {
      paintBase(ctx, w, h, pal.bg, pal.bg2);
      const gA = getGlowStamp('gpA', acc), gW = getGlowStamp('gpW', mixRgb(acc2, [255, 255, 255], 0.5));
      for (const p of data) {
        const y = wrap(p.y - p.vy * t, h + 24) - 12, x = wrap(p.x + Math.sin(t * p.fr + p.p) * p.sw, w);
        const tw = 0.58 + 0.42 * Math.sin(t * 2.2 + p.p);
        if (p.h) { const hs = p.r * 9.5; ctx.globalAlpha = 0.48 * tw; ctx.drawImage(p.w ? gA : gW, x - hs / 2, y - hs / 2, hs, hs); }
        ctx.globalAlpha = 0.42 + 0.5 * tw; dot(x, y, p.r, p.w ? rgba(acc2, 0.95) : '#fff8e7');
      }
      ctx.globalAlpha = 1;
    } else if (anim === 'pollen_bees') {
      paintBase(ctx, w, h, pal.bg, pal.bg2);
      const fg = [getGlowStamp('f0', acc), getGlowStamp('f1', [249, 168, 212]), getGlowStamp('f2', cool)];
      for (const f of data.flowers) {
        ctx.globalAlpha = 0.34 * (0.85 + Math.sin(t * 1.4 + f.p) * 0.15); ctx.drawImage(fg[f.t], f.x - f.r * 3, f.y - f.r * 3, f.r * 6, f.r * 6);
        ctx.globalAlpha = 0.72; dot(f.x, f.y, f.r * 0.45, rgba(f.t === 1 ? [251, 207, 232] : acc2, 0.75));
      }
      for (const b of data.bees) {
        const pos = (tt) => ({ x: b.cx + Math.sin(tt * b.s + b.p) * b.rx, y: b.cy + Math.sin(tt * b.s * 2 + b.p) * b.ry * 0.62 });
        for (let k = 4; k >= 1; k--) { const tp = pos(t - k * 0.18); ctx.globalAlpha = 0.12 + (5 - k) * 0.08; dot(tp.x, tp.y, 2.2 - k * 0.25, rgba(acc2, 0.9)); }
        const cur = pos(t), nxt = pos(t + 0.04), fl = Math.sin(t * 36 + b.p) * 0.42;
        ctx.save(); ctx.translate(cur.x, cur.y); ctx.rotate(Math.atan2(nxt.y - cur.y, nxt.x - cur.x)); ctx.scale(b.sc, b.sc);
        ctx.globalAlpha = 0.72; ctx.fillStyle = '#e0f2fe';
        ctx.beginPath(); ctx.ellipse(-2, -9 + fl * 3, 6.5, 4.2, -0.45 - fl * 0.3, 0, 6.2832); ctx.fill();
        ctx.beginPath(); ctx.ellipse(-2, 9 - fl * 3, 6.5, 4.2, 0.45 + fl * 0.3, 0, 6.2832); ctx.fill();
        ctx.globalAlpha = 0.96; ctx.fillStyle = '#f59e0b'; ctx.beginPath(); ctx.ellipse(0, 0, 10, 6.2, 0, 0, 6.2832); ctx.fill();
        ctx.fillStyle = '#241a10'; ctx.fillRect(-5, -5.8, 3, 11.6); ctx.fillRect(1, -6, 3, 12); dot(9.5, 0, 3.2, '#241a10');
        ln(11, -2, 15, -5, '#3b2b1d'); ln(11, 2, 15, 5, '#3b2b1d'); ctx.restore();
      }
      ctx.globalAlpha = 1;
    } else if (anim === 'hive_mind_neural') {
      paintBase(ctx, w, h, pal.bg, pal.bg2);
      ctx.strokeStyle = rgba(acc, 0.055); ctx.lineWidth = 1.4;
      for (let i = 0; i < 6; i++) { const a = 1.0472 * i; polyHex(ctx, w * 0.5 + Math.cos(a) * 118, h * 0.5 + Math.sin(a) * 118, 66); ctx.stroke(); }
      const { nodes, edges } = data, sm = running ? 2.6 : 1, ng = getGlowStamp('hn', running ? acc2 : acc);
      for (const e of edges) {
        const na = nodes[e.a], nb = nodes[e.b], u = (t * e.s * sm + e.p) % 1;
        ln(na.x, na.y, nb.x, nb.y, rgba(acc, running ? 0.24 : 0.14));
        const px = na.x + (nb.x - na.x) * u, py = na.y + (nb.y - na.y) * u;
        ctx.globalAlpha = running ? 0.92 : 0.58; ctx.drawImage(ng, px - 12, py - 12, 24, 24);
        dot(px, py, running ? 2.8 : 2, running ? '#fff7d6' : rgba(acc2, 0.95));
      }
      ctx.globalAlpha = 1;
      for (const nd of nodes) {
        const pu = 0.72 + 0.28 * Math.sin(t * (running ? 4.2 : 1.6) + nd.p), rad = nd.hub ? 5.5 : 3.4;
        if (nd.hub) { ctx.globalAlpha = 0.45 * pu; ctx.drawImage(ng, nd.x - 24, nd.y - 24, 48, 48); ctx.globalAlpha = 1; }
        ctx.strokeStyle = rgba(acc2, 0.48 * pu); ctx.lineWidth = 1.2; ctx.beginPath(); ctx.arc(nd.x, nd.y, rad + 4, 0, 6.2832); ctx.stroke();
        dot(nd.x, nd.y, rad, rgba(nd.hub ? acc2 : acc, 0.88));
      }
    } else if (anim === 'saturn_orrery') {
      paintBase(ctx, w, h, '#060812', '#131126');
      for (const s of data.stars) dot(s.x, s.y, s.r, `rgba(235,242,255,${0.25 + 0.65 * Math.abs(Math.sin(t * s.tw * 0.5 + s.p))})`);
      const cx = w * 0.54, cy = h * 0.5, pr = Math.min(w, h) * 0.165;
      const planet = getStamp(`sat:${Math.round(pr)}`, 240, (o, sz) => {
        const c = sz / 2, r = c - 8; o.save(); o.beginPath(); o.arc(c, c, r, 0, 6.2832); o.clip();
        const bg = o.createLinearGradient(c - r, c - r * 0.6, c + r, c + r * 0.6);
        bg.addColorStop(0, '#f3d7a0'); bg.addColorStop(0.55, '#c99c62'); bg.addColorStop(1, '#3e2d24');
        o.fillStyle = bg; o.fillRect(0, 0, sz, sz);
        [[-0.65, 0.14, 255, 241, 210, 0.3], [-0.36, 0.16, 138, 94, 52, 0.28], [-0.08, 0.18, 247, 219, 165, 0.26], [0.22, 0.15, 120, 82, 48, 0.28], [0.52, 0.12, 230, 196, 142, 0.22]].forEach(([fy, fh, r1, g1, b1, a1]) => { o.fillStyle = `rgba(${r1},${g1},${b1},${a1})`; o.fillRect(0, c + fy * r, sz, fh * r); });
        const sh = o.createRadialGradient(c - r * 0.38, c - r * 0.35, r * 0.15, c, c, r * 1.15);
        sh.addColorStop(0, 'rgba(255,248,230,0.18)'); sh.addColorStop(0.62, 'rgba(12,10,20,0.18)'); sh.addColorStop(1, 'rgba(6,8,18,0.82)');
        o.fillStyle = sh; o.fillRect(0, 0, sz, sz); o.restore();
      });
      const ring = (back) => {
        ctx.save(); ctx.translate(cx, cy); ctx.rotate(-0.3);
        [[1.38, 0.36, 0.16, rgba(acc2, back ? 0.24 : 0.38)], [1.72, 0.45, 0.22, 'rgba(232,216,188,0.34)'], [2.08, 0.54, 0.1, 'rgba(182,196,220,0.24)']].forEach(([rx, ry, lw, col]) => {
          ctx.strokeStyle = col; ctx.lineWidth = pr * lw; ctx.beginPath(); ctx.ellipse(0, 0, pr * rx, pr * ry, 0, back ? Math.PI : 0, back ? 6.2832 : Math.PI); ctx.stroke();
        });
        ctx.restore();
      };
      const ma = t * 0.48 + 0.7, mx = cx + Math.cos(ma) * pr * 2.45, my = cy + Math.sin(ma) * pr * 0.62 - Math.cos(ma) * pr * 0.32;
      const moon = () => { dot(mx, my, Math.max(4, pr * 0.12), '#e7decb'); dot(mx + 2, my + 1, Math.max(3.5, pr * 0.11), 'rgba(10,12,24,0.45)'); };
      if (Math.sin(ma) < 0) moon();
      ring(true); ctx.drawImage(planet, cx - pr * 1.07, cy - pr * 1.07, pr * 2.14, pr * 2.14); ring(false);
      if (Math.sin(ma) >= 0) moon();
    } else if (anim === 'earth_horizon') {
      paintBase(ctx, w, h, '#040812', '#0b182c');
      for (const s of data.stars) dot(s.x, s.y, s.r, `rgba(225,238,255,${0.25 + 0.65 * Math.abs(Math.sin(t * s.tw * 0.45 + s.p))})`);
      const r = Math.max(w * 0.92, h * 1.35), cx = w * 0.5, cy = h * 0.68 + r;
      const atm = ctx.createRadialGradient(cx, cy, r - 8, cx, cy, r + 58);
      atm.addColorStop(0, 'rgba(92,190,255,0.68)'); atm.addColorStop(0.32, 'rgba(56,142,235,0.28)'); atm.addColorStop(1, 'rgba(20,60,140,0)');
      ctx.fillStyle = atm; ctx.beginPath(); ctx.arc(cx, cy, r + 58, 3.61, 5.81); ctx.arc(cx, cy, r - 8, 5.81, 3.61, true); ctx.closePath(); ctx.fill();
      ctx.save(); ctx.beginPath(); ctx.arc(cx, cy, r, 0, 6.2832); ctx.clip();
      const eg = ctx.createLinearGradient(w * 0.15, h * 0.62, w * 0.85, h);
      eg.addColorStop(0, '#071426'); eg.addColorStop(0.45, '#0d3158'); eg.addColorStop(1, '#1e699b');
      ctx.fillStyle = eg; ctx.fillRect(0, h * 0.55, w, h * 0.55);
      ctx.fillStyle = 'rgba(34,88,72,0.52)';
      ctx.beginPath(); ctx.ellipse(w * 0.64 + Math.sin(t * 0.05) * 28, h * 0.84, w * 0.16, h * 0.08, -0.18, 0, 6.2832); ctx.fill();
      ctx.beginPath(); ctx.ellipse(w * 0.36 + Math.sin(t * 0.05) * 28, h * 0.90, w * 0.13, h * 0.07, 0.14, 0, 6.2832); ctx.fill();
      for (const cl of data.lights) { const ang = -1.5708 + cl.a * 0.5 + Math.sin(t * 0.04) * 0.03, rr = r * (0.985 - cl.o); dot(cx + Math.cos(ang) * rr, cy + Math.sin(ang) * rr, cl.s, `rgba(255,198,96,${cl.al * 0.82})`); }
      ctx.strokeStyle = 'rgba(235,246,255,0.22)'; ctx.lineWidth = 8; ctx.beginPath(); ctx.arc(cx - 20 + Math.sin(t * 0.12) * 30, cy + 16, r * 0.99, 4.33, 4.9); ctx.stroke();
      ctx.lineWidth = 5; ctx.beginPath(); ctx.arc(cx + 40 - Math.sin(t * 0.1) * 24, cy + 32, r * 0.99, 4.71, 5.4); ctx.stroke();
      ctx.restore();
      ctx.strokeStyle = 'rgba(135,214,255,0.72)'; ctx.lineWidth = 2.2; ctx.beginPath(); ctx.arc(cx, cy, r, 3.71, 5.72); ctx.stroke();
      const sx = wrap(t * 42 + w * 0.22, w + 60) - 30, sy = h * 0.28 + Math.sin(sx * 0.004) * 38;
      dot(sx, sy, 2.6, Math.sin(t * 6) > 0.2 ? '#fff' : '#7dd3fc'); ln(sx - 18, sy - 3, sx - 4, sy - 0.5, 'rgba(147,197,253,0.5)');
    } else if (anim === 'nebula_star_shower') {
      paintBase(ctx, w, h, '#060511', '#100a24');
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = 0.28; ctx.drawImage(getGlowStamp('nbB', [124, 58, 237]), w * 0.24 + Math.sin(t * 0.14) * 40 - 260, h * 0.36 - 220, 520, 440);
      ctx.globalAlpha = 0.22; ctx.drawImage(getGlowStamp('nbA', acc), w * 0.68 - Math.cos(t * 0.12) * 34 - 240, h * 0.58 - 200, 480, 400);
      ctx.globalAlpha = 0.18; ctx.drawImage(getGlowStamp('nbC', cool), w * 0.52 + Math.sin(t * 0.18) * 30 - 220, h * 0.24 - 180, 440, 360);
      ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1;
      for (const s of data.stars) {
        const tw = 0.25 + 0.75 * Math.abs(Math.sin(t * s.tw * 0.6 + s.p));
        dot(s.x, s.y, s.r, `rgba(244,246,255,${tw})`);
        if (s.h && tw > 0.55) { const col = `rgba(255,255,255,${tw * 0.65})`; ln(s.x - 6, s.y, s.x + 6, s.y, col); ln(s.x, s.y - 6, s.x, s.y + 6, col); }
      }
      for (const m of data.meteors) {
        const u = ((t + m.off) % m.per) / 1.35; if (u > 1) continue;
        const hx = m.x0 + u * 260, hy = m.y0 + u * 145, tx = hx - m.len * 0.87, ty = hy - m.len * 0.48;
        const mg = ctx.createLinearGradient(tx, ty, hx, hy); mg.addColorStop(0, 'rgba(255,255,255,0)'); mg.addColorStop(0.75, rgba(acc2, 0.55)); mg.addColorStop(1, 'rgba(255,255,255,0.95)');
        ln(tx, ty, hx, hy, mg, 2); dot(hx, hy, 2.2, '#fff');
      }
    } else if (anim === 'sky_lanterns') {
      paintBase(ctx, w, h, '#0b1024', '#271929');
      const hz = h * 0.78;
      if (currentMediaKind === 'none') {
        const hg = ctx.createLinearGradient(0, hz - h * 0.25, 0, hz); hg.addColorStop(0, 'rgba(245,158,11,0)'); hg.addColorStop(1, 'rgba(245,158,11,0.16)');
        ctx.fillStyle = hg; ctx.fillRect(0, hz - h * 0.25, w, h * 0.25);
        ctx.fillStyle = '#090b16'; ctx.beginPath(); ctx.moveTo(0, hz);
        for (let x = 0; x <= w; x += 60) ctx.lineTo(x, hz - 10 - Math.sin(x * 0.008) * 14 - Math.cos(x * 0.021) * 7);
        ctx.lineTo(w, hz + 2); ctx.closePath(); ctx.fill();
        const wg = ctx.createLinearGradient(0, hz, 0, h); wg.addColorStop(0, '#13162b'); wg.addColorStop(1, '#070912');
        ctx.fillStyle = wg; ctx.fillRect(0, hz, w, h - hz);
      }
      const lg = getGlowStamp('lan', [251, 178, 72]);
      for (const l of data) {
        const lx = l.x + Math.sin(t * 0.8 + l.p) * l.sw, ly = wrap(l.y - l.vy * t, hz + 36) - 18, s = l.s * 14;
        ctx.globalAlpha = 0.42; ctx.drawImage(lg, lx - s * 2.2, ly - s * 2.2, s * 4.4, s * 4.4);
        ctx.globalAlpha = 0.94; const bg = ctx.createLinearGradient(lx, ly - s, lx, ly + s);
        bg.addColorStop(0, '#f59e0b'); bg.addColorStop(0.6, '#fbbf24'); bg.addColorStop(1, '#fff3c4');
        ctx.fillStyle = bg; ctx.beginPath(); ctx.moveTo(lx - s * 0.6, ly - s * 0.9); ctx.lineTo(lx + s * 0.6, ly - s * 0.9); ctx.lineTo(lx + s * 0.44, ly + s * 0.8); ctx.lineTo(lx - s * 0.44, ly + s * 0.8); ctx.closePath(); ctx.fill();
        ctx.fillStyle = '#451a03'; ctx.fillRect(lx - s * 0.36, ly + s * 0.78, s * 0.72, 2);
        const ry = hz + (hz - ly) * 0.22;
        if (ry > hz + 2 && ry < h - 4) { ctx.globalAlpha = 0.16; ctx.fillStyle = '#fbbf24'; ctx.fillRect(lx - s * 0.9 + Math.sin(t * 3 + l.p) * 3, ry, s * 1.8, 3); }
      }
      ctx.globalAlpha = 1;
    } else if (anim === 'sakura_twilight') {
      paintBase(ctx, w, h, '#191026', '#2e1930');
      ctx.globalAlpha = 0.3; ctx.drawImage(getGlowStamp('mn', [254, 240, 245]), w * 0.78 - 110, h * 0.2 - 110, 220, 220);
      ctx.globalAlpha = 0.86; dot(w * 0.78, h * 0.2, 32, '#fff5f8'); ctx.globalAlpha = 1;
      ctx.strokeStyle = 'rgba(20,11,28,0.82)'; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(-10, h * 0.14); ctx.quadraticCurveTo(w * 0.14, h * 0.18, w * 0.26, h * 0.08); ctx.stroke();
      ln(w * 0.12, h * 0.15, w * 0.2, h * 0.24, 'rgba(20,11,28,0.82)', 3);
      for (const p of data) {
        const x = wrap(p.x + p.vx * t + Math.sin(t * 1.2 + p.p) * 20, w + 30) - 15, y = wrap(p.y + p.vy * t, h + 30) - 15;
        ctx.save(); ctx.translate(x, y); ctx.rotate(p.r + t * p.sp); ctx.scale(p.s, p.s * (0.45 + 0.55 * Math.abs(Math.cos(t * 1.4 + p.p))));
        ctx.fillStyle = p.p > 3.1 ? '#fbcfe8' : '#f9a8d4'; ctx.globalAlpha = 0.78;
        ctx.beginPath(); ctx.moveTo(0, -8); ctx.bezierCurveTo(7, -6, 8, 4, 0, 9); ctx.bezierCurveTo(-8, 4, -7, -6, 0, -8); ctx.fill(); ctx.restore();
      }
      ctx.globalAlpha = 1;
    } else if (anim === 'rain_on_glass') {
      paintBase(ctx, w, h, '#090e18', '#151c2d');
      const cs = [getBokehStamp('r0', [251, 191, 36]), getBokehStamp('r1', acc), getBokehStamp('r2', [56, 189, 248])];
      for (const c of data.city) { ctx.globalAlpha = 0.26; ctx.drawImage(cs[c.t], c.x - c.r, c.y - c.r, c.r * 2, c.r * 2); }
      ctx.globalAlpha = 1;
      ln(w * 0.18, 0, w * 0.04, h, 'rgba(220,238,255,0.035)', 46);
      ln(w * 0.62, 0, w * 0.48, h, 'rgba(220,238,255,0.025)', 28);
      for (const s of data.streaks) { const y = wrap(s.y + s.s * t, h + s.l) - s.l, x = s.x - y * 0.14; ln(x, y, x - s.l * 0.14, y + s.l, `rgba(210,228,255,${s.a})`, 1.2); }
      for (const d of data.drops) {
        const y = wrap(d.y + d.s * t, h + 40) - 20, x = d.x + Math.sin(y * 0.04 + d.p) * 2.5;
        ln(x, y - 24, x, y, 'rgba(226,238,255,0.16)', d.r * 0.55);
        ctx.fillStyle = 'rgba(205,225,255,0.34)'; ctx.beginPath(); ctx.ellipse(x, y, d.r * 0.85, d.r * 1.15, 0, 0, 6.2832); ctx.fill();
        dot(x - d.r * 0.25, y - d.r * 0.35, d.r * 0.26, 'rgba(255,255,255,0.78)');
      }
    } else if (anim === 'coder_stream') {
      paintBase(ctx, w, h, '#0b0e12', '#121820');
      ctx.font = '600 12px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
      const cols = [acc, [74, 222, 128], [56, 189, 248]], step = Math.floor(t * 1.4);
      for (const c of data) {
        const hy = wrap(c.y + c.s * t, h + 240) - 40, rgb = cols[c.t];
        for (let k = 0; k < c.l; k++) {
          const yy = hy - k * 19; if (yy < -20 || yy > h + 20) continue;
          ctx.fillStyle = k === 0 ? 'rgba(240,253,244,0.88)' : rgba(rgb, 0.14 + (1 - k / c.l) * 0.44);
          ctx.fillText(c.w[(k + step) % c.w.length], c.x, yy);
        }
      }
    } else if (anim === 'circuit_nodes') {
      paintBase(ctx, w, h, '#071214', '#0e1d22');
      const pg = getGlowStamp('pcb', acc2);
      for (const tr of data) {
        const col = tr.alt ? acc : cool;
        ctx.strokeStyle = rgba(col, 0.28); ctx.lineWidth = 1.8; ctx.beginPath();
        tr.pts.forEach((pt, i) => (i ? ctx.lineTo(pt.x, pt.y) : ctx.moveTo(pt.x, pt.y))); ctx.stroke();
        for (const pad of [tr.pts[0], tr.pts[tr.pts.length - 1]]) { dot(pad.x, pad.y, 4.2, '#0a1619'); ctx.strokeStyle = rgba(col, 0.62); ctx.lineWidth = 1.6; ctx.beginPath(); ctx.arc(pad.x, pad.y, 4.2, 0, 6.2832); ctx.stroke(); }
        let dist = ((t * tr.s + tr.p) % 1) * tr.tot;
        for (let i = 0; i < tr.lens.length; i++) {
          if (dist <= tr.lens[i] || i === tr.lens.length - 1) {
            const f = tr.lens[i] > 0 ? clamp(dist / tr.lens[i], 0, 1) : 0;
            const px = tr.pts[i].x + (tr.pts[i + 1].x - tr.pts[i].x) * f, py = tr.pts[i].y + (tr.pts[i + 1].y - tr.pts[i].y) * f;
            ctx.globalAlpha = 0.85; ctx.drawImage(pg, px - 14, py - 14, 28, 28); dot(px, py, 2.4, '#fff'); ctx.globalAlpha = 1; break;
          }
          dist -= tr.lens[i];
        }
      }
    } else if (anim === 'roblox_obby_studs') {
      paintBase(ctx, w, h, '#10182b', '#1b2640');
      const cols = [acc, [96, 165, 250], [52, 211, 153], [244, 114, 182]];
      for (const b of data) {
        const y = b.y + Math.sin(t * 1.1 + b.p) * b.am, s = b.s, hh = b.h, rgb = cols[b.t], dy = s * 0.52;
        const face = (pts, col) => { ctx.fillStyle = col; ctx.beginPath(); pts.forEach(([px, py], i) => (i ? ctx.lineTo(px, py) : ctx.moveTo(px, py))); ctx.closePath(); ctx.fill(); };
        face([[b.x, y - dy], [b.x + s, y], [b.x, y + dy], [b.x - s, y]], rgba(mixRgb(rgb, [255, 255, 255], 0.16), 0.85));
        face([[b.x - s, y], [b.x, y + dy], [b.x, y + dy + hh], [b.x - s, y + hh]], rgba(mixRgb(rgb, [0, 0, 0], 0.25), 0.86));
        face([[b.x + s, y], [b.x, y + dy], [b.x, y + dy + hh], [b.x + s, y + hh]], rgba(mixRgb(rgb, [0, 0, 0], 0.45), 0.88));
        [[0, -dy * 0.48], [s * 0.48, 0], [-s * 0.48, 0], [0, dy * 0.48]].forEach(([ox, oy]) => {
          ctx.fillStyle = rgba(mixRgb(rgb, [0, 0, 0], 0.2), 0.72); ctx.beginPath(); ctx.ellipse(b.x + ox, y + oy + 1, s * 0.18, s * 0.095, 0, 0, 6.2832); ctx.fill();
          ctx.fillStyle = rgba(mixRgb(rgb, [255, 255, 255], 0.42), 0.9); ctx.beginPath(); ctx.ellipse(b.x + ox, y + oy - 2, s * 0.16, s * 0.085, 0, 0, 6.2832); ctx.fill();
        });
      }
    } else if (anim === 'custom_sprites') {
      paintBase(ctx, w, h, pal.bg, pal.bg2);
      const sg = getGlowStamp('sp', acc2), ready = spriteImages.filter((im) => im.complete && im.naturalWidth > 0);
      for (const p of data) {
        const x = wrap(p.x + p.vx * t, w + 100) - 50, y = p.y + Math.sin(t * 1.2 + p.p) * p.am;
        ctx.globalAlpha = 0.22; ctx.drawImage(sg, x - p.s * 0.9, y - p.s * 0.9, p.s * 1.8, p.s * 1.8);
        ctx.save(); ctx.translate(x, y); ctx.rotate(p.ti + Math.sin(t * 0.9 + p.p) * 0.08); ctx.globalAlpha = 0.92;
        if (ready.length) { const im = ready[p.i % ready.length], ar = im.naturalWidth / Math.max(1, im.naturalHeight); const dw = ar >= 1 ? p.s : p.s * ar, dh = ar >= 1 ? p.s / ar : p.s; ctx.drawImage(im, -dw / 2, -dh / 2, dw, dh); }
        else drawStickerVector(ctx, p.i, p.s);
        ctx.restore();
      }
      ctx.globalAlpha = 1;
    }
  }

  function animLoop(ts) {
    animRafId = null;
    if (!shouldAnimateCanvas()) return;
    if (!animLastFrameTs) animLastFrameTs = ts;
    const elapsed = ts - animLastFrameTs;
    if (elapsed >= ANIM_FRAME_MS) { animLastFrameTs = ts; animSimTime += Math.min(0.1, elapsed / 1000) * activeAnimCfg.speed; renderAnimFrame(animSimTime); }
    animRafId = requestAnimationFrame(animLoop);
  }

  function syncAnimLoopState(opts = {}) {
    const video = byId('app-bg-video');
    if (video) { if (shouldRunVideo()) video.play().catch(() => {}); else video.pause(); }
    if (shouldAnimateCanvas()) {
      if (opts.forceFrame) renderAnimFrame(animSimTime);
      if (animRafId === null) { animLastFrameTs = 0; animRafId = requestAnimationFrame(animLoop); }
    } else {
      if (animRafId !== null) { cancelAnimationFrame(animRafId); animRafId = null; }
      if (opts.forceFrame || activeAnimCfg.anim === 'none') renderAnimFrame(animSimTime);
    }
  }

  function syncMotionButton() {
    const btn = byId('btn-toggle-anim-motion');
    if (btn) { btn.textContent = motionPaused ? 'Play Motion' : 'Pause Motion'; btn.removeAttribute('aria-pressed'); }
    document.documentElement.dataset.motionPaused = String(motionPaused);
  }

  function syncAccentSwatches(accentHex, autoAccent) {
    const norm = normalizeHex(accentHex);
    document.querySelectorAll('#ui-accent-swatches .accent-swatch').forEach((btn) => {
      const on = !autoAccent && normalizeHex(btn.dataset.accent, '') === norm;
      btn.classList.toggle('active', on); btn.setAttribute('aria-pressed', String(on));
    });
  }

  function setAnimCategoryFilter(cat, autoSelectFirst = false) {
    activeAnimCat = cat || 'all';
    document.querySelectorAll('#anim-cat-pills .anim-pill').forEach((p) => {
      const on = p.dataset.animCat === activeAnimCat; p.classList.toggle('active', on); p.setAttribute('aria-pressed', String(on));
    });
    const sel = byId('cfg-ui-anim-bg');
    if (sel) Array.from(sel.options).forEach((opt) => {
      const show = opt.value === 'none' || activeAnimCat === 'all' || (opt.dataset.cat || ANIM_CAT_MAP.get(opt.value) || '') === activeAnimCat;
      opt.hidden = !show; opt.disabled = !show;
    });
    if (autoSelectFirst && activeAnimCat !== 'all') {
      const first = ANIM_LIST.find((a) => a.cat === activeAnimCat);
      if (first) { if (sel) sel.value = first.id; applyAppearance(readAppearanceFromDOM()); setDirtyFlag('settings', true); scheduleAutoSaveConfig('settings'); }
    }
  }

  function readAppearanceFromDOM() {
    const p = currentConfig.ui || {}, th = byId('cfg-ui-theme')?.value ?? p.theme_preset, an = byId('cfg-ui-anim-bg')?.value ?? p.animated_background, fv = byId('cfg-ui-font-vibe')?.value ?? p.font_vibe;
    const sw = (id, fb) => { const el = byId(id); return el ? Boolean(el.checked) : fb !== false; };
    return {
      theme_preset: THEME_SET.has(th) ? th : 'obsidian_amber',
      animated_background: ANIM_SET.has(an) ? an : 'none',
      bg_dim_opacity: Number(clamp(byId('cfg-ui-bg-dim')?.value ?? p.bg_dim_opacity ?? 0.85, 0.2, 0.98).toFixed(2)),
      custom_accent: normalizeHex(byId('cfg-ui-custom-accent')?.value ?? p.custom_accent),
      auto_theme_accent: sw('cfg-ui-auto-accent', p.auto_theme_accent),
      font_vibe: FONT_VIBE_SET.has(fv) ? fv : 'clean_sans',
      anim_speed: Number(clamp(byId('cfg-ui-anim-speed')?.value ?? p.anim_speed ?? 1, 0.25, 3).toFixed(2)),
      anim_intensity: Number(clamp(byId('cfg-ui-anim-intensity')?.value ?? p.anim_intensity ?? 1, 0.25, 2).toFixed(2)),
      card_opacity: Number(clamp(byId('cfg-ui-card-opacity')?.value ?? p.card_opacity ?? 0.88, 0.45, 1).toFixed(2)),
      translucent_cards: sw('cfg-ui-translucent-cards', p.translucent_cards),
      glow_effects: sw('cfg-ui-glow-effects', p.glow_effects),
      eco_pause_on_focus: sw('cfg-ui-eco-pause', p.eco_pause_on_focus),
    };
  }

  function applyAppearance(uiCfg) {
    const ui = uiCfg || currentConfig.ui || {};
    const theme = THEME_SET.has(ui.theme_preset) ? ui.theme_preset : 'obsidian_amber';
    const anim = ANIM_SET.has(ui.animated_background) ? ui.animated_background : 'none';
    const customAccent = normalizeHex(ui.custom_accent), autoAccent = ui.auto_theme_accent !== false;
    const speed = clamp(ui.anim_speed ?? 1, 0.25, 3), intensity = clamp(ui.anim_intensity ?? 1, 0.25, 2);
    const root = document.documentElement;
    root.dataset.theme = theme; root.dataset.fontVibe = FONT_VIBE_SET.has(ui.font_vibe) ? ui.font_vibe : 'clean_sans';
    root.dataset.customAccent = String(!autoAccent); root.dataset.translucentCards = String(ui.translucent_cards !== false);
    root.dataset.glowEffects = String(ui.glow_effects !== false); root.dataset.motionPaused = String(motionPaused);
    root.style.setProperty('--custom-accent', customAccent);
    root.style.setProperty('--bg-dim', clamp(ui.bg_dim_opacity ?? 0.85, 0.2, 0.98).toFixed(2));
    root.style.setProperty('--card-opacity', clamp(ui.card_opacity ?? 0.88, 0.45, 1).toFixed(2));
    const bg = byId('app-bg-layer'); if (bg) bg.dataset.anim = anim;
    const nextPal = buildPalette(theme, autoAccent, customAccent);
    if (nextPal.key !== activePalette.key) { activePalette = nextPal; stampCache.clear(); }
    if (activeAnimCfg.anim !== anim) animSeedKey = '';
    activeAnimCfg = { theme, anim, speed, intensity, autoAccent, customAccent, ecoPause: ui.eco_pause_on_focus !== false };
    syncAccentSwatches(customAccent, autoAccent); syncMotionButton(); syncAnimLoopState({ forceFrame: true });
  }

  function dataUriToBlob(dataUri) {
    if (typeof dataUri !== 'string' || !dataUri.startsWith('data:')) return null;
    const idx = dataUri.indexOf(';base64,'); if (idx <= 5) return null;
    const mime = dataUri.slice(5, idx).trim().toLowerCase(); if (!mime || mime === 'image/svg+xml') return null;
    const bin = atob(dataUri.slice(idx + 8)), bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new Blob([bytes], { type: mime });
  }
  const readFileAsDataURI = (file) => new Promise((res, rej) => { const r = new FileReader(); r.onerror = () => rej(new Error('Could not read file.')); r.onload = () => res(String(r.result || '')); r.readAsDataURL(file); });
  const revokeBgBlobUrl = () => { if (activeBgBlobUrl) { URL.revokeObjectURL(activeBgBlobUrl); activeBgBlobUrl = ''; } };
  const revokeSpriteBlobUrls = () => { activeSpriteBlobUrls.forEach((u) => URL.revokeObjectURL(u)); activeSpriteBlobUrls = []; spriteImages = []; };

  function applyBackgroundMedia(dataUri) {
    const bg = byId('app-bg-layer'), img = byId('app-bg-img'), video = byId('app-bg-video');
    if (bg) bg.style.backgroundImage = '';
    revokeBgBlobUrl();
    if (img) { img.removeAttribute('src'); img.hidden = true; }
    if (video) { video.pause(); video.removeAttribute('src'); video.load(); video.hidden = true; }
    currentMediaKind = 'none';
    if (typeof dataUri === 'string' && dataUri.startsWith('data:')) {
      const blob = dataUriToBlob(dataUri);
      if (blob && BG_ALLOWED_IMG_MIMES.has(blob.type) && img) { activeBgBlobUrl = URL.createObjectURL(blob); img.src = activeBgBlobUrl; img.hidden = false; currentMediaKind = 'image'; }
      else if (blob && BG_ALLOWED_VID_MIMES.has(blob.type) && video) { activeBgBlobUrl = URL.createObjectURL(blob); video.muted = true; video.loop = true; video.playsInline = true; video.src = activeBgBlobUrl; video.hidden = false; currentMediaKind = 'video'; }
    }
    if (bg) bg.dataset.hasImg = String(currentMediaKind !== 'none');
    syncAnimLoopState({ forceFrame: true });
  }

  async function fetchBackgroundImage() {
    try { const res = await apiFetch('/api/ui/background', { method: 'GET' }); applyBackgroundMedia(res && typeof res.data_uri === 'string' ? res.data_uri : ''); } catch { /* ignore */ }
  }

  function applySprites(list) {
    revokeSpriteBlobUrls();
    (Array.isArray(list) ? list.slice(0, SPRITE_MAX_COUNT) : []).forEach((uri) => {
      const blob = dataUriToBlob(uri); if (!blob || !BG_ALLOWED_IMG_MIMES.has(blob.type)) return;
      const url = URL.createObjectURL(blob); activeSpriteBlobUrls.push(url);
      const im = new Image(); im.onload = () => { if (activeAnimCfg.anim === 'custom_sprites') renderAnimFrame(animSimTime); };
      im.src = url; spriteImages.push(im);
    });
    if (activeAnimCfg.anim === 'custom_sprites') renderAnimFrame(animSimTime);
  }

  async function fetchSprites() {
    try {
      const res = await apiFetch('/api/ui/sprites', { method: 'GET' }), list = res && Array.isArray(res.sprites) ? res.sprites : [];
      applySprites(list);
      if (list.length) setText('ui-sprite-feedback', `${list.length} custom sprite${list.length === 1 ? '' : 's'} loaded.`);
    } catch { /* ignore */ }
  }

  function detectMediaMime(file) {
    const raw = String(file?.type || '').toLowerCase(), n = String(file?.name || '').toLowerCase();
    if (raw === 'image/svg+xml' || n.endsWith('.svg')) return 'image/svg+xml';
    if (raw) return raw;
    const ext = [['.gif', 'image/gif'], ['.webp', 'image/webp'], ['.png', 'image/png'], ['.jpg', 'image/jpeg'], ['.jpeg', 'image/jpeg'], ['.webm', 'video/webm'], ['.mp4', 'video/mp4']].find(([e]) => n.endsWith(e));
    return ext ? ext[1] : '';
  }

  function resizeImageToDataURI(file) {
    return new Promise((resolve, reject) => {
      readFileAsDataURI(file).then((src) => {
        const img = new Image();
        img.onerror = () => reject(new Error('Unsupported image format.'));
        img.onload = () => {
          const sc = Math.min(1, 1600 / Math.max(img.naturalWidth || img.width || 1, img.naturalHeight || img.height || 1));
          const c = document.createElement('canvas'); c.width = Math.max(1, Math.round((img.naturalWidth || 1) * sc)); c.height = Math.max(1, Math.round((img.naturalHeight || 1) * sc));
          const ctx = c.getContext('2d'); if (!ctx) { reject(new Error('Canvas unavailable.')); return; }
          ctx.drawImage(img, 0, 0, c.width, c.height);
          let uri = ''; for (const q of [0.86, 0.78, 0.68, 0.56, 0.44]) { uri = c.toDataURL('image/jpeg', q); if (uri.length <= 920000) break; }
          resolve(uri);
        };
        img.src = src;
      }, reject);
    });
  }

  async function handleBackgroundUpload(file) {
    if (!file) return;
    const mime = detectMediaMime(file);
    if (mime === 'image/svg+xml' || (!BG_ALLOWED_IMG_MIMES.has(mime) && !BG_ALLOWED_VID_MIMES.has(mime))) { setText('ui-bg-feedback', 'Unsupported format. Use GIF, WebP, PNG, JPG, WebM, or MP4 (SVG blocked).'); return; }
    if (!file.size || file.size > BG_MAX_BYTES) { setText('ui-bg-feedback', 'Error: File must be between 1 byte and 8 MB.'); return; }
    const raw = mime === 'image/gif' || mime === 'image/webp' || BG_ALLOWED_VID_MIMES.has(mime) || file.size <= 400 * 1024;
    setText('ui-bg-feedback', raw ? 'Saving media…' : 'Optimizing image…');
    try {
      const dataUri = raw ? await readFileAsDataURI(file) : await resizeImageToDataURI(file);
      await apiFetch('/api/ui/background', { method: 'POST', body: JSON.stringify({ data_uri: dataUri }) });
      applyBackgroundMedia(dataUri);
      setText('ui-bg-feedback', `Saved ${BG_ALLOWED_VID_MIMES.has(mime) ? 'video loop' : mime === 'image/gif' ? 'animated GIF' : mime === 'image/webp' ? 'WebP' : 'image'} (${Math.round(file.size / 1024)} KB)`);
    } catch (err) { setText('ui-bg-feedback', `Error: ${err.message}`); }
  }

  async function handleSpriteUpload(fileList) {
    const files = Array.from(fileList || []); if (!files.length) return;
    if (files.length > SPRITE_MAX_COUNT) { setText('ui-sprite-feedback', `Error: Choose up to ${SPRITE_MAX_COUNT} sprite files.`); return; }
    for (const f of files) {
      const mime = detectMediaMime(f);
      if (mime === 'image/svg+xml' || !BG_ALLOWED_IMG_MIMES.has(mime)) { setText('ui-sprite-feedback', 'Unsupported sprite format. Use PNG, GIF, WebP, or JPG (SVG blocked).'); return; }
      if (!f.size || f.size > SPRITE_MAX_BYTES) { setText('ui-sprite-feedback', `Error: "${f.name}" exceeds 512 KB limit.`); return; }
    }
    setText('ui-sprite-feedback', 'Saving sprites…');
    try {
      const sprites = await Promise.all(files.map(readFileAsDataURI));
      await apiFetch('/api/ui/sprites', { method: 'POST', body: JSON.stringify({ sprites }) });
      applySprites(sprites);
      if (activeAnimCat !== 'all' && activeAnimCat !== 'roblox') setAnimCategoryFilter('roblox', false);
      const sel = byId('cfg-ui-anim-bg'); if (sel) sel.value = 'custom_sprites';
      applyAppearance(readAppearanceFromDOM()); setDirtyFlag('settings', true);
      setText('ui-sprite-feedback', `Loaded ${sprites.length} sprite${sprites.length === 1 ? '' : 's'}. Save to config.json to keep preset.`);
    } catch (err) { setText('ui-sprite-feedback', `Error: ${err.message}`); }
  }

  function populateConfigForms(cfg) {
    const ver = cfg.app.version || APP_VERSION;
    setText('app-version', ver);
    setText('footer-version', ver);
    setText('upd-current-ver', ver);
    document.documentElement.dataset.compact = String(cfg.app.compact_mode !== false);
    applyAppearance(cfg.ui);
    syncHotkeyBadges();

    // 8 Quick Master Switches on Dashboard
    const auto = cfg.automation || {};
    setSwitchChecked(byId('dash-sw-ai-gather'), (auto.pattern || 'ai_gather') === 'ai_gather' && auto.seek_detected_tokens !== false);
    setSwitchChecked(byId('quick-overlay-switch'), cfg.vision.overlay_enabled);
    setSwitchChecked(byId('dash-sw-dipper'), auto.mouse_hold_gather !== false);
    setSwitchChecked(byId('dash-sw-sprinkler'), auto.auto_sprinkler !== false);
    setSwitchChecked(byId('dash-sw-drift'), auto.drift_compensation !== false);
    setSwitchChecked(byId('dash-sw-haste'), auto.haste_compensation !== false);
    setSwitchChecked(byId('dash-sw-convert'), auto.auto_convert_bag !== false);
    setSwitchChecked(byId('quick-focus-pause-switch'), cfg.safety.pause_on_focus_loss);
    setText('buff-active-preset', cfg.presets.active || 'blue_pine_meta');

    if (!visionDirty) {
      const confSlider = byId('vis-conf-slider');
      const iouSlider = byId('vis-iou-slider');
      const opacSlider = byId('vis-opacity-slider');
      if (confSlider) {
        confSlider.value = String(clamp(cfg.vision.confidence_threshold, 0.05, 0.95));
        setText('vis-conf-val', Number(confSlider.value).toFixed(2));
        setRangeProgress(confSlider);
      }
      if (iouSlider) {
        iouSlider.value = String(clamp(cfg.vision.iou_threshold, 0.10, 0.90));
        setText('vis-iou-val', Number(iouSlider.value).toFixed(2));
        setRangeProgress(iouSlider);
      }
      if (opacSlider) {
        opacSlider.value = String(clamp(cfg.vision.overlay_opacity, 0.10, 1.00));
        setText('vis-opacity-val', Number(opacSlider.value).toFixed(2));
        setRangeProgress(opacSlider);
      }
      const fpsEl = byId('vis-target-fps');
      if (fpsEl) fpsEl.value = String(cfg.vision.target_fps ?? 30);
      const srcEl = byId('vis-capture-source');
      if (srcEl) srcEl.value = cfg.vision.capture_source || 'roblox';
      const modeEl = byId('vis-capture-mode');
      if (modeEl) modeEl.value = cfg.vision.capture_mode || 'auto';
      const mdlEl = byId('vis-model-path');
      if (mdlEl) mdlEl.value = cfg.vision.model_path || 'models/yolov8n_bss.onnx';
      setSwitchChecked(byId('vis-hybrid-switch'), cfg.vision.hybrid_cv_fallback);
      setSwitchChecked(byId('vis-hud-cal-switch'), cfg.vision.hud_calibration_overlay !== false);
      setSwitchChecked(byId('vis-overlay-switch'), cfg.vision.overlay_enabled);
      setSwitchChecked(byId('vis-live-preview-switch'), cfg.vision.live_preview_enabled !== false);
    }

    if (!gatherDirty) {
      syncHiveCards(auto.hive_color || 'blue');
      renderPresetSelector();
      const fieldSel = byId('gather-field');
      if (fieldSel) populateSelectOptions(fieldSel, BSS_FIELDS, auto.field || 'Pine Tree');
      const beeSlider = byId('gather-bee-count');
      if (beeSlider) {
        beeSlider.value = String(clamp(auto.bee_count ?? 45, 0, 50));
        setText('gather-bee-count-val', beeSlider.value);
        setRangeProgress(beeSlider);
      }
      const patEl = byId('gather-pattern');
      if (patEl) patEl.value = auto.pattern || 'ai_gather';
      const pwEl = byId('gather-pattern-width');
      if (pwEl) pwEl.value = String(auto.pattern_width ?? 5);
      const msEl = byId('gather-move-speed');
      if (msEl) msEl.value = String(auto.move_speed ?? 28.0);
      const hsEl = byId('gather-hive-slot');
      if (hsEl) hsEl.value = String(clamp(auto.hive_slot ?? 1, 1, 6));
      const rmEl = byId('gather-return-mode');
      if (rmEl) rmEl.value = auto.convert_return_mode === 'walk' ? 'walk' : 'cannon';
      const gmEl = byId('gather-mins');
      const gSecs = auto.gather_secs ?? (auto.gather_mins ? auto.gather_mins * 60 : 5);
      if (gmEl) gmEl.value = String(clamp(gSecs, 1, 86400));
      setSwitchChecked(byId('gather-haste-comp'), auto.haste_compensation);
      setSwitchChecked(byId('cfg-mouse-gather'), auto.mouse_hold_gather);
      setSwitchChecked(byId('cfg-seek-tokens'), auto.seek_detected_tokens);

      setSwitchChecked(byId('ai-eco-mode'), auto.eco_mode);
      setSwitchChecked(byId('ai-loot-mode'), auto.loot_mode);
      setSwitchChecked(byId('ai-duped-priority'), auto.duped_token_priority !== false);
      setSwitchChecked(byId('ai-precise-hold'), auto.precise_target_hold !== false);
      setSwitchChecked(byId('ai-bubble-mark-chain'), auto.bubble_mark_chain !== false);
      setSwitchChecked(byId('ai-hazard-dodge'), auto.hazard_dodge !== false);
      setSwitchChecked(byId('ai-auto-sprinkler'), auto.auto_sprinkler !== false);
      setSwitchChecked(byId('ai-drift-comp'), auto.drift_compensation !== false);
      setSwitchChecked(byId('ai-auto-convert'), auto.auto_convert_bag !== false);

      const spEl = byId('ai-sprinkler-slot');
      if (spEl) spEl.value = String(clamp(auto.sprinkler_slot ?? 1, 1, 7));
      const stEl = byId('ai-sprinkler-type');
      if (stEl) stEl.value = ['auto', 'supreme', 'diamond', 'golden', 'silver', 'basic'].includes(auto.sprinkler_type) ? auto.sprinkler_type : 'auto';
      const lcmEl = byId('cfg-left-click-mode');
      if (lcmEl) lcmEl.value = ['hold_reengage', 'rapid_click', 'off'].includes(auto.left_click_mode) ? auto.left_click_mode : 'hold_reengage';
      const ancEl = byId('ai-field-anchor');
      if (ancEl) ancEl.value = auto.field_anchor || 'center';
      const drEl = byId('ai-max-drift');
      if (drEl) drEl.value = String(clamp(auto.max_drift_studs ?? 18, 4, 60));
      const bpEl = byId('ai-backpack-pct');
      if (bpEl) bpEl.value = String(clamp(auto.backpack_convert_pct ?? 95, 50, 100));

      const prioEl = byId('cfg-target-priority');
      if (prioEl) prioEl.value = (auto.target_priority || []).join(', ');
      const dslEl = byId('gather-pattern-dsl');
      if (dslEl) dslEl.value = auto.custom_pattern_dsl || '';

      buildTokenCategoriesGrid();
      buildHotbarToysGrid();

      const tools = cfg.gameplay.tools || {};
      setSwitchChecked(byId('tool-jelly-enabled'), tools.auto_jelly_enabled);
      const jTarget = byId('tool-jelly-target');
      if (jTarget) jTarget.value = tools.auto_jelly_target || 'Mythic';
      setSwitchChecked(byId('tool-jelly-pause-combo'), tools.auto_jelly_pause_on_combo);
      setSwitchChecked(byId('tool-feed-enabled'), tools.auto_feed_enabled);
      const fTreat = byId('tool-feed-treat');
      if (fTreat) fTreat.value = tools.auto_feed_treat || 'Treat';
      const fAmt = byId('tool-feed-amount');
      if (fAmt) fAmt.value = String(tools.auto_feed_amount ?? 50);
      setSwitchChecked(byId('tool-feed-grid-view'), tools.auto_feed_grid_view);
      setSwitchChecked(byId('tool-buy-treats-enabled'), Boolean(tools.auto_buy_treats_enabled));
      const btAmt = byId('tool-buy-treats-amount');
      if (btAmt) btAmt.value = String(tools.auto_buy_treats_amount ?? 1000);
      setSwitchChecked(byId('tool-buy-treats-walk'), tools.auto_buy_treats_walk !== false);
      setSwitchChecked(byId('tool-buy-treats-feed'), Boolean(tools.auto_buy_treats_feed_after));
      setSwitchChecked(byId('tool-mm-enabled'), tools.memory_match_enabled);
      setText('route-cost-readout', `Hive → ${auto.field || 'Pine Tree'}`);
    }

    if (!timersDirty) {
      buildPriorityList();
      const pl = cfg.gameplay.planters || {};
      setSwitchChecked(byId('planters-enabled'), pl.enabled);
      const maxSlotsEl = byId('planters-max-slots');
      if (maxSlotsEl) maxSlotsEl.value = String(clamp(pl.max_slots ?? 3, 1, 3));
      const lootEl = byId('planters-loot-mode');
      if (lootEl) lootEl.value = pl.loot_mode || 'full_grown';
      const nectarEl = byId('planters-nectar-priority');
      if (nectarEl) nectarEl.value = (pl.nectar_priority || NECTAR_TYPES).join(', ');
      setSwitchChecked(byId('planters-allow-paper'), pl.allow_paper);
      setSwitchChecked(byId('planters-allow-ticket'), pl.allow_ticket);
      buildPlantersTable(latestStatus?.gameplay?.planters?.slots);

      const q = cfg.gameplay.quests || {};
      setSwitchChecked(byId('quests-enabled'), q.enabled);
      setSwitchChecked(byId('quests-strict-100'), q.strict_100_percent);
      setSwitchChecked(byId('quests-sticker-guard'), q.pause_on_sticker_prompt);
      buildQuestGiversGrid();

      const bm = cfg.gameplay.beesmas || {};
      setSwitchChecked(byId('beesmas-enabled'), bm.enabled);
      const ml = byId('beesmas-menu-layout');
      if (ml) ml.value = bm.menu_layout_mode || 'auto';
      const ss = byId('beesmas-shaker-slot');
      if (ss) ss.value = String(clamp(bm.shaker_slot ?? 2, 1, 7));
      setSwitchChecked(byId('beesmas-pinned-hud'), bm.pinned_quests_hud);
      setSwitchChecked(byId('beesmas-blooms'), bm.blooms_enabled);
      setSwitchChecked(byId('beesmas-shaker'), bm.auto_bloom_shaker);
      buildStationsTable();

      const dp = cfg.gameplay.dispensers || {};
      setSwitchChecked(byId('disp-enabled'), dp.enabled);
      setSwitchChecked(byId('disp-bug-runs'), dp.bug_runs);
      buildDispensersGrid();
    }

    if (!settingsDirty) {
      document.querySelectorAll('.keybind-btn[data-keybind]').forEach((btn) => {
        const k = btn.dataset.keybind;
        if (!capturingKey || capturingKey.key !== k) btn.textContent = cfg.keybinds[k] || '';
      });
      setSwitchChecked(byId('hdr-always-on-top'), Boolean(cfg.app.always_on_top));
      setSwitchChecked(byId('cfg-always-on-top'), Boolean(cfg.app.always_on_top));
      setSwitchChecked(byId('cfg-compact-mode'), cfg.app.compact_mode !== false);
      setSwitchChecked(byId('cfg-minimize-on-start'), cfg.app.minimize_on_start !== false);
      setSwitchChecked(byId('cfg-pause-focus'), cfg.safety.pause_on_focus_loss);
      renderKeybindConflicts();
      setSwitchChecked(byId('cfg-auto-resume'), cfg.safety.auto_resume_on_focus);
      setSwitchChecked(byId('cfg-release-pause'), cfg.safety.release_inputs_on_pause);
      setSwitchChecked(byId('cfg-current-session-only'), cfg.safety.current_session_only);
      setSwitchChecked(byId('cfg-shift-lock-guard'), cfg.safety.shift_lock_guard);
      setSwitchChecked(byId('cfg-close-menus'), cfg.safety.close_menus_before_travel);
      setSwitchChecked(byId('cfg-open-gui'), cfg.app.open_gui_on_start);

      const wwEl = byId('cfg-win-width');
      if (wwEl) wwEl.value = String(clamp(cfg.app.window_width ?? 720, 520, 2560));
      const whEl = byId('cfg-win-height');
      if (whEl) whEl.value = String(clamp(cfg.app.window_height ?? 500, 380, 1600));
      const dgEl = byId('cfg-disconnect-grace');
      if (dgEl) dgEl.value = String(clamp(cfg.safety.disconnect_grace_sec ?? 90, 15, 600));
      const titlesEl = byId('cfg-win-titles');
      if (titlesEl) titlesEl.value = (cfg.safety.roblox_window_titles || []).join(', ');
      const procsEl = byId('cfg-proc-names');
      if (procsEl) procsEl.value = (cfg.safety.roblox_process_names || []).join(', ');
      const hostEl = byId('cfg-app-host');
      if (hostEl) hostEl.value = cfg.app.host || '127.0.0.1';
      const portEl = byId('cfg-app-port');
      if (portEl) portEl.value = String(cfg.app.port || 8787);

      const chEl = byId('cfg-update-channel');
      if (chEl) chEl.value = cfg.updates.channel || 'alpha';
      setSwitchChecked(byId('cfg-update-startup'), cfg.updates.check_on_startup !== false);
      setSwitchChecked(byId('cfg-auto-wiki-sync'), Boolean(cfg.updates.auto_wiki_sync));

      const ui = cfg.ui || {};
      const thEl = byId('cfg-ui-theme');
      if (thEl) thEl.value = THEME_SET.has(ui.theme_preset) ? ui.theme_preset : 'obsidian_amber';
      const fvEl = byId('cfg-ui-font-vibe');
      if (fvEl) fvEl.value = FONT_VIBE_SET.has(ui.font_vibe) ? ui.font_vibe : 'clean_sans';
      const animVal = ANIM_SET.has(ui.animated_background) ? ui.animated_background : 'none';
      if (activeAnimCat !== 'all' && animVal !== 'none' && ANIM_CAT_MAP.get(animVal) !== activeAnimCat) {
        setAnimCategoryFilter('all', false);
      }
      const anEl = byId('cfg-ui-anim-bg');
      if (anEl) anEl.value = animVal;
      const setSliderUI = (id, valId, raw, lo, hi, fmt) => {
        const el = byId(id);
        if (!el) return;
        const v = clamp(raw, lo, hi);
        el.value = v.toFixed(2);
        setText(valId, fmt(v));
        setRangeProgress(el);
      };
      setSliderUI('cfg-ui-bg-dim', 'cfg-ui-bg-dim-val', ui.bg_dim_opacity ?? 0.85, 0.20, 0.98, (v) => v.toFixed(2));
      setSliderUI('cfg-ui-anim-speed', 'cfg-ui-anim-speed-val', ui.anim_speed ?? 1.0, 0.25, 3.00, (v) => `${v.toFixed(2)}×`);
      setSliderUI('cfg-ui-anim-intensity', 'cfg-ui-anim-intensity-val', ui.anim_intensity ?? 1.0, 0.25, 2.00, (v) => `${Math.round(v * 100)}%`);
      setSliderUI('cfg-ui-card-opacity', 'cfg-ui-card-opacity-val', ui.card_opacity ?? 0.88, 0.45, 1.00, (v) => v.toFixed(2));
      const caVal = normalizeHex(ui.custom_accent, '#f59e0b');
      const caEl = byId('cfg-ui-custom-accent');
      if (caEl) caEl.value = caVal;
      setSwitchChecked(byId('cfg-ui-auto-accent'), ui.auto_theme_accent !== false);
      setSwitchChecked(byId('cfg-ui-translucent-cards'), ui.translucent_cards !== false);
      setSwitchChecked(byId('cfg-ui-glow-effects'), ui.glow_effects !== false);
      setSwitchChecked(byId('cfg-ui-eco-pause'), ui.eco_pause_on_focus !== false);
      syncAccentSwatches(caVal, ui.auto_theme_accent !== false);

      const rd = cfg.remote_dashboard || {};
      setSwitchChecked(byId('remote-dash-enabled'), Boolean(rd.enabled));
      const rdbEl = byId('remote-dash-bind');
      if (rdbEl) rdbEl.value = rd.bind_host === '0.0.0.0' ? '0.0.0.0' : '127.0.0.1';
      const rdpEl = byId('remote-dash-port');
      if (rdpEl) rdpEl.value = String(clamp(rd.port ?? 8790, 1024, 65535));

      buildRegionsTable();
    }
  }

  function parseList(str) {
    return String(str || '').split(',').map((s) => s.trim()).filter(Boolean);
  }

  function readRegionsFromDOM() {
    const out = deepClone(currentConfig.screen_regions || {});
    document.querySelectorAll('#regions-tbody tr[data-region-key]').forEach((tr) => {
      const key = tr.dataset.regionKey;
      const existing = out[key] || { label: key, enabled: true, x: 0, y: 0, w: 1, h: 1 };
      out[key] = {
        label: existing.label || key,
        enabled: Boolean(tr.querySelector('[data-field="enabled"]')?.checked),
        x: clamp(tr.querySelector('[data-field="x"]')?.value ?? 0, 0, 1),
        y: clamp(tr.querySelector('[data-field="y"]')?.value ?? 0, 0, 1),
        w: clamp(tr.querySelector('[data-field="w"]')?.value ?? 1, 0, 1),
        h: clamp(tr.querySelector('[data-field="h"]')?.value ?? 1, 0, 1),
      };
    });
    return out;
  }

  function collectFullConfig() {
    const cfg = deepClone(currentConfig);
    // Vision
    cfg.vision.confidence_threshold = Number(clamp(byId('vis-conf-slider')?.value ?? 0.4, 0.05, 0.95).toFixed(2));
    cfg.vision.iou_threshold = Number(clamp(byId('vis-iou-slider')?.value ?? 0.45, 0.1, 0.9).toFixed(2));
    cfg.vision.target_fps = Math.round(clamp(byId('vis-target-fps')?.value ?? 30, 1, 120));
    cfg.vision.model_path = (byId('vis-model-path')?.value || 'models/yolov8n_bss.onnx').trim();
    cfg.vision.capture_source = byId('vis-capture-source')?.value || 'roblox';
    cfg.vision.capture_mode = byId('vis-capture-mode')?.value || 'auto';
    cfg.vision.hybrid_cv_fallback = Boolean(byId('vis-hybrid-switch')?.checked);
    cfg.vision.hud_calibration_overlay = Boolean(byId('vis-hud-cal-switch')?.checked);
    cfg.vision.overlay_enabled = Boolean(byId('vis-overlay-switch')?.checked);
    cfg.vision.live_preview_enabled = Boolean(byId('vis-live-preview-switch')?.checked);
    cfg.vision.overlay_opacity = Number(clamp(byId('vis-opacity-slider')?.value ?? 0.88, 0.1, 1.0).toFixed(2));

    // Gather & Automation & Tools
    cfg.automation.field = byId('gather-field')?.value || 'Pine Tree';
    cfg.automation.bee_count = Math.round(clamp(byId('gather-bee-count')?.value ?? 45, 0, 50));
    cfg.automation.pattern = byId('gather-pattern')?.value || 'ai_gather';
    cfg.automation.pattern_width = Math.round(clamp(byId('gather-pattern-width')?.value ?? 5, 1, 20));
    cfg.automation.move_speed = clamp(byId('gather-move-speed')?.value ?? 28.0, 1, 100);
    cfg.automation.hive_slot = Math.round(clamp(byId('gather-hive-slot')?.value ?? 1, 1, 6));
    cfg.automation.convert_return_mode = byId('gather-return-mode')?.value === 'walk' ? 'walk' : 'cannon';
    cfg.automation.gather_secs = Math.round(clamp(byId('gather-mins')?.value ?? 5, 1, 86400));
    delete cfg.automation.gather_mins;
    cfg.automation.haste_compensation = Boolean(byId('gather-haste-comp')?.checked);
    cfg.automation.mouse_hold_gather = Boolean(byId('cfg-mouse-gather')?.checked);
    cfg.automation.left_click_mode = byId('cfg-left-click-mode')?.value || 'hold_reengage';
    cfg.automation.seek_detected_tokens = Boolean(byId('cfg-seek-tokens')?.checked);
    cfg.automation.eco_mode = Boolean(byId('ai-eco-mode')?.checked);
    cfg.automation.loot_mode = Boolean(byId('ai-loot-mode')?.checked);
    cfg.automation.duped_token_priority = Boolean(byId('ai-duped-priority')?.checked);
    cfg.automation.precise_target_hold = Boolean(byId('ai-precise-hold')?.checked);
    cfg.automation.bubble_mark_chain = Boolean(byId('ai-bubble-mark-chain')?.checked);
    cfg.automation.hazard_dodge = Boolean(byId('ai-hazard-dodge')?.checked);
    cfg.automation.auto_sprinkler = Boolean(byId('ai-auto-sprinkler')?.checked);
    cfg.automation.sprinkler_slot = Math.round(clamp(byId('ai-sprinkler-slot')?.value ?? 1, 1, 7));
    cfg.automation.sprinkler_type = byId('ai-sprinkler-type')?.value || 'auto';
    cfg.automation.drift_compensation = Boolean(byId('ai-drift-comp')?.checked);
    cfg.automation.field_anchor = byId('ai-field-anchor')?.value || 'center';
    cfg.automation.max_drift_studs = Math.round(clamp(byId('ai-max-drift')?.value ?? 18, 4, 60));
    cfg.automation.auto_convert_bag = Boolean(byId('ai-auto-convert')?.checked);
    cfg.automation.backpack_convert_pct = Math.round(clamp(byId('ai-backpack-pct')?.value ?? 95, 50, 100));
    cfg.automation.target_priority = parseList(byId('cfg-target-priority')?.value);
    cfg.automation.custom_pattern_dsl = byId('gather-pattern-dsl')?.value || '';

    const tokCats = {};
    document.querySelectorAll('#token-categories-grid input[data-tok-cat]').forEach((el) => {
      tokCats[el.dataset.tokCat] = Boolean(el.checked);
    });
    if (Object.keys(tokCats).length > 0) cfg.automation.token_category_toggles = tokCats;

    const toys = {};
    document.querySelectorAll('#hotbar-toys-grid .toy-card[data-toy-key]').forEach((card) => {
      const k = card.dataset.toyKey;
      toys[k] = {
        enabled: Boolean(card.querySelector('[data-toy-role="enabled"]')?.checked),
        slot: Math.round(clamp(card.querySelector('[data-toy-role="slot"]')?.value ?? 2, 1, 7)),
        interval_sec: Math.round(clamp(card.querySelector('[data-toy-role="interval"]')?.value ?? 180, 10, 3600)),
      };
    });
    if (Object.keys(toys).length > 0) cfg.automation.hotbar_toys = toys;

    cfg.gameplay.tools = {
      auto_jelly_enabled: Boolean(byId('tool-jelly-enabled')?.checked),
      auto_jelly_target: byId('tool-jelly-target')?.value || 'Mythic',
      auto_jelly_pause_on_combo: Boolean(byId('tool-jelly-pause-combo')?.checked),
      auto_feed_enabled: Boolean(byId('tool-feed-enabled')?.checked),
      auto_feed_treat: byId('tool-feed-treat')?.value || 'Treat',
      auto_feed_amount: Math.round(clamp(byId('tool-feed-amount')?.value ?? 50, 1, 10000)),
      auto_feed_grid_view: Boolean(byId('tool-feed-grid-view')?.checked),
      auto_buy_treats_enabled: Boolean(byId('tool-buy-treats-enabled')?.checked),
      auto_buy_treats_amount: parseShorthandAmount(byId('tool-buy-treats-amount')?.value) ?? 1000,
      auto_buy_treats_walk: Boolean(byId('tool-buy-treats-walk')?.checked),
      auto_buy_treats_feed_after: Boolean(byId('tool-buy-treats-feed')?.checked),
      memory_match_enabled: Boolean(byId('tool-mm-enabled')?.checked),
    };

    // Timers & Beesmas
    const prioNodes = Array.from(document.querySelectorAll('#task-priority-list .priority-item'));
    if (prioNodes.length > 0) {
      cfg.gameplay.task_priority = sanitizeTaskPriority(prioNodes.map((n) => n.dataset.taskId));
    }
    cfg.gameplay.planters = {
      enabled: Boolean(byId('planters-enabled')?.checked),
      max_slots: Math.round(clamp(byId('planters-max-slots')?.value ?? 3, 1, 3)),
      allow_paper: Boolean(byId('planters-allow-paper')?.checked),
      allow_ticket: Boolean(byId('planters-allow-ticket')?.checked),
      loot_mode: byId('planters-loot-mode')?.value || 'full_grown',
      nectar_priority: parseList(byId('planters-nectar-priority')?.value),
    };
    const skipGivers = [];
    document.querySelectorAll('#quest-givers-grid input[data-giver]').forEach((el) => {
      if (el.checked) skipGivers.push(el.dataset.giver);
    });
    cfg.gameplay.quests = {
      enabled: Boolean(byId('quests-enabled')?.checked),
      strict_100_percent: Boolean(byId('quests-strict-100')?.checked),
      pause_on_sticker_prompt: Boolean(byId('quests-sticker-guard')?.checked),
      skip_givers: skipGivers,
    };
    const stations = [];
    document.querySelectorAll('#stations-tbody input[data-station-toggle]').forEach((el) => {
      if (el.checked) stations.push(el.dataset.stationToggle);
    });
    cfg.gameplay.beesmas = {
      enabled: Boolean(byId('beesmas-enabled')?.checked),
      menu_layout_mode: byId('beesmas-menu-layout')?.value || 'auto',
      pinned_quests_hud: Boolean(byId('beesmas-pinned-hud')?.checked),
      blooms_enabled: Boolean(byId('beesmas-blooms')?.checked),
      auto_bloom_shaker: Boolean(byId('beesmas-shaker')?.checked),
      shaker_slot: Math.round(clamp(byId('beesmas-shaker-slot')?.value ?? 2, 1, 7)),
      stations,
    };
    const dispItems = [];
    document.querySelectorAll('#dispensers-grid input[data-dispenser]').forEach((el) => {
      if (el.checked) dispItems.push(el.dataset.dispenser);
    });
    cfg.gameplay.dispensers = {
      enabled: Boolean(byId('disp-enabled')?.checked),
      bug_runs: Boolean(byId('disp-bug-runs')?.checked),
      items: dispItems,
    };

    // Settings
    cfg.app.open_gui_on_start = Boolean(byId('cfg-open-gui')?.checked);
    cfg.app.always_on_top = Boolean(byId('cfg-always-on-top')?.checked);
    cfg.app.compact_mode = byId('cfg-compact-mode') ? Boolean(byId('cfg-compact-mode').checked) : true;
    cfg.app.minimize_on_start = byId('cfg-minimize-on-start') ? Boolean(byId('cfg-minimize-on-start').checked) : true;
    cfg.app.window_width = Math.round(clamp(byId('cfg-win-width')?.value ?? 720, 520, 2560));
    cfg.app.window_height = Math.round(clamp(byId('cfg-win-height')?.value ?? 500, 380, 1600));
    cfg.app.port = Math.round(clamp(byId('cfg-app-port')?.value ?? 8787, 1024, 65535));
    cfg.safety.pause_on_focus_loss = Boolean(byId('cfg-pause-focus')?.checked);
    cfg.safety.auto_resume_on_focus = Boolean(byId('cfg-auto-resume')?.checked);
    cfg.safety.release_inputs_on_pause = Boolean(byId('cfg-release-pause')?.checked);
    cfg.safety.current_session_only = Boolean(byId('cfg-current-session-only')?.checked);
    cfg.safety.shift_lock_guard = Boolean(byId('cfg-shift-lock-guard')?.checked);
    cfg.safety.close_menus_before_travel = Boolean(byId('cfg-close-menus')?.checked);
    cfg.safety.disconnect_grace_sec = Math.round(clamp(byId('cfg-disconnect-grace')?.value ?? 90, 15, 600));
    cfg.safety.roblox_window_titles = parseList(byId('cfg-win-titles')?.value);
    cfg.safety.roblox_process_names = parseList(byId('cfg-proc-names')?.value);
    cfg.updates.channel = byId('cfg-update-channel')?.value || 'alpha';
    cfg.updates.check_on_startup = Boolean(byId('cfg-update-startup')?.checked);
    cfg.updates.auto_wiki_sync = Boolean(byId('cfg-auto-wiki-sync')?.checked);
    cfg.ui = readAppearanceFromDOM();
    cfg.remote_dashboard = {
      enabled: Boolean(byId('remote-dash-enabled')?.checked),
      bind_host: byId('remote-dash-bind')?.value === '0.0.0.0' ? '0.0.0.0' : '127.0.0.1',
      port: Math.round(clamp(byId('remote-dash-port')?.value ?? 8790, 1024, 65535)),
    };
    cfg.screen_regions = readRegionsFromDOM();
    return cfg;
  }

  // ---- Presets Actions ----
  async function handlePresetOp(op, extra = {}) {
    const sel = byId('preset-select');
    const id = extra.id || sel?.value || currentConfig.presets.active;
    try {
      const res = await apiFetch('/api/presets', {
        method: 'POST',
        body: JSON.stringify({ op, id, ...extra }),
      });
      if (res && res.config) {
        currentConfig = mergeConfig(res.config);
        setDirtyFlag('gather', false);
        populateConfigForms(currentConfig);
      } else if (op !== 'export') {
        await fetchConfig();
      }
      return res;
    } catch (err) {
      showBanner('gather-feedback', `Preset ${op} failed: ${err.message}`, 'error');
      return null;
    }
  }

  // ---- Smart Update Bar, Staging & Rollback ----
  function renderUpdateResult(info) {
    if (!info || typeof info !== 'object') return;
    latestUpdateInfo = info;
    const pill = byId('update-status-pill');
    if (pill) {
      if (info.ok === false) {
        pill.textContent = 'Error';
        pill.dataset.ok = 'error';
      } else if (info.update_available) {
        pill.textContent = 'Update Ready';
        pill.dataset.ok = 'warn';
      } else {
        pill.textContent = 'Up to Date';
        pill.dataset.ok = 'true';
      }
    }
    setText('upd-current-ver', info.current_version || APP_VERSION);
    setText('upd-latest-ver', info.latest_version || '—');
    setText('upd-urgency', info.urgency || (info.update_available ? 'optional' : 'none'));
    setText('upd-staged-ver', info.staged_version || '—');
    setText('upd-asset-name', info.asset_name || '—');
    setText('upd-checked-at', info.checked_at ? formatTs(info.checked_at) : '—');
    setText('upd-recommendation', info.recommendation || '—');
    setText('upd-summary', info.summary || '—');
    setText('update-result-msg', info.message || 'Check complete.');

    const rbBtn = byId('btn-rollback-update');
    if (rbBtn && typeof info.can_rollback === 'boolean') rbBtn.disabled = !info.can_rollback;

    const bar = byId('smart-update-bar');
    if (bar) {
      const latestVer = info.latest_version || '';
      const show = Boolean(info.update_available && latestVer && latestVer !== dismissedUpdateVersion);
      bar.hidden = !show;
      if (show) {
        const urg = String(info.urgency || 'optional');
        const urgEl = byId('sub-urgency');
        if (urgEl) {
          urgEl.textContent = urg;
          urgEl.dataset.ok = urg === 'critical_fix' ? 'error' : (urg === 'game_patch' ? 'warn' : 'true');
        }
        setText('sub-version', latestVer.startsWith('v') ? latestVer : `v${latestVer}`);
        setText('sub-rec', info.recommendation || info.summary || 'Update available.');
      }
    }
  }

  async function checkUpdatesNow() {
    const channel = byId('cfg-update-channel')?.value || 'alpha';
    const pill = byId('update-status-pill');
    if (pill) { pill.textContent = 'Checking…'; pill.dataset.ok = 'warn'; }
    try {
      const res = await apiFetch('/api/updates/check', {
        method: 'POST',
        body: JSON.stringify({ channel }),
      });
      renderUpdateResult(res);
    } catch (err) {
      renderUpdateResult({ ok: false, message: `Update check failed: ${err.message}` });
    }
  }

  async function stageUpdateNow() {
    const channel = byId('cfg-update-channel')?.value || 'alpha';
    setText('update-result-msg', 'Downloading & verifying SHA-256 checksum locally…');
    try {
      const res = await apiFetch('/api/updates/stage', {
        method: 'POST',
        body: JSON.stringify({ channel }),
      });
      const staged = res?.staged_version || res?.version || latestUpdateInfo?.latest_version || '';
      if (staged) setText('upd-staged-ver', staged);
      setText('update-result-msg', res?.message || `Staged update ${staged} locally (config.json preserved).`);
      if (res?.update_status) renderUpdateResult(res.update_status);
      else if (staged && latestUpdateInfo) renderUpdateResult({ ...latestUpdateInfo, staged_version: staged, can_rollback: true, message: res?.message || `Staged ${staged} locally.` });
      showBanner('settings-feedback', res?.message || `Staged ${staged || 'update'} locally.`, 'ok');
    } catch (err) {
      setText('update-result-msg', `Stage failed: ${err.message}`);
      showBanner('settings-feedback', `Stage failed: ${err.message}`, 'error');
    }
  }

  async function applyUpdateNow() {
    const channel = byId('cfg-update-channel')?.value || 'alpha';
    setText('update-result-msg', 'Verifying staged update & launching updater…');
    try {
      const res = await apiFetch('/api/updates/apply', {
        method: 'POST',
        body: JSON.stringify({ channel }),
      });
      const ver = res?.version || latestUpdateInfo?.latest_version || '';
      if (ver) setText('upd-staged-ver', ver);
      setText('update-result-msg', res?.message || `Applying update ${ver}; app will restart automatically.`);
      showBanner('settings-feedback', res?.message || `Applying update ${ver}…`, 'ok');
    } catch (err) {
      setText('update-result-msg', `Install failed: ${err.message}`);
      showBanner('settings-feedback', `Install failed: ${err.message}`, 'error');
    }
  }

  async function rollbackUpdateNow() {
    setText('update-result-msg', 'Rolling back last update…');
    try {
      const res = await apiFetch('/api/updates/rollback', { method: 'POST', body: '{}' });
      setText('update-result-msg', res?.message || 'Rollback complete (config.json preserved).');
      showBanner('settings-feedback', res?.message || 'Rollback complete.', 'ok');
    } catch (err) {
      setText('update-result-msg', `Rollback failed: ${err.message}`);
      showBanner('settings-feedback', `Rollback failed: ${err.message}`, 'error');
    }
  }

  // ---- Bee Swarm Wiki & Cross-Macro Sync ----
  function renderWikiSync(raw) {
    const report = raw && raw.wiki_sync ? raw.wiki_sync : raw;
    if (!report || typeof report !== 'object') return;
    latestWikiSync = report;
    const compat = String(report.compatibility_status || 'aligned');
    const pill = byId('wiki-compat-pill');
    if (pill) {
      pill.textContent = compat;
      pill.dataset.ok = compat === 'aligned' ? 'true' : 'warn';
    }
    setText('wiki-bss-patch', report.latest_bss_patch || '—');
    setText('wiki-beesmas-active', report.beesmas_active ? 'Yes' : 'No');
    setText('wiki-synced-at', report.synced_at ? formatTs(report.synced_at) : '—');
    setText('wiki-source', report.live_source ? 'Live' : 'Cached / Baseline');
    const notes = Array.isArray(report.notes) && report.notes.length > 0
      ? report.notes.join(' · ')
      : (report.summary || 'Synced.');
    setText('wiki-notes', notes);

    const refsEl = byId('wiki-macro-refs');
    if (refsEl) {
      const refs = Array.isArray(report.cross_macro_refs) ? report.cross_macro_refs : [];
      const sig = JSON.stringify(refs.map((r) => [r.name, r.latest_tag, r.published_at]));
      if (refsEl.dataset.sig !== sig) {
        refsEl.dataset.sig = sig;
        clearChildren(refsEl);
        if (refs.length === 0) {
          refsEl.appendChild(makeEl('span', 'muted', 'No cross-macro references returned.'));
        } else {
          refs.forEach((r) => {
            const row = makeEl('div', 'wiki-ref-row');
            row.appendChild(makeEl('strong', '', r.name || r.repo || 'Macro'));
            const meta = [r.latest_tag || '—', r.published_at ? String(r.published_at).slice(0, 10) : ''].filter(Boolean).join(' · ');
            row.appendChild(makeEl('span', 'mono muted', meta));
            refsEl.appendChild(row);
          });
        }
      }
    }
  }

  async function fetchWikiSyncStatus() {
    try {
      const res = await apiFetch('/api/wikisync/status', { method: 'GET' });
      renderWikiSync(res);
    } catch {
      // Ignore if unavailable on boot
    }
  }

  async function syncWikiNow() {
    const btn = byId('btn-sync-wiki');
    if (btn) btn.disabled = true;
    setText('wiki-notes', 'Syncing Bee Swarm Wiki & cross-macro tags…');
    try {
      const res = await apiFetch('/api/wikisync/sync', { method: 'POST', body: '{}' });
      renderWikiSync(res);
    } catch (err) {
      setText('wiki-notes', `Wiki sync failed: ${err.message}`);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  // ---- Remote Progress Dashboard ----
  function renderRemoteDash(raw) {
    const rd = raw && raw.remote_dash ? raw.remote_dash : raw;
    if (!rd || typeof rd !== 'object') return;
    latestRemoteDash = rd;
    const running = Boolean(rd.running);
    const pill = byId('remote-dash-status-pill');
    if (pill) {
      if (rd.error) { pill.textContent = 'Error'; pill.dataset.ok = 'error'; }
      else if (running) { pill.textContent = 'Running'; pill.dataset.ok = 'true'; }
      else if (rd.enabled) { pill.textContent = 'Pending'; pill.dataset.ok = 'warn'; }
      else { pill.textContent = 'Stopped'; pill.dataset.ok = 'false'; }
    }
    const urlStr = rd.url || (running ? `http://${rd.bind_host || '127.0.0.1'}:${rd.port || 8790}` : '—');
    setText('remote-dash-url', urlStr);
    if (!settingsDirty) {
      const enEl = byId('remote-dash-enabled');
      if (enEl && typeof rd.enabled === 'boolean' && document.activeElement !== enEl) setSwitchChecked(enEl, rd.enabled);
      const bEl = byId('remote-dash-bind');
      if (bEl && rd.bind_host && document.activeElement !== bEl) bEl.value = rd.bind_host === '0.0.0.0' ? '0.0.0.0' : '127.0.0.1';
      const pEl = byId('remote-dash-port');
      if (pEl && rd.port && document.activeElement !== pEl) pEl.value = String(clamp(rd.port, 1024, 65535));
    }
  }

  async function fetchRemoteDashStatus() {
    try {
      const res = await apiFetch('/api/remote/status', { method: 'GET' });
      renderRemoteDash(res);
    } catch {
      // Ignore if unavailable on boot
    }
  }

  async function applyRemoteDash() {
    hideBanner('remote-dash-feedback');
    const enabled = Boolean(byId('remote-dash-enabled')?.checked);
    const bind_host = byId('remote-dash-bind')?.value === '0.0.0.0' ? '0.0.0.0' : '127.0.0.1';
    const port = Math.round(clamp(byId('remote-dash-port')?.value ?? 8790, 1024, 65535));
    try {
      const res = await apiFetch('/api/remote/toggle', {
        method: 'POST',
        body: JSON.stringify({ enabled, bind_host, port }),
      });
      currentConfig.remote_dashboard = { enabled, bind_host, port };
      renderRemoteDash(res);
      showBanner('remote-dash-feedback', enabled ? `Remote dashboard enabled at ${res?.url || res?.remote_dash?.url || `${bind_host}:${port}`}.` : 'Remote dashboard stopped.', 'ok');
    } catch (err) {
      showBanner('remote-dash-feedback', `Remote dashboard error: ${err.message}`, 'error');
      fetchRemoteDashStatus();
    }
  }

  // ---- Telemetry Renderers ----
  function setConnectionState(kind, label) {
    const chip = byId('conn-chip');
    if (chip) chip.dataset.conn = kind;
    setText('conn-label', label);
  }

  function renderWindowInfo(win) {
    const w = win || {};
    const found = Boolean(w.found);
    const focused = Boolean(w.is_focused);
    const minimized = Boolean(w.is_minimized);

    const foundPill = byId('win-found-pill');
    if (foundPill) { foundPill.dataset.ok = String(found); foundPill.textContent = found ? 'Window Found' : 'Not Found'; }
    const focusPill = byId('win-focus-pill');
    if (focusPill) { focusPill.dataset.ok = String(focused); focusPill.textContent = focused ? 'Focused' : 'Unfocused'; }
    const minPill = byId('win-min-pill');
    if (minPill) { minPill.dataset.ok = String(!minimized); minPill.textContent = minimized ? 'Minimized' : 'Normal'; }

    setText('win-title', w.title || '—');
    setText('win-process', w.process_name || '—');
    setText('win-xy', `${w.client_x ?? 0}, ${w.client_y ?? 0}`);
    setText('win-wh', `${w.client_w ?? 0} × ${w.client_h ?? 0}`);
    const dpi = Number(w.dpi || 96);
    const scale = Number(w.scale_factor || dpi / 96 || 1.0);
    setText('win-dpi', `${dpi} DPI (${Math.round(scale * 100)}%)`);
    setText('win-class-hwnd', w.class_name || w.hwnd ? `${w.class_name || '—'} / ${w.hwnd || '—'}` : '—');
    setText('win-session-id', w.session_id !== undefined && w.session_id !== null && (found || w.session_id > 0) ? String(w.session_id) : '—');
  }

  function renderGameplaySnapshot(gp) {
    if (!gp || typeof gp !== 'object') return;
    const buffs = gp.buffs || {};
    const guards = gp.ui_guards || {};
    const haste = clamp(buffs.haste_stacks ?? 0, 0, 10);

    setText('buff-haste', `${haste} / 10`);
    const fill = byId('buff-haste-fill');
    if (fill) fill.style.inlineSize = `${haste * 10}%`;
    setText('buff-bear-morph', buffs.bear_morph ? 'Active' : 'Inactive');
    setText('buff-oil', buffs.oil ? 'Active' : 'Inactive');
    setText('buff-super-smoothie', buffs.super_smoothie ? 'Active' : 'Inactive');
    setText('buff-star-passive', buffs.star_passive || 'none');
    const effSpeed = Number(gp.effective_movespeed ?? buffs.effective_movespeed ?? currentConfig.automation.move_speed ?? 28);
    setText('buff-eff-speed', `${effSpeed.toFixed(1)} studs/s`);
    setText('buff-active-preset', gp.active_preset || currentConfig.presets.active || '—');
    setText('buff-active-task', gp.active_task || 'gather');

    const health = String(guards.client_health || 'ok').toLowerCase();
    const hp = byId('client-health-pill');
    if (hp) {
      hp.textContent = `Health: ${health.replace(/_/g, ' ').toUpperCase()}`;
      hp.dataset.ok = health === 'ok' ? 'true' : (health === 'updating' ? 'warn' : 'error');
    }
    const sl = byId('guard-shift-lock-pill');
    if (sl) {
      const stuck = Boolean(guards.shift_lock_stuck);
      sl.textContent = stuck ? 'Shift-Lock: STUCK' : 'Shift-Lock: Clear';
      sl.dataset.ok = stuck ? 'error' : 'true';
    }
    const mp = byId('guard-menu-pill');
    if (mp) {
      const open = Boolean(guards.menu_open);
      const layout = guards.menu_layout ? ` (${guards.menu_layout})` : '';
      mp.textContent = open ? `Menu: Open${layout}` : `Menu: Closed${layout}`;
      mp.dataset.ok = open ? 'warn' : 'true';
    }
    if (guards.disconnect_reason) {
      setText('guard-status-note', guards.disconnect_reason);
    }

    // Route preview
    if (gp.route_preview && typeof gp.route_preview === 'object') {
      renderRoutePreview(gp.route_preview);
    }

    // Pattern preview / DSL status
    if (gp.pattern_preview && typeof gp.pattern_preview === 'object') {
      const pp = gp.pattern_preview;
      if (pp.valid === false && pp.error) {
        showBanner('dsl-validation-msg', `DSL error: ${pp.error}`, 'error');
      } else if (Array.isArray(pp.steps)) {
        showBanner('dsl-validation-msg', `Pattern valid: ${pp.steps.length} steps compiled.`, 'ok');
      }
    }

    // Planters diagnostic & slots
    const planters = gp.planters || {};
    if (planters.diagnostic) {
      showBanner('planter-diagnostic', planters.diagnostic, 'error');
    } else {
      hideBanner('planter-diagnostic');
    }
    if (Array.isArray(planters.slots) && planters.slots.length > 0 && !timersDirty) {
      const tbody = byId('planters-tbody');
      const sig = JSON.stringify(planters.slots);
      if (tbody && !tbody.contains(document.activeElement) && tbody.dataset.sig !== sig) {
        tbody.dataset.sig = sig;
        buildPlantersTable(planters.slots);
      }
    }

    // Beesmas stations & bloom status
    const bm = gp.beesmas || {};
    if (bm.shaker_status || typeof bm.blooms_active === 'number') {
      const info = [
        typeof bm.blooms_active === 'number' ? `${bm.blooms_active} blooms` : '',
        bm.shaker_status || '',
      ].filter(Boolean).join(' · ');
      if (info) setText('beesmas-bloom-status', info);
    }
    if (bm.station_status && typeof bm.station_status === 'object') {
      Object.entries(bm.station_status).forEach(([id, st]) => {
        const badge = document.querySelector(`[data-station-status="${id}"]`);
        if (!badge) return;
        const label = typeof st === 'string' ? st : (st.ready ? 'READY' : `${Math.ceil((st.remaining_sec || 0) / 60)}m`);
        badge.textContent = label;
        badge.dataset.ok = label.toUpperCase() === 'READY' ? 'true' : 'warn';
      });
    }

    // Dispensers status
    if (gp.dispensers && gp.dispensers.status && typeof gp.dispensers.status === 'object') {
      Object.entries(gp.dispensers.status).forEach(([id, st]) => {
        const badge = document.querySelector(`[data-disp-badge="${id}"]`);
        if (!badge) return;
        const label = typeof st === 'string' ? st : (st.ready ? 'READY' : `${Math.ceil((st.remaining_sec || 0) / 60)}m`);
        badge.textContent = label;
        badge.dataset.ok = label.toUpperCase() === 'READY' ? 'true' : 'warn';
      });
    }

    // Tools status
    const tools = gp.tools || {};
    if (tools.auto_jelly_result) setText('tool-jelly-result', String(tools.auto_jelly_result));
    if (tools.auto_feed_result) setText('tool-feed-result', String(tools.auto_feed_result));
    if (tools.auto_buy_treats_result) setText('tool-buy-treats-result', String(tools.auto_buy_treats_result));
    if (tools.memory_match_pairs) {
      const pairs = tools.memory_match_pairs;
      setText('tool-mm-result', Array.isArray(pairs) ? `${pairs.length} pairs matched.` : String(pairs));
    }
  }

  function renderRoutePreview(route) {
    const pill = byId('route-status-pill');
    const reachable = Boolean(route.reachable);
    if (pill) {
      pill.textContent = reachable ? 'Reachable' : 'Blocked';
      pill.dataset.ok = reachable ? 'true' : 'error';
    }
    const cost = typeof route.total_cost === 'number' ? ` · Cost ${route.total_cost.toFixed(1)}` : '';
    setText('route-cost-readout', `Hive → ${route.target_field || '—'}${cost}`);
    setText('route-summary', route.reason || (reachable ? 'No-reset route ready.' : 'Route blocked by gate or unknown node.'));

    const stepsEl = byId('route-steps');
    if (!stepsEl) return;
    const steps = Array.isArray(route.steps) ? route.steps : [];
    const sig = JSON.stringify([reachable, steps]);
    if (stepsEl.dataset.sig === sig) return;
    stepsEl.dataset.sig = sig;
    clearChildren(stepsEl);
    if (steps.length === 0) {
      stepsEl.appendChild(makeEl('span', 'muted', reachable ? 'Direct route (0 intermediate hops).' : 'Travel paused — no reset loop.'));
      return;
    }
    steps.forEach((s, i) => {
      const label = typeof s === 'string' ? s : (s.label || s.to || s.node || s.action || `Step ${i + 1}`);
      stepsEl.appendChild(makeEl('span', 'key-chip', `${i + 1}. ${label}`));
    });
  }

  function renderModelsTable(models) {
    const tbody = byId('models-tbody');
    if (!tbody) return;
    const list = Array.isArray(models) ? models : [];
    const sig = JSON.stringify(list.map((m) => [m.name, m.active, m.exists, m.size_kb, m.sha256_short, m.backend, m.path]));
    if (tbody.dataset.sig === sig) return;
    tbody.dataset.sig = sig;
    clearChildren(tbody);
    if (list.length === 0) {
      const tr = document.createElement('tr');
      const td = makeEl('td', 'empty-cell muted', 'No .onnx models found yet. Drop weights in models/ and click Refresh Models.');
      td.colSpan = 6;
      tr.appendChild(td);
      tbody.appendChild(tr);
      return;
    }
    list.forEach((m) => {
      const tr = document.createElement('tr');
      tr.appendChild(makeEl('td', 'mono', m.name || '—'));
      const tdSt = document.createElement('td');
      const statusText = m.active ? 'ACTIVE' : (m.exists ? 'AVAILABLE' : 'MISSING');
      const pill = makeEl('span', 'pill mono', statusText);
      pill.dataset.ok = m.active ? 'true' : (m.exists ? 'warn' : 'error');
      tdSt.appendChild(pill);
      tr.appendChild(tdSt);
      tr.appendChild(makeEl('td', 'mono', m.size_kb !== undefined ? Number(m.size_kb).toFixed(1) : '—'));
      tr.appendChild(makeEl('td', 'mono', m.sha256_short || '—'));
      tr.appendChild(makeEl('td', 'mono', m.backend || '—'));
      tr.appendChild(makeEl('td', 'mono', m.path || '—'));
      tbody.appendChild(tr);
    });
  }

  function renderLogs(logs) {
    const container = byId('log-list');
    if (!container) return;
    const entries = Array.isArray(logs) ? logs : [];
    setText('log-count', `${entries.length} ${entries.length === 1 ? 'entry' : 'entries'}`);
    const recent = entries.slice(-60);
    const last = recent[recent.length - 1];
    const sig = `${entries.length}|${last ? `${last.ts}|${last.level}|${last.msg}` : ''}`;
    if (container.dataset.sig === sig) return;
    container.dataset.sig = sig;
    clearChildren(container);
    if (recent.length === 0) {
      container.appendChild(makeEl('div', 'log-empty muted', 'No events logged yet.'));
      return;
    }
    recent.reverse().forEach((entry) => {
      const row = makeEl('div', 'log-row');
      row.dataset.level = String(entry.level || 'info').toLowerCase();
      row.appendChild(makeEl('span', 'log-ts', formatTs(entry.ts)));
      row.appendChild(makeEl('span', 'log-lvl', String(entry.level || 'info').toUpperCase()));
      row.appendChild(makeEl('span', 'log-msg', String(entry.msg || '')));
      container.appendChild(row);
    });
  }

  function appendLocalLog(level, msg) {
    const list = latestStatus && Array.isArray(latestStatus.logs) ? latestStatus.logs.slice() : [];
    list.push({ ts: new Date().toISOString(), level, msg });
    if (latestStatus) latestStatus.logs = list;
    renderLogs(list);
  }

  function formatTs(raw) {
    if (!raw) return '--:--:--';
    const d = new Date(raw);
    if (Number.isNaN(d.getTime())) return String(raw);
    return d.toLocaleTimeString([], { hour12: false });
  }

  function renderDetectionsTable(detections) {
    const tbody = byId('detections-tbody');
    if (!tbody) return;
    const list = Array.isArray(detections) ? detections : [];
    setText('det-table-count', `${list.length} ${list.length === 1 ? 'object' : 'objects'}`);
    const sig = JSON.stringify(list.map((d) => [d.label, d.confidence, d.source, d.region, d.px, d.py, d.pw, d.ph]));
    if (tbody.dataset.sig === sig) return;
    tbody.dataset.sig = sig;
    clearChildren(tbody);
    if (list.length === 0) {
      const tr = document.createElement('tr');
      const td = makeEl('td', 'empty-cell muted', 'No detections reported yet. Switch Capture Source to synthetic or drop an .onnx model.');
      td.colSpan = 6;
      tr.appendChild(td);
      tbody.appendChild(tr);
      return;
    }
    list.forEach((d) => {
      const tr = document.createElement('tr');
      tr.appendChild(makeEl('td', 'mono', d.label || 'unknown'));
      tr.appendChild(makeEl('td', 'mono', `${(Number(d.confidence || 0) * 100).toFixed(1)}%`));
      const tdSrc = document.createElement('td');
      const srcName = String(d.source || 'hsv').toLowerCase();
      const pill = makeEl('span', 'pill', srcName.toUpperCase());
      pill.dataset.ok = String(srcName.includes('onnx'));
      tdSrc.appendChild(pill);
      tr.appendChild(tdSrc);
      tr.appendChild(makeEl('td', 'mono', d.region || 'field_play_area'));
      tr.appendChild(makeEl('td', 'mono', `${Number(d.nx || 0).toFixed(2)}, ${Number(d.ny || 0).toFixed(2)}, ${Number(d.nw || 0).toFixed(2)}, ${Number(d.nh || 0).toFixed(2)}`));
      tr.appendChild(makeEl('td', 'mono', `${d.px ?? 0}, ${d.py ?? 0}, ${d.pw ?? 0}, ${d.ph ?? 0}`));
      tbody.appendChild(tr);
    });
  }

  // ---- On-Device Local Account Lock ----
  function renderAuthStatus(auth) {
    if (!auth || typeof auth !== 'object') return;
    latestAuthStatus = auth;
    const configured = Boolean(auth.configured);
    const unlocked = Boolean(auth.unlocked);
    const locked = configured && !unlocked;

    const hdrBtn = byId('btn-account-header');
    if (hdrBtn) {
      hdrBtn.dataset.configured = String(configured);
      hdrBtn.dataset.locked = String(locked);
      if (!configured) hdrBtn.textContent = 'Lock';
      else if (locked) hdrBtn.textContent = 'Locked';
      else hdrBtn.textContent = auth.username || 'Local';
    }

    const pill = byId('local-auth-state-pill');
    if (pill) {
      if (!configured) { pill.textContent = 'Not Configured'; pill.dataset.ok = 'false'; }
      else if (locked) { pill.textContent = 'Locked'; pill.dataset.ok = 'error'; }
      else { pill.textContent = `Unlocked · ${auth.username || 'Local'}`; pill.dataset.ok = 'true'; }
    }
    if (auth.storage_path) setText('local-auth-storage-path', auth.storage_path);
    const lockNowBtn = byId('btn-local-auth-lock-now');
    if (lockNowBtn) lockNowBtn.disabled = !configured || locked;
    const startSw = byId('local-auth-startup-lock');
    if (startSw && document.activeElement !== startSw) {
      setSwitchChecked(startSw, configured ? auth.lock_on_startup !== false : true);
    }
    const userIn = byId('local-auth-username');
    if (userIn && !userIn.value && auth.username) userIn.value = auth.username;
    const curPw = byId('local-auth-current-password');
    if (curPw) curPw.required = configured;

    const dlg = byId('local-auth-lock-dialog');
    if (!dlg) return;
    if (locked) {
      const unlockUser = byId('unlock-username');
      if (unlockUser && !unlockUser.value && auth.username) unlockUser.value = auth.username;
      if (!dlg.open && typeof dlg.showModal === 'function') {
        dlg.showModal();
      }
    } else if (dlg.open && typeof dlg.close === 'function') {
      dlg.close();
      hideBanner('unlock-error-msg');
      const pw = byId('unlock-password');
      if (pw) pw.value = '';
    }
  }

  function initLockDialog() {
    const dlg = byId('local-auth-lock-dialog');
    if (!dlg) return;
    // Fallback for engines without closedby="none": block Esc dismissal while locked.
    dlg.addEventListener('cancel', (e) => {
      if (latestAuthStatus && latestAuthStatus.configured && !latestAuthStatus.unlocked) {
        e.preventDefault();
      }
    });
  }

  async function fetchAuthStatus() {
    try {
      const res = await apiFetch('/api/auth/status', { method: 'GET' });
      const st = res && res.auth_status ? res.auth_status : res;
      if (st && typeof st.configured === 'boolean') renderAuthStatus(st);
    } catch {
      // Ignore if backend unavailable yet
    }
  }

  // ---- AI Gather Telemetry, Vision Health & Live Camera Preview ----
  function renderAITelemetry(snap) {
    const gp = snap.gameplay || {};
    const ag = gp.ai_guidance || snap.ai_guidance || {};
    const input = snap.input || {};
    const hive = String(ag.hive_color || input.active_hive_mode || currentConfig.automation.hive_color || 'blue').toLowerCase();
    const badge = byId('dash-hive-badge');
    if (badge) {
      badge.dataset.hive = hive;
      badge.textContent = `${hive.toUpperCase()} HIVE AI`;
    }
    const locked = ag.locked_label || input.last_target || 'Scanning…';
    setText('dash-ai-target', locked);
    const confVal = ag.locked_target && typeof ag.locked_target.confidence === 'number'
      ? `${(ag.locked_target.confidence * 100).toFixed(0)}%`
      : '—';
    setText('dash-ai-conf', confVal);
    setText('dash-ai-step', ag.action_step || input.active_step || 'idle');

    const bagRaw = typeof ag.bag_fill_pct === 'number'
      ? ag.bag_fill_pct
      : (typeof input.bag_fill_pct === 'number' ? input.bag_fill_pct : 0);
    const bagPct = clamp(Math.round(bagRaw), 0, 100);
    setText('dash-bag-pct', `${bagPct}%`);
    const bagFill = byId('dash-bag-fill');
    if (bagFill) {
      bagFill.style.inlineSize = `${bagPct}%`;
      bagFill.dataset.high = String(bagPct >= (currentConfig.automation.backpack_convert_pct || 95));
    }

    const spPill = byId('dash-sprinkler-pill');
    if (spPill) {
      const placed = Boolean(input.sprinkler_placed);
      spPill.dataset.ok = placed ? 'true' : 'false';
      spPill.textContent = placed ? 'Sprinkler: Placed' : 'Sprinkler: Pending';
    }
    const ovPill = byId('dash-overlay-pill');
    if (ovPill) {
      const ovOn = Boolean(snap.overlay_active);
      ovPill.dataset.ok = ovOn ? 'true' : 'warn';
      ovPill.textContent = ovOn ? 'Overlay: Active' : 'Overlay: Off';
    }

    const phasePill = byId('dash-macro-phase');
    if (phasePill) {
      const rawPhase = String(input.macro_phase || ag.macro_phase || 'idle').toLowerCase();
      const fieldName = currentConfig.automation.field || 'Field';
      const phaseMap = {
        idle: 'Idle',
        orient: 'Orienting',
        travel_to_field: `Travel to ${fieldName}`,
        place_sprinkler: 'Place Sprinkler',
        gather: 'Gather',
        return_to_hive: 'Return to Hive',
        make_honey: 'Make Honey',
        buy_treats: 'Buy Treats',
      };
      const label = phaseMap[rawPhase] || rawPhase.replace(/_/g, ' ');
      phasePill.textContent = `Phase: ${label}`;
      phasePill.dataset.ok =
        rawPhase === 'gather' || rawPhase === 'place_sprinkler' || rawPhase === 'travel_to_field'
          ? 'true'
          : rawPhase === 'idle'
            ? 'false'
            : 'warn';
    }
    const zonePill = byId('dash-player-zone');
    if (zonePill) {
      const rawZone = String(input.player_zone || ag.player_zone || 'unknown').toLowerCase();
      const zoneLabel = rawZone === 'in_field' ? 'In Field' : rawZone === 'hive_hub' ? 'Hive Hub' : 'Unknown';
      zonePill.textContent = `Screen: ${zoneLabel}`;
      zonePill.dataset.ok = rawZone === 'in_field' ? 'true' : rawZone === 'hive_hub' ? 'warn' : 'false';
    }
    const spStatusPill = byId('dash-sprinkler-status');
    if (spStatusPill) {
      const spActive = Boolean(input.sprinkler_detected || ag.sprinkler_detected || input.sprinkler_placed);
      spStatusPill.textContent = spActive ? 'Sprinkler: Active' : 'Sprinkler: Ready';
      spStatusPill.dataset.ok = spActive ? 'true' : 'false';
    }
  }

  function renderVisionHealth(vh, snap) {
    const h = vh && typeof vh === 'object' ? vh : {};
    const backend = String(h.capture_backend || snap.vision_backend || currentConfig.vision.capture_mode || 'auto');
    const onnxPill = byId('vh-onnx-pill');
    if (onnxPill) {
      const ok = Boolean(h.onnx_loaded);
      onnxPill.dataset.ok = ok ? 'true' : 'warn';
      onnxPill.textContent = ok ? 'ONNX Loaded' : 'ONNX: Fallback CV';
    }
    const capPill = byId('vh-capture-pill');
    if (capPill) {
      capPill.dataset.ok = h.is_black_frame ? 'error' : 'true';
      capPill.textContent = h.is_black_frame ? `Capture: BLACK (${backend})` : `Capture: ${backend}`;
    }
    const brPill = byId('vh-brightness-pill');
    if (brPill) {
      const br = typeof h.frame_brightness === 'number' ? h.frame_brightness.toFixed(1) : '—';
      brPill.dataset.ok = h.is_black_frame ? 'error' : 'true';
      brPill.textContent = `Brightness: ${br}`;
    }
    const resPill = byId('vh-res-pill');
    if (resPill) {
      const resOk = h.resolution_ok !== false;
      resPill.dataset.ok = resOk ? 'true' : 'warn';
      resPill.textContent = resOk ? `Resolution OK${h.resolution_label ? ' (' + h.resolution_label + ')' : ''}` : `Screen Too Small${h.resolution_label ? ' (' + h.resolution_label + ')' : ''}`;
    }
    const ovPill = byId('vh-overlay-pill');
    if (ovPill) {
      ovPill.dataset.ok = h.overlay_active ? 'true' : 'false';
      ovPill.textContent = `Overlay: ${h.overlay_backend || 'auto'}`;
    }
    setText('vis-screen-profile', String(h.screen_profile || h.resolution_label || '—'));
  }

  function renderPreviewFrame(dataUri) {
    const img = byId('vision-preview-img');
    const empty = byId('vision-preview-empty');
    if (!img || !empty) return;
    if (typeof dataUri === 'string' && dataUri.startsWith('data:image/')) {
      if (img.src !== dataUri) img.src = dataUri;
      img.hidden = false;
      empty.hidden = true;
    } else if (!img.getAttribute('src')) {
      img.hidden = true;
      empty.hidden = false;
    }
  }

  // ---- 12-Check Interactive Auto-Troubleshooter ----
  const CHECK_BADGE_LABELS = { pass: 'PASS', warn: 'CHECK', fail: 'FIX NEEDED' };

  function renderDiagnostics(report) {
    if (!report || typeof report !== 'object') return;
    latestDiagnostics = report;
    const checks = Array.isArray(report.checks) ? report.checks : [];
    const total = report.total_checks || checks.length || 12;
    const passed = report.score_passed ?? checks.filter((c) => c.status === 'pass').length;

    const banner = byId('doctor-banner');
    if (banner) banner.dataset.status = report.overall_status || 'attention';
    setText('doctor-score', `${passed} / ${total} Checks Passing`);
    setText('doctor-summary', report.summary_plain_english || 'System check complete.');

    const fixAllBtn = byId('btn-autofix-all');
    if (fixAllBtn) fixAllBtn.disabled = (report.fixable_count ?? 0) === 0;

    const grid = byId('doctor-grid');
    if (!grid) return;
    const sig = JSON.stringify(checks.map((c) => [c.id, c.status, c.summary, c.fix_id, c.can_auto_fix]));
    if (sig === lastDoctorSig && grid.children.length === checks.length) return;
    lastDoctorSig = sig;
    clearChildren(grid);

    checks.forEach((c) => {
      const st = c.status === 'pass' || c.status === 'warn' || c.status === 'fail' ? c.status : 'warn';
      const card = makeEl('article', 'check-card');
      card.dataset.status = st;

      const head = makeEl('div', 'check-card-head');
      head.appendChild(makeEl('h3', 'check-title', c.title || c.id || 'Check'));
      const badge = makeEl('span', 'check-badge', CHECK_BADGE_LABELS[st] || 'CHECK');
      badge.dataset.status = st;
      head.appendChild(badge);
      card.appendChild(head);

      card.appendChild(makeEl('p', 'check-text', c.summary || ''));
      if (c.detail) card.appendChild(makeEl('p', 'check-fix-note', `What it means: ${c.detail}`));
      if (c.how_to_fix && st !== 'pass') card.appendChild(makeEl('p', 'check-fix-note', `How to fix: ${c.how_to_fix}`));

      if (c.can_auto_fix && c.fix_id && st !== 'pass') {
        const btn = makeEl('button', 'btn btn-sm btn-primary', 'Auto-Fix Now');
        btn.type = 'button';
        btn.addEventListener('click', () => applyDiagnosticFix(c.fix_id, c.title || c.fix_id));
        card.appendChild(btn);
      }
      grid.appendChild(card);
    });
  }

  async function runDiagnosticsCheck() {
    try {
      const res = await apiFetch('/api/diagnostics/run', { method: 'GET' });
      const report = res && res.diagnostics ? res.diagnostics : res;
      renderDiagnostics(report);
      showBanner('doctor-feedback', `System check finished: ${report.score_passed ?? 0} / ${report.total_checks ?? 12} checks passing.`, report.overall_status === 'healthy' ? 'ok' : 'warn');
    } catch (err) {
      showBanner('doctor-feedback', `Diagnostics failed: ${err.message}`, 'error');
    }
  }

  async function applyDiagnosticFix(fixId, label) {
    try {
      const res = await apiFetch('/api/diagnostics/autofix', {
        method: 'POST',
        body: JSON.stringify({ fix_id: fixId }),
      });
      if (res && res.config) {
        currentConfig = mergeConfig(res.config);
        populateConfigForms(currentConfig);
      }
      if (res && res.diagnostics) renderDiagnostics(res.diagnostics);
      if (res && res.status) renderStatus(res.status);
      showBanner('doctor-feedback', res?.message || `Applied Auto-Fix: ${label || fixId}.`, 'ok');
    } catch (err) {
      showBanner('doctor-feedback', `Auto-Fix failed: ${err.message}`, 'error');
    }
  }

  async function copyDiagnosticReport() {
    const r = latestDiagnostics;
    if (!r) {
      showBanner('doctor-feedback', 'Run Full System Check first to generate a report.', 'warn');
      return;
    }
    const win = latestStatus?.window || {};
    const lines = [
      `Projecthoney Desktop v${currentConfig.app.version || APP_VERSION} Diagnostic Report (ARX)`,
      `Overall: ${r.overall_status || 'unknown'} (${r.score_passed ?? 0}/${r.total_checks ?? 12} passing)`,
      `Summary: ${r.summary_plain_english || ''}`,
      `Window: ${win.found ? `${win.client_w}x${win.client_h} @ ${win.dpi || 96} DPI (session ${win.session_id ?? 0})` : 'Not found'}`,
      `Pattern: ${currentConfig.automation.pattern} | Hive: ${currentConfig.automation.hive_color || 'blue'} | Model: ${currentConfig.vision.model_path}`,
      '--- Checks ---',
      ...(Array.isArray(r.checks) ? r.checks.map((c) => `[${String(c.status || '').toUpperCase()}] ${c.title}: ${c.summary}`) : []),
    ];
    try {
      await navigator.clipboard.writeText(lines.join('\n'));
      showBanner('doctor-feedback', 'Copied diagnostic report to clipboard.', 'ok');
    } catch {
      showBanner('doctor-feedback', 'Clipboard unavailable. Run system check inside the desktop app or copy manually.', 'warn');
    }
  }

  async function fetchDiagBundle() {
    const res = await apiFetch('/api/diagnostics/bundle', { method: 'GET' });
    if (!res || !res.code) throw new Error('No diagnostic bundle returned.');
    latestDiagBundle = res;
    const box = byId('troubleshoot-code-box');
    if (box) box.value = res.code;
    return res;
  }

  async function copyTroubleshootCode() {
    try {
      const res = await fetchDiagBundle();
      try {
        await navigator.clipboard.writeText(res.code);
        showBanner('doctor-feedback', 'Copied redacted PH-DIAG code to clipboard. Share it with ARX or paste into a GitHub Issue.', 'ok');
      } catch {
        const box = byId('troubleshoot-code-box');
        if (box) { box.focus(); box.select(); }
        showBanner('doctor-feedback', 'PH-DIAG code generated and selected — press Ctrl+C to copy.', 'warn');
      }
    } catch (err) {
      showBanner('doctor-feedback', `Could not generate PH-DIAG code: ${err.message}`, 'error');
    }
  }

  async function sendGithubIssueWithDiag() {
    try {
      const res = latestDiagBundle && latestDiagBundle.github_issue_url
        ? latestDiagBundle
        : await fetchDiagBundle();
      const box = byId('troubleshoot-code-box');
      if (box && res.code) box.value = res.code;
      if (!res.github_issue_url) throw new Error('No GitHub Issue URL returned.');
      await apiFetch('/api/ui/open-url', {
        method: 'POST',
        body: JSON.stringify({ url: res.github_issue_url }),
      });
      showBanner('doctor-feedback', 'Opened pre-filled GitHub Issue to ARX with your redacted PH-DIAG code.', 'ok');
    } catch (err) {
      showBanner('doctor-feedback', `Could not open GitHub Issue: ${err.message}`, 'error');
    }
  }

  async function decodeTroubleshootCode() {
    const input = byId('troubleshoot-decode-input');
    const out = byId('troubleshoot-decode-output');
    const code = (input?.value || '').trim();
    if (!code) {
      showBanner('doctor-feedback', 'Paste a PH-DIAG-v1-... code first.', 'warn');
      return;
    }
    try {
      const res = await apiFetch('/api/diagnostics/decode', {
        method: 'POST',
        body: JSON.stringify({ code }),
      });
      if (out) {
        out.textContent = JSON.stringify(res && res.decoded !== undefined ? res.decoded : res, null, 2);
        out.hidden = false;
      }
      showBanner('doctor-feedback', 'Decoded troubleshoot code locally (read-only).', 'ok');
    } catch (err) {
      if (out) { out.textContent = ''; out.hidden = true; }
      showBanner('doctor-feedback', `Decode failed: ${err.message}`, 'error');
    }
  }

  function renderStatus(snap) {
    if (!snap || typeof snap !== 'object') return;
    latestStatus = snap;

    const estopBanner = byId('estop-relaunch-banner');
    if (estopBanner) estopBanner.hidden = snap.emergency_stopped !== true;

    const stateKey = snap.state || 'idle';
    const meta = STATE_META[stateKey] || { label: stateKey, symbol: '●' };
    const hdrChip = byId('header-state-chip');
    if (hdrChip) hdrChip.dataset.state = stateKey;
    setText('header-state-symbol', meta.symbol);
    setText('header-state-text', meta.label.toUpperCase());

    const dashBadge = byId('dash-state-badge');
    if (dashBadge) dashBadge.dataset.state = stateKey;
    setText('dash-state-symbol', meta.symbol);
    setText('dash-state-label', meta.label);
    setText('dash-state-reason', snap.state_reason || 'Active telemetry connected.');
    if (snap.config_path) {
      setText('dash-config-path', snap.config_path);
      setText('settings-config-path', snap.config_path);
    }

    setText('kpi-state', meta.label);
    setText('kpi-estop', snap.emergency_stopped ? 'Kill-switch TRIGGERED' : 'Kill-switch armed');
    const fps = Number(snap.vision_fps || 0);
    const infMs = Number(snap.inference_ms || 0);
    const detections = Array.isArray(snap.detections) ? snap.detections : [];
    const input = snap.input || {};
    setText('kpi-fps', fps.toFixed(1));
    setText('kpi-backend', `Backend: ${snap.vision_backend || '—'}`);
    setText('kpi-detections', String(detections.length));
    setText('kpi-inference', `${infMs.toFixed(1)} ms inference`);
    setText('kpi-ticks', String(input.ticks_total ?? 0));
    setText('kpi-queue', `Queue depth: ${input.queue_depth ?? 0}`);

    renderWindowInfo(snap.window);

    const mousePill = byId('input-mouse-pill');
    if (mousePill) {
      mousePill.dataset.ok = String(Boolean(input.mouse_down));
      mousePill.textContent = input.mouse_down ? 'Mouse Down' : 'Mouse Up';
    }
    setText('input-step', input.active_step || '—');
    setText('input-target', input.last_target || '—');
    setText('input-queue-depth', String(input.queue_depth ?? 0));
    setText('input-ticks-total', String(input.ticks_total ?? 0));

    const heldContainer = byId('held-keys-list');
    if (heldContainer) {
      const held = Array.isArray(input.held_keys) ? input.held_keys : [];
      const hsig = held.join(',');
      if (heldContainer.dataset.sig !== hsig) {
        heldContainer.dataset.sig = hsig;
        clearChildren(heldContainer);
        if (held.length === 0) heldContainer.appendChild(makeEl('span', 'muted', 'None (all released)'));
        else held.forEach((k) => heldContainer.appendChild(makeEl('span', 'key-chip', k)));
      }
    }

    if (typeof snap.overlay_active === 'boolean') {
      setSwitchChecked(byId('quick-overlay-switch'), snap.overlay_active);
      if (!visionDirty) setSwitchChecked(byId('vis-overlay-switch'), snap.overlay_active);
    }

    if (typeof snap.always_on_top === 'boolean') {
      currentConfig.app.always_on_top = snap.always_on_top;
      if (document.activeElement !== byId('hdr-always-on-top')) setSwitchChecked(byId('hdr-always-on-top'), snap.always_on_top);
      if (!settingsDirty && document.activeElement !== byId('cfg-always-on-top')) setSwitchChecked(byId('cfg-always-on-top'), snap.always_on_top);
    }

    const visPill = byId('vision-conn-pill');
    if (visPill) {
      visPill.dataset.ok = String(Boolean(snap.vision_connected));
      visPill.textContent = snap.vision_connected ? 'Connected' : 'Disconnected';
    }
    setText('vis-backend', snap.vision_backend || '—');
    setText('vis-fps', fps.toFixed(1));
    setText('vis-inf-ms', `${infMs.toFixed(1)} ms`);
    setText('vis-frame-seq', String(snap.frame_seq ?? 0));
    setText('vis-overlay-status', snap.overlay_active ? 'Active' : 'Inactive');
    setText('vis-det-count', String(detections.length));

    if (snap.auth_status) renderAuthStatus(snap.auth_status);
    renderKeybindConflicts(snap.hotkey_conflicts);
    renderAITelemetry(snap);
    renderVisionHealth(snap.vision_health, snap);
    renderPreviewFrame(snap.preview_frame || snap.gameplay?.preview_frame);
    if (snap.diagnostics) renderDiagnostics(snap.diagnostics);
    if (snap.gameplay) renderGameplaySnapshot(snap.gameplay);
    if (Array.isArray(snap.models)) renderModelsTable(snap.models);
    if (snap.update_status) renderUpdateResult(snap.update_status);
    if (snap.wiki_sync) renderWikiSync(snap.wiki_sync);
    if (snap.remote_dash) renderRemoteDash(snap.remote_dash);

    renderDetectionsTable(detections);
    renderLogs(snap.logs);
    drawVisionCanvas();
    syncAnimLoopState();
  }

  // ---- Interactive Vision Preview Canvas ----
  function drawVisionCanvas() {
    const visionPanel = byId('panel-vision');
    if (visionPanel && visionPanel.hasAttribute('hidden')) return;
    const canvas = byId('vision-canvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const W = canvas.width;
    const H = canvas.height;
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = '#141311';
    ctx.fillRect(0, 0, W, H);

    ctx.strokeStyle = 'rgba(230, 169, 55, 0.08)';
    ctx.lineWidth = 1;
    for (let x = 0; x <= W; x += 48) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 0; y <= H; y += 48) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }

    const regions = settingsDirty ? readRegionsFromDOM() : currentConfig.screen_regions || {};
    ctx.font = '600 13px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
    Object.keys(regions).forEach((key) => {
      const r = regions[key];
      if (!r || !r.enabled) return;
      const rx = clamp(r.x, 0, 1) * W;
      const ry = clamp(r.y, 0, 1) * H;
      const rw = clamp(r.w, 0, 1) * W;
      const rh = clamp(r.h, 0, 1) * H;
      const color = REGION_COLORS[key] || '#d4c8b4';
      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.setLineDash(key === 'active_capture' ? [4, 4] : [8, 5]);
      ctx.strokeRect(rx + 1, ry + 1, Math.max(0, rw - 2), Math.max(0, rh - 2));
      ctx.setLineDash([]);
      ctx.fillStyle = 'rgba(20, 19, 17, 0.82)';
      const tw = ctx.measureText(key).width + 12;
      const ty = Math.min(H - 22, Math.max(4, ry + 6));
      ctx.fillRect(rx + 6, ty, tw, 20);
      ctx.fillStyle = color;
      ctx.fillText(key, rx + 12, ty + 14);
      ctx.restore();
    });

    const detections = latestStatus && Array.isArray(latestStatus.detections) ? latestStatus.detections : [];
    if (detections.length > 0) {
      detections.forEach((d) => {
        const bx = clamp(d.nx, 0, 1) * W;
        const by = clamp(d.ny, 0, 1) * H;
        const bw = clamp(d.nw, 0, 1) * W;
        const bh = clamp(d.nh, 0, 1) * H;
        const isOnnx = String(d.source || '').toLowerCase().includes('onnx');
        const boxColor = d.label === 'hazard' ? '#e85d50' : isOnnx ? '#e6a937' : '#46c496';
        ctx.save();
        ctx.strokeStyle = boxColor;
        ctx.lineWidth = 2.5;
        ctx.strokeRect(bx, by, Math.max(4, bw), Math.max(4, bh));
        const text = `${d.label || 'obj'} ${(Number(d.confidence || 0) * 100).toFixed(0)}%`;
        const tw = ctx.measureText(text).width + 12;
        const ly = by > 24 ? by - 22 : by + 2;
        ctx.fillStyle = boxColor;
        ctx.fillRect(bx, ly, tw, 20);
        ctx.fillStyle = '#141311';
        ctx.fillText(text, bx + 6, ly + 14);
        ctx.restore();
      });
    } else {
      ctx.save();
      ctx.fillStyle = 'rgba(28, 26, 22, 0.88)';
      ctx.strokeStyle = '#6f6658';
      ctx.lineWidth = 1.5;
      const bx = (W - 470) / 2;
      const by = (H - 82) / 2;
      ctx.fillRect(bx, by, 470, 82);
      ctx.strokeRect(bx, by, 470, 82);
      ctx.fillStyle = '#f2ece1';
      ctx.textAlign = 'center';
      ctx.font = '700 15px system-ui, -apple-system, sans-serif';
      ctx.fillText('Awaiting live detections from Vision Worker', W / 2, by + 32);
      ctx.fillStyle = '#a69b8a';
      ctx.font = '500 13px system-ui, -apple-system, sans-serif';
      ctx.fillText('Switch Capture Source to "synthetic" or place an .onnx model in models/', W / 2, by + 57);
      ctx.restore();
    }
  }

  function initCanvasCursor() {
    const canvas = byId('vision-canvas');
    if (!canvas) return;
    canvas.addEventListener('pointermove', (e) => {
      const rect = canvas.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) return;
      const nx = clamp((e.clientX - rect.left) / rect.width, 0, 1);
      const ny = clamp((e.clientY - rect.top) / rect.height, 0, 1);
      setText('canvas-cursor-readout', `Cursor: x=${nx.toFixed(3)}, y=${ny.toFixed(3)}`);
    });
    canvas.addEventListener('pointerleave', () => setText('canvas-cursor-readout', 'Cursor: —'));
  }

  // ---- WebSocket + Polling Fallback & Native Push Bridge ----
  window.__phReceiveStatus = (snap) => {
    if (shutdownRequested) return;
    try {
      const obj = typeof snap === 'string' ? JSON.parse(snap) : snap;
      renderStatus(obj);
      setConnectionState('ws', 'Native App');
    } catch {
      // Ignore malformed status snapshot
    }
  };

  async function refreshStatusOnce() {
    if (shutdownRequested) return;
    try {
      const snap = await apiFetch('/api/status', { method: 'GET' });
      renderStatus(snap);
      if (isNativeMode()) setConnectionState('ws', 'Native App');
      else if (!ws || ws.readyState !== WebSocket.OPEN) setConnectionState('polling', 'Polling');
    } catch {
      if (isNativeMode()) setConnectionState('offline', 'Bridge Error');
      else if (!ws || ws.readyState !== WebSocket.OPEN) setConnectionState('offline', 'Offline');
    }
  }

  function startPolling() {
    if (pollTimer || shutdownRequested) return;
    pollTimer = setInterval(refreshStatusOnce, 1500);
  }

  function stopPolling() {
    if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
  }

  function connectWebSocket() {
    if (shutdownRequested) return;
    const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
    try {
      ws = new WebSocket(`${proto}//${location.host}/ws/ui`);
    } catch {
      startPolling();
      scheduleReconnect();
      return;
    }
    ws.addEventListener('open', () => {
      wsRetryMs = 1000;
      stopPolling();
      setConnectionState('ws', 'Live WS');
    });
    ws.addEventListener('message', (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg && msg.type === 'status' && msg.data) renderStatus(msg.data);
      } catch {
        // Ignore malformed frame
      }
    });
    ws.addEventListener('close', () => {
      ws = null;
      if (shutdownRequested) return;
      setConnectionState('polling', 'Polling');
      startPolling();
      scheduleReconnect();
    });
    ws.addEventListener('error', () => {
      if (ws) { try { ws.close(); } catch { /* ignore */ } }
    });
  }

  function scheduleReconnect() {
    if (wsReconnectTimer || shutdownRequested) return;
    const delay = wsRetryMs;
    wsRetryMs = Math.min(8000, wsRetryMs * 2);
    wsReconnectTimer = setTimeout(() => { wsReconnectTimer = null; connectWebSocket(); }, delay);
  }

  // ---- Wire Controls ----
  function wireEvents() {
    byId('btn-start')?.addEventListener('click', () => sendControl({ action: 'start' }));
    byId('btn-pause')?.addEventListener('click', () => sendControl({ action: 'pause' }));
    byId('btn-resume')?.addEventListener('click', () => sendControl({ action: 'resume' }));
    byId('btn-relaunch-after-estop')?.addEventListener('click', () => sendControl({ action: 'relaunch' }));
    byId('hdr-keybind-warn')?.addEventListener('click', () => {
      const settingsTab = byId('tab-btn-settings');
      if (settingsTab) selectTab(settingsTab, { focus: false, scroll: true });
      byId('keybinds-heading')?.scrollIntoView({ behavior: prefersReducedMotion ? 'auto' : 'smooth', block: 'start' });
    });
    byId('btn-estop')?.addEventListener('click', triggerEmergencyStop);
    byId('btn-estop-header')?.addEventListener('click', triggerEmergencyStop);
    byId('btn-locate-window')?.addEventListener('click', locateWindowNow);

    const saveQuickSwitch = async (mutateFn) => {
      const cfg = deepClone(currentConfig);
      mutateFn(cfg);
      try {
        await saveConfigObject(cfg, 'dashboard');
      } catch (err) {
        appendLocalLog('error', `Quick switch save failed: ${err.message}`);
        populateConfigForms(currentConfig);
      }
    };
    byId('dash-sw-ai-gather')?.addEventListener('change', (e) => {
      const on = e.target.checked;
      saveQuickSwitch((cfg) => {
        cfg.automation.pattern = on ? 'ai_gather' : 'e_lol';
        cfg.automation.seek_detected_tokens = on;
      });
    });
    byId('quick-overlay-switch')?.addEventListener('change', (e) => {
      const enabled = e.target.checked;
      currentConfig.vision.overlay_enabled = enabled;
      setSwitchChecked(byId('vis-overlay-switch'), enabled);
      sendControl({ action: 'set_overlay', overlay_enabled: enabled });
      saveQuickSwitch((cfg) => { cfg.vision.overlay_enabled = enabled; });
    });
    byId('dash-sw-dipper')?.addEventListener('change', (e) => saveQuickSwitch((cfg) => { cfg.automation.mouse_hold_gather = e.target.checked; }));
    byId('dash-sw-sprinkler')?.addEventListener('change', (e) => saveQuickSwitch((cfg) => { cfg.automation.auto_sprinkler = e.target.checked; }));
    byId('dash-sw-drift')?.addEventListener('change', (e) => saveQuickSwitch((cfg) => { cfg.automation.drift_compensation = e.target.checked; }));
    byId('dash-sw-haste')?.addEventListener('change', (e) => saveQuickSwitch((cfg) => { cfg.automation.haste_compensation = e.target.checked; }));
    byId('dash-sw-convert')?.addEventListener('change', (e) => saveQuickSwitch((cfg) => { cfg.automation.auto_convert_bag = e.target.checked; }));
    byId('quick-focus-pause-switch')?.addEventListener('change', (e) => saveQuickSwitch((cfg) => { cfg.safety.pause_on_focus_loss = e.target.checked; }));

    // 1-Click Hive AI Mode Cards
    document.querySelectorAll('#hive-ai-cards .hive-card').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const hive = btn.dataset.hive || 'blue';
        const presetMeta = HIVE_AI_PRESETS[hive] || HIVE_AI_PRESETS.blue;
        const cfg = deepClone(currentConfig);
        cfg.automation.hive_color = hive;
        cfg.automation.pattern = 'ai_gather';
        cfg.automation.seek_detected_tokens = true;
        cfg.automation.field = presetMeta.field;
        cfg.automation.target_priority = presetMeta.target_priority.slice();
        cfg.automation.precise_target_hold = presetMeta.precise_target_hold;
        cfg.automation.bubble_mark_chain = presetMeta.bubble_mark_chain;
        if (cfg.presets.saved && cfg.presets.saved[presetMeta.presetId]) {
          cfg.presets.active = presetMeta.presetId;
        }
        try {
          await saveConfigObject(cfg, 'gather');
          showBanner('gather-feedback', `Switched to ${hive.toUpperCase()} Hive AI mode (${presetMeta.field}).`, 'ok');
        } catch (err) {
          showBanner('gather-feedback', `Hive AI switch failed: ${err.message}`, 'error');
        }
      });
    });

    // Presets & Gather
    byId('preset-select')?.addEventListener('change', (e) => updatePresetPreview(e.target.value));
    byId('btn-preset-activate')?.addEventListener('click', async () => {
      const id = byId('preset-select')?.value;
      const res = await handlePresetOp('activate', { id });
      if (res) showBanner('gather-feedback', `Activated preset "${id}".`, 'ok');
    });
    byId('btn-preset-duplicate')?.addEventListener('click', async () => {
      const id = byId('preset-select')?.value;
      const targetName = (byId('preset-name-input')?.value || '').trim();
      const res = await handlePresetOp('duplicate', { id, target_name: targetName });
      if (res) showBanner('gather-feedback', 'Duplicated preset.', 'ok');
    });
    byId('btn-preset-rename')?.addEventListener('click', async () => {
      const id = byId('preset-select')?.value;
      const targetName = (byId('preset-name-input')?.value || '').trim();
      if (!targetName) { showBanner('gather-feedback', 'Enter a new preset name first.', 'warn'); return; }
      const res = await handlePresetOp('rename', { id, target_name: targetName });
      if (res) showBanner('gather-feedback', `Renamed preset to "${targetName}".`, 'ok');
    });
    byId('btn-preset-delete')?.addEventListener('click', async () => {
      const id = byId('preset-select')?.value;
      const res = await handlePresetOp('delete', { id });
      if (res) showBanner('gather-feedback', `Deleted custom preset "${id}".`, 'ok');
    });
    byId('btn-preset-json')?.addEventListener('click', openPresetJsonDialog);
    byId('btn-preset-copy-json')?.addEventListener('click', async () => {
      const text = byId('preset-json-textarea')?.value || '';
      try {
        await navigator.clipboard.writeText(text);
        showBanner('preset-json-feedback', 'Copied preset JSON to clipboard.', 'ok');
      } catch {
        showBanner('preset-json-feedback', 'Select text in the box and copy manually.', 'warn');
      }
    });
    byId('btn-preset-import-submit')?.addEventListener('click', async () => {
      const raw = byId('preset-json-textarea')?.value || '';
      const importId = (byId('preset-import-id')?.value || '').trim();
      let parsed;
      try { parsed = JSON.parse(raw); }
      catch (err) { showBanner('preset-json-feedback', `Invalid JSON: ${err.message}`, 'error'); return; }
      const presetObj = parsed && parsed.preset ? parsed.preset : parsed;
      const id = importId || (parsed && parsed.id) || `custom_${Date.now()}`;
      try {
        const res = await apiFetch('/api/presets', {
          method: 'POST',
          body: JSON.stringify({ op: 'import', id, preset: presetObj }),
        });
        if (res && res.config) currentConfig = mergeConfig(res.config);
        renderPresetSelector();
        showBanner('preset-json-feedback', `Imported preset "${id}".`, 'ok');
      } catch (err) {
        showBanner('preset-json-feedback', `Import failed: ${err.message}`, 'error');
      }
    });

    const beeSlider = byId('gather-bee-count');
    if (beeSlider) {
      beeSlider.addEventListener('input', () => {
        setText('gather-bee-count-val', beeSlider.value);
        setRangeProgress(beeSlider);
        setDirtyFlag('gather', true);
      });
    }
    byId('btn-plan-route')?.addEventListener('click', async () => {
      const target_field = byId('gather-field')?.value || 'Pine Tree';
      const bee_count = Number(byId('gather-bee-count')?.value ?? 45);
      try {
        const res = await sendGameplayAction('plan_route', { start: 'Hive', target_field, bee_count });
        const route = res?.result || res?.gameplay?.route_preview;
        if (route) renderRoutePreview(route);
        else showBanner('gather-feedback', `Route request queued: Hive → ${target_field} (${bee_count} bees).`, 'ok');
      } catch (err) {
        showBanner('gather-feedback', `Route preview failed: ${err.message}`, 'error');
      }
    });

    byId('btn-validate-dsl')?.addEventListener('click', async () => {
      try {
        const res = await sendGameplayAction('compile_pattern', {
          name: byId('gather-pattern')?.value || 'e_lol',
          base_movespeed: Number(byId('gather-move-speed')?.value ?? 28),
          pattern_width: Number(byId('gather-pattern-width')?.value ?? 5),
          haste_compensation: Boolean(byId('gather-haste-comp')?.checked),
          custom_pattern_dsl: byId('gather-pattern-dsl')?.value || '',
        });
        const pat = res?.result || res?.gameplay?.pattern_preview;
        if (pat && pat.valid === false) showBanner('dsl-validation-msg', `Invalid DSL: ${pat.error}`, 'error');
        else showBanner('dsl-validation-msg', pat ? `Valid DSL (${(pat.steps || []).length} steps).` : 'DSL validation request sent to vision worker.', 'ok');
      } catch (err) {
        showBanner('dsl-validation-msg', `DSL validation failed: ${err.message}`, 'error');
      }
    });

    byId('btn-test-jelly')?.addEventListener('click', async () => {
      try {
        await sendGameplayAction('check_auto_jelly', {
          roll_result: 'Basic',
          target: byId('tool-jelly-target')?.value || 'Mythic',
          pause_on_hive_combo: Boolean(byId('tool-jelly-pause-combo')?.checked),
          hive_combo_warning_detected: true,
        });
        setText('tool-jelly-result', 'Combo check dispatched (auto-pause verified when guard is ON).');
      } catch (err) {
        setText('tool-jelly-result', `Error: ${err.message}`);
      }
    });
    byId('btn-plan-feed')?.addEventListener('click', async () => {
      try {
        await sendGameplayAction('plan_auto_feed', {
          treat_name: byId('tool-feed-treat')?.value || 'Treat',
          amount: Number(byId('tool-feed-amount')?.value ?? 50),
          grid_view: Boolean(byId('tool-feed-grid-view')?.checked),
        });
        setText('tool-feed-result', 'Feed sequence dispatched (includes close-bee-menu post-step).');
      } catch (err) {
        setText('tool-feed-result', `Error: ${err.message}`);
      }
    });
    byId('buy-treats-chips')?.addEventListener('click', (e) => {
      const chip = e.target instanceof Element ? e.target.closest('button[data-treat-qty]') : null;
      if (!chip) return;
      const amtEl = byId('tool-buy-treats-amount');
      if (amtEl) {
        amtEl.value = String(chip.dataset.treatQty || '1000');
        setDirtyFlag('gather', true);
        scheduleAutoSaveConfig('gather');
      }
    });
    byId('btn-buy-treats-now')?.addEventListener('click', async () => {
      const parsed = parseShorthandAmount(byId('tool-buy-treats-amount')?.value);
      if (parsed === null) {
        setText('tool-buy-treats-result', 'Invalid treat amount. Enter a whole quantity between 1 and 1,000T (e.g., 100k, 1.25M, 1T, 10T).');
        return;
      }
      const amount = parsed;
      const walk_from_hive = Boolean(byId('tool-buy-treats-walk')?.checked);
      const feed_after = Boolean(byId('tool-buy-treats-feed')?.checked);
      try {
        await sendGameplayAction('buy_treats', {
          amount,
          walk_from_hive,
          feed_after,
          treat_name: 'Treat',
          run_now: true,
        });
        setText('tool-buy-treats-result', `Queued buy_treats: ${amount.toLocaleString()} Treats${feed_after ? ' + feed after' : ''}.`);
      } catch (err) {
        setText('tool-buy-treats-result', `Error: ${err.message}`);
      }
    });
    byId('btn-solve-mm')?.addEventListener('click', async () => {
      try {
        await sendGameplayAction('solve_memory_match', { grid_shape: [4, 4] });
        setText('tool-mm-result', 'Memory Match scan requested (4×4 dHash).');
      } catch (err) {
        setText('tool-mm-result', `Error: ${err.message}`);
      }
    });

    const gatherPanel = byId('panel-gather');
    if (gatherPanel) {
      gatherPanel.addEventListener('change', (e) => {
        if (e.target && e.target.id !== 'preset-select' && e.target.id !== 'preset-name-input' && e.target.type !== 'file') {
          setDirtyFlag('gather', true);
          scheduleAutoSaveConfig('gather');
        }
      });
    }
    byId('btn-save-gather')?.addEventListener('click', async () => {
      hideBanner('gather-feedback');
      try { await saveConfigObject(collectFullConfig(), 'gather'); }
      catch (err) { showBanner('gather-feedback', `Save failed: ${err.message}`, 'error'); }
    });

    // Timers & Beesmas
    const timersPanel = byId('panel-timers');
    if (timersPanel) {
      timersPanel.addEventListener('change', (e) => {
        if (e.target && !e.target.dataset.role) {
          setDirtyFlag('timers', true);
          scheduleAutoSaveConfig('timers');
        }
      });
    }
    byId('btn-save-timers')?.addEventListener('click', async () => {
      hideBanner('timers-feedback');
      try { await saveConfigObject(collectFullConfig(), 'timers'); }
      catch (err) { showBanner('timers-feedback', `Save failed: ${err.message}`, 'error'); }
    });
    byId('btn-reset-timers')?.addEventListener('click', async () => {
      try {
        await sendGameplayAction('reset_timers', { scope: 'all' });
        showBanner('timers-feedback', 'Timer reset requested for planters, stations, and dispensers.', 'ok');
      } catch (err) {
        showBanner('timers-feedback', `Reset failed: ${err.message}`, 'error');
      }
    });

    // Vision
    const wireRange = (sliderId, labelId) => {
      const slider = byId(sliderId);
      if (!slider) return;
      slider.addEventListener('input', () => {
        setDirtyFlag('vision', true);
        setText(labelId, Number(slider.value).toFixed(2));
        setRangeProgress(slider);
      });
      slider.addEventListener('change', () => {
        setDirtyFlag('vision', true);
        scheduleAutoSaveConfig('vision');
      });
    };
    wireRange('vis-conf-slider', 'vis-conf-val');
    wireRange('vis-iou-slider', 'vis-iou-val');
    wireRange('vis-opacity-slider', 'vis-opacity-val');

    ['vis-target-fps', 'vis-capture-source', 'vis-capture-mode', 'vis-model-path', 'vis-hybrid-switch', 'vis-hud-cal-switch'].forEach((id) => {
      byId(id)?.addEventListener('change', () => {
        setDirtyFlag('vision', true);
        scheduleAutoSaveConfig('vision');
      });
    });
    byId('vis-live-preview-switch')?.addEventListener('change', async (e) => {
      const cfg = deepClone(currentConfig);
      cfg.vision.live_preview_enabled = e.target.checked;
      try { await saveConfigObject(cfg, 'vision'); }
      catch (err) { appendLocalLog('error', `Failed to save preview toggle: ${err.message}`); }
    });
    byId('btn-capture-preview')?.addEventListener('click', async () => {
      try {
        await sendGameplayAction('capture_preview', {});
        appendLocalLog('info', 'Requested immediate camera preview snapshot.');
      } catch (err) {
        appendLocalLog('error', `Capture test frame failed: ${err.message}`);
      }
    });
    byId('vis-overlay-switch')?.addEventListener('change', (e) => {
      const enabled = e.target.checked;
      currentConfig.vision.overlay_enabled = enabled;
      setSwitchChecked(byId('quick-overlay-switch'), enabled);
      sendControl({ action: 'set_overlay', overlay_enabled: enabled });
      scheduleAutoSaveConfig('vision');
    });
    byId('vision-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      try { await saveConfigObject(collectFullConfig(), 'vision'); }
      catch (err) { setText('vision-save-msg', `Error: ${err.message}`); }
    });
    byId('btn-refresh-models')?.addEventListener('click', async () => {
      try {
        await sendGameplayAction('inspect_models', {});
        appendLocalLog('info', 'Requested .onnx model scan.');
      } catch (err) {
        appendLocalLog('error', `Model refresh failed: ${err.message}`);
      }
    });

    // Self-Troubleshooter (12-check Auto-Doctor)
    byId('btn-run-diagnostics')?.addEventListener('click', runDiagnosticsCheck);
    byId('btn-autofix-all')?.addEventListener('click', () => applyDiagnosticFix('fix_all', 'All Fixable Issues'));
    byId('btn-copy-diagnostics')?.addEventListener('click', copyDiagnosticReport);
    byId('btn-copy-troubleshoot-code')?.addEventListener('click', copyTroubleshootCode);
    byId('btn-send-github-issue')?.addEventListener('click', sendGithubIssueWithDiag);
    byId('btn-decode-troubleshoot')?.addEventListener('click', decodeTroubleshootCode);

    // Header Account Chip & Password Visibility Toggles
    byId('btn-account-header')?.addEventListener('click', async () => {
      if (latestAuthStatus && latestAuthStatus.configured && latestAuthStatus.unlocked) {
        try {
          const res = await apiFetch('/api/auth/lock', { method: 'POST', body: '{}' });
          renderAuthStatus(res?.auth_status || res);
        } catch (err) {
          appendLocalLog('error', `Lock failed: ${err.message}`);
        }
        return;
      }
      const settingsTab = byId('tab-btn-settings');
      if (settingsTab) selectTab(settingsTab, { focus: false, scroll: true });
      byId('local-account-section')?.scrollIntoView({ behavior: prefersReducedMotion ? 'auto' : 'smooth', block: 'start' });
    });

    document.querySelectorAll('.pwd-toggle-btn[data-pwd-target]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const input = byId(btn.dataset.pwdTarget);
        if (!input) return;
        const showing = input.type === 'text';
        input.type = showing ? 'password' : 'text';
        btn.setAttribute('aria-pressed', String(!showing));
        btn.textContent = showing ? 'Show' : 'Hide';
        btn.setAttribute('aria-label', showing ? 'Show password' : 'Hide password');
      });
    });

    // On-Device Local Account Forms
    byId('local-auth-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      hideBanner('local-auth-feedback');
      const username = (byId('local-auth-username')?.value || '').trim();
      const current_password = byId('local-auth-current-password')?.value || '';
      const new_password = byId('local-auth-new-password')?.value || '';
      const lock_on_startup = Boolean(byId('local-auth-startup-lock')?.checked);
      try {
        const res = await apiFetch('/api/auth/setup', {
          method: 'POST',
          body: JSON.stringify({ username, current_password, new_password, lock_on_startup }),
        });
        if (res?.auth_status) renderAuthStatus(res.auth_status);
        if (res?.status) renderStatus(res.status);
        const curEl = byId('local-auth-current-password');
        const newEl = byId('local-auth-new-password');
        if (curEl) curEl.value = '';
        if (newEl) newEl.value = '';
        showBanner('local-auth-feedback', 'On-device local account saved securely on this PC.', 'ok');
      } catch (err) {
        showBanner('local-auth-feedback', `Account update failed: ${err.message}`, 'error');
      }
    });

    byId('local-auth-startup-lock')?.addEventListener('change', async (e) => {
      if (!latestAuthStatus?.configured || !latestAuthStatus?.unlocked) return;
      try {
        const res = await apiFetch('/api/auth/toggle-startup-lock', {
          method: 'POST',
          body: JSON.stringify({ lock_on_startup: e.target.checked }),
        });
        if (res?.auth_status) renderAuthStatus(res.auth_status);
      } catch (err) {
        showBanner('local-auth-feedback', `Startup lock toggle failed: ${err.message}`, 'error');
        setSwitchChecked(e.target, !e.target.checked);
      }
    });

    byId('btn-local-auth-lock-now')?.addEventListener('click', async () => {
      try {
        const res = await apiFetch('/api/auth/lock', { method: 'POST', body: '{}' });
        if (res?.auth_status) renderAuthStatus(res.auth_status);
      } catch (err) {
        showBanner('local-auth-feedback', `Lock failed: ${err.message}`, 'error');
      }
    });

    byId('btn-local-auth-reset')?.addEventListener('click', async () => {
      const confirm_phrase = (byId('local-auth-reset-input')?.value || '').trim();
      try {
        const res = await apiFetch('/api/auth/reset-local', {
          method: 'POST',
          body: JSON.stringify({ confirm_phrase }),
        });
        if (res?.auth_status) renderAuthStatus(res.auth_status);
        if (res?.status) renderStatus(res.status);
        const inp = byId('local-auth-reset-input');
        if (inp) inp.value = '';
        const det = byId('local-auth-reset-details');
        if (det) det.open = false;
        showBanner('local-auth-feedback', 'Local lock reset on this PC. Your config.json presets were preserved.', 'ok');
      } catch (err) {
        showBanner('local-auth-feedback', `Reset failed: ${err.message}`, 'error');
      }
    });

    byId('local-auth-unlock-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      hideBanner('unlock-error-msg');
      const username = (byId('unlock-username')?.value || '').trim();
      const password = byId('unlock-password')?.value || '';
      try {
        const res = await apiFetch('/api/auth/login', {
          method: 'POST',
          body: JSON.stringify({ username, password }),
        });
        if (res?.auth_status) renderAuthStatus(res.auth_status);
        if (res?.status) renderStatus(res.status);
        fetchConfig();
        runDiagnosticsCheck();
      } catch (err) {
        showBanner('unlock-error-msg', `Unlock failed: ${err.message}`, 'error');
      }
    });

    // Settings
    const settingsForm = byId('settings-form');
    if (settingsForm) {
      settingsForm.addEventListener('input', () => setDirtyFlag('settings', true));
      settingsForm.addEventListener('change', (e) => {
        const t = e.target;
        if (t instanceof Element && (t.getAttribute('type') === 'file' || t.closest('#local-account-section'))) return;
        setDirtyFlag('settings', true);
        scheduleAutoSaveConfig('settings');
      });
    }
    byId('btn-save-config')?.addEventListener('click', async () => {
      hideBanner('settings-feedback');
      try { await saveConfigObject(collectFullConfig(), 'settings'); }
      catch (err) { showBanner('settings-feedback', `Failed to save config.json: ${err.message}`, 'error'); }
    });
    byId('btn-reset-config')?.addEventListener('click', resetConfigDefaults);
    byId('btn-check-updates')?.addEventListener('click', checkUpdatesNow);
    byId('btn-stage-update')?.addEventListener('click', stageUpdateNow);
    byId('btn-stage-update-bar')?.addEventListener('click', stageUpdateNow);
    byId('btn-apply-update')?.addEventListener('click', applyUpdateNow);
    byId('btn-apply-update-bar')?.addEventListener('click', applyUpdateNow);
    byId('btn-rollback-update')?.addEventListener('click', rollbackUpdateNow);
    byId('btn-dismiss-update-bar')?.addEventListener('click', () => {
      const ver = latestUpdateInfo?.latest_version || '';
      if (ver) {
        dismissedUpdateVersion = ver;
        try { localStorage.setItem('ph_dismissed_upd', ver); } catch { /* ignore */ }
      }
      const bar = byId('smart-update-bar');
      if (bar) bar.hidden = true;
    });

    const toggleAlwaysOnTop = (enabled, otherId) => {
      currentConfig.app.always_on_top = enabled;
      setSwitchChecked(byId(otherId), enabled);
      sendControl({ action: 'set_always_on_top', always_on_top: enabled });
      scheduleAutoSaveConfig('settings');
    };
    byId('hdr-always-on-top')?.addEventListener('change', (e) => toggleAlwaysOnTop(e.target.checked, 'cfg-always-on-top'));
    byId('cfg-always-on-top')?.addEventListener('change', (e) => toggleAlwaysOnTop(e.target.checked, 'hdr-always-on-top'));
    byId('cfg-compact-mode')?.addEventListener('change', (e) => {
      document.documentElement.dataset.compact = String(e.target.checked);
      setDirtyFlag('settings', true);
    });
    byId('btn-revo-size')?.addEventListener('click', () => {
      const wEl = byId('cfg-win-width');
      const hEl = byId('cfg-win-height');
      if (wEl) wEl.value = '720';
      if (hEl) hEl.value = '500';
      setSwitchChecked(byId('cfg-compact-mode'), true);
      document.documentElement.dataset.compact = 'true';
      setDirtyFlag('settings', true);
      scheduleAutoSaveConfig('settings');
      showBanner('settings-feedback', 'Preset set to Revo Size (720×500, compact). Auto-saving to config.json…', 'ok');
    });

    byId('btn-sync-wiki')?.addEventListener('click', syncWikiNow);

    const previewUI = () => {
      applyAppearance(readAppearanceFromDOM());
      setDirtyFlag('settings', true);
    };
    const bindSliderUI = (id, valId, lo, hi, fmt) => {
      const el = byId(id);
      if (!el) return;
      el.addEventListener('input', (e) => {
        setText(valId, fmt(clamp(e.target.value, lo, hi)));
        setRangeProgress(e.target);
        previewUI();
      });
      el.addEventListener('change', () => scheduleAutoSaveConfig('settings'));
    };

    byId('cfg-ui-theme')?.addEventListener('change', previewUI);
    byId('cfg-ui-font-vibe')?.addEventListener('change', previewUI);
    byId('btn-reset-font-vibe')?.addEventListener('click', () => {
      const fvEl = byId('cfg-ui-font-vibe');
      if (fvEl) fvEl.value = 'clean_sans';
      document.documentElement.dataset.fontVibe = 'clean_sans';
      previewUI();
      scheduleAutoSaveConfig('settings');
    });
    byId('cfg-ui-anim-bg')?.addEventListener('change', previewUI);
    byId('cfg-ui-auto-accent')?.addEventListener('change', previewUI);
    byId('cfg-ui-translucent-cards')?.addEventListener('change', previewUI);
    byId('cfg-ui-glow-effects')?.addEventListener('change', previewUI);
    byId('cfg-ui-eco-pause')?.addEventListener('change', previewUI);
    bindSliderUI('cfg-ui-bg-dim', 'cfg-ui-bg-dim-val', 0.20, 0.98, (v) => v.toFixed(2));
    bindSliderUI('cfg-ui-anim-speed', 'cfg-ui-anim-speed-val', 0.25, 3.00, (v) => `${v.toFixed(2)}×`);
    bindSliderUI('cfg-ui-anim-intensity', 'cfg-ui-anim-intensity-val', 0.25, 2.00, (v) => `${Math.round(v * 100)}%`);
    bindSliderUI('cfg-ui-card-opacity', 'cfg-ui-card-opacity-val', 0.45, 1.00, (v) => v.toFixed(2));

    const onCustomAccent = () => {
      setSwitchChecked(byId('cfg-ui-auto-accent'), false);
      previewUI();
    };
    byId('cfg-ui-custom-accent')?.addEventListener('input', onCustomAccent);
    byId('cfg-ui-custom-accent')?.addEventListener('change', onCustomAccent);
    byId('ui-accent-swatches')?.addEventListener('click', (e) => {
      const btn = e.target instanceof Element ? e.target.closest('.accent-swatch[data-accent]') : null;
      if (!btn) return;
      const ca = byId('cfg-ui-custom-accent');
      if (ca) ca.value = normalizeHex(btn.dataset.accent, '#f59e0b');
      setSwitchChecked(byId('cfg-ui-auto-accent'), false);
      previewUI();
      scheduleAutoSaveConfig('settings');
    });

    byId('anim-cat-pills')?.addEventListener('click', (e) => {
      const pill = e.target instanceof Element ? e.target.closest('.anim-pill[data-anim-cat]') : null;
      if (!pill) return;
      setAnimCategoryFilter(pill.dataset.animCat, true);
    });
    byId('btn-cycle-anim-bg')?.addEventListener('click', () => {
      const pool = activeAnimCat === 'all'
        ? ANIM_LIST.map((a) => a.id)
        : ANIM_LIST.filter((a) => a.cat === activeAnimCat).map((a) => a.id);
      if (!pool.length) return;
      const sel = byId('cfg-ui-anim-bg');
      const cur = sel?.value || activeAnimCfg.anim;
      const next = pool[(pool.indexOf(cur) + 1) % pool.length];
      if (sel) sel.value = next;
      previewUI();
      scheduleAutoSaveConfig('settings');
    });
    byId('btn-toggle-anim-motion')?.addEventListener('click', () => {
      motionPaused = !motionPaused;
      syncMotionButton();
      syncAnimLoopState();
    });

    byId('cfg-ui-bg-upload')?.addEventListener('change', (e) => {
      const file = e.target.files && e.target.files[0];
      if (file) handleBackgroundUpload(file);
    });
    byId('btn-ui-bg-clear')?.addEventListener('click', async () => {
      try {
        await apiFetch('/api/ui/background', { method: 'POST', body: JSON.stringify({ data_uri: '' }) });
        applyBackgroundMedia('');
        const inp = byId('cfg-ui-bg-upload');
        if (inp) inp.value = '';
        setText('ui-bg-feedback', 'Background cleared.');
      } catch (err) {
        setText('ui-bg-feedback', `Clear failed: ${err.message}`);
      }
    });
    byId('cfg-ui-sprite-upload')?.addEventListener('change', (e) => {
      if (e.target.files && e.target.files.length) handleSpriteUpload(e.target.files);
    });
    byId('btn-ui-sprite-clear')?.addEventListener('click', async () => {
      try {
        await apiFetch('/api/ui/sprites', { method: 'POST', body: JSON.stringify({ sprites: [] }) });
        applySprites([]);
        const inp = byId('cfg-ui-sprite-upload');
        if (inp) inp.value = '';
        setText('ui-sprite-feedback', 'Custom sprites cleared (using built-in stickers).');
      } catch (err) {
        setText('ui-sprite-feedback', `Clear failed: ${err.message}`);
      }
    });

    document.addEventListener('visibilitychange', () => syncAnimLoopState());
    window.addEventListener('resize', () => {
      if (activeAnimCfg.anim !== 'none') renderAnimFrame(animSimTime);
    });
    window.addEventListener('pagehide', () => {
      revokeBgBlobUrl();
      revokeSpriteBlobUrls();
    });
    if (reducedMotionMq) {
      const onRmChange = (ev) => {
        prefersReducedMotion = Boolean(ev.matches);
        syncAnimLoopState({ forceFrame: true });
      };
      if (typeof reducedMotionMq.addEventListener === 'function') reducedMotionMq.addEventListener('change', onRmChange);
      else if (typeof reducedMotionMq.addListener === 'function') reducedMotionMq.addListener(onRmChange);
    }

    window.addEventListener('keydown', (e) => {
      if (capturingKey || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
      const target = e.target;
      if (target instanceof Element && target.closest('input, textarea, select, [contenteditable]')) return;
      const pressed = formatCapturedKey(e).toLowerCase();
      if (!pressed) return;
      const kb = currentConfig.keybinds || {};
      const pauseKey = String(kb.toggle_pause || 'F1').toLowerCase();
      const overlayKey = String(kb.toggle_overlay || 'F2').toLowerCase();
      const stopKey = String(kb.emergency_stop || 'F3').toLowerCase();
      if (pressed === stopKey) {
        e.preventDefault();
        triggerEmergencyStop();
      } else if (pressed === pauseKey) {
        e.preventDefault();
        if (latestStatus?.emergency_stopped === true || latestStatus?.state === 'emergency_stopped') {
          sendControl({ action: 'relaunch' });
        } else {
          sendControl({ action: 'toggle_pause' });
        }
      } else if (pressed === overlayKey) {
        e.preventDefault();
        const cur = typeof latestStatus?.overlay_active === 'boolean'
          ? latestStatus.overlay_active
          : Boolean(currentConfig.vision.overlay_enabled);
        const next = !cur;
        currentConfig.vision.overlay_enabled = next;
        setSwitchChecked(byId('quick-overlay-switch'), next);
        setSwitchChecked(byId('vis-overlay-switch'), next);
        sendControl({ action: 'set_overlay', overlay_enabled: next });
      }
    });

    byId('btn-remote-dash-apply')?.addEventListener('click', applyRemoteDash);
    byId('btn-copy-remote-url')?.addEventListener('click', async () => {
      const url = ((latestRemoteDash && latestRemoteDash.url) || byId('remote-dash-url')?.textContent || '').trim();
      if (!url || url === '—' || !/^https?:\/\//i.test(url)) {
        showBanner('remote-dash-feedback', 'Remote Dashboard is not running yet — turn it ON and click Apply & Save first.', 'warn');
        return;
      }
      try {
        await navigator.clipboard.writeText(url);
        showBanner('remote-dash-feedback', `Copied Remote Dashboard link: ${url}`, 'ok');
      } catch {
        showBanner('remote-dash-feedback', `Open this link in your phone/tablet browser: ${url}`, 'warn');
      }
    });
  }

  function disableBrowserisms() {
    document.addEventListener('contextmenu', (e) => {
      const target = e.target;
      if (target instanceof Element && target.closest('input, textarea, [contenteditable]')) return;
      e.preventDefault();
    });
    window.addEventListener('keydown', (e) => {
      if (capturingKey) return;
      const key = e.key ? e.key.toLowerCase() : '';
      if (e.key === 'F5' || ((e.ctrlKey || e.metaKey) && key === 'r')) e.preventDefault();
    });
  }

  // ---- Boot ----
  function init() {
    syncSwitchFallback();
    initTabs();
    initAccordion();
    initShutdownDialog();
    try { initLockDialog(); } catch (err) { console.error(err); }
    initCanvasCursor();
    try { buildKeybindGrid(); } catch (err) { console.error(err); }
    syncMotionButton();
    setAnimCategoryFilter('all', false);
    try { populateConfigForms(currentConfig); } catch (err) { console.error(err); }
    wireEvents();
    drawVisionCanvas();

    if (isNativeMode()) {
      setConnectionState('ws', 'Native App');
      const netRow = byId('headless-network-row');
      if (netRow) netRow.hidden = true;
      disableBrowserisms();
      fetchAuthStatus();
      fetchConfig();
      refreshStatusOnce();
      runDiagnosticsCheck();
      fetchBackgroundImage();
      fetchSprites();
      fetchWikiSyncStatus();
      fetchRemoteDashStatus();
      return;
    }

    fetchAuthStatus();
    fetchConfig();
    refreshStatusOnce();
    runDiagnosticsCheck();
    fetchBackgroundImage();
    fetchSprites();
    fetchWikiSyncStatus();
    fetchRemoteDashStatus();
    startPolling();
    connectWebSocket();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
