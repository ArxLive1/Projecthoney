// Projecthoney Desktop — Frontend Control Logic (v0.8.0-alpha)
// Created & Credited to ARX
// SPDX-License-Identifier: MIT

(() => {
  'use strict';

  const APP_VERSION = '0.8.0-alpha';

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
      auto_resume_on_focus: false,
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
      hud_calibration_overlay: false,
    },
    screen_regions: {
      active_capture: { label: 'Full Roblox Client Area', enabled: true, x: 0.0, y: 0.0, w: 1.0, h: 1.0 },
      field_play_area: { label: 'Field & Token Detection Zone', enabled: true, x: 0.06, y: 0.14, w: 0.88, h: 0.74 },
      top_hud_bars: { label: 'Pollen & Health HUD Strip', enabled: true, x: 0.20, y: 0.01, w: 0.60, h: 0.09 },
      hotbar_slots: { label: 'Bottom Action Hotbar', enabled: true, x: 0.25, y: 0.89, w: 0.50, h: 0.10 },
    },
    automation: {
      field: 'Pine Tree',
      bee_count: 45,
      pattern: 'ai_gather',
      hive_color: 'blue',
      pattern_width: 5,
      move_speed: 28.0,
      haste_compensation: true,
      custom_pattern_dsl: '',
      mouse_hold_gather: true,
      seek_detected_tokens: true,
      auto_sprinkler: true,
      sprinkler_slot: 1,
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
  const ANIM_SET = new Set(['none', 'honeycomb_pulse', 'golden_particles']);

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
  const prefersReducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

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

  async function saveConfigObject(cfg, source = 'settings') {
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
      showBanner('settings-feedback', `Updated "${key}" to ${mapped}. Save to persist to config.json.`, 'ok');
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

  function applyAppearance(uiCfg) {
    const ui = uiCfg || currentConfig.ui || {};
    const theme = THEME_SET.has(ui.theme_preset) ? ui.theme_preset : 'obsidian_amber';
    const anim = ANIM_SET.has(ui.animated_background) ? ui.animated_background : 'none';
    const dim = clamp(ui.bg_dim_opacity ?? 0.85, 0.50, 0.98);
    document.documentElement.dataset.theme = theme;
    const bg = byId('app-bg-layer');
    if (bg) bg.dataset.anim = anim;
    document.documentElement.style.setProperty('--bg-dim', dim.toFixed(2));
  }

  function applyBackgroundImage(dataUri) {
    const bg = byId('app-bg-layer');
    if (!bg) return;
    if (typeof dataUri === 'string' && dataUri.startsWith('data:image/')) {
      bg.style.backgroundImage = `url("${dataUri.replace(/["\\\r\n]/g, '')}")`;
      bg.dataset.hasImg = 'true';
    } else {
      bg.style.backgroundImage = '';
      bg.dataset.hasImg = 'false';
    }
  }

  async function fetchBackgroundImage() {
    try {
      const res = await apiFetch('/api/ui/background', { method: 'GET' });
      const uri = res && typeof res.data_uri === 'string' ? res.data_uri : '';
      if (uri) applyBackgroundImage(uri);
    } catch {
      // Silently ignore if empty or unavailable on boot
    }
  }

  function resizeImageToDataURI(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(new Error('Could not read image file.'));
      reader.onload = () => {
        const img = new Image();
        img.onerror = () => reject(new Error('Unsupported image format.'));
        img.onload = () => {
          const maxDim = 1280;
          let w = img.naturalWidth || img.width || 1;
          let h = img.naturalHeight || img.height || 1;
          const scale = Math.min(1, maxDim / Math.max(w, h));
          w = Math.max(1, Math.round(w * scale));
          h = Math.max(1, Math.round(h * scale));
          const canvas = document.createElement('canvas');
          canvas.width = w;
          canvas.height = h;
          const ctx = canvas.getContext('2d');
          if (!ctx) { reject(new Error('Canvas unavailable.')); return; }
          ctx.drawImage(img, 0, 0, w, h);
          const qualities = [0.82, 0.72, 0.62, 0.50, 0.40, 0.30, 0.22];
          let uri = '';
          for (const q of qualities) {
            uri = canvas.toDataURL('image/jpeg', q);
            if (uri.length <= 122880) break;
          }
          if (uri.length > 122880) {
            reject(new Error('Image is still larger than 120 KB after compression.'));
            return;
          }
          resolve(uri);
        };
        img.src = String(reader.result || '');
      };
      reader.readAsDataURL(file);
    });
  }

  async function handleBackgroundUpload(file) {
    if (!file) return;
    setText('ui-bg-feedback', 'Compressing…');
    try {
      const dataUri = await resizeImageToDataURI(file);
      await apiFetch('/api/ui/background', { method: 'POST', body: JSON.stringify({ data_uri: dataUri }) });
      applyBackgroundImage(dataUri);
      setText('ui-bg-feedback', `Saved (${Math.round(dataUri.length / 1024)} KB)`);
    } catch (err) {
      setText('ui-bg-feedback', `Error: ${err.message}`);
    }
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
      setSwitchChecked(byId('vis-hud-cal-switch'), cfg.vision.hud_calibration_overlay);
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
      setSwitchChecked(byId('cfg-pause-focus'), cfg.safety.pause_on_focus_loss);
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
      const anEl = byId('cfg-ui-anim-bg');
      if (anEl) anEl.value = ANIM_SET.has(ui.animated_background) ? ui.animated_background : 'none';
      const dimEl = byId('cfg-ui-bg-dim');
      if (dimEl) {
        const dv = clamp(ui.bg_dim_opacity ?? 0.85, 0.50, 0.98);
        dimEl.value = dv.toFixed(2);
        setText('cfg-ui-bg-dim-val', dv.toFixed(2));
        setRangeProgress(dimEl);
      }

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
    cfg.automation.haste_compensation = Boolean(byId('gather-haste-comp')?.checked);
    cfg.automation.mouse_hold_gather = Boolean(byId('cfg-mouse-gather')?.checked);
    cfg.automation.seek_detected_tokens = Boolean(byId('cfg-seek-tokens')?.checked);
    cfg.automation.eco_mode = Boolean(byId('ai-eco-mode')?.checked);
    cfg.automation.loot_mode = Boolean(byId('ai-loot-mode')?.checked);
    cfg.automation.duped_token_priority = Boolean(byId('ai-duped-priority')?.checked);
    cfg.automation.precise_target_hold = Boolean(byId('ai-precise-hold')?.checked);
    cfg.automation.bubble_mark_chain = Boolean(byId('ai-bubble-mark-chain')?.checked);
    cfg.automation.hazard_dodge = Boolean(byId('ai-hazard-dodge')?.checked);
    cfg.automation.auto_sprinkler = Boolean(byId('ai-auto-sprinkler')?.checked);
    cfg.automation.sprinkler_slot = Math.round(clamp(byId('ai-sprinkler-slot')?.value ?? 1, 1, 7));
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
    cfg.ui = {
      theme_preset: THEME_SET.has(byId('cfg-ui-theme')?.value) ? byId('cfg-ui-theme').value : 'obsidian_amber',
      animated_background: ANIM_SET.has(byId('cfg-ui-anim-bg')?.value) ? byId('cfg-ui-anim-bg').value : 'none',
      bg_dim_opacity: Number(clamp(byId('cfg-ui-bg-dim')?.value ?? 0.85, 0.50, 0.98).toFixed(2)),
    };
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

  function renderStatus(snap) {
    if (!snap || typeof snap !== 'object') return;
    latestStatus = snap;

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
        if (e.target && e.target.id !== 'preset-select' && e.target.id !== 'preset-name-input') {
          setDirtyFlag('gather', true);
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
        if (e.target && !e.target.dataset.role) setDirtyFlag('timers', true);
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
    };
    wireRange('vis-conf-slider', 'vis-conf-val');
    wireRange('vis-iou-slider', 'vis-iou-val');
    wireRange('vis-opacity-slider', 'vis-opacity-val');

    ['vis-target-fps', 'vis-capture-source', 'vis-capture-mode', 'vis-model-path', 'vis-hybrid-switch', 'vis-hud-cal-switch', 'vis-live-preview-switch'].forEach((id) => {
      byId(id)?.addEventListener('change', () => setDirtyFlag('vision', true));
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
      settingsForm.addEventListener('change', () => setDirtyFlag('settings', true));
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
      showBanner('settings-feedback', 'Preset set to Revo Size (720×500, compact). Click Save to config.json to persist.', 'ok');
    });

    byId('btn-sync-wiki')?.addEventListener('click', syncWikiNow);

    byId('cfg-ui-theme')?.addEventListener('change', (e) => {
      const theme = THEME_SET.has(e.target.value) ? e.target.value : 'obsidian_amber';
      document.documentElement.dataset.theme = theme;
      setDirtyFlag('settings', true);
    });
    byId('cfg-ui-anim-bg')?.addEventListener('change', (e) => {
      const anim = ANIM_SET.has(e.target.value) ? e.target.value : 'none';
      const bg = byId('app-bg-layer');
      if (bg) bg.dataset.anim = anim;
      setDirtyFlag('settings', true);
    });
    byId('cfg-ui-bg-dim')?.addEventListener('input', (e) => {
      const dv = clamp(e.target.value, 0.50, 0.98);
      setText('cfg-ui-bg-dim-val', dv.toFixed(2));
      document.documentElement.style.setProperty('--bg-dim', dv.toFixed(2));
      setRangeProgress(e.target);
      setDirtyFlag('settings', true);
    });
    byId('cfg-ui-bg-upload')?.addEventListener('change', (e) => {
      const file = e.target.files && e.target.files[0];
      if (file) handleBackgroundUpload(file);
    });
    byId('btn-ui-bg-clear')?.addEventListener('click', async () => {
      try {
        await apiFetch('/api/ui/background', { method: 'POST', body: JSON.stringify({ data_uri: '' }) });
        applyBackgroundImage('');
        const inp = byId('cfg-ui-bg-upload');
        if (inp) inp.value = '';
        setText('ui-bg-feedback', 'Background cleared.');
      } catch (err) {
        setText('ui-bg-feedback', `Clear failed: ${err.message}`);
      }
    });

    byId('btn-remote-dash-apply')?.addEventListener('click', applyRemoteDash);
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
      fetchWikiSyncStatus();
      fetchRemoteDashStatus();
      return;
    }

    fetchAuthStatus();
    fetchConfig();
    refreshStatusOnce();
    runDiagnosticsCheck();
    fetchBackgroundImage();
    fetchWikiSyncStatus();
    fetchRemoteDashStatus();
    startPolling();
    connectWebSocket();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
