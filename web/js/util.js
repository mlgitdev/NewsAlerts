/* Shared helpers + event hub. Python pushes events via App.on(event, payload). */
(function () {
  const handlers = {};
  const _api = {
    get_state: () => fetch("/api/state").then((r) => r.json()),
    poll_events: (after_id) => fetch(`/api/events?after=${encodeURIComponent(after_id || 0)}`).then((r) => r.json()),
    save_config: (cfg) => fetch("/api/config", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cfg),
    }).then((r) => r.json()),
    send_telegram_test: (creds) => fetch("/api/test_telegram", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(creds || {}),
    }).then((r) => r.json()),
    test_alpaca: (creds) => fetch("/api/test_alpaca", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(creds || {}),
    }).then((r) => r.json()),
    get_watchlists: () => fetch("/api/tv_watchlists").then((r) => r.json()),
    select_watchlist: (list_id, title) => fetch("/api/tv_watchlist/select", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ list_id, title }),
    }).then((r) => r.json()),
    add_to_watchlist: (list_id, symbol) => fetch("/api/tv_watchlist/add", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ list_id, symbol }),
    }).then((r) => r.json()),
    set_focused: (focused) => fetch("/api/set_focused", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ focused }),
    }).then((r) => r.json()).catch(() => {}),
    get_news: (ticker, force) => fetch(`/api/news?ticker=${encodeURIComponent(ticker)}&force=${force ? "1" : "0"}`).then((r) => r.json()),
    get_earnings: (ticker, force) => fetch(`/api/earnings?ticker=${encodeURIComponent(ticker)}&force=${force ? "1" : "0"}`).then((r) => r.json()),
    get_bamsec: (ticker, force) => fetch(`/api/bamsec?ticker=${encodeURIComponent(ticker)}&force=${force ? "1" : "0"}`).then((r) => r.json()),
    get_bamsec_alphai: (ticker, force) => fetch(`/api/bamsec/alphai?ticker=${encodeURIComponent(ticker)}&force=${force ? "1" : "0"}`).then((r) => r.json()),
    get_bamsec_insider: (ticker, force) => fetch(`/api/bamsec/alphai_insider?ticker=${encodeURIComponent(ticker)}&force=${force ? "1" : "0"}`).then((r) => r.json()),
    get_alphai_insider_trades: (ticker, opts = {}) => {
      const qs = new URLSearchParams();
      qs.set("ticker", String(ticker || ""));
      qs.set("page_size", String(opts.page_size || 200));
      if (opts.cursor) qs.set("cursor", String(opts.cursor));
      if (opts.force) qs.set("force", "1");
      return fetch(`/api/alphai/insider_trades?${qs.toString()}`).then((r) => r.json());
    },
    get_alphai_status: () => fetch("/api/alphai/status").then((r) => r.json()),
    get_alphai_news: (opts = {}) => {
      const qs = new URLSearchParams();
      if (opts.ticker) qs.set("ticker", String(opts.ticker));
      if (opts.min_relevance != null && opts.min_relevance !== "") qs.set("min_relevance", String(opts.min_relevance));
      if (opts.page_size != null && opts.page_size !== "") qs.set("page_size", String(opts.page_size));
      if (opts.sort) qs.set("sort", String(opts.sort));
      if (opts.cursor) qs.set("cursor", String(opts.cursor));
      if (opts.force) qs.set("force", "1");
      return fetch(`/api/alphai/news?${qs.toString()}`).then((r) => r.json());
    },
    get_alphai_radar: (opts = {}) => {
      const qs = new URLSearchParams();
      if (opts.scope) qs.set("scope", opts.scope);
      if (opts.window) qs.set("window", opts.window);
      if (opts.market) qs.set("market", opts.market);
      if (opts.ticker) qs.set("ticker", String(opts.ticker));
      if (opts.tickers) qs.set("tickers", Array.isArray(opts.tickers) ? opts.tickers.join(",") : String(opts.tickers));
      if (opts.search) qs.set("search", opts.search);
      if (opts.sentiment && opts.sentiment !== "all") qs.set("sentiment", opts.sentiment);
      if (opts.min_z != null && opts.min_z !== "") qs.set("min_z", String(opts.min_z));
      if (opts.sort) qs.set("sort", opts.sort);
      if (opts.order) qs.set("order", opts.order);
      if (opts.limit) qs.set("limit", String(opts.limit));
      if (opts.cursor) qs.set("cursor", opts.cursor);
      if (opts.force) qs.set("force", "1");
      return fetch(`/api/alphai/radar?${qs.toString()}`).then((r) => r.json());
    },
    save_alphai_key: (api_key) => fetch("/api/alphai/key", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ api_key: api_key || "" }),
    }).then((r) => r.json()),
    test_alphai: (api_key) => fetch("/api/test_alphai", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ api_key: api_key || "" }),
    }).then((r) => r.json()),
    get_earnings_alphai: (ticker, force) => fetch(`/api/earnings/alphai?ticker=${encodeURIComponent(ticker)}&force=${force ? "1" : "0"}`).then((r) => r.json()),
    get_finnhub_status: () => fetch("/api/finnhub/status").then((r) => r.json()),
    save_finnhub_key: (api_key) => fetch("/api/finnhub/key", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ api_key: api_key || "" }),
    }).then((r) => r.json()),
    test_finnhub: (api_key) => fetch("/api/test_finnhub", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ api_key: api_key || "" }),
    }).then((r) => r.json()),
    get_stock_info: (ticker, force) => fetch(`/api/stock_info?ticker=${encodeURIComponent(ticker)}&force=${force ? "1" : "0"}`).then((r) => r.json()),
    get_story: (id) => fetch(`/api/story?id=${encodeURIComponent(id)}`).then((r) => r.json()),
    get_quote: (ticker) => fetch(`/api/quote?ticker=${encodeURIComponent(ticker)}`).then((r) => r.json()),
    play_sound: (path) => fetch("/api/play_sound", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    }).then((r) => r.json()),
    set_volume: (volume) => fetch("/api/set_volume", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ volume }),
    }).then((r) => r.json()),
    play_alert: (kind) => fetch("/api/play_alert", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ kind }),
    }).then((r) => r.json()),
    open_url: (url) => fetch("/api/open_url", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    }).then((r) => r.json()),
    open_chart: (ticker) => fetch("/api/open_chart", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ticker }),
    }).then((r) => r.json()),
    pop_tape: () => fetch("/api/pop_tape", { method: "POST" }).then((r) => r.json()),
    refresh: () => fetch("/api/refresh", { method: "POST" }).then((r) => r.json()).catch(() => {}),
    select_symbol: (ticker) => fetch("/api/select_symbol", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ticker }),
    }).then((r) => r.json()),
    set_on_top: (on) => fetch("/api/set_on_top", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ on }),
    }).then((r) => r.json()),
    clear_tape: () => fetch("/api/clear_tape", { method: "POST" }).then((r) => r.json()),
    ban_symbol: (symbol) => fetch("/api/ban_symbol", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbol }),
    }).then((r) => r.json()),
    unban_symbol: (symbol) => fetch("/api/unban_symbol", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbol }),
    }).then((r) => r.json()),
    toggle_filter_banned: (enabled) => fetch("/api/toggle_filter_banned", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ enabled }),
    }).then((r) => r.json()),
    set_power: (patch) => fetch("/api/set_power", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch || {}),
    }).then((r) => r.json()),
    open_app_dir: () => fetch("/api/open_app_dir", { method: "POST" }).then((r) => r.json()),
    reset_config: () => fetch("/api/reset_config", { method: "POST" }).then((r) => r.json()),
    get_whats_new: () => fetch("/api/whats_new").then((r) => r.json()),
    mark_whats_new_seen: (version) => fetch("/api/mark_whats_new_seen", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ version: version || "" }),
    }).then((r) => r.json()),
    check_update: (force) => fetch(`/api/check_update?force=${force ? "1" : "0"}`).then((r) => r.json()),
    skip_update_version: (version) => fetch("/api/skip_update_version", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ version: version || "" }),
    }).then((r) => r.json()),
    tv_link_windows: () => fetch("/api/tv_link/windows").then((r) => r.json()),
    tv_link_status: () => fetch("/api/tv_link/status").then((r) => r.json()),
    tv_link_push: (symbol, color) => fetch("/api/tv_link/push", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbol: symbol || "", color: color || "" }),
    }).then((r) => r.json()),
    tv_link_bind: (payload) => fetch("/api/tv_link/bind", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload || {}),
    }).then((r) => r.json()),
    tv_link_active: (color) => fetch("/api/tv_link/active", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ color: color || "" }),
    }).then((r) => r.json()),
  };


  const App = {
    config: null,
    sounds: [],
    on(event, payload) {
      if (event === "config") {
        if (App._saveT || Date.now() - App._lastSave < 1500) return;
        App.config = payload;
      }
      (handlers[event] || []).forEach((fn) => {
        try { fn(payload); } catch (e) { console.error(event, e); }
      });
    },
    sub(event, fn) { (handlers[event] = handlers[event] || []).push(fn); },
    api() { return _api; },
    ready: Promise.resolve(),
    _saveT: null,
    _lastSave: 0,
    saveConfig(immediate) {
      clearTimeout(App._saveT);
      const go = () => {
        App._saveT = null;
        App._lastSave = Date.now();
        App.api().save_config(App.config).catch((err) => {
          console.error("save_config failed:", err);
        });
        if (window.News && News.onConfigChanged) News.onConfigChanged();
      };
      if (immediate) go(); else App._saveT = setTimeout(go, 250);
    },
    applyTheme(ui) {
      const u = ui || (App.config && App.config.ui) || {};
      const theme = u.theme === "standard" ? "standard" : "glass";
      const raw = Number(u.glass_intensity);
      const intensity = Number.isFinite(raw) ? Math.max(0, Math.min(100, Math.round(raw))) : 65;
      const t = intensity / 100;
      const root = document.documentElement;
      document.body.classList.toggle("theme-glass", theme === "glass");
      document.body.classList.toggle("theme-standard", theme === "standard");
      // Strictly bounded readability floor: never full transparency (surface alpha >= 0.60)
      root.style.setProperty("--g-blur", (6 + t * 14).toFixed(1) + "px");
      root.style.setProperty("--g-sat", Math.round(120 + t * 70) + "%");
      root.style.setProperty("--g-surface-a", (0.86 - t * 0.26).toFixed(3));
      root.style.setProperty("--g-head-a", (0.90 - t * 0.22).toFixed(3));
      root.style.setProperty("--g-border-a", (0.08 + t * 0.11).toFixed(3));
      root.style.setProperty("--g-spec-a", (0.06 + t * 0.16).toFixed(3));
      root.style.setProperty("--g-glow-a", (0.08 + t * 0.26).toFixed(3));
      return { theme, intensity };
    },
    async handleAddToWatchlist(btn, symbol) {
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
    },

    // ---- TradingView Desktop 9-Color Workspace Linking (shared across main + pop-out tape) ----
    TV_LINK_COLORS: [
      { id: "red", name: "Red", hex: "#F23645" },
      { id: "green", name: "Green", hex: "#4CAF50" },
      { id: "blue", name: "Blue", hex: "#2962FF" },
      { id: "yellow", name: "Yellow", hex: "#F2C94C" },
      { id: "orange", name: "Orange", hex: "#FF9800" },
      { id: "cyan", name: "Cyan", hex: "#00BCD4" },
      { id: "purple", name: "Purple", hex: "#9C27B0" },
      { id: "pink", name: "Pink", hex: "#F48FB1" },
      { id: "violet", name: "Violet", hex: "#651FFF" },
    ],
    getTvLinkCfg() {
      const tl = (App.config && App.config.tv_link && typeof App.config.tv_link === "object")
        ? App.config.tv_link
        : {};
      return {
        enabled: tl.enabled !== false,
        active_color: tl.active_color || "orange",
        return_focus: tl.return_focus !== false,
        include_exchange: !!tl.include_exchange,
        slots: (tl.slots && typeof tl.slots === "object") ? tl.slots : {},
      };
    },
    getTvLinkColorMeta(id) {
      const k = String(id || "").toLowerCase();
      return App.TV_LINK_COLORS.find((c) => c.id === k) || App.TV_LINK_COLORS[4]; // default orange
    },
    _formatTvSlotSummary(slot) {
      if (!slot) return "Unbound";
      const base = slot.layout || slot.title_hint || `Monitor ${slot.monitor || 1}`;
      const tabPart = slot.tab > 0 ? ` · Tab ${slot.tab}` : "";
      const monPart = slot.monitor ? ` (M${slot.monitor})` : "";
      return `${base}${monPart}${tabPart}`;
    },
    syncTvLinkButtons() {
      const tl = App.getTvLinkCfg();
      const meta = App.getTvLinkColorMeta(tl.active_color);
      const slot = tl.slots[meta.id] || null;
      const bound = !!slot;
      const tipExtra = bound
        ? `${meta.name} → ${App._formatTvSlotSummary(slot)}`
        : `${meta.name} (unbound — click to bind window)`;

      U.$$(".btn-tv-link").forEach((btn) => {
        btn.style.display = tl.enabled ? "" : "none";
        btn.style.setProperty("--tv-link-hex", meta.hex);
        btn.classList.toggle("is-bound", bound);
        btn.classList.toggle("is-unbound", !bound);
        const sym = btn.dataset.sym || "";
        btn.title = `Send ${sym} to TradingView ${tipExtra} · Right-click for all 9 colors`;
      });

      const pill = U.$("#btn-tv-link");
      if (pill) {
        const dot = U.$("#tv-link-dot");
        const txt = U.$("#tv-link-text");
        if (dot) dot.style.background = meta.hex;
        pill.style.setProperty("--tv-link-hex", meta.hex);
        pill.classList.toggle("is-bound", bound);
        pill.classList.toggle("is-disabled", !tl.enabled);
        const boundCount = Object.keys(tl.slots || {}).length;
        if (txt) {
          if (!tl.enabled) {
            txt.textContent = "TV Link: OFF";
          } else if (slot && slot.layout) {
            const shortLay = slot.layout.length > 12 ? slot.layout.slice(0, 12) + "…" : slot.layout;
            txt.textContent = `${meta.name} · ${shortLay}`;
          } else {
            txt.textContent = `Link: ${meta.name}`;
          }
        }
        pill.title = `TradingView Workspace Link (${meta.name}: ${bound ? App._formatTvSlotSummary(slot) : "Not bound"} · ${boundCount}/9 colors bound) — Click to switch color or bind TradingView windows`;
      }
    },
    makeTvLinkBtn(symbol) {
      const tl = App.getTvLinkCfg();
      const meta = App.getTvLinkColorMeta(tl.active_color);
      const slot = tl.slots[meta.id] || null;
      const bound = !!slot;
      const bareSym = String(symbol || "").split(":").pop().trim().toUpperCase();
      const btn = U.el("button", {
        type: "button",
        class: "btn-tv-link " + (bound ? "is-bound" : "is-unbound"),
        "data-sym": bareSym,
        "aria-label": `Link ${bareSym} to TradingView ${meta.name} workspace`,
        title: `Send ${bareSym} to TradingView ${bound ? `${meta.name} → ${App._formatTvSlotSummary(slot)}` : `${meta.name} (unbound — click to bind window)`} · Right-click for all 9 colors`,
        onclick: (e) => {
          e.stopPropagation();
          App.handleTvLinkPush(btn, symbol);
        },
        oncontextmenu: (e) => {
          e.preventDefault();
          e.stopPropagation();
          App.openTvLinkQuickPicker(btn, symbol);
        },
      }, U.el("span", { class: "tv-link-dot-inner" }));
      btn.style.setProperty("--tv-link-hex", meta.hex);
      if (!tl.enabled) btn.style.display = "none";
      return btn;
    },
    async handleTvLinkPush(btn, symbol, explicitColor) {
      if (!symbol) return;
      const tl = App.getTvLinkCfg();
      const targetColor = explicitColor || tl.active_color || "orange";
      const meta = App.getTvLinkColorMeta(targetColor);
      const slot = tl.slots[meta.id];
      if (!slot) {
        App.openTvLinkPopover(btn || U.$("#btn-tv-link") || document.body, {
          color: meta.id,
          symbol,
        });
        return;
      }
      if (btn && btn.classList.contains("linking")) return;
      if (btn) btn.classList.add("linking");
      try {
        const res = await App.api().tv_link_push(symbol, meta.id);
        if (btn) btn.classList.remove("linking");
        if (res && res.ok) {
          if (btn) {
            btn.classList.add("flicker-green");
            btn.textContent = "✓";
            setTimeout(() => {
              btn.classList.remove("flicker-green");
              btn.replaceChildren(U.el("span", { class: "tv-link-dot-inner" }));
            }, 1500);
          }
          const winLbl = res.window?.layout || res.window?.title || `Monitor ${res.window?.monitor || 1}`;
          const tabLbl = res.tab > 0 ? ` · Tab ${res.tab}` : "";
          U.toast("ok", `Linked ${res.symbol} → ${meta.name}`, `${winLbl}${tabLbl}`, null, 2200);
        } else {
          if (btn) {
            btn.classList.add("flicker-red");
            btn.textContent = "✕";
            setTimeout(() => {
              btn.classList.remove("flicker-red");
              btn.replaceChildren(U.el("span", { class: "tv-link-dot-inner" }));
            }, 2200);
          }
          U.toast(
            "err",
            `TradingView ${meta.name} Link Failed`,
            res?.error || "Could not send symbol to TradingView Desktop. Click to re-bind.",
            () => App.openTvLinkPopover(U.$("#btn-tv-link") || btn || document.body, { color: meta.id, symbol }),
            5500
          );
        }
      } catch (err) {
        if (btn) btn.classList.remove("linking");
        U.toast("err", `TradingView ${meta.name} Link Error`, String(err.message || err), null, 4500);
      }
    },
    openTvLinkQuickPicker(anchor, symbol) {
      const tl = App.getTvLinkCfg();
      const bareSym = String(symbol || "").split(":").pop().trim().toUpperCase();
      const wrap = U.el("div", { class: "tv-link-quick-pop" });
      wrap.append(U.el("div", { class: "tv-link-pop-title" }, `Send ${bareSym} to Workspace`));
      const row = U.el("div", { class: "tv-link-color-row" });
      for (const c of App.TV_LINK_COLORS) {
        const slot = tl.slots[c.id];
        const isActive = tl.active_color === c.id;
        const dotBtn = U.el("button", {
          type: "button",
          class: "tv-color-dot" + (isActive ? " active" : "") + (slot ? " bound" : ""),
          title: `${c.name}: ${slot ? App._formatTvSlotSummary(slot) : "Not bound (click to bind)"}`,
          style: `--dot-hex:${c.hex}`,
          onclick: (e) => {
            e.stopPropagation();
            U.closePops();
            if (slot) {
              App.handleTvLinkPush(anchor, symbol, c.id);
            } else {
              App.openTvLinkPopover(anchor, { color: c.id, symbol });
            }
          },
        }, isActive ? "✓" : "");
        row.append(dotBtn);
      }
      wrap.append(row);

      const boundSlots = App.TV_LINK_COLORS.filter((c) => !!tl.slots[c.id]);
      if (boundSlots.length) {
        const list = U.el("div", { class: "tv-link-quick-list" });
        for (const c of boundSlots) {
          list.append(
            U.el("button", {
              type: "button",
              class: "tv-link-quick-item",
              onclick: (e) => {
                e.stopPropagation();
                U.closePops();
                App.handleTvLinkPush(anchor, symbol, c.id);
              },
            },
              U.el("span", { class: "tv-mini-dot", style: `background:${c.hex}` }),
              U.el("span", { class: "tv-quick-name" }, c.name),
              U.el("span", { class: "tv-quick-hint" }, App._formatTvSlotSummary(tl.slots[c.id]))
            )
          );
        }
        wrap.append(list);
      } else {
        wrap.append(U.el("div", { class: "tv-link-empty-hint" }, "No color workspaces bound yet."));
      }

      wrap.append(
        U.el("div", { class: "tv-link-quick-foot" },
          U.el("button", {
            type: "button",
            class: "btn sm",
            style: "width:100%",
            onclick: (e) => {
              e.stopPropagation();
              App.openTvLinkPopover(anchor, { symbol });
            },
          }, "Configure / Bind TradingView Windows…")
        )
      );
      U.pop(anchor, wrap);
    },
    openTvLinkPopover(anchor, opts = {}) {
      const tl = App.getTvLinkCfg();
      let selColor = opts.color || tl.active_color || "orange";
      let liveWindows = [];

      const wrap = U.el("div", { class: "tv-link-pop" });
      const head = U.el("div", { class: "tv-link-pop-head" });
      const titleEl = U.el("span", { class: "tv-link-pop-title" }, "TradingView Workspace Link");
      const countEl = U.el("span", { class: "tv-link-pop-count" }, "");
      head.append(titleEl, countEl);
      wrap.append(head);

      const dotRow = U.el("div", { class: "tv-link-color-row" });
      wrap.append(dotRow);

      const statusLine = U.el("div", { class: "tv-link-slot-status" });
      wrap.append(statusLine);

      const winSel = U.el("select", { class: "tv-link-select", "aria-label": "Target TradingView Desktop window" });
      const scanBtn = U.el("button", { type: "button", class: "btn sm", title: "Scan open TradingView Desktop windows" }, "↻ Scan");
      const winRow = U.el("div", { class: "tv-link-row" }, winSel, scanBtn);
      wrap.append(U.el("div", { class: "tv-link-field-lbl" }, "Target TradingView Window"), winRow);

      const isMac = /Mac|iPhone|iPad/i.test(navigator.platform || navigator.userAgent || "");
      const modKey = isMac ? "Cmd" : "Ctrl";
      const tabSel = U.el("select", { class: "tv-link-select", "aria-label": "Target Tab inside TradingView window" },
        U.el("option", { value: "0" }, "Active tab (recommended for single-tab windows)"),
        ...[1, 2, 3, 4, 5, 6, 7, 8].map((n) => U.el("option", { value: String(n) }, `Tab ${n} (${modKey}+${n})`)),
        U.el("option", { value: "9" }, `Tab 9 — Last / Rightmost tab (${modKey}+9)`)
      );
      wrap.append(U.el("div", { class: "tv-link-field-lbl" }, "Target Tab (for multi-tab windows)"), tabSel);

      const btnBind = U.el("button", { type: "button", class: "btn primary sm" }, "Bind");
      const btnClear = U.el("button", { type: "button", class: "btn sm" }, "Unbind");
      const testSym = String(opts.symbol || (window.News && News.ticker) || "").split(":").pop().trim().toUpperCase();
      const btnTest = testSym
        ? U.el("button", { type: "button", class: "btn sm", title: `Send ${testSym} now to test this binding` }, `Test ${testSym}`)
        : null;
      const actRow = U.el("div", { class: "tv-link-actions" }, btnBind, btnClear, btnTest);
      wrap.append(actRow);

      const chkReturn = U.el("input", { type: "checkbox" });
      chkReturn.checked = tl.return_focus;
      chkReturn.onchange = () => {
        if (!App.config) return;
        App.config.tv_link = App.config.tv_link || {};
        App.config.tv_link.return_focus = chkReturn.checked;
        App.saveConfig(true);
      };
      const chkExch = U.el("input", { type: "checkbox" });
      chkExch.checked = tl.include_exchange;
      chkExch.onchange = () => {
        if (!App.config) return;
        App.config.tv_link = App.config.tv_link || {};
        App.config.tv_link.include_exchange = chkExch.checked;
        App.saveConfig(true);
      };
      wrap.append(
        U.el("div", { class: "tv-link-opts" },
          U.el("label", { class: "tv-link-chk" }, chkReturn, "Return focus to NewsAlerts"),
          U.el("label", { class: "tv-link-chk" }, chkExch, "Include exchange prefix (e.g. NASDAQ:NVDA)")
        )
      );

      const renderSelected = () => {
        const curCfg = App.getTvLinkCfg();
        const meta = App.getTvLinkColorMeta(selColor);
        const slot = curCfg.slots[selColor] || null;
        const boundCount = Object.keys(curCfg.slots).length;
        countEl.textContent = `${boundCount}/9 bound`;

        dotRow.replaceChildren(...App.TV_LINK_COLORS.map((c) => {
          const isSel = c.id === selColor;
          const isBound = !!curCfg.slots[c.id];
          return U.el("button", {
            type: "button",
            class: "tv-color-dot" + (isSel ? " active" : "") + (isBound ? " bound" : ""),
            style: `--dot-hex:${c.hex}`,
            title: `${c.name}${isBound ? " · " + App._formatTvSlotSummary(curCfg.slots[c.id]) : " (unbound)"}`,
            onclick: async (e) => {
              e.stopPropagation();
              selColor = c.id;
              if (App.config) {
                App.config.tv_link = App.config.tv_link || {};
                App.config.tv_link.active_color = c.id;
              }
              App.syncTvLinkButtons();
              renderSelected();
              try {
                await App.api().tv_link_active(c.id);
              } catch (err) {}
            },
          }, isSel ? "✓" : "");
        }));

        statusLine.replaceChildren(
          U.el("span", { class: "tv-mini-dot", style: `background:${meta.hex}` }),
          U.el("strong", {}, meta.name),
          U.el("span", { class: "tv-slot-desc" }, slot ? `→ ${App._formatTvSlotSummary(slot)}` : "— Not bound yet")
        );
        btnBind.textContent = `Bind ${meta.name}`;
        btnClear.disabled = !slot;
        if (btnTest) btnTest.disabled = !slot;
        tabSel.value = String(slot ? (slot.tab || 0) : 0);

        if (slot && liveWindows.length) {
          const matchIdx = liveWindows.findIndex((w) =>
            (slot.hwnd && w.hwnd === slot.hwnd)
            || (slot.layout && w.layout && w.layout.toLowerCase() === slot.layout.toLowerCase())
          );
          if (matchIdx >= 0) winSel.value = String(matchIdx);
        }
      };

      const scanWindows = async () => {
        scanBtn.disabled = true;
        winSel.replaceChildren(U.el("option", { value: "" }, "Scanning TradingView Desktop windows…"));
        try {
          const res = await App.api().tv_link_windows();
          liveWindows = (res && Array.isArray(res.windows)) ? res.windows : [];
          if (!liveWindows.length) {
            winSel.replaceChildren(
              U.el("option", { value: "" }, res?.error || "No open TradingView Desktop windows detected")
            );
          } else {
            winSel.replaceChildren(
              ...liveWindows.map((w, i) => {
                const lay = w.layout ? w.layout : (w.title.length > 32 ? w.title.slice(0, 32) + "…" : w.title);
                const sym = w.symbol ? ` [${w.symbol}]` : "";
                return U.el("option", { value: String(i) }, `Monitor ${w.monitor || 1} — ${lay}${sym}`);
              })
            );
          }
        } catch (err) {
          liveWindows = [];
          winSel.replaceChildren(U.el("option", { value: "" }, `Scan error: ${err.message || err}`));
        } finally {
          scanBtn.disabled = false;
          renderSelected();
        }
      };

      scanBtn.onclick = (e) => { e.stopPropagation(); scanWindows(); };

      btnBind.onclick = async (e) => {
        e.stopPropagation();
        const idx = parseInt(winSel.value, 10);
        const w = Number.isFinite(idx) ? liveWindows[idx] : null;
        if (!w) {
          U.toast("err", "No TradingView Window Selected", "Open TradingView Desktop and click ↻ Scan first.", null, 4000);
          return;
        }
        const tab = parseInt(tabSel.value, 10) || 0;
        const res = await App.api().tv_link_bind({
          color: selColor,
          hwnd: w.hwnd || 0,
          layout: w.layout || "",
          title_hint: w.title || "",
          monitor: w.monitor || 1,
          tab,
        });
        if (res && res.ok) {
          if (App.config) {
            App.config.tv_link = App.config.tv_link || {};
            App.config.tv_link.active_color = selColor;
            App.config.tv_link.slots = App.config.tv_link.slots || {};
            App.config.tv_link.slots[selColor] = {
              hwnd: w.hwnd || 0,
              layout: w.layout || "",
              title_hint: w.title || "",
              monitor: w.monitor || 1,
              tab,
            };
          }
          App.syncTvLinkButtons();
          renderSelected();
          if (typeof opts.onChanged === "function") opts.onChanged(App.getTvLinkCfg());
          const meta = App.getTvLinkColorMeta(selColor);
          U.toast("ok", `Bound ${meta.name} Workspace`, `${w.layout || w.title} (Monitor ${w.monitor || 1})${tab > 0 ? ` · Tab ${tab}` : ""}`, null, 3000);
          if (opts.symbol) {
            App.handleTvLinkPush(null, opts.symbol, selColor);
          }
        } else {
          U.toast("err", "Bind Failed", res?.error || "Could not save workspace binding.", null, 4000);
        }
      };

      btnClear.onclick = async (e) => {
        e.stopPropagation();
        const res = await App.api().tv_link_bind({ color: selColor, clear: true });
        if (res && res.ok) {
          if (App.config?.tv_link?.slots) delete App.config.tv_link.slots[selColor];
          App.syncTvLinkButtons();
          renderSelected();
          if (typeof opts.onChanged === "function") opts.onChanged(App.getTvLinkCfg());
        }
      };

      if (btnTest) {
        btnTest.onclick = (e) => {
          e.stopPropagation();
          App.handleTvLinkPush(null, testSym, selColor);
        };
      }

      renderSelected();
      const overModal = !!(opts.overModal || (anchor && anchor.closest && anchor.closest(".modal-bg")));
      U.pop(anchor, wrap, { right: true, overModal });
      scanWindows();
    },
  };
  window.App = App;

  const _popCleanups = [];

  const U = {
    $: (s, el = document) => el.querySelector(s),
    $$: (s, el = document) => Array.from(el.querySelectorAll(s)),
    el(tag, attrs = {}, ...kids) {
      const e = document.createElement(tag);
      for (const [k, v] of Object.entries(attrs)) {
        if (k === "class") e.className = v;
        else if (k === "html") e.innerHTML = v;
        else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
        else if (v !== undefined && v !== null && v !== false) e.setAttribute(k, v);
      }
      kids.flat().forEach((k) => k != null && e.append(k.nodeType ? k : document.createTextNode(k)));
      return e;
    },
    esc: (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])),
    big(v, dp = 2) {
      if (v == null || isNaN(v)) return "—";
      const a = Math.abs(v);
      if (a >= 1e12) return (v / 1e12).toFixed(dp) + "T";
      if (a >= 1e9) return (v / 1e9).toFixed(dp) + "B";
      if (a >= 1e6) return (v / 1e6).toFixed(dp) + "M";
      if (a >= 1e3) return (v / 1e3).toFixed(dp) + "K";
      return (+v).toFixed(a < 10 && v % 1 ? dp : 0);
    },
    price(v) {
      if (v == null || isNaN(v)) return "—";
      return v < 1 ? v.toFixed(4) : v.toFixed(2);
    },
    pct(v, sign = true) {
      if (v == null || isNaN(v)) return "—";
      return (sign && v > 0 ? "+" : "") + v.toFixed(2) + "%";
    },
    dec(v, dp = 2) { return v == null || isNaN(v) ? "—" : (+v).toFixed(dp); },
    cls(v) { return v == null ? "" : v > 0 ? "up" : v < 0 ? "down" : ""; },
    parseNum(s) {
      if (s == null) return null;
      s = String(s).trim().replace(/[,$%\s]/g, "").toUpperCase();
      if (!s) return null;
      const m = s.match(/^(-?\d*\.?\d+)([KMBT]?)$/);
      if (!m) return null;
      return +m[1] * ({ "": 1, K: 1e3, M: 1e6, B: 1e9, T: 1e12 }[m[2]]);
    },
    fmtInput(v) { return v == null ? "" : U.big(v, v >= 1e3 && v % 1e3 ? 2 : 0).replace(/\.00(?=[KMBT])/, ""); },
    timeET(ts, secs = true) {
      if (!ts) return "—";
      return new Date(ts * 1000).toLocaleTimeString("en-US", {
        timeZone: "America/New_York", hour: "numeric", minute: "2-digit", second: secs ? "2-digit" : undefined,
      }).toLowerCase();
    },
    timeTape(ts) {
      if (!ts) return "—";
      const d = new Date(ts * 1000);
      const now = new Date();
      const optDate = { timeZone: "America/New_York", year: "numeric", month: "numeric", day: "numeric" };
      const dStr = d.toLocaleDateString("en-US", optDate);
      const nowStr = now.toLocaleDateString("en-US", optDate);
      if (dStr === nowStr) {
        return d.toLocaleTimeString("en-US", {
          timeZone: "America/New_York", hour: "numeric", minute: "2-digit", second: "2-digit",
        }).toLowerCase();
      }
      const datePart = d.toLocaleDateString("en-US", { timeZone: "America/New_York", month: "short", day: "numeric" });
      const timePart = d.toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit" }).toLowerCase();
      return `${datePart} ${timePart}`;
    },
    fullDateET(ts) {
      if (!ts) return "";
      return new Date(ts * 1000).toLocaleString("en-US", {
        timeZone: "America/New_York",
        weekday: "short",
        year: "numeric",
        month: "short",
        day: "numeric",
        hour: "numeric",
        minute: "2-digit",
        second: "2-digit",
      }) + ` ET (${U.ago(ts)})`;
    },
    ago(ts) {
      const s = Math.max(0, Date.now() / 1000 - ts);
      if (s < 60) return Math.floor(s) + "s ago";
      if (s < 3600) return Math.floor(s / 60) + "m ago";
      if (s < 86400) return Math.floor(s / 3600) + "h " + Math.floor((s % 3600) / 60) + "m ago";
      return Math.floor(s / 86400) + "d ago";
    },
    logo(logoid, symbol) {
      const box = U.el("span", { class: "logo" });
      if (logoid) {
        const img = U.el("img", { src: `https://s3-symbol-logo.tradingview.com/${logoid}.svg`, loading: "lazy" });
        img.onerror = () => { box.textContent = (symbol || "?")[0]; };
        box.append(img);
      } else box.textContent = (symbol || "?")[0];
      return box;
    },
    closePops() {
      while (_popCleanups.length) {
        const fn = _popCleanups.pop();
        try { fn(); } catch (e) {}
      }
      U.$$(".pop").forEach((p) => p.remove());
    },
    pop(anchor, content, opts = {}) {
      U.closePops();
      const overModal = !!(opts.overModal || (anchor && anchor.closest && anchor.closest(".modal-bg")));
      const p = U.el("div", { class: "pop" + (overModal ? " pop-over-modal" : "") });
      p.append(content);
      document.body.append(p);
      const r = anchor.getBoundingClientRect();
      let x = opts.right ? r.right - p.offsetWidth : r.left;
      let y = r.bottom + 6;
      if (y + p.offsetHeight > innerHeight - 8) y = Math.max(8, r.top - p.offsetHeight - 6);
      x = Math.min(Math.max(8, x), innerWidth - p.offsetWidth - 8);
      p.style.left = x + "px"; p.style.top = y + "px";
      let closed = false;
      const close = (e) => {
        if (!closed && !p.contains(e.target)) {
          closed = true;
          p.remove();
          document.removeEventListener("mousedown", close);
          opts.onClose && opts.onClose();
        }
      };
      const timer = setTimeout(() => {
        if (!closed) document.addEventListener("mousedown", close);
      }, 0);
      _popCleanups.push(() => {
        closed = true;
        clearTimeout(timer);
        document.removeEventListener("mousedown", close);
      });
      return p;
    },
    toast(kind, title, sub, onclick, ms = 8000) {
      let host = U.$(".toasts");
      if (!host) { host = U.el("div", { class: "toasts" }); document.body.append(host); }
      const t = U.el("div", { class: "toast " + kind },
        U.el("div", {}, U.el("div", { class: "t-title" }, title), sub ? U.el("div", { class: "t-sub" }, sub) : null));
      t.onclick = () => { onclick && onclick(); t.remove(); };
      host.append(t);
      while (host.children.length > 5) host.firstChild.remove();
      setTimeout(() => t.remove(), ms);
    },
    icons: {
      bell: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/></svg>',
      bellOff: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8.7 3A6 6 0 0 1 18 8a21.3 21.3 0 0 0 .6 5"/><path d="M17 17H3s3-2 3-9a4.67 4.67 0 0 1 .3-1.7"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/><path d="m2 2 20 20"/></svg>',
      tgBell: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m15 3-12.5 6 5.5 2.2 1.5 4 2-2 4.5 3.3 1.5-11.5z"/><path d="M8 10.2 14.5 4.5"/><path d="M14 14.5a2.5 2.5 0 0 1 5 0c0 2 1 2.5 1 2.5h-7s1-.5 1-2.5"/><path d="M15.5 19a1 1 0 0 0 2 0"/></svg>',
      tgBellOff: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m15 3-12.5 6 5.5 2.2 1.5 4 2-2 4.5 3.3 1.5-11.5z"/><path d="M8 10.2 14.5 4.5"/><path d="M14 14.5a2.5 2.5 0 0 1 5 0c0 2 1 2.5 1 2.5h-7s1-.5 1-2.5"/><path d="M15.5 19a1 1 0 0 0 2 0"/><line x1="2" y1="2" x2="22" y2="22" stroke="currentColor" stroke-width="2"/></svg>',
      volHigh: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14M15.54 8.46a5 5 0 0 1 0 7.07"/></svg>',
      volLow: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/></svg>',
      volMute: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg>',
      gear: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>',
      list: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/></svg>',
      pause: '<svg viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></svg>',
      play: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 5v14l11-7z"/></svg>',
      popout: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/></svg>',
      refresh: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36L21 8"/><path d="M21 3v5h-5"/></svg>',
      chart: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 5-6"/></svg>',
      filter: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 3H2l8 9.46V19l4 2v-8.54z"/></svg>',
      lockOpen: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/></svg>',
      lockClosed: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>',
      bolt: '<svg viewBox="0 0 24 24" fill="#fff"><path d="M13 2 3 14h9l-1 8 10-12h-9z"/></svg>',
    },
  };
  window.U = U;

  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[href]");
    if (a && /^https?:/.test(a.getAttribute("href"))) {
      e.preventDefault();
      App.api().open_url(a.getAttribute("href"));
    }
  });

  let _isFocused = true;
  window.addEventListener("focus", () => {
    if (!_isFocused) {
      _isFocused = true;
      App.api().set_focused(true);
    }
  });
  window.addEventListener("blur", () => {
    if (_isFocused) {
      _isFocused = false;
      App.api().set_focused(false);
    }
  });
})();
