/* Main application coordinator: boots modules, wires splitters, status bar, and alert drawer. */
(function () {
  const alertsLog = [];
  let unreadAlerts = 0;

  async function init() {
    await App.ready;
    const state = await App.api().get_state();
    App.config = state.config;
    App.sounds = state.sounds;
    App.alpaca_active = state.alpaca_active;
    App.alpaca_key_masked = state.alpaca_key_masked;
    App.version = state.version || "";
    App.semver = state.semver || null;
    App.app_dir = state.app_dir || "";
    App.secrets_file = state.secrets_file || "";
    App.has_keys_toml = !!state.has_keys_toml;
    App.alphai_status = state.alphai_status || null;
    App.finnhub_status = state.finnhub_status || null;

    updateMuteBtn();
    updateTelegramBtn();
    renderVersionBadges(App.version);
    Settings.applyUi();

    // Mount core panels
    Screener.mount();
    News.mount();
    Tape.mount(U.$("#tape-host"), { popout: false });

    // Load initial cached data
    if (state.screener && state.screener.rows) {
      Screener.data = state.screener;
      Screener.renderTable();
    }
    if (state.tape) {
      Tape.load(state.tape);
    }
    if (state.status) {
      updateStatus(state.status);
      updateTvStatus(state.status);
    } else if (state.tv_connected !== undefined) {
      updateTvStatus(state);
    }
    if (state.news_status && window.News && News.updateStatus) {
      News.updateStatus(state.news_status);
    }
    const tvBadge = U.$("#tv-status-badge");
    if (tvBadge) {
      tvBadge.onclick = () => Settings.open("general");
    }
    const tvLinkBtn = U.$("#btn-tv-link");
    if (tvLinkBtn) {
      tvLinkBtn.onclick = (e) => {
        e.stopPropagation();
        if (App.openTvLinkPopover) App.openTvLinkPopover(tvLinkBtn);
      };
    }
    if (App.syncTvLinkButtons) App.syncTvLinkButtons();
    const statusPill = U.$("#status-pill");
    if (statusPill) {
      statusPill.onclick = () => {
        if (Screener.status && !Screener.status.ok) {
          App.api().refresh().catch(() => {});
        }
      };
    }
    setTapePopped(state.tape_popped);

    // Topbar wiring
    initTopbarScroll();
    initVolumeControl();
    initGlassThemeControl();
    initWatchlistControl();
    initFilterBannedControl();
    U.$("#btn-mute").onclick = toggleMute;
    const btnTg = U.$("#btn-telegram");
    if (btnTg) btnTg.onclick = toggleTelegram;
    const btnLock = U.$("#btn-prevent-lock");
    if (btnLock) btnLock.onclick = togglePreventLock;
    updateMuteBtn();
    updateTelegramBtn();
    updatePreventLockBtn();
    updateGlassThemeBtn();
    U.$("#btn-alerts").onclick = toggleDrawer;
    U.$("#btn-settings").onclick = () => Settings.open();
    const brand = U.$("#btn-brand-about") || U.$(".brand");
    if (brand) {
      const openAbout = () => Settings.open("about");
      brand.onclick = openAbout;
      brand.onkeydown = (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openAbout();
        }
      };
    }

    // Keyboard Shortcuts & Hotkeys Coordinator
    initHotkeys();

    // Event subscriptions from Python
    App.sub("status", (st) => {
      updateStatus(st);
      updateTvStatus(st);
    });
    App.sub("tv_auth", (auth) => {
      updateTvStatus({
        tv_connected: auth.connected,
        tv_username: auth.username,
        tv_pro_plan: auth.pro_plan,
        tv_error: auth.error,
      });
      if (App.reloadWatchlists) App.reloadWatchlists();
    });
    App.sub("new_symbols", onNewSymbols);
    App.sub("tape_popped", setTapePopped);
    App.sub("config", onConfig);
    App.sub("alphai_status", (st) => {
      if (st && typeof st === "object") {
        App.alphai_status = st;
        if (window.News && News.onAlphaiStatus) News.onAlphaiStatus(st);
      }
    });
    App.sub("finnhub_status", (st) => {
      if (st && typeof st === "object") {
        App.finnhub_status = st;
      }
    });
    App.sub("update_available", handleUpdateNotification);

    initSplitters();

    lastEventId = state.last_event_id || 0;
    startEventPolling();
    initUpdatesAndWhatsNew();
  }

  let lastEventId = 0;
  async function startEventPolling() {
    while (true) {
      try {
        const events = await App.api().poll_events(lastEventId);
        if (events && events.length) {
          for (const ev of events) {
            if (ev.id > lastEventId) lastEventId = ev.id;
            App.on(ev.event, ev.payload);
          }
        }
      } catch (e) {
        await new Promise((r) => setTimeout(r, 1000));
      }
      await new Promise((r) => setTimeout(r, 350));
    }
  }

  function updateTvStatus(st) {
    const badge = U.$("#tv-status-badge");
    const txt = U.$("#tv-status-text");
    if (!badge || !txt) return;
    const connected = !!st.tv_connected;
    badge.className = "pill tv-status-pill " + (connected ? "connected" : "disconnected");
    if (connected) {
      txt.textContent = "TradingView — Connected";
      const u = st.tv_username ? ` as ${st.tv_username}` : "";
      const p = st.tv_pro_plan ? ` (${st.tv_pro_plan})` : "";
      badge.title = `TradingView: Connected${u}${p} · Real-time streaming active (click for settings)`;
    } else {
      txt.textContent = "TradingView — Disconnected";
      const err = st.tv_error ? `: ${st.tv_error}` : " (cookies invalid or expired)";
      badge.title = `TradingView: Disconnected${err} · Click to update session cookies in Settings`;
    }
  }

  function sanitizeStatusError(raw) {
    const clean = String(raw || "Disconnected")
      .replace(/<!doctype[^>]*>/gi, " ")
      .replace(/<[^>]+>/g, " ")
      .replace(/\s+/g, " ")
      .trim();
    return clean || "Disconnected";
  }

  function updateStatus(st) {
    Screener.status = st;
    if (st.news_status && window.News && News.updateStatus) {
      News.updateStatus(st.news_status);
    }
    const pill = U.$("#status-pill");
    const dot = U.$("#status-dot");
    const txt = U.$("#status-text");
    if (!st.ok) {
      const errMsg = sanitizeStatusError(st.error);
      const backoffSec = Number(st.backoff_sec || 0);
      const etStr = st.et ? String(st.et) : "";
      if (backoffSec > 0) {
        dot.className = "dot warn";
        txt.textContent = etStr ? `Retry ${backoffSec}s · ${etStr}` : `Retry ${backoffSec}s`;
        if (pill) {
          pill.classList.remove("status-err");
          pill.classList.add("status-warn");
          pill.title = `TradingView Scanner Cooldown: ${errMsg} · Auto-retrying in ${backoffSec}s${etStr ? ` (ET ${etStr})` : ""} · Click to retry now`;
        }
        return;
      }
      dot.className = "dot err";
      txt.textContent = etStr ? `${etStr} · ${errMsg}` : errMsg;
      if (pill) {
        pill.classList.remove("status-warn");
        pill.classList.add("status-err");
        pill.title = `TradingView Scanner Error: ${errMsg}${etStr ? ` (ET ${etStr})` : ""} · Click to retry now`;
      }
      return;
    }
    dot.className = "dot ok";
    const rt = st.realtime ? "RT" : "15m";
    const sess = (st.market || "open").toUpperCase();
    txt.textContent = `${rt} · ${sess} · ${st.et || ""}`;
    if (pill) {
      pill.classList.remove("status-err", "status-warn");
      pill.title = `TradingView Scanner Status · ${rt} (${sess})`;
    }
  }

  function initTopbarScroll() {
    const bar = U.$("#topbar");
    const track = U.$("#topbar-track");
    const leftBtn = U.$("#topbar-scroll-left");
    const rightBtn = U.$("#topbar-scroll-right");
    if (!bar || !track || !leftBtn || !rightBtn) return;

    let rafId = null;

    function update() {
      rafId = null;
      const wasOverflow = bar.classList.contains("has-overflow");
      const contentW = track.scrollWidth;
      const barW = bar.clientWidth;
      const hasOverflow = wasOverflow
        ? contentW > barW - 1
        : contentW > barW + 1;

      bar.classList.toggle("has-overflow", hasOverflow);
      if (!hasOverflow) {
        if (track.scrollLeft !== 0) track.scrollLeft = 0;
        leftBtn.disabled = true;
        rightBtn.disabled = true;
        return;
      }
      const maxScroll = Math.max(0, track.scrollWidth - track.clientWidth);
      leftBtn.disabled = track.scrollLeft <= 1;
      rightBtn.disabled = track.scrollLeft >= maxScroll - 1;
    }

    function scheduleUpdate() {
      if (rafId !== null) return;
      rafId = requestAnimationFrame(update);
    }

    const scrollByStep = (dir) => {
      const step = Math.max(180, Math.round(track.clientWidth * 0.45));
      track.scrollBy({ left: dir * step, behavior: "smooth" });
    };

    leftBtn.addEventListener("click", () => scrollByStep(-1));
    rightBtn.addEventListener("click", () => scrollByStep(1));
    track.addEventListener("scroll", scheduleUpdate, { passive: true });
    track.addEventListener("wheel", (e) => {
      if (!bar.classList.contains("has-overflow")) return;
      if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) {
        e.preventDefault();
        track.scrollBy({ left: e.deltaY, behavior: "auto" });
      }
    }, { passive: false });

    if (typeof ResizeObserver === "function") {
      const ro = new ResizeObserver(scheduleUpdate);
      ro.observe(bar);
      ro.observe(track);
    }
    if (typeof MutationObserver === "function") {
      const mo = new MutationObserver(scheduleUpdate);
      mo.observe(track, { childList: true, subtree: true, characterData: true });
    }
    window.addEventListener("resize", scheduleUpdate);
    App.updateTopbarScroll = scheduleUpdate;
    update();
  }

  let _lastNonZeroVol = 80;
  let _volDebounceTimer = null;

  function renderVolume(vol) {
    vol = Math.max(0, Math.min(100, Math.round(vol)));
    const clipRect = U.$("#vol-clip-rect");
    const label = U.$("#vol-label");
    const btn = U.$("#btn-vol");
    if (clipRect) {
      clipRect.setAttribute("width", ((vol / 100) * 64).toFixed(1));
    }
    if (label) {
      label.textContent = `${vol}%`;
    }
    if (btn) {
      if (vol === 0) {
        btn.innerHTML = U.icons.volMute;
        btn.title = "Volume: 0% (Muted) — Click to restore";
      } else if (vol <= 50) {
        btn.innerHTML = U.icons.volLow;
        btn.title = `Volume: ${vol}% — Click to mute`;
      } else {
        btn.innerHTML = U.icons.volHigh;
        btn.title = `Volume: ${vol}% — Click to mute`;
      }
    }
  }

  function setVolume(vol, save = false) {
    vol = Math.max(0, Math.min(100, Math.round(vol)));
    if (!App.config) App.config = {};
    if (!App.config.alerts) App.config.alerts = {};
    if (vol > 0) _lastNonZeroVol = vol;
    App.config.alerts.volume = vol;
    renderVolume(vol);

    clearTimeout(_volDebounceTimer);
    if (save) {
      App._lastSave = Date.now();
      App.api().set_volume(vol).catch(() => {});
    } else {
      _volDebounceTimer = setTimeout(() => {
        App._lastSave = Date.now();
        App.api().set_volume(vol).catch(() => {});
      }, 40);
    }
  }

  function initVolumeControl() {
    const track = U.$("#vol-bar-track");
    const btnVol = U.$("#btn-vol");
    const initialVol = App.config?.alerts?.volume !== undefined ? App.config.alerts.volume : 80;
    if (initialVol > 0) _lastNonZeroVol = initialVol;
    renderVolume(initialVol);

    if (btnVol) {
      btnVol.onclick = () => {
        const cur = App.config?.alerts?.volume !== undefined ? App.config.alerts.volume : 80;
        if (cur > 0) {
          _lastNonZeroVol = cur;
          setVolume(0, true);
        } else {
          setVolume(_lastNonZeroVol || 80, true);
        }
      };
    }

    if (track) {
      function getVolFromEvent(e) {
        const r = track.getBoundingClientRect();
        const x = Math.max(0, Math.min(r.width, e.clientX - r.left));
        return Math.round((x / r.width) * 100);
      }

      track.onmousedown = (e) => {
        e.preventDefault();
        const vol = getVolFromEvent(e);
        setVolume(vol, false);

        const onMove = (moveEv) => {
          setVolume(getVolFromEvent(moveEv), false);
        };
        const onUp = (upEv) => {
          window.removeEventListener("mousemove", onMove);
          window.removeEventListener("mouseup", onUp);
          setVolume(getVolFromEvent(upEv), true);
        };
        window.addEventListener("mousemove", onMove);
        window.addEventListener("mouseup", onUp);
      };
    }
  }

  function toggleMute() {
    if (!App.config.alerts) App.config.alerts = {};
    App.config.alerts.mute = !App.config.alerts.mute;
    updateMuteBtn();
    App.saveConfig(true);
  }

  function updateMuteBtn() {
    const btn = U.$("#btn-mute");
    if (!btn) return;
    const isPaused = !!App.config?.alerts?.mute;
    btn.innerHTML = isPaused ? U.icons.bellOff : U.icons.bell;
    btn.classList.toggle("paused", isPaused);
    btn.classList.toggle("active", isPaused);
    btn.title = isPaused
      ? "In-App Audio Alerts MUTED — Click to resume"
      : "In-App Audio Alerts ACTIVE — Click to mute";
  }

  function toggleTelegram() {
    if (!App.config.alerts) App.config.alerts = {};
    App.config.alerts.telegram_enabled = !(App.config.alerts.telegram_enabled !== false);
    updateTelegramBtn();
    App.saveConfig(true);
  }

  function updateTelegramBtn() {
    const btn = U.$("#btn-telegram");
    if (!btn) return;
    const isEnabled = App.config?.alerts?.telegram_enabled !== false;
    btn.innerHTML = isEnabled ? U.icons.tgBell : U.icons.tgBellOff;
    btn.classList.toggle("paused", !isEnabled);
    btn.classList.toggle("active", !isEnabled);
    btn.title = isEnabled
      ? "Telegram Alerts ACTIVE — Click to pause / mute"
      : "Telegram Alerts PAUSED — Click to resume";
  }

  function togglePreventLock() {
    if (!App.config.power) App.config.power = {};
    const prev = !!App.config.power.prevent_lock;
    const next = !prev;
    App.config.power.prevent_lock = next;
    updatePreventLockBtn();
    U.toast(
      next ? "info" : "muted",
      next ? "🔓 Screen Lock Prevented" : "🔒 Screen Lock Prevention OFF",
      next
        ? "Keeping session unlocked, awake, and monitors on while NewsAlerts is running."
        : "Normal OS screen lock policy restored.",
      null,
      3000
    );
    App._lastSave = Date.now();
    App.api().set_power({ prevent_lock: next }).then((res) => {
      if (!res || !res.ok) {
        App.config.power.prevent_lock = prev;
        updatePreventLockBtn();
      }
    }).catch((e) => {
      console.error("set_power error:", e);
      App.config.power.prevent_lock = prev;
      updatePreventLockBtn();
    });
  }

  function updatePreventLockBtn() {
    const btn = U.$("#btn-prevent-lock");
    if (!btn) return;
    const p = App.config?.power || {};
    const lockOn = !!p.prevent_lock;
    const anyOther = !!(p.prevent_sleep || p.prevent_display_off);
    btn.innerHTML = lockOn ? U.icons.lockOpen : U.icons.lockClosed;
    btn.classList.toggle("awake-on", lockOn);
    btn.classList.toggle("awake-partial", !lockOn && anyOther);
    btn.setAttribute("aria-pressed", lockOn ? "true" : "false");
    if (lockOn) {
      btn.title = "Prevent Screen Lock: ON — Session kept unlocked (click to disable)";
    } else if (anyOther) {
      const parts = [];
      if (p.prevent_sleep) parts.push("prevent sleep");
      if (p.prevent_display_off) parts.push("prevent monitors off");
      btn.title = `Prevent Screen Lock: OFF (${parts.join(" & ")} active in General Settings) — Click to prevent lock`;
    } else {
      btn.title = "Prevent Screen Lock: OFF — Click to keep session unlocked";
    }
  }

  function updateGlassThemeBtn() {
    const btn = U.$("#btn-glass-theme");
    const txt = U.$("#glass-level-text");
    if (!btn || !txt) return;
    const ui = App.config?.ui || {};
    const theme = ui.theme === "standard" ? "standard" : "glass";
    const raw = Number(ui.glass_intensity);
    const intensity = Number.isFinite(raw) ? Math.max(0, Math.min(100, Math.round(raw))) : 65;
    const isGlass = theme === "glass";
    btn.classList.toggle("is-glass", isGlass);
    btn.classList.toggle("is-standard", !isGlass);
    txt.textContent = isGlass ? `${intensity}%` : "Std";
    btn.title = isGlass
      ? `iOS Glass Theme (${intensity}%) — Hover, scroll, or click to adjust intensity or switch to Standard`
      : "Standard Theme — Hover or click to switch to iOS Glass";

    const pop = U.$("#glass-popover");
    if (pop) {
      const bGlass = pop.querySelector("#glass-mode-glass");
      const bStd = pop.querySelector("#glass-mode-standard");
      const sl = pop.querySelector("#glass-intensity-slider");
      const valEl = pop.querySelector("#glass-pop-val");
      const slRow = pop.querySelector(".glass-pop-slider");
      if (bGlass) bGlass.classList.toggle("active", isGlass);
      if (bStd) bStd.classList.toggle("active", !isGlass);
      if (sl) {
        sl.value = String(intensity);
        sl.disabled = !isGlass;
      }
      if (slRow) slRow.classList.toggle("disabled", !isGlass);
      if (valEl) valEl.textContent = isGlass ? `${intensity}%` : "Off";
    }
  }

  function initGlassThemeControl() {
    const btn = U.$("#btn-glass-theme");
    if (!btn) return;
    let pop = U.$("#glass-popover");
    if (!pop) {
      const bGlass = U.el("button", { type: "button", id: "glass-mode-glass", class: "active" }, "iOS Glass");
      const bStd = U.el("button", { type: "button", id: "glass-mode-standard" }, "Standard");
      const seg = U.el("div", { class: "glass-pop-seg", role: "group", "aria-label": "Interface Theme" }, bGlass, bStd);
      const valEl = U.el("span", { class: "num glass-pop-val", id: "glass-pop-val" }, "65%");
      const slider = U.el("input", {
        type: "range",
        id: "glass-intensity-slider",
        min: "0",
        max: "100",
        step: "1",
        value: "65",
        "aria-label": "Glass intensity percentage",
      });
      const slRow = U.el(
        "div",
        { class: "glass-pop-slider" },
        U.el("div", { class: "glass-pop-row" }, U.el("span", { class: "glass-pop-label" }, "Glass Intensity"), valEl),
        slider,
        U.el("div", { class: "glass-pop-scale" }, U.el("span", {}, "Subtle"), U.el("span", {}, "Frosted Max"))
      );
      pop = U.el(
        "div",
        { class: "glass-popover", id: "glass-popover", role: "dialog", "aria-label": "Glass theme controls" },
        U.el("div", { class: "glass-pop-head" }, "Appearance"),
        seg,
        slRow
      );
      document.body.append(pop);
    }

    let hideTimer = null;
    let pinned = false;
    let dragging = false;

    const positionPopover = () => {
      const r = btn.getBoundingClientRect();
      const popW = pop.offsetWidth || 232;
      const left = Math.max(10, Math.min(window.innerWidth - popW - 10, r.left + r.width / 2 - popW / 2));
      const top = Math.min(window.innerHeight - 160, r.bottom + 8);
      pop.style.left = `${Math.round(left)}px`;
      pop.style.top = `${Math.round(top)}px`;
    };

    const showPop = (pin = false) => {
      clearTimeout(hideTimer);
      if (pin) pinned = true;
      updateGlassThemeBtn();
      pop.classList.add("show");
      btn.setAttribute("aria-expanded", "true");
      positionPopover();
    };

    const hidePop = (force = false) => {
      clearTimeout(hideTimer);
      if (!force && (pinned || dragging)) return;
      pinned = false;
      pop.classList.remove("show");
      btn.setAttribute("aria-expanded", "false");
    };

    const scheduleHide = () => {
      if (pinned || dragging) return;
      clearTimeout(hideTimer);
      hideTimer = setTimeout(() => hidePop(false), 220);
    };

    const setThemeAndIntensity = (theme, intensity, immediateSave) => {
      if (!App.config) return;
      if (!App.config.ui) App.config.ui = {};
      if (theme === "glass" || theme === "standard") {
        App.config.ui.theme = theme;
      }
      if (intensity !== undefined) {
        App.config.ui.glass_intensity = Math.max(0, Math.min(100, Math.round(Number(intensity))));
      }
      App.applyTheme(App.config.ui);
      updateGlassThemeBtn();
      if (App.updateTopbarScroll) requestAnimationFrame(App.updateTopbarScroll);
      App.saveConfig(!!immediateSave);
    };

    btn.addEventListener("mouseenter", () => showPop(false));
    btn.addEventListener("mouseleave", scheduleHide);
    btn.addEventListener("focus", () => showPop(false));
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      if (pop.classList.contains("show") && pinned) hidePop(true);
      else showPop(true);
    });

    const onWheelAdjust = (e) => {
      e.preventDefault();
      e.stopPropagation();
      showPop(false);
      const cur = Number(App.config?.ui?.glass_intensity);
      const base = Number.isFinite(cur) ? cur : 65;
      const step = e.deltaY < 0 ? 5 : -5;
      setThemeAndIntensity("glass", base + step, false);
    };
    btn.addEventListener("wheel", onWheelAdjust, { passive: false });
    pop.addEventListener("wheel", onWheelAdjust, { passive: false });

    pop.addEventListener("mouseenter", () => clearTimeout(hideTimer));
    pop.addEventListener("mouseleave", scheduleHide);

    const bGlass = pop.querySelector("#glass-mode-glass");
    const bStd = pop.querySelector("#glass-mode-standard");
    const slider = pop.querySelector("#glass-intensity-slider");

    if (bGlass) bGlass.onclick = () => setThemeAndIntensity("glass", undefined, true);
    if (bStd) bStd.onclick = () => setThemeAndIntensity("standard", undefined, true);
    if (slider) {
      slider.addEventListener("pointerdown", () => { dragging = true; clearTimeout(hideTimer); });
      window.addEventListener("pointerup", () => {
        if (dragging) {
          dragging = false;
          if (!pop.matches(":hover") && !btn.matches(":hover") && !pinned) scheduleHide();
        }
      });
      slider.addEventListener("input", () => setThemeAndIntensity("glass", slider.value, false));
      slider.addEventListener("change", () => setThemeAndIntensity("glass", slider.value, true));
    }

    document.addEventListener("click", (e) => {
      if (!pop.classList.contains("show")) return;
      if (!pop.contains(e.target) && !btn.contains(e.target)) hidePop(true);
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && pop.classList.contains("show")) hidePop(true);
    });
    window.addEventListener("resize", () => {
      if (pop.classList.contains("show")) positionPopover();
    });

    updateGlassThemeBtn();
  }

  App.updateMuteBtn = updateMuteBtn;
  App.updateTelegramBtn = updateTelegramBtn;
  App.updatePreventLockBtn = updatePreventLockBtn;
  App.updateGlassThemeBtn = updateGlassThemeBtn;
  App.renderVolume = renderVolume;

  function onConfig(c) {
    App.config = c;
    updateMuteBtn();
    updateTelegramBtn();
    updatePreventLockBtn();
    updateGlassThemeBtn();
    updateFilterBannedButton();
    if (App.syncTvLinkButtons) App.syncTvLinkButtons();
    if (c.alerts?.volume !== undefined) {
      renderVolume(c.alerts.volume);
    }
    Settings.applyUi();
  }

  function updateFilterBannedButton() {
    const btn = U.$("#btn-filter-banned");
    const txt = U.$("#filter-banned-text");
    if (!btn || !txt) return;
    const active = !!(App.config && App.config.filter_banned);
    const count = (App.config && App.config.banned_symbols) ? App.config.banned_symbols.length : 0;
    btn.classList.toggle("banned-on", active);
    btn.classList.toggle("active", active);
    txt.textContent = active ? `Banned: ON (${count})` : `Banned: OFF`;
    btn.title = active
      ? `IB Closing-Only Filter ACTIVE (${count} symbol(s) hidden). Click to show all.`
      : `IB Closing-Only Filter OFF. Click to hide ${count} banned / closing-only symbol(s).`;
  }

  App.updateFilterBannedButton = updateFilterBannedButton;

  function initFilterBannedControl() {
    const btn = U.$("#btn-filter-banned");
    if (btn) {
      btn.onclick = async () => {
        const current = !!(App.config && App.config.filter_banned);
        const next = !current;
        App.config.filter_banned = next;
        updateFilterBannedButton();
        Screener.renderTable();
        Tape.renderAll();
        U.toast(
          next ? "info" : "muted",
          `Closing-Only Filter ${next ? "ON" : "OFF"}`,
          next
            ? `Hiding ${App.config.banned_symbols?.length || 0} banned symbols from Screener & Tape.`
            : `Showing all symbols on Screener & Tape.`
        );
        try {
          await App.api().toggle_filter_banned(next);
        } catch (e) {
          console.error("toggle_filter_banned error:", e);
        }
      };
    }
    updateFilterBannedButton();
  }

  App.banSymbol = async function (symbol) {
    const sym = String(symbol || "").split(":").pop().trim().toUpperCase();
    if (!sym) return;
    App.config.banned_symbols = App.config.banned_symbols || [];
    if (!App.config.banned_symbols.includes(sym)) {
      App.config.banned_symbols.push(sym);
      updateFilterBannedButton();
      Screener.renderTable();
      Tape.renderAll();
      if (window.News && News.renderHead) News.renderHead();
      U.toast(
        "warn",
        `🚫 Symbol Banned: ${sym}`,
        App.config.filter_banned
          ? `${sym} added to banned list and hidden from Screener & Tape.`
          : `${sym} added to banned list. Turn ON the topbar 🚫 Banned filter to hide it.`,
        null,
        3500
      );
      try {
        await App.api().ban_symbol(sym);
      } catch (e) {
        console.error("ban_symbol error:", e);
      }
    } else {
      U.toast("info", `${sym} already in banned list`, `Symbol is already cataloged in Closing-Only list.`);
    }
  };

  App.unbanSymbol = async function (symbol) {
    const sym = String(symbol || "").split(":").pop().trim().toUpperCase();
    if (!sym) return;
    App.config.banned_symbols = App.config.banned_symbols || [];
    const idx = App.config.banned_symbols.indexOf(sym);
    if (idx !== -1) {
      App.config.banned_symbols.splice(idx, 1);
      updateFilterBannedButton();
      Screener.renderTable();
      Tape.renderAll();
      if (window.News && News.renderHead) News.renderHead();
      U.toast("info", `Unbanned: ${sym}`, `${sym} removed from banned list.`);
      try {
        await App.api().unban_symbol(sym);
      } catch (e) {
        console.error("unban_symbol error:", e);
      }
    }
  };



  function onNewSymbols(p) {
    const syms = p.symbols || [];
    if (!syms.length) return;
    const sNames = syms.map((s) => s.symbol).join(", ");
    unreadAlerts += syms.length;
    document.title = `(${unreadAlerts}) NewsAlerts — Momentum Screener`;
    U.$("#alerts-badge").textContent = unreadAlerts || "";

    syms.forEach((s) => {
      alertsLog.unshift({ ts: p.ts || Date.now() / 1000, screen: p.screen_name, symbol: s });
    });
    while (alertsLog.length > 200) alertsLog.pop();

    U.toast(
      "alert",
      `🔔 ${p.screen_name}: ${sNames}`,
      `${syms.length} new symbol(s) popped up`,
      () => {
        Screener.select(syms[0].ticker);
      },
      9000
    );
    renderDrawer();
  }

  function toggleDrawer() {
    const d = U.$("#alerts-drawer");
    const show = !d.classList.contains("show");
    d.classList.toggle("show", show);
    if (show) {
      unreadAlerts = 0;
      document.title = "NewsAlerts — Momentum Screener";
      U.$("#alerts-badge").textContent = "";
      renderDrawer();
    }
  }

  function renderDrawer() {
    const list = U.$("#drawer-list");
    list.replaceChildren();
    if (!alertsLog.length) {
      list.append(U.el("div", { class: "empty", style: "padding:20px" }, "No symbol alerts recorded yet."));
      return;
    }
    alertsLog.forEach((item) => {
      const s = item.symbol;
      const b = s.borrow || { status: "na", label: "N/A" };
      const el = U.el(
        "div",
        { class: "d-item" },
        U.el("span", { class: "d-time" }, U.timeET(item.ts)),
        U.logo(s.logoid, s.symbol),
        U.el("strong", {}, s.symbol),
        U.el("span", { class: "tag-borrow " + b.status }, b.label),
        U.el("span", { class: "num " + U.cls(s.sc), style: "margin-left:auto" }, U.pct(s.sc)),
        U.el("span", { class: "muted", style: "font-size:11px" }, item.screen)
      );
      el.onclick = () => {
        Screener.select(s.ticker);
        U.$("#alerts-drawer").classList.remove("show");
      };
      list.append(el);
    });
  }

  function setTapePopped(popped) {
    const main = U.$("#main-grid");
    if (!main) return;
    main.classList.toggle("tape-hidden", !!popped);
  }

  function initSplitters() {
    const sv = U.$("#split-v");
    const sh = U.$("#split-h");
    const mainEl = U.$("#main-grid");
    const leftEl = U.$("#left-col");
    const newsEl = U.$("#news-pane");
    const tapeEl = U.$("#tape-host");
    const root = document.documentElement;
    const MIN_NEWS_W = 280;
    const MAX_NEWS_W = 1200;
    const MIN_LEFT_W = 320;
    const MIN_TAPE_H = 140;
    const MAX_TAPE_H = 1200;
    const MIN_SCREENER_H = 140;

    // Restore saved sizes with safe clamping
    const savedNewsW = Number(App.config?.ui?.news_width);
    if (Number.isFinite(savedNewsW) && savedNewsW > 0) {
      root.style.setProperty("--news-w", Math.max(MIN_NEWS_W, Math.min(MAX_NEWS_W, Math.round(savedNewsW))) + "px");
    }
    const savedTapeH = Number(App.config?.ui?.tape_height);
    if (Number.isFinite(savedTapeH) && savedTapeH > 0) {
      root.style.setProperty("--tape-h", Math.max(MIN_TAPE_H, Math.min(MAX_TAPE_H, Math.round(savedTapeH))) + "px");
    }

    // Vertical splitter (Left Screener+Tape Column vs Full-Height News/Intelligence Rail)
    if (sv) {
      sv.addEventListener("mousedown", (e) => {
        e.preventDefault();
        const startX = e.clientX;
        const measuredW = newsEl ? Math.round(newsEl.getBoundingClientRect().width) : 0;
        const startW = measuredW || parseInt(getComputedStyle(root).getPropertyValue("--news-w"), 10) || 420;
        const onMove = (ev) => {
          const mainW = (mainEl && mainEl.clientWidth) ? mainEl.clientWidth : window.innerWidth;
          const maxW = Math.min(MAX_NEWS_W, Math.max(MIN_NEWS_W, mainW - MIN_LEFT_W - 6));
          const nw = Math.round(Math.max(MIN_NEWS_W, Math.min(maxW, startW - (ev.clientX - startX))));
          root.style.setProperty("--news-w", nw + "px");
          if (App.config?.ui) App.config.ui.news_width = nw;
        };
        const onUp = () => {
          window.removeEventListener("mousemove", onMove);
          window.removeEventListener("mouseup", onUp);
          App.saveConfig();
        };
        window.addEventListener("mousemove", onMove);
        window.addEventListener("mouseup", onUp);
      });
    }

    // Horizontal splitter (Left Column: Screener vs Running Tape)
    if (sh) {
      sh.addEventListener("mousedown", (e) => {
        e.preventDefault();
        const startY = e.clientY;
        const measuredH = tapeEl ? Math.round(tapeEl.getBoundingClientRect().height) : 0;
        const startH = measuredH || parseInt(getComputedStyle(root).getPropertyValue("--tape-h"), 10) || 300;
        const onMove = (ev) => {
          const colH = (leftEl && leftEl.clientHeight) ? leftEl.clientHeight : (window.innerHeight - 120);
          const maxH = Math.min(MAX_TAPE_H, Math.max(MIN_TAPE_H, colH - MIN_SCREENER_H - 6));
          const nh = Math.round(Math.max(MIN_TAPE_H, Math.min(maxH, startH - (ev.clientY - startY))));
          root.style.setProperty("--tape-h", nh + "px");
          if (App.config?.ui) App.config.ui.tape_height = nh;
        };
        const onUp = () => {
          window.removeEventListener("mousemove", onMove);
          window.removeEventListener("mouseup", onUp);
          App.saveConfig();
        };
        window.addEventListener("mousemove", onMove);
        window.addEventListener("mouseup", onUp);
      });
    }
  }

  function parseHotkeySpec(spec) {
    const raw = String(spec || "").trim();
    if (!raw) return null;
    const parts = raw.split("+").map((p) => p.trim()).filter(Boolean);
    if (!parts.length) return null;
    let ctrl = false, alt = false, shift = false, meta = false;
    let key = "";
    for (const part of parts) {
      const lo = part.toLowerCase();
      if (lo === "ctrl" || lo === "control") ctrl = true;
      else if (lo === "alt" || lo === "option") alt = true;
      else if (lo === "shift") shift = true;
      else if (lo === "meta" || lo === "cmd" || lo === "command") meta = true;
      else key = part === " " ? "Space" : part;
    }
    if (!key) return null;
    return { ctrl, alt, shift, meta, key: key.toLowerCase() };
  }

  function matchesHotkeyEvent(e, spec) {
    const parsed = parseHotkeySpec(spec);
    if (!parsed) return false;
    const normKey = (e.key === " " ? "Space" : e.key).toLowerCase();
    if (normKey !== parsed.key) return false;
    if (!!e.ctrlKey !== parsed.ctrl) return false;
    if (!!e.altKey !== parsed.alt) return false;
    if (!!e.metaKey !== parsed.meta) return false;
    if (!!e.shiftKey !== parsed.shift) return false;
    return true;
  }

  App.matchesHotkeyEvent = matchesHotkeyEvent;

  function initHotkeys() {
    document.addEventListener("keydown", (e) => {
      const tag = document.activeElement ? document.activeElement.tagName : "";
      const isEditable = /INPUT|SELECT|TEXTAREA/.test(tag) || (document.activeElement && document.activeElement.isContentEditable);

      const hk = App.config?.hotkeys || {};
      const matchKey = (action, defaultKey) => {
        const configured = (hk[action] !== undefined && hk[action] !== "") ? hk[action] : defaultKey;
        if (!configured) return false;
        return matchesHotkeyEvent(e, configured);
      };

      // ESCAPE key / configured close_modal: always allow close_modal to close modal/drawer/story or unfocus active input
      if (matchKey("close_modal", "Escape")) {
        if (isEditable) {
          document.activeElement.blur();
          e.preventDefault();
          return;
        }
        let handled = false;
        if (closeWhatsNewModal()) {
          handled = true;
        } else if (closeUpdateModal()) {
          handled = true;
        } else if (window.Settings && Settings.isOpen && Settings.isOpen()) {
          Settings.close();
          handled = true;
        }
        const drawer = U.$("#alerts-drawer");
        if (drawer && drawer.classList.contains("show")) {
          drawer.classList.remove("show");
          handled = true;
        }
        if (window.News && News.closeAllStories && News.open && News.open.size > 0) {
          News.closeAllStories();
          handled = true;
        }
        if (handled) e.preventDefault();
        return;
      }

      // If user is actively typing in an input/select/textarea, ignore terminal hotkeys
      if (isEditable) return;

      // 1 – 5: Switch screener tab presets
      for (let i = 1; i <= 5; i++) {
        if (matchKey(`preset_${i}`, String(i))) {
          const idx = i - 1;
          if (App.config?.screens && App.config.screens[idx]) {
            e.preventDefault();
            Screener.switchTab(App.config.screens[idx].id);
          }
          return;
        }
      }

      // Master Mute (In-App Audio)
      if (matchKey("mute", "m")) {
        e.preventDefault();
        toggleMute();
        const isMuted = !!App.config?.alerts?.mute;
        U.toast(
          "info",
          isMuted ? "🔔 In-App Audio Muted" : "🔔 In-App Audio Active",
          isMuted ? "In-app audio alert chimes paused" : "In-app audio alert chimes active",
          null,
          2500
        );
        return;
      }

      // Telegram Alerts Toggle
      if (matchKey("toggle_telegram", "Ctrl+Shift+T")) {
        e.preventDefault();
        toggleTelegram();
        const isEnabled = App.config?.alerts?.telegram_enabled !== false;
        U.toast(
          "info",
          isEnabled ? "📲 Telegram Alerts Active" : "📲 Telegram Alerts Paused",
          isEnabled ? "Telegram push notifications enabled" : "Telegram push notifications paused",
          null,
          2500
        );
        return;
      }

      // Pop-Out Tape
      if (matchKey("popout_tape", "t")) {
        e.preventDefault();
        App.api().pop_tape();
        U.toast("info", "⚡ Pop-Out Tape", "Opening detached floating tape window", null, 2500);
        return;
      }

      // Space / configured pause_tape: Pause / Resume tape stream
      if (matchKey("pause_tape", "Space")) {
        e.preventDefault();
        Tape.setPaused(!Tape.paused);
        U.toast(
          "info",
          Tape.paused ? "⏸ Tape Stream Paused" : "▶ Tape Stream Resumed",
          Tape.paused ? "Incoming tape momentum events held in buffer" : "Tape momentum stream running",
          null,
          2500
        );
        return;
      }

      // Open / Toggle Settings Modal
      if (matchKey("settings", "s")) {
        e.preventDefault();
        if (window.Settings && Settings.isOpen && Settings.isOpen()) {
          Settings.close();
        } else if (window.Settings && Settings.open) {
          Settings.open();
        }
        return;
      }

      // Force Refresh
      if (matchKey("refresh", "r")) {
        e.preventDefault();
        if (App.api().refresh) App.api().refresh();
        if (window.News && News.ticker) {
          News.load(true);
        }
        U.toast("info", "🔄 Force Refresh", "Re-scanning screener and refreshing news headlines", null, 2500);
        return;
      }

      // Focus / expand first catalyst story
      if (matchKey("focus_story", "Enter")) {
        if (window.News && News.openFirstStory && News.openFirstStory()) {
          e.preventDefault();
        }
        return;
      }
    });
  }

  async function initWatchlistControl() {
    const select = U.$("#watchlist-select");
    const syncBtn = U.$("#btn-watchlist-sync");
    const badge = U.$("#watchlist-status-badge");
    if (!select) return;

    async function loadWatchlists(silent = false) {
      if (syncBtn && !silent) syncBtn.classList.add("rotating");
      try {
        const res = await App.api().get_watchlists();
        if (select) {
          const currentVal = select.value || (res && res.active_id) || "";
          select.replaceChildren();
          const wls = res.watchlists || [];
          App.watchlists = wls;
          if (!wls.length) {
            select.append(U.el("option", { value: "" }, "No watchlists found"));
          } else {
            let matched = false;
            wls.forEach((w) => {
              const opt = U.el("option", { value: w.id }, `${w.title} (${w.count || 0})`);
              if (w.id === currentVal) {
                opt.selected = true;
                matched = true;
              }
              select.append(opt);
            });
            if (matched) {
              select.value = currentVal;
            } else if (res.active_id) {
              select.value = res.active_id;
            } else if (wls[0]) {
              select.value = wls[0].id;
            }
          }
        }
        if (badge) {
          if (res.connected) {
            badge.textContent = "TV Cloud";
            badge.className = "watchlist-status-badge";
            badge.title = "Synchronized with TradingView Cloud Watchlists";
            badge.onclick = null;
          } else {
            badge.textContent = "Local";
            badge.className = "watchlist-status-badge local";
            badge.title = "TradingView session not active — using local watchlist (Click for Settings)";
            badge.onclick = () => Settings.open("general");
          }
        }
      } catch (e) {
        if (badge) {
          badge.textContent = "Offline";
          badge.className = "watchlist-status-badge local";
        }
      } finally {
        if (syncBtn && !silent) syncBtn.classList.remove("rotating");
      }
    }

    App.reloadWatchlists = loadWatchlists;

    select.onchange = async () => {
      const selectedId = select.value;
      const selectedTitle = select.options[select.selectedIndex]?.text?.replace(/\s*\(\d+\)$/, "") || "";
      if (!App.config) App.config = {};
      if (!App.config.watchlist) App.config.watchlist = {};
      App.config.watchlist.active_id = selectedId;
      App.config.watchlist.active_title = selectedTitle;
      try {
        await App.api().select_watchlist(selectedId, selectedTitle);
      } catch (e) {}
    };

    if (syncBtn) {
      syncBtn.onclick = () => {
        loadWatchlists(false);
        U.toast("info", "🔄 Watchlists Synced", "Refreshed TradingView custom watchlists", null, 2000);
      };
    }

    // Auto-refresh watchlist synchronization every 5 minutes (300,000 ms)
    if (App._wlInterval) clearInterval(App._wlInterval);
    App._wlInterval = setInterval(() => {
      loadWatchlists(true);
    }, 5 * 60 * 1000);

    await loadWatchlists(false);
  }

  async function handleAddToWatchlist(btn, symbol) {
    if (!symbol || !btn) return;
    if (btn.classList.contains("adding") || btn.classList.contains("flicker-green") || btn.classList.contains("flicker-red")) {
      return;
    }
    const select = U.$("#watchlist-select");
    const activeId = select ? select.value : (App.config?.watchlist?.active_id || "");
    const origText = btn.textContent;
    btn.classList.add("adding");

    try {
      const res = await App.api().add_to_watchlist(activeId, symbol);
      btn.classList.remove("adding");

      if (res && res.ok) {
        // Success or already exists: silent green flickering for 3 seconds
        btn.classList.add("flicker-green");
        btn.textContent = "✓";
        if (select && select.options[select.selectedIndex] && !res.already_exists) {
          const opt = select.options[select.selectedIndex];
          const m = opt.textContent.match(/^(.*?)\s*\((\d+)\)$/);
          if (m) {
            opt.textContent = `${m[1]} (${parseInt(m[2], 10) + 1})`;
          }
        }
        setTimeout(() => {
          btn.classList.remove("flicker-green");
          btn.textContent = origText;
        }, 3000);
      } else {
        // Failure: red flickering for 3 seconds + alert popup toast
        btn.classList.add("flicker-red");
        btn.textContent = "✕";
        setTimeout(() => {
          btn.classList.remove("flicker-red");
          btn.textContent = origText;
        }, 3000);
        U.toast(
          "err",
          "⚠️ Failed to Add to Watchlist",
          res?.message || res?.error || "Could not add symbol to TradingView watchlist. Please check session cookies.",
          null,
          5000
        );
      }
    } catch (err) {
      btn.classList.remove("adding");
      btn.classList.add("flicker-red");
      btn.textContent = "✕";
      setTimeout(() => {
        btn.classList.remove("flicker-red");
        btn.textContent = origText;
      }, 3000);
      U.toast(
        "err",
        "⚠️ Failed to Add to Watchlist",
        String(err.message || err),
        null,
        5000
      );
    }
  }

  App.handleAddToWatchlist = handleAddToWatchlist;

  function renderVersionBadges(ver) {
    const formatted = ver.startsWith("v") ? ver : `v${ver}`;
    const cornerEl = U.$("#corner-version-text");
    if (cornerEl) cornerEl.textContent = formatted;
    const brandEl = U.$("#brand-version");
    if (brandEl) brandEl.textContent = formatted;
    const cornerBadge = U.$("#corner-version-badge");
    if (cornerBadge) {
      cornerBadge.onclick = () => Settings.open("about");
      cornerBadge.title = `NewsAlerts ${formatted} (SemVer 2.0.0) — Click for Details`;
    }
    const brand = U.$("#btn-brand-about") || U.$(".brand");
    if (brand) {
      brand.title = `NewsAlerts ${formatted} (SemVer 2.0.0) — Click to view About & System Info`;
    }
  }

  // --------------------------------------------------- What's New & Update Modals
  let _whatsNewMarkOnClose = false;
  let _whatsNewVersion = "";
  let _queuedUpdate = null;
  let _shownUpdateVersion = "";
  let _activeUpdateInfo = null;

  function isWhatsNewOpen() {
    const bg = U.$("#whats-new-modal");
    return !!(bg && bg.classList.contains("show"));
  }

  function closeWhatsNewModal() {
    const bg = U.$("#whats-new-modal");
    if (!bg || !bg.classList.contains("show")) return false;
    bg.classList.remove("show");
    if (_whatsNewMarkOnClose) {
      _whatsNewMarkOnClose = false;
      const ver = _whatsNewVersion || App.version || "";
      if (App.config) {
        if (!App.config.ui) App.config.ui = {};
        App.config.ui.last_seen_version = ver;
      }
      App._lastSave = Date.now();
      App.api().mark_whats_new_seen(ver).catch(() => {});
    }
    if (_queuedUpdate) {
      const nextUpdate = _queuedUpdate;
      _queuedUpdate = null;
      setTimeout(() => openUpdateModal(nextUpdate), 180);
    }
    return true;
  }

  function openWhatsNewModal(data, markOnClose = true) {
    const bg = U.$("#whats-new-modal");
    const badge = U.$("#whats-new-badge");
    const title = U.$("#whats-new-title");
    const body = U.$("#whats-new-body");
    if (!bg || !body || !data) return;
    _whatsNewVersion = data.version || App.version || "";
    _whatsNewMarkOnClose = !!markOnClose;

    const tag = data.tag || (_whatsNewVersion ? `v${_whatsNewVersion}` : "");
    if (badge) badge.textContent = tag || "Release";
    if (title) {
      title.textContent = data.is_fresh_install && markOnClose
        ? `✨ Welcome to NewsAlerts ${tag}`
        : `✨ What's New in NewsAlerts ${tag}`;
    }
    body.innerHTML = data.html || `<p class="wn-p">Release notes for ${U.esc(tag)}.</p>`;
    body.scrollTop = 0;

    const btnAll = U.$("#whats-new-all-releases");
    const btnOk = U.$("#whats-new-ok");
    const btnClose = U.$("#whats-new-close");
    if (btnAll) {
      btnAll.onclick = () => {
        App.api().open_url(data.release_url || "https://github.com/mlgitdev/NewsAlerts/releases");
      };
    }
    if (btnOk) btnOk.onclick = () => closeWhatsNewModal();
    if (btnClose) btnClose.onclick = () => closeWhatsNewModal();
    bg.onclick = (e) => {
      if (e.target === bg) closeWhatsNewModal();
    };
    bg.classList.add("show");
  }

  function closeUpdateModal() {
    const bg = U.$("#update-modal");
    if (!bg || !bg.classList.contains("show")) return false;
    bg.classList.remove("show");
    _activeUpdateInfo = null;
    return true;
  }

  function openUpdateModal(info) {
    if (!info || !info.latest_version) return;
    const bg = U.$("#update-modal");
    const badge = U.$("#update-modal-badge");
    const title = U.$("#update-modal-title");
    const body = U.$("#update-modal-body");
    if (!bg || !body) return;

    _activeUpdateInfo = info;
    _shownUpdateVersion = info.latest_version;
    const curTag = `v${info.current_version || App.version || ""}`;
    const latTag = info.latest_tag || `v${info.latest_version}`;
    if (badge) badge.textContent = latTag;
    if (title) title.textContent = `Update Available — ${latTag}`;

    const pubDate = info.published_at ? String(info.published_at).slice(0, 10) : "";
    const summaryWrap = U.el("div", { class: "update-modal-content" },
      U.el("div", { class: "update-ver-banner" },
        U.el("span", { class: "update-ver-pill current" }, curTag),
        U.el("span", { class: "update-ver-arrow" }, "→"),
        U.el("span", { class: "update-ver-pill latest" }, latTag),
        pubDate ? U.el("span", { class: "update-ver-date" }, `Released ${pubDate}`) : null
      ),
      U.el("p", { class: "update-lead" },
        "A newer version of NewsAlerts is ready to download from the official Download Hub."
      )
    );
    if (info.body_html) {
      const notesBox = U.el("div", { class: "update-notes-box wn-body", html: info.body_html });
      summaryWrap.append(notesBox);
    }
    body.replaceChildren(summaryWrap);

    const btnDl = U.$("#update-btn-download");
    const btnSkip = U.$("#update-btn-skip");
    const btnLater = U.$("#update-btn-later");
    const btnClose = U.$("#update-modal-close");

    if (btnDl) {
      btnDl.textContent = `⬇ Download ${latTag}`;
      btnDl.onclick = () => {
        App.api().open_url(info.download_url || "https://mlgitdev.github.io/NewsAlerts/download");
        closeUpdateModal();
      };
    }
    if (btnSkip) {
      btnSkip.onclick = async () => {
        const ver = info.latest_version;
        if (App.config) {
          if (!App.config.updates) App.config.updates = {};
          App.config.updates.skipped_version = ver;
        }
        App._lastSave = Date.now();
        try {
          await App.api().skip_update_version(ver);
        } catch (e) {}
        closeUpdateModal();
        U.toast("info", `Skipped ${latTag}`, "You won't be prompted for this version on startup. You can still download it anytime from Settings → About.", null, 4500);
      };
    }
    if (btnLater) btnLater.onclick = () => closeUpdateModal();
    if (btnClose) btnClose.onclick = () => closeUpdateModal();
    bg.onclick = (e) => {
      if (e.target === bg) closeUpdateModal();
    };
    bg.classList.add("show");
  }

  function handleUpdateNotification(info) {
    if (!info || !info.ok || !info.should_notify || !info.latest_version) return;
    if (_shownUpdateVersion === info.latest_version) return;
    if (isWhatsNewOpen()) {
      _queuedUpdate = info;
      return;
    }
    openUpdateModal(info);
  }

  async function initUpdatesAndWhatsNew() {
    try {
      const wn = await App.api().get_whats_new();
      if (wn && wn.should_show) {
        openWhatsNewModal(wn, true);
      }
    } catch (e) {}

    if (App.config?.updates?.check_on_startup !== false) {
      App.api().check_update(false).then((res) => {
        handleUpdateNotification(res);
      }).catch(() => {});
    }
  }

  App.openWhatsNew = async function () {
    try {
      const wn = await App.api().get_whats_new();
      if (wn) openWhatsNewModal(wn, false);
    } catch (e) {
      U.toast("err", "Unable to load release notes", String(e));
    }
  };

  window.addEventListener("DOMContentLoaded", init);
})();
