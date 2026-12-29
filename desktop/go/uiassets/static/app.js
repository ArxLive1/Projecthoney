// Projecthoney Desktop — Frontend Control Logic
// Created & Credited to ARX
// SPDX-License-Identifier: MIT

(() => {
  'use strict';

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

  const FALLBACK_CONFIG = {
    app: {
      name: 'Projecthoney Desktop',
      version: '0.5.0-alpha',
      credits: 'ARX',
      host: '127.0.0.1',
      port: 8787,
      open_gui_on_start: true,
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
      roblox_window_titles: ['Roblox'],
      roblox_process_names: ['RobloxPlayerBeta.exe', 'Windows10Universal.exe'],
    },
    vision: {
      confidence_threshold: 0.40,
      iou_threshold: 0.45,
      target_fps: 30,
      model_path: '../models/yolov8n_bss.onnx',
      hybrid_cv_fallback: true,
      overlay_enabled: false,
      overlay_opacity: 0.88,
      capture_source: 'roblox',
    },
    screen_regions: {
      active_capture: { label: 'Full Roblox Client Area', enabled: true, x: 0.0, y: 0.0, w: 1.0, h: 1.0 },
      field_play_area: { label: 'Field & Token Detection Zone', enabled: true, x: 0.06, y: 0.14, w: 0.88, h: 0.74 },
      top_hud_bars: { label: 'Pollen & Health HUD Strip', enabled: true, x: 0.20, y: 0.01, w: 0.60, h: 0.09 },
      hotbar_slots: { label: 'Bottom Action Hotbar', enabled: true, x: 0.25, y: 0.89, w: 0.50, h: 0.10 },
    },
    automation: {
      pattern: 'e_lol',
      pattern_width: 5,
      move_speed: 28.0,
      mouse_hold_gather: true,
      seek_detected_tokens: true,
      target_priority: [
        'token_link',
        'ability_token',
        'rare_drop',
        'beesmas_snowflake',
        'pollen_bubble',
        'hazard',
      ],
    },
  };

  let currentConfig = deepClone(FALLBACK_CONFIG);
  let latestStatus = null;
  let settingsDirty = false;
  let visionDirty = false;
  let capturingKey = null;
  let ws = null;
  let wsRetryMs = 1000;
  let wsReconnectTimer = null;
  let pollTimer = null;
  let shutdownRequested = false;

  const isNativeApp = Boolean(window.__PH_NATIVE_APP || typeof window.__phBridgeCall === 'function');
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
    while (el.firstChild) {
      el.removeChild(el.firstChild);
    }
  }

  function setText(id, value) {
    const el = byId(id);
    if (el) el.textContent = String(value);
  }

  function setRangeProgress(slider) {
    if (!slider || CSS.supports('accent-color', 'auto')) return;
    const min = Number(slider.min || 0);
    const max = Number(slider.max || 100);
    const val = Number(slider.value || 0);
    const pct = max > min ? ((val - min) / (max - min)) * 100 : 0;
    slider.style.setProperty('--progress', `${pct.toFixed(1)}%`);
  }

  function syncSwitchFallback() {
    if (!hasNativeSwitch) {
      document.documentElement.classList.add('no-native-switch');
    }
    const switches = document.querySelectorAll('input[type="checkbox"][switch]');
    switches.forEach((input) => {
      if (!hasNativeSwitch) {
        input.setAttribute('role', 'switch');
        input.setAttribute('aria-checked', String(input.checked));
        input.addEventListener('change', () => {
          input.setAttribute('aria-checked', String(input.checked));
        });
      }
    });
  }

  function setSwitchChecked(el, checked) {
    if (!el) return;
    el.checked = Boolean(checked);
    if (!hasNativeSwitch) {
      el.setAttribute('aria-checked', String(el.checked));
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
      const match = panel.id === targetPanelId;
      if (match) {
        panel.removeAttribute('hidden');
      } else {
        panel.setAttribute('hidden', 'until-found');
      }
    });

    if (focus) {
      targetTab.focus();
    }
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
    }
  }

  function initTabs() {
    tabs.forEach((tab, idx) => {
      if (!hasNativeFocusGroup) {
        tab.tabIndex = idx === 0 ? 0 : -1;
      }
      tab.addEventListener('click', () => {
        selectTab(tab, { focus: false, scroll: true });
      });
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

    // Find-in-page reveal synchronization
    panels.forEach((panel) => {
      panel.addEventListener('beforematch', () => {
        const owner = tabs.find((t) => t.dataset.panel === panel.id);
        if (owner) {
          selectTab(owner, { focus: false, scroll: true });
        }
      });
    });

    // Edge fade fallback when scroll-driven animations are unavailable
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

  // ---- Troubleshooting Accordion (Expand/Collapse All) ----
  function syncAccordionButton(accordion) {
    const btn = byId('btn-toggle-all');
    if (!btn || !accordion) return;
    const items = accordion.querySelectorAll(':scope > details');
    const allOpen = items.length > 0 && Array.prototype.every.call(items, (d) => d.open);
    btn.setAttribute('aria-expanded', String(allOpen));
  }

  function toggleAllAccordion(accordion, btn) {
    const expand = btn.getAttribute('aria-expanded') !== 'true';
    accordion.querySelectorAll(':scope > details').forEach((d) => {
      d.open = expand;
    });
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

  // ---- Native <dialog> Shutdown Confirmation ----
  function initShutdownDialog() {
    const openBtn = byId('btn-open-shutdown');
    const dialog = byId('shutdown-dialog');
    if (!openBtn || !dialog) return;

    if (!hasInvokerCommands) {
      openBtn.addEventListener('click', () => {
        if (typeof dialog.showModal === 'function') {
          dialog.showModal();
        }
      });
    }

    dialog.addEventListener('close', () => {
      const choice = dialog.returnValue;
      dialog.returnValue = '';
      if (choice === 'confirm') {
        performShutdown();
      }
    });
  }

  // ---- Banner Feedback ----
  function showSettingsBanner(message, kind = 'ok') {
    const banner = byId('settings-feedback');
    if (!banner) return;
    banner.textContent = message;
    banner.dataset.kind = kind;
    banner.hidden = false;
  }

  function clearSettingsBanner() {
    const banner = byId('settings-feedback');
    if (!banner) return;
    banner.hidden = true;
    banner.textContent = '';
  }

  function markSettingsDirty(dirty) {
    settingsDirty = dirty;
    const flag = byId('settings-dirty-flag');
    if (flag) flag.hidden = !dirty;
  }

  // ---- IPC / HTTP Helpers ----
  async function apiRequest(url, options = {}) {
    if (typeof window.__phBridgeCall === 'function') {
      const method = options.method || 'GET';
      const bodyStr =
        typeof options.body === 'string'
          ? options.body
          : options.body
            ? JSON.stringify(options.body)
            : '';
      const raw = await window.__phBridgeCall(url, method, bodyStr);
      const data = typeof raw === 'string' ? (raw ? JSON.parse(raw) : null) : raw;
      if (data && data.ok === false && data.error) {
        throw new Error(data.error);
      }
      return data;
    }
    if (isNativeApp) {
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
      const errMsg = (data && (data.error || data.message)) || `HTTP ${res.status}`;
      throw new Error(errMsg);
    }
    return data;
  }

  async function sendControl(payload) {
    try {
      await apiRequest('/api/control', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      refreshStatusOnce();
    } catch (err) {
      appendLocalLog('error', `Control action failed: ${err.message}`);
    }
  }

  async function triggerEmergencyStop() {
    try {
      await apiRequest('/api/emergency-stop', { method: 'POST', body: '{}' });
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
      await apiRequest('/api/control', {
        method: 'POST',
        body: JSON.stringify({ action: 'shutdown' }),
      });
      setConnectionState('offline', 'Shut down');
      setText(
        'dash-state-reason',
        isNativeApp
          ? 'Projecthoney Desktop is closing. All inputs released.'
          : 'Desktop app is shutting down. You may close this tab.'
      );
      showSettingsBanner('Shutdown signal sent. All held inputs released.', 'ok');
    } catch (err) {
      shutdownRequested = false;
      showSettingsBanner(`Shutdown failed: ${err.message}`, 'error');
    }
  }

  async function locateWindowNow() {
    try {
      const info = await apiRequest('/api/window/locate', { method: 'GET' });
      if (latestStatus) {
        latestStatus.window = info;
      } else {
        latestStatus = { window: info };
      }
      renderWindowInfo(info);
    } catch (err) {
      appendLocalLog('error', `Window locate failed: ${err.message}`);
    }
  }

  async function fetchConfig() {
    try {
      const cfg = await apiRequest('/api/config', { method: 'GET' });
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
    const res = await apiRequest('/api/config', {
      method: 'POST',
      body: JSON.stringify(cfg),
    });
    if (res && res.config) {
      currentConfig = mergeConfig(res.config);
    } else {
      currentConfig = mergeConfig(cfg);
    }
    markSettingsDirty(false);
    visionDirty = false;
    populateConfigForms(currentConfig);
    drawVisionCanvas();
    if (source === 'vision') {
      setText('vision-save-msg', 'Saved to config.json');
      setTimeout(() => setText('vision-save-msg', ''), 2500);
    } else {
      showSettingsBanner('Saved configuration to config.json.', 'ok');
    }
  }

  async function resetConfigDefaults() {
    try {
      const res = await apiRequest('/api/config/reset', { method: 'POST', body: '{}' });
      currentConfig = mergeConfig(res && res.config ? res.config : FALLBACK_CONFIG);
      markSettingsDirty(false);
      visionDirty = false;
      populateConfigForms(currentConfig);
      drawVisionCanvas();
      showSettingsBanner('Reset config.json to default settings.', 'ok');
    } catch (err) {
      showSettingsBanner(`Reset failed: ${err.message}`, 'error');
    }
  }

  function mergeConfig(incoming) {
    const base = deepClone(FALLBACK_CONFIG);
    if (!incoming || typeof incoming !== 'object') return base;
    if (incoming.app) Object.assign(base.app, incoming.app);
    if (incoming.keybinds) Object.assign(base.keybinds, incoming.keybinds);
    if (incoming.safety) Object.assign(base.safety, incoming.safety);
    if (incoming.vision) Object.assign(base.vision, incoming.vision);
    if (incoming.automation) Object.assign(base.automation, incoming.automation);
    if (incoming.screen_regions && typeof incoming.screen_regions === 'object') {
      for (const key of Object.keys(incoming.screen_regions)) {
        base.screen_regions[key] = {
          ...(base.screen_regions[key] || { label: key, enabled: true, x: 0, y: 0, w: 1, h: 1 }),
          ...incoming.screen_regions[key],
        };
      }
    }
    return base;
  }

  // ---- Dynamic Settings Rows (Keybinds & Regions) ----
  function buildKeybindGrid() {
    const grid = byId('keybind-grid');
    if (!grid) return;
    clearChildren(grid);

    KEYBIND_DEFS.forEach(({ key, label }) => {
      const row = document.createElement('div');
      row.className = 'keybind-row';

      const lbl = document.createElement('span');
      lbl.className = 'keybind-label';
      lbl.textContent = label;

      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'keybind-btn';
      btn.dataset.keybind = key;
      btn.textContent = currentConfig.keybinds[key] || '';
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
    showSettingsBanner(`Listening for "${key}" keybind. Press Esc to cancel.`, 'ok');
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
        showSettingsBanner(`Keybind capture cancelled for "${canceledKey}".`, 'ok');
        return;
      }

      if (event.key === 'Shift' || event.key === 'Control' || event.key === 'Alt' || event.key === 'Meta') {
        return;
      }

      const mapped = formatCapturedKey(event);
      const { key, btn } = capturingKey;
      currentConfig.keybinds[key] = mapped;
      btn.classList.remove('capturing');
      btn.textContent = mapped;
      capturingKey = null;
      markSettingsDirty(true);
      syncHotkeyBadges();
      showSettingsBanner(`Updated "${key}" to ${mapped}. Save to persist to config.json.`, 'ok');
    },
    { capture: true }
  );

  function buildRegionsTable() {
    const tbody = byId('regions-tbody');
    if (!tbody) return;
    clearChildren(tbody);

    const keys = Array.from(
      new Set([...REGION_ORDER, ...Object.keys(currentConfig.screen_regions || {})])
    );

    keys.forEach((key) => {
      const r = currentConfig.screen_regions[key] || {
        label: key,
        enabled: true,
        x: 0,
        y: 0,
        w: 1,
        h: 1,
      };

      const tr = document.createElement('tr');
      tr.dataset.regionKey = key;

      const tdName = document.createElement('td');
      const meta = document.createElement('div');
      meta.className = 'region-meta';
      const keySpan = document.createElement('span');
      keySpan.className = 'region-key';
      keySpan.textContent = key;
      const lblSpan = document.createElement('span');
      lblSpan.className = 'muted';
      lblSpan.textContent = r.label || key;
      meta.appendChild(keySpan);
      meta.appendChild(lblSpan);
      tdName.appendChild(meta);

      const tdEn = document.createElement('td');
      const enInput = document.createElement('input');
      enInput.type = 'checkbox';
      enInput.setAttribute('switch', '');
      enInput.setAttribute('aria-label', `Enable ${key}`);
      enInput.dataset.field = 'enabled';
      enInput.checked = Boolean(r.enabled);
      if (!hasNativeSwitch) {
        enInput.setAttribute('role', 'switch');
        enInput.setAttribute('aria-checked', String(enInput.checked));
        enInput.addEventListener('change', () => {
          enInput.setAttribute('aria-checked', String(enInput.checked));
        });
      }
      enInput.addEventListener('change', () => {
        markSettingsDirty(true);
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
          markSettingsDirty(true);
          drawVisionCanvas();
        });
        td.appendChild(num);
        tr.appendChild(td);
      });

      tbody.appendChild(tr);
    });
  }

  function syncHotkeyBadges() {
    const kb = currentConfig.keybinds || {};
    const estop = kb.emergency_stop || 'F3';
    const pause = kb.toggle_pause || 'F1';
    const overlay = kb.toggle_overlay || 'F2';
    setText('estop-key-badge', estop);
    setText('dash-f3-hint', estop);
    setText('dash-f1-hint', pause);
    setText('dash-f2-hint', overlay);
  }

  function populateConfigForms(cfg) {
    setText('app-version', cfg.app.version || '0.5.0-alpha');
    syncHotkeyBadges();

    // Dashboard quick switches
    setSwitchChecked(byId('quick-focus-pause-switch'), cfg.safety.pause_on_focus_loss);
    setSwitchChecked(byId('quick-overlay-switch'), cfg.vision.overlay_enabled);

    // Vision tab controls (skip overwriting while dirty)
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
      const mdlEl = byId('vis-model-path');
      if (mdlEl) mdlEl.value = cfg.vision.model_path || '';
      setSwitchChecked(byId('vis-hybrid-switch'), cfg.vision.hybrid_cv_fallback);
      setSwitchChecked(byId('vis-overlay-switch'), cfg.vision.overlay_enabled);
    }

    // Settings tab controls (skip overwriting while dirty)
    if (!settingsDirty) {
      document.querySelectorAll('.keybind-btn[data-keybind]').forEach((btn) => {
        const k = btn.dataset.keybind;
        if (!capturingKey || capturingKey.key !== k) {
          btn.textContent = cfg.keybinds[k] || '';
        }
      });
      setSwitchChecked(byId('cfg-pause-focus'), cfg.safety.pause_on_focus_loss);
      setSwitchChecked(byId('cfg-auto-resume'), cfg.safety.auto_resume_on_focus);
      setSwitchChecked(byId('cfg-release-pause'), cfg.safety.release_inputs_on_pause);
      setSwitchChecked(byId('cfg-open-gui'), cfg.app.open_gui_on_start);

      const titlesEl = byId('cfg-win-titles');
      if (titlesEl) titlesEl.value = (cfg.safety.roblox_window_titles || []).join(', ');
      const procsEl = byId('cfg-proc-names');
      if (procsEl) procsEl.value = (cfg.safety.roblox_process_names || []).join(', ');
      const hostEl = byId('cfg-app-host');
      if (hostEl) hostEl.value = cfg.app.host || '127.0.0.1';
      const portEl = byId('cfg-app-port');
      if (portEl) portEl.value = String(cfg.app.port || 8787);

      const patEl = byId('cfg-pattern');
      if (patEl) patEl.value = cfg.automation.pattern || 'e_lol';
      const pwEl = byId('cfg-pattern-width');
      if (pwEl) pwEl.value = String(cfg.automation.pattern_width ?? 5);
      const msEl = byId('cfg-move-speed');
      if (msEl) msEl.value = String(cfg.automation.move_speed ?? 28.0);
      setSwitchChecked(byId('cfg-mouse-gather'), cfg.automation.mouse_hold_gather);
      setSwitchChecked(byId('cfg-seek-tokens'), cfg.automation.seek_detected_tokens);
      const prioEl = byId('cfg-target-priority');
      if (prioEl) prioEl.value = (cfg.automation.target_priority || []).join(', ');

      buildRegionsTable();
    }
  }

  function parseList(str) {
    return String(str || '')
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
  }

  function readRegionsFromDOM() {
    const out = deepClone(currentConfig.screen_regions || {});
    const rows = document.querySelectorAll('#regions-tbody tr[data-region-key]');
    rows.forEach((tr) => {
      const key = tr.dataset.regionKey;
      const existing = out[key] || { label: key, enabled: true, x: 0, y: 0, w: 1, h: 1 };
      const en = tr.querySelector('[data-field="enabled"]');
      const x = tr.querySelector('[data-field="x"]');
      const y = tr.querySelector('[data-field="y"]');
      const w = tr.querySelector('[data-field="w"]');
      const h = tr.querySelector('[data-field="h"]');
      out[key] = {
        label: existing.label || key,
        enabled: en ? en.checked : true,
        x: clamp(x ? x.value : 0, 0, 1),
        y: clamp(y ? y.value : 0, 0, 1),
        w: clamp(w ? w.value : 1, 0, 1),
        h: clamp(h ? h.value : 1, 0, 1),
      };
    });
    return out;
  }

  function collectSettingsConfig() {
    const cfg = deepClone(currentConfig);
    cfg.app.open_gui_on_start = Boolean(byId('cfg-open-gui')?.checked);
    cfg.app.port = Math.round(clamp(byId('cfg-app-port')?.value ?? 8787, 1024, 65535));

    cfg.safety.pause_on_focus_loss = Boolean(byId('cfg-pause-focus')?.checked);
    cfg.safety.auto_resume_on_focus = Boolean(byId('cfg-auto-resume')?.checked);
    cfg.safety.release_inputs_on_pause = Boolean(byId('cfg-release-pause')?.checked);
    cfg.safety.roblox_window_titles = parseList(byId('cfg-win-titles')?.value);
    cfg.safety.roblox_process_names = parseList(byId('cfg-proc-names')?.value);

    cfg.automation.pattern = byId('cfg-pattern')?.value || 'e_lol';
    cfg.automation.pattern_width = Math.round(clamp(byId('cfg-pattern-width')?.value ?? 5, 1, 20));
    cfg.automation.move_speed = clamp(byId('cfg-move-speed')?.value ?? 28.0, 1, 100);
    cfg.automation.mouse_hold_gather = Boolean(byId('cfg-mouse-gather')?.checked);
    cfg.automation.seek_detected_tokens = Boolean(byId('cfg-seek-tokens')?.checked);
    cfg.automation.target_priority = parseList(byId('cfg-target-priority')?.value);

    cfg.screen_regions = readRegionsFromDOM();
    return cfg;
  }

  function collectVisionConfig() {
    const cfg = deepClone(currentConfig);
    cfg.vision.confidence_threshold = Number(clamp(byId('vis-conf-slider')?.value ?? 0.4, 0.05, 0.95).toFixed(2));
    cfg.vision.iou_threshold = Number(clamp(byId('vis-iou-slider')?.value ?? 0.45, 0.1, 0.9).toFixed(2));
    cfg.vision.target_fps = Math.round(clamp(byId('vis-target-fps')?.value ?? 30, 1, 120));
    cfg.vision.model_path = (byId('vis-model-path')?.value || '').trim();
    cfg.vision.capture_source = byId('vis-capture-source')?.value || 'roblox';
    cfg.vision.hybrid_cv_fallback = Boolean(byId('vis-hybrid-switch')?.checked);
    cfg.vision.overlay_enabled = Boolean(byId('vis-overlay-switch')?.checked);
    cfg.vision.overlay_opacity = Number(clamp(byId('vis-opacity-slider')?.value ?? 0.88, 0.1, 1.0).toFixed(2));
    return cfg;
  }

  // ---- Rendering Telemetry ----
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
    if (foundPill) {
      foundPill.dataset.ok = String(found);
      foundPill.textContent = found ? 'Window Found' : 'Not Found';
    }
    const focusPill = byId('win-focus-pill');
    if (focusPill) {
      focusPill.dataset.ok = String(focused);
      focusPill.textContent = focused ? 'Focused' : 'Unfocused';
    }
    const minPill = byId('win-min-pill');
    if (minPill) {
      minPill.dataset.ok = String(!minimized);
      minPill.textContent = minimized ? 'Minimized' : 'Normal';
    }

    setText('win-title', w.title || '—');
    setText('win-process', w.process_name || '—');
    setText('win-xy', `${w.client_x ?? 0}, ${w.client_y ?? 0}`);
    setText('win-wh', `${w.client_w ?? 0} × ${w.client_h ?? 0}`);

    const dpi = Number(w.dpi || 96);
    const scale = Number(w.scale_factor || dpi / 96 || 1.0);
    setText('win-dpi', `${dpi} DPI (${Math.round(scale * 100)}%)`);

    const classHwnd = w.class_name || w.hwnd ? `${w.class_name || '—'} / ${w.hwnd || '—'}` : '—';
    setText('win-class-hwnd', classHwnd);
  }

  function renderLogs(logs) {
    const container = byId('log-list');
    if (!container) return;
    const entries = Array.isArray(logs) ? logs : [];
    setText('log-count', `${entries.length} ${entries.length === 1 ? 'entry' : 'entries'}`);
    clearChildren(container);

    if (entries.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'log-empty muted';
      empty.textContent = 'No events logged yet.';
      container.appendChild(empty);
      return;
    }

    const newestFirst = entries.slice(-60).reverse();
    newestFirst.forEach((entry) => {
      const row = document.createElement('div');
      row.className = 'log-row';
      row.dataset.level = String(entry.level || 'info').toLowerCase();

      const ts = document.createElement('span');
      ts.className = 'log-ts';
      ts.textContent = formatTs(entry.ts);

      const lvl = document.createElement('span');
      lvl.className = 'log-lvl';
      lvl.textContent = String(entry.level || 'info').toUpperCase();

      const msg = document.createElement('span');
      msg.className = 'log-msg';
      msg.textContent = String(entry.msg || '');

      row.appendChild(ts);
      row.appendChild(lvl);
      row.appendChild(msg);
      container.appendChild(row);
    });
  }

  function appendLocalLog(level, msg) {
    const list = latestStatus && Array.isArray(latestStatus.logs) ? latestStatus.logs.slice() : [];
    list.push({ ts: new Date().toISOString(), level, msg });
    if (latestStatus) {
      latestStatus.logs = list;
    }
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
    clearChildren(tbody);

    if (list.length === 0) {
      const tr = document.createElement('tr');
      const td = document.createElement('td');
      td.colSpan = 6;
      td.className = 'empty-cell muted';
      td.textContent = 'No detections reported yet. Switch Capture Source to synthetic or drop an .onnx model.';
      tr.appendChild(td);
      tbody.appendChild(tr);
      return;
    }

    list.forEach((d) => {
      const tr = document.createElement('tr');

      const cLabel = document.createElement('td');
      cLabel.className = 'mono';
      cLabel.textContent = String(d.label || 'unknown');

      const cConf = document.createElement('td');
      cConf.className = 'mono';
      cConf.textContent = `${(Number(d.confidence || 0) * 100).toFixed(1)}%`;

      const cSrc = document.createElement('td');
      const srcPill = document.createElement('span');
      const srcName = String(d.source || 'hsv').toLowerCase();
      srcPill.className = 'pill';
      srcPill.dataset.ok = String(srcName.includes('onnx'));
      srcPill.textContent = srcName.toUpperCase();
      cSrc.appendChild(srcPill);

      const cReg = document.createElement('td');
      cReg.className = 'mono';
      cReg.textContent = String(d.region || 'field_play_area');

      const cNorm = document.createElement('td');
      cNorm.className = 'mono';
      cNorm.textContent = `${Number(d.nx || 0).toFixed(2)}, ${Number(d.ny || 0).toFixed(2)}, ${Number(d.nw || 0).toFixed(2)}, ${Number(d.nh || 0).toFixed(2)}`;

      const cPx = document.createElement('td');
      cPx.className = 'mono';
      cPx.textContent = `${d.px ?? 0}, ${d.py ?? 0}, ${d.pw ?? 0}, ${d.ph ?? 0}`;

      tr.appendChild(cLabel);
      tr.appendChild(cConf);
      tr.appendChild(cSrc);
      tr.appendChild(cReg);
      tr.appendChild(cNorm);
      tr.appendChild(cPx);
      tbody.appendChild(tr);
    });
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

    // Window telemetry
    renderWindowInfo(snap.window);

    // Input stats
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
      clearChildren(heldContainer);
      const held = Array.isArray(input.held_keys) ? input.held_keys : [];
      if (held.length === 0) {
        const none = document.createElement('span');
        none.className = 'muted';
        none.textContent = 'None (all released)';
        heldContainer.appendChild(none);
      } else {
        held.forEach((k) => {
          const chip = document.createElement('span');
          chip.className = 'key-chip';
          chip.textContent = String(k);
          heldContainer.appendChild(chip);
        });
      }
    }

    // Quick overlay switch mirrors live backend state
    if (typeof snap.overlay_active === 'boolean') {
      setSwitchChecked(byId('quick-overlay-switch'), snap.overlay_active);
      if (!visionDirty) {
        setSwitchChecked(byId('vis-overlay-switch'), snap.overlay_active);
      }
    }

    // Vision stats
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

    renderDetectionsTable(detections);
    renderLogs(snap.logs);
    drawVisionCanvas();
  }

  // ---- Interactive Vision Preview Canvas ----
  function drawVisionCanvas() {
    const canvas = byId('vision-canvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const W = canvas.width;
    const H = canvas.height;

    ctx.clearRect(0, 0, W, H);

    // Subtle dark field background & grid
    ctx.fillStyle = '#141311';
    ctx.fillRect(0, 0, W, H);

    ctx.strokeStyle = 'rgba(230, 169, 55, 0.08)';
    ctx.lineWidth = 1;
    const step = 48;
    for (let x = 0; x <= W; x += step) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, H);
      ctx.stroke();
    }
    for (let y = 0; y <= H; y += step) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(W, y);
      ctx.stroke();
    }

    // Use edited DOM regions when on Settings so users see live preview changes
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
      const tag = `${key}`;
      const tw = ctx.measureText(tag).width + 12;
      const ty = Math.min(H - 22, Math.max(4, ry + 6));
      ctx.fillRect(rx + 6, ty, tw, 20);
      ctx.fillStyle = color;
      ctx.fillText(tag, rx + 12, ty + 14);
      ctx.restore();
    });

    // Draw live detection boxes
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
      // Demo frame hint when no detections have arrived yet
      ctx.save();
      ctx.fillStyle = 'rgba(28, 26, 22, 0.88)';
      ctx.strokeStyle = '#6f6658';
      ctx.lineWidth = 1.5;
      const boxW = 470;
      const boxH = 82;
      const bx = (W - boxW) / 2;
      const by = (H - boxH) / 2;
      ctx.fillRect(bx, by, boxW, boxH);
      ctx.strokeRect(bx, by, boxW, boxH);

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
    canvas.addEventListener('pointerleave', () => {
      setText('canvas-cursor-readout', 'Cursor: —');
    });
  }

  // ---- WebSocket + Polling Fallback (Headless) & Native Push Bridge ----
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
      const snap = await apiRequest('/api/status', { method: 'GET' });
      renderStatus(snap);
      if (isNativeApp) {
        setConnectionState('ws', 'Native App');
      } else if (!ws || ws.readyState !== WebSocket.OPEN) {
        setConnectionState('polling', 'Polling');
      }
    } catch {
      if (isNativeApp) {
        setConnectionState('offline', 'Bridge Error');
      } else if (!ws || ws.readyState !== WebSocket.OPEN) {
        setConnectionState('offline', 'Offline');
      }
    }
  }

  function startPolling() {
    if (pollTimer || shutdownRequested) return;
    pollTimer = setInterval(refreshStatusOnce, 1500);
  }

  function stopPolling() {
    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }

  function connectWebSocket() {
    if (shutdownRequested) return;
    const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const url = `${proto}//${location.host}/ws/ui`;

    try {
      ws = new WebSocket(url);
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
        if (msg && msg.type === 'status' && msg.data) {
          renderStatus(msg.data);
        }
      } catch {
        // Ignore malformed non-JSON frame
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
      if (ws) {
        try {
          ws.close();
        } catch {
          // Ignore close error
        }
      }
    });
  }

  function scheduleReconnect() {
    if (wsReconnectTimer || shutdownRequested) return;
    const delay = wsRetryMs;
    wsRetryMs = Math.min(8000, wsRetryMs * 2);
    wsReconnectTimer = setTimeout(() => {
      wsReconnectTimer = null;
      connectWebSocket();
    }, delay);
  }

  // ---- Wire Controls ----
  function wireEvents() {
    byId('btn-start')?.addEventListener('click', () => sendControl({ action: 'start' }));
    byId('btn-pause')?.addEventListener('click', () => sendControl({ action: 'pause' }));
    byId('btn-resume')?.addEventListener('click', () => sendControl({ action: 'resume' }));
    byId('btn-estop')?.addEventListener('click', triggerEmergencyStop);
    byId('btn-estop-header')?.addEventListener('click', triggerEmergencyStop);
    byId('btn-locate-window')?.addEventListener('click', locateWindowNow);

    // Quick Dashboard switches
    byId('quick-overlay-switch')?.addEventListener('change', (e) => {
      const enabled = e.target.checked;
      currentConfig.vision.overlay_enabled = enabled;
      setSwitchChecked(byId('vis-overlay-switch'), enabled);
      sendControl({ action: 'set_overlay', overlay_enabled: enabled });
    });

    byId('quick-focus-pause-switch')?.addEventListener('change', async (e) => {
      const cfg = deepClone(currentConfig);
      cfg.safety.pause_on_focus_loss = e.target.checked;
      try {
        await saveConfigObject(cfg, 'settings');
      } catch (err) {
        appendLocalLog('error', `Failed to save focus-loss toggle: ${err.message}`);
      }
    });

    // Vision sliders & controls
    const wireRange = (sliderId, labelId) => {
      const slider = byId(sliderId);
      if (!slider) return;
      slider.addEventListener('input', () => {
        visionDirty = true;
        setText(labelId, Number(slider.value).toFixed(2));
        setRangeProgress(slider);
      });
    };
    wireRange('vis-conf-slider', 'vis-conf-val');
    wireRange('vis-iou-slider', 'vis-iou-val');
    wireRange('vis-opacity-slider', 'vis-opacity-val');

    ['vis-target-fps', 'vis-capture-source', 'vis-model-path', 'vis-hybrid-switch'].forEach((id) => {
      byId(id)?.addEventListener('change', () => {
        visionDirty = true;
      });
    });

    byId('vis-overlay-switch')?.addEventListener('change', (e) => {
      const enabled = e.target.checked;
      currentConfig.vision.overlay_enabled = enabled;
      setSwitchChecked(byId('quick-overlay-switch'), enabled);
      sendControl({ action: 'set_overlay', overlay_enabled: enabled });
    });

    byId('vision-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        const cfg = collectVisionConfig();
        await saveConfigObject(cfg, 'vision');
      } catch (err) {
        setText('vision-save-msg', `Error: ${err.message}`);
      }
    });

    // Settings form dirty tracking
    const settingsForm = byId('settings-form');
    if (settingsForm) {
      settingsForm.addEventListener('input', () => markSettingsDirty(true));
      settingsForm.addEventListener('change', () => markSettingsDirty(true));
    }

    byId('btn-save-config')?.addEventListener('click', async () => {
      clearSettingsBanner();
      try {
        const cfg = collectSettingsConfig();
        await saveConfigObject(cfg, 'settings');
      } catch (err) {
        showSettingsBanner(`Failed to save config.json: ${err.message}`, 'error');
      }
    });

    byId('btn-reset-config')?.addEventListener('click', resetConfigDefaults);
  }

  function disableBrowserisms() {
    document.addEventListener('contextmenu', (e) => {
      const target = e.target;
      if (target instanceof Element && target.closest('input, textarea, [contenteditable]')) {
        return;
      }
      e.preventDefault();
    });

    window.addEventListener('keydown', (e) => {
      if (capturingKey) return;
      const key = e.key ? e.key.toLowerCase() : '';
      if (e.key === 'F5' || ((e.ctrlKey || e.metaKey) && key === 'r')) {
        e.preventDefault();
      }
    });
  }

  // ---- Boot ----
  function init() {
    syncSwitchFallback();
    initTabs();
    initAccordion();
    initShutdownDialog();
    initCanvasCursor();
    buildKeybindGrid();
    populateConfigForms(currentConfig);
    wireEvents();
    drawVisionCanvas();

    if (isNativeApp) {
      setConnectionState('ws', 'Native App');
      const netRow = byId('headless-network-row');
      if (netRow) netRow.hidden = true;
      disableBrowserisms();
      fetchConfig();
      refreshStatusOnce();
      return;
    }

    // Load initial config and status, then attach live WS (with polling fallback)
    fetchConfig();
    refreshStatusOnce();
    startPolling();
    connectWebSocket();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
