/* Settings modal: TradingView login, polling, sounds, news, tape strategies. */
(function () {
  const STRAT_COLS = [["float_min", "Float ≥"], ["float_max", "Float <"], ["relvol_min", "RelVol ≥"], ["relvol_max", "RelVol <"],
    ["price_min", "Price ≥"], ["price_max", "Price <"], ["hi52_ratio_min", "52wH/Px ≥"], ["up_pct", "Up %"], ["window_min", "In min"]];

  const Settings = {
    open(initialTab = "general") {
      const c = JSON.parse(JSON.stringify(App.config));
      Settings.c = c;
      App.api().get_state().then((st) => {
        if (st) {
          App.alpaca_active = st.alpaca_active;
          App.alpaca_key_masked = st.alpaca_key_masked;
          App.app_dir = st.app_dir;
          App.secrets_file = st.secrets_file;
          App.has_keys_toml = st.has_keys_toml;
          App.alphai_status = st.alphai_status || null;
        }
      });
      const bg = U.$("#settings");
      const body = U.$("#settings-body");
      const tabs = U.$$("#settings-tabs button");
      const show = (name) => {
        const resolved = typeof Settings["tab_" + name] === "function" ? name : "general";
        tabs.forEach((b) => b.classList.toggle("active", b.dataset.tab === resolved));
        body.replaceChildren(Settings["tab_" + resolved](c));
      };
      tabs.forEach((b) => (b.onclick = () => show(b.dataset.tab)));
      show(initialTab || "general");
      bg.classList.add("show");
      const syncAllUi = () => {
        Settings.applyUi();
        if (App.updateMuteBtn) App.updateMuteBtn();
        if (App.updateTelegramBtn) App.updateTelegramBtn();
        if (App.updatePreventLockBtn) App.updatePreventLockBtn();
        if (App.updateGlassThemeBtn) App.updateGlassThemeBtn();
        if (App.renderVolume && App.config?.alerts?.volume !== undefined) App.renderVolume(App.config.alerts.volume);
        if (App.updateFilterBannedButton) App.updateFilterBannedButton();
        if (App.syncTvLinkButtons) App.syncTvLinkButtons();
        Screener.renderBar(); Screener.renderTable(); Tape.renderAll(); News.syncTools();
        if (window.News && News.renderHead) News.renderHead();
        if (window.News && News.onConfigChanged) News.onConfigChanged();
      };
      Settings._syncAllUi = syncAllUi;
      U.$("#settings-save").onclick = () => {
        // Preserve any workspace bindings edited via the live popover while Settings was open
        if (App.config?.tv_link?.slots && c.tv_link) {
          c.tv_link.slots = JSON.parse(JSON.stringify(App.config.tv_link.slots));
        }
        App.config = c; App.saveConfig(true); bg.classList.remove("show");
        syncAllUi();
      };
      U.$("#settings-cancel").onclick = () => Settings.close();
      U.$("#settings-close").onclick = () => Settings.close();
    },

    close() {
      const bg = U.$("#settings");
      if (bg) bg.classList.remove("show");
      if (App.config && App.config.ui) {
        App.applyTheme(App.config.ui);
        if (App.updateGlassThemeBtn) App.updateGlassThemeBtn();
      }
    },

    isOpen() {
      const bg = U.$("#settings");
      return !!(bg && bg.classList.contains("show"));
    },

    _currentOnTop: null,

    applyUi() {
      const ui = App.config.ui || {};
      document.documentElement.style.setProperty("--fs", (ui.font_size || 13) + "px");
      document.documentElement.style.setProperty("--row-h", Math.round((ui.font_size || 13) * 2.3) + "px");
      const nw = Number(ui.news_width);
      if (Number.isFinite(nw) && nw > 0) {
        document.documentElement.style.setProperty("--news-w", Math.max(280, Math.min(1200, Math.round(nw))) + "px");
      }
      const th = Number(ui.tape_height);
      if (Number.isFinite(th) && th > 0) {
        document.documentElement.style.setProperty("--tape-h", Math.max(140, Math.min(1200, Math.round(th))) + "px");
      }
      document.body.classList.toggle("bright", !!ui.tape_bright);
      if (App.applyTheme) App.applyTheme(ui);
      if (App.updateGlassThemeBtn) App.updateGlassThemeBtn();
      const onTop = !!ui.always_on_top;
      if (Settings._currentOnTop !== onTop) {
        Settings._currentOnTop = onTop;
        App.api().set_on_top(onTop);
      }
    },

    // -- helpers
    field(label, input, help) {
      const items = [U.el("label", {}, label), input];
      if (help) items.push(U.el("div", { class: "help" }, help));
      return items;
    },
    num(obj, key, opts = {}) {
      const i = U.el("input", { type: "text", class: "numin", value: opts.big ? U.fmtInput(obj[key]) : (obj[key] ?? "") });
      i.oninput = () => { obj[key] = U.parseNum(i.value); };
      return i;
    },
    check(obj, key, label) {
      const i = U.el("input", { type: "checkbox" }); i.checked = !!obj[key];
      i.onchange = () => (obj[key] = i.checked);
      return U.el("label", { style: "display:flex;gap:8px;align-items:center;cursor:pointer" }, i, label || "");
    },
    text(obj, key, type = "text", ph = "") {
      const i = U.el("input", { type, value: obj[key] || "", placeholder: ph, style: "width:100%" });
      i.oninput = () => (obj[key] = i.value.trim());
      return i;
    },
    sound(obj, key) {
      const sel = U.el("select", {}, U.el("option", { value: "" }, "(none)"),
        App.sounds.map((s) => U.el("option", { value: s.path }, s.name)));
      sel.value = obj[key] || "";
      sel.onchange = () => (obj[key] = sel.value);
      const test = U.el("button", { class: "btn sm", onclick: () => App.api().play_sound(sel.value) }, "▶ Test");
      return U.el("div", { class: "sound-row" }, sel, test);
    },

    // -- tabs
    tab_general(c) {
      const g = U.el("div", { class: "form-grid" });
      g.append(U.el("h3", {}, "TradingView login (real-time data)"),
        ...Settings.field("sessionid", Settings.text(c.tv, "sessionid", "password", "paste cookie value"),
          "tradingview.com → F12 → Application → Cookies → copy 'sessionid'. Without it data is ~15 min delayed."),
        ...Settings.field("sessionid_sign", Settings.text(c.tv, "sessionid_sign", "password", "optional")),
        U.el("h3", {}, "TradingView Desktop Workspace Linking (9-Color Tab Sync)"),
        ...(() => {
          c.tv_link = c.tv_link || {
            enabled: true,
            active_color: "orange",
            return_focus: true,
            include_exchange: false,
            slots: {},
          };
          const colorSel = U.el(
            "select",
            { id: "settings-tv-link-color" },
            ...(App.TV_LINK_COLORS || []).map((col) => U.el("option", { value: col.id }, col.name))
          );
          colorSel.value = c.tv_link.active_color || "orange";
          colorSel.onchange = () => { c.tv_link.active_color = colorSel.value; };

          const summaryWrap = U.el("div", { class: "tv-link-settings-summary" });
          const renderSummary = () => {
            const slots = (c.tv_link && c.tv_link.slots) ? c.tv_link.slots : {};
            const boundEntries = (App.TV_LINK_COLORS || []).filter((col) => slots[col.id]);
            if (boundEntries.length) {
              summaryWrap.replaceChildren(
                ...boundEntries.map((col) =>
                  U.el("span", { class: "tv-link-chip" },
                    U.el("span", { class: "tv-mini-dot", style: `background:${col.hex}` }),
                    `${col.name}: ${App._formatTvSlotSummary(slots[col.id])}`
                  )
                )
              );
            } else {
              summaryWrap.replaceChildren(
                U.el("span", { class: "help", style: "margin:0" }, "No color workspaces bound yet — click Bind TradingView Windows below or the topbar Link pill.")
              );
            }
          };
          renderSummary();
          const cfgBtn = U.el("button", {
            type: "button",
            class: "btn sm",
            onclick: (e) => {
              e.stopPropagation();
              if (App.openTvLinkPopover) {
                App.openTvLinkPopover(cfgBtn, {
                  color: c.tv_link.active_color,
                  overModal: true,
                  onChanged: (updated) => {
                    c.tv_link.slots = JSON.parse(JSON.stringify(updated.slots || {}));
                    if (updated.active_color) {
                      c.tv_link.active_color = updated.active_color;
                      colorSel.value = updated.active_color;
                    }
                    renderSummary();
                  },
                });
              }
            },
          }, "Bind TradingView Windows…");
          const bindBox = U.el("div", { style: "display:flex;flex-direction:column;gap:8px;width:100%" }, summaryWrap, U.el("div", {}, cfgBtn));

          return [
            ...Settings.field(
              "Workspace link button",
              Settings.check(c.tv_link, "enabled", "Show TradingView color-link dot next to '+' in Screener, Tape, News & Radar"),
              "Left-click sends the ticker to your active TradingView color workspace; right-click opens all 9 TradingView Tab Linking colors."
            ),
            ...Settings.field("Default active color", colorSel, "Matches all 9 TradingView Desktop Tab Linking colors (Red, Green, Blue, Yellow, Orange, Cyan, Purple, Pink, Violet)."),
            ...Settings.field("Return focus", Settings.check(c.tv_link, "return_focus", "Restore focus back to NewsAlerts right after sending a ticker to TradingView")),
            ...Settings.field("Exchange prefix", Settings.check(c.tv_link, "include_exchange", "Send EXCHANGE:SYMBOL (e.g. NASDAQ:NVDA) instead of bare symbol (NVDA)")),
            ...Settings.field("Bound workspaces", bindBox, "Bind each color to an open TradingView Desktop window (+ optional Tab 1–9 for multi-tab windows). Works across Windows, macOS (Accessibility), and Linux X11 (wmctrl + xdotool) without debug flags."),
          ];
        })(),
        U.el("h3", {}, "Polling"),
        ...Settings.field("Screener refresh (sec)", Settings.num(c.poll, "screener_sec")),
        ...Settings.field("Tape refresh (sec)", Settings.num(c.poll, "tape_sec")),
        ...Settings.field("News refresh (sec)", Settings.num(c.poll, "news_sec")),
        U.el("h3", {}, "Window & Appearance"),
        ...(() => {
          c.ui = c.ui || {};
          if (c.ui.theme !== "standard" && c.ui.theme !== "glass") c.ui.theme = "glass";
          const rawInt = Number(c.ui.glass_intensity);
          c.ui.glass_intensity = Number.isFinite(rawInt) ? Math.max(0, Math.min(100, Math.round(rawInt))) : 65;

          const themeSel = U.el(
            "select",
            { id: "settings-theme-select" },
            U.el("option", { value: "glass" }, "✦ iOS Glass (Default)"),
            U.el("option", { value: "standard" }, "Standard (Classic Dark)")
          );
          themeSel.value = c.ui.theme;

          const intVal = U.el("span", { class: "num", id: "settings-glass-val", style: "min-width:38px;text-align:right;font-weight:700;color:var(--cyan)" }, `${c.ui.glass_intensity}%`);
          const intRange = U.el("input", {
            type: "range",
            id: "settings-glass-intensity",
            min: "0",
            max: "100",
            step: "1",
            value: String(c.ui.glass_intensity),
            style: "flex:1;accent-color:var(--cyan);cursor:pointer",
          });
          const intWrap = U.el("div", { style: "display:flex;align-items:center;gap:10px;width:100%" }, intRange, intVal);

          const syncThemePreview = () => {
            const isGlass = c.ui.theme === "glass";
            intRange.disabled = !isGlass;
            intWrap.style.opacity = isGlass ? "1" : "0.42";
            intVal.textContent = isGlass ? `${c.ui.glass_intensity}%` : "Off";
            if (App.applyTheme) App.applyTheme(c.ui);
          };

          themeSel.onchange = () => {
            c.ui.theme = themeSel.value === "standard" ? "standard" : "glass";
            syncThemePreview();
          };
          intRange.oninput = () => {
            c.ui.glass_intensity = Math.max(0, Math.min(100, Math.round(Number(intRange.value) || 0)));
            syncThemePreview();
          };
          syncThemePreview();

          return [
            ...Settings.field(
              "Interface theme",
              themeSel,
              "Choose iOS Frosted Glass (default, rounded surfaces & icons) or classic flat Standard dark mode."
            ),
            ...Settings.field(
              "Glass intensity",
              intWrap,
              "Bar-level frosted intensity (0% subtle matte to 100% frosted max; never fully transparent). Also adjustable from the topbar percentage hover slider."
            ),
          ];
        })(),
        ...Settings.field("Always on top", Settings.check(c.ui, "always_on_top")),
        ...Settings.field("Font size (px)", Settings.num(c.ui, "font_size")),
        ...Settings.field("Bright tape colors", Settings.check(c.ui, "tape_bright", "Warrior-style solid row colors")),
        U.el("h3", {}, "Power & Keep-Awake"),
        ...(() => {
          c.power = c.power || { prevent_lock: false, prevent_sleep: false, prevent_display_off: false };
          return [
            ...Settings.field(
              "Prevent screen lock",
              Settings.check(c.power, "prevent_lock", "Keep OS session unlocked during active trading (also toggleable from the topbar lock icon)"),
              "Prevents automatic screen lock, screensaver, system sleep, and monitors turning off while NewsAlerts is running."
            ),
            ...Settings.field(
              "Prevent system sleep",
              Settings.check(c.power, "prevent_sleep", "Stop the computer from entering sleep / standby mode")
            ),
            ...Settings.field(
              "Prevent monitors turning off",
              Settings.check(c.power, "prevent_display_off", "Keep display monitors powered on while NewsAlerts is open")
            ),
          ];
        })(),
        U.el("h3", {}, "BamSEC SEC Filings & Catalysts"),
        ...Settings.field("Enable BamSEC Filings", (() => {
          c.news = c.news || {};
          if (c.news.bamsec_enabled === undefined) c.news.bamsec_enabled = true;
          const chk = Settings.check(c.news, "bamsec_enabled", "Fetch and display live SEC filings from BamSEC for the active symbol");
          const input = chk.querySelector("input");
          input.addEventListener("change", () => {
            const sel = U.$("#settings-bamsec-mode-select");
            if (sel) {
              sel.disabled = !input.checked;
              sel.style.opacity = input.checked ? "1" : "0.45";
            }
          });
          return chk;
        })(), "Opt-in or fully remove BamSEC filings, badges, and background network calls across the terminal."),
        ...Settings.field("Display Layout Mode", (() => {
          const sel = U.el("select", { id: "settings-bamsec-mode-select" },
            U.el("option", { value: "drawer" }, "⚡ Collapsible Drawer (Top Accordion)"),
            U.el("option", { value: "tabs" }, "📑 Sub-Tabs (Wire News / BamSEC Filings)")
          );
          sel.value = c.news.bamsec_mode || "drawer";
          sel.disabled = c.news.bamsec_enabled === false;
          sel.style.opacity = c.news.bamsec_enabled === false ? "0.45" : "1";
          sel.onchange = () => (c.news.bamsec_mode = sel.value);
          return sel;
        })(), "Choose between a collapsible top drawer above news headlines or dedicated pane sub-tabs."));
      return g;
    },

    tab_alerts(c) {
      const a = c.alerts;
      const g = U.el("div", { class: "form-grid" });
      g.append(U.el("h3", {}, "New symbol in screener (the bell)"),
        ...Settings.field("Sound", Settings.sound(a, "sound_new_symbol")),
        ...Settings.field("Volume (%)", Settings.num(a, "volume"), "Alert chime volume (0% to 100%)."),
        ...Settings.field("Re-entry window (min)", Settings.num(a, "reentry_min"),
          "A symbol that drops out and comes back within this window will not ring again."),
        ...Settings.field("Mute in-app audio alerts", Settings.check(a, "mute"),
          "When active, local terminal sound chimes are muted. (Telegram alerts are toggled independently via the topbar Telegram icon or below)."),
        ...Settings.field("Quiet while app focused", Settings.check(a, "quiet_when_focused")),
        U.el("h3", {}, "News"),
        ...Settings.field("Play news sound", Settings.check(a, "news_sound_enabled", "New symbol has fresh news / new headline for selected symbol")),
        ...Settings.field("News sound", Settings.sound(a, "sound_news")),
        U.el("h3", {}, "Tape"),
        ...Settings.field("Play tape sound", Settings.check(a, "tape_sound_enabled", "Fires on every enabled-strategy event (noisy)")),
        ...Settings.field("Tape sound", Settings.sound(a, "sound_tape")),
        U.el("h3", {}, "Telegram Bot Push Alerts"),
        ...Settings.field("Enable Telegram Alerts", Settings.check(a, "telegram_enabled", "Master toggle for Telegram notifications (can also be toggled directly via the topbar Telegram bell icon)")),
        ...Settings.field("Tape Momentum Alerts", Settings.check(a, "telegram_tape_enabled", "Send push alert when a momentum symbol pops up on the tape (e.g. HOD / Squeeze breakout)")),
        ...Settings.field("Tape Alert Cooldown (sec)", Settings.num(a, "telegram_tape_cooldown_sec"), "Minimum seconds between alerts for the same symbol to prevent spam (default: 60s)"),
        ...Settings.field("Bot Token", Settings.text(a, "telegram_bot_token", "password", "Optional (from @BotFather)"), "Leave blank to read from AppData\\NewsAlerts\\keys.toml or local keys.toml"),
        ...Settings.field("Chat ID", Settings.text(a, "telegram_chat_id", "text", "Optional chat ID (e.g. 526065926)"), "Leave blank to read from keys.toml"),
        ...Settings.field("Test Bot Connection", U.el("button", {
          class: "btn sm primary",
          style: "width:180px",
          onclick: async (e) => {
            const btn = e.target;
            btn.disabled = true;
            btn.textContent = "Sending…";
            try {
              const res = await App.api().send_telegram_test({
                bot_token: a.telegram_bot_token || "",
                chat_id: a.telegram_chat_id || "",
              });
              if (res.ok) {
                U.toast("alert", "✈️ Telegram Sent", res.message);
                btn.textContent = "✓ Sent!";
              } else {
                U.toast("alert", "⚠️ Telegram Failed", res.message);
                btn.textContent = "Failed";
              }
            } catch (err) {
              U.toast("alert", "⚠️ Error", String(err));
              btn.textContent = "Error";
            }
            setTimeout(() => { btn.disabled = false; btn.textContent = "✈️ Send Test Message"; }, 2500);
          }
        }, "✈️ Send Test Message"), "Sends a test message using configured credentials or keys.toml"));
      return g;
    },

    tab_news(c) {
      c.news = c.news || {};
      if (c.news.earnings_enabled === undefined) c.news.earnings_enabled = true;
      if (c.news.alphai_enabled === undefined) c.news.alphai_enabled = false;
      if (!c.news.alphai_mode) c.news.alphai_mode = "manual";
      if (c.news.alphai_daily_cap === undefined) c.news.alphai_daily_cap = 0;
      if (c.news.alphai_cache_hours === undefined) c.news.alphai_cache_hours = 6;
      if (c.news.alphai_news_enabled === undefined) c.news.alphai_news_enabled = false;
      if (c.news.alphai_news_min_relevance === undefined) c.news.alphai_news_min_relevance = 5;
      if (c.news.alphai_news_local_cutoff === undefined) c.news.alphai_news_local_cutoff = 7;
      if (!c.news.alphai_news_refresh) c.news.alphai_news_refresh = "tier";
      if (c.news.alphai_earnings_enabled === undefined) c.news.alphai_earnings_enabled = false;
      if (!c.news.alphai_earnings_mode) c.news.alphai_earnings_mode = "manual";
      if (c.news.alphai_insider_enabled === undefined) c.news.alphai_insider_enabled = false;
      if (!c.news.alphai_insider_mode) c.news.alphai_insider_mode = "manual";
      if (c.news.alphai_insider_cache_hours === undefined) c.news.alphai_insider_cache_hours = 6;
      if (c.news.finnhub_enabled === undefined) c.news.finnhub_enabled = false;
      if (c.news.finnhub_earnings_enabled === undefined) c.news.finnhub_earnings_enabled = true;
      if (c.news.finnhub_news_enabled === undefined) c.news.finnhub_news_enabled = false;

      const g = U.el("div", { class: "form-grid" });
      g.append(U.el("h3", {}, "News filter"),
        ...Settings.field("Recency (hours)", Settings.num(c.news, "recency_hours"), "Only show headlines newer than this (also drives the 📊 Earnings window highlight icon)."),
        ...Settings.field("Benzinga only", Settings.check(c.news, "benzinga_only")),
        ...Settings.field("Enable Earnings Pane", Settings.check(c.news, "earnings_enabled", "Show zero-key 📊 Earnings tab & window badge"), "Combines TradingView schedule/forecasts, live Wire earnings flashes, and SEC EDGAR 8-K Item 2.02 filings (zero API keys required)."),
        U.el("div", { class: "help", style: "grid-column:1/-1;margin:0" },
          "Source: TradingView news feed (includes Benzinga, Dow Jones, Reuters, press releases)."));

      // Optional AlphAI SEC 8-K Offerings & News Radar
      const alphaiHeader = U.el("div", { class: "alphai-settings-head", style: "grid-column:1/-1;" },
        U.el("button", {
          type: "button",
          class: "alphai-logo-link",
          title: "Open AlphAI Developer Portal (https://alphai.io/developers)",
          onclick: () => App.api().open_url("https://alphai.io/developers"),
        },
          U.el("img", { src: "img/alphai/alphai-logo-white.svg", alt: "AlphAI", class: "alphai-settings-logo", height: "20" })
        ),
        U.el("span", { class: "alphai-settings-sub" }, "SEC 8-K Offerings, Form 4 Insiders, AI News, Radar & Earnings (Optional · Opt-In)")
      );
      g.append(alphaiHeader);

      const disclosure = U.el("div", { class: "alphai-disclosure", style: "grid-column:1/-1;" },
        "When enabled, NewsAlerts sends selected or active Screener/Watchlist tickers to ",
        U.el("code", {}, "api.alphai.io"),
        " using your own API key (stored locally in ",
        U.el("code", {}, "keys.toml"),
        ", never in ",
        U.el("code", {}, "config.json"),
        " or backups). SEC 8-K Offerings, Form 4 Insiders, AI-Scored News, News Radar, and Filing-Read Earnings all share the exact same key and quota guard. Local BamSEC and free Wire/Earnings continue to run out of the box."
      );
      g.append(disclosure);

      const statusCard = U.el("div", { class: "alphai-status-box", id: "settings-alphai-status", style: "grid-column:1/-1;" });
      const renderAlphaiStatus = (st) => {
        const s = st || App.alphai_status || {};
        const tierName = (s.tier || "free").toUpperCase();
        const keyBadge = s.configured
          ? U.el("span", { class: "alphai-badge ok" }, `Key in keys.toml (${s.key_masked || "configured"})`)
          : U.el("span", { class: "alphai-badge muted" }, "No API key in keys.toml");
        const tierBadge = U.el("span", { class: "alphai-badge tier" }, `Tier: ${tierName}`);
        const pollSec = Number(s.recommended_radar_poll_sec || 0);
        const radarCadence = pollSec >= 300 ? "Radar: 5m auto" : (pollSec > 0 ? "Radar: 1m auto" : "Radar: manual");
        const radarBadge = U.el("span", { class: "alphai-badge muted" }, radarCadence);
        const quotaText = `Remaining: ${s.remaining_today != null ? Number(s.remaining_today).toLocaleString("en-US") : "—"} / ${s.daily_limit != null ? Number(s.daily_limit).toLocaleString("en-US") : "100"} · Local cap: ${s.effective_daily_cap || 80}/day · Burst: ${s.burst_per_min || 20}/min · Resets ${s.reset_utc || "00:00 UTC"}`;
        const warnLine = s.daily_paused
          ? U.el("div", { class: "alphai-warn" }, `⏸ Daily limit paused until ${s.reset_utc || "00:00 UTC"}`)
          : (s.burst_cooldown_sec > 0
            ? U.el("div", { class: "alphai-warn" }, `⏳ Burst cooldown active (${s.burst_cooldown_sec}s remaining)`)
            : (s.last_error ? U.el("div", { class: "alphai-warn" }, `⚠️ ${s.last_error}`) : null));
        statusCard.replaceChildren(...[
          U.el("div", { class: "alphai-status-row" }, keyBadge, tierBadge, radarBadge),
          U.el("div", { class: "alphai-quota-line" }, quotaText),
          warnLine,
        ].filter(Boolean));
      };
      renderAlphaiStatus(App.alphai_status);
      App.api().get_alphai_status().then((st) => {
        if (st && st.ok) {
          App.alphai_status = st;
          renderAlphaiStatus(st);
        }
      }).catch(() => {});

      const modeSel = U.el("select", { id: "settings-alphai-mode" },
        U.el("option", { value: "manual" }, "On-Demand (✦ Enrich 8-K button — recommended for Free tier)"),
        U.el("option", { value: "auto" }, "Auto on ticker select (cached per ticker)")
      );
      modeSel.value = c.news.alphai_mode === "auto" ? "auto" : "manual";
      modeSel.onchange = () => { c.news.alphai_mode = modeSel.value; };

      const capInput = U.el("input", {
        type: "number",
        id: "settings-alphai-daily-cap",
        min: "0",
        max: "1000000",
        step: "1",
        value: String(c.news.alphai_daily_cap ?? 0),
        style: "width:140px",
      });
      capInput.oninput = () => {
        const v = parseInt(capInput.value, 10);
        c.news.alphai_daily_cap = Number.isFinite(v) && v >= 0 ? v : 0;
      };

      const ttlInput = U.el("input", {
        type: "number",
        id: "settings-alphai-cache-hours",
        min: "1",
        max: "24",
        step: "1",
        value: String(c.news.alphai_cache_hours ?? 6),
        style: "width:100px",
      });
      ttlInput.oninput = () => {
        const v = parseInt(ttlInput.value, 10);
        c.news.alphai_cache_hours = Number.isFinite(v) ? Math.max(1, Math.min(24, v)) : 6;
      };

      const radarSourceSel = U.el("select", { id: "settings-alphai-radar-source" },
        U.el("option", { value: "screener" }, "Active Screener Tickers (1 batched call)"),
        U.el("option", { value: "watchlist" }, "Active NewsAlerts Watchlist / Custom Chips"),
        U.el("option", { value: "alphai_watchlist" }, "Saved AlphAI Watchlist (scope=watchlist)"),
        U.el("option", { value: "market" }, "US Equity Market Scan (scope=market)")
      );
      const validSources = ["screener", "watchlist", "alphai_watchlist", "market"];
      radarSourceSel.value = validSources.includes(c.news.alphai_radar_source) ? c.news.alphai_radar_source : "screener";
      radarSourceSel.onchange = () => { c.news.alphai_radar_source = radarSourceSel.value; };

      const radarWinSel = U.el("select", { id: "settings-alphai-radar-window" },
        U.el("option", { value: "4h" }, "4h (Intraday momentum)"),
        U.el("option", { value: "24h" }, "24h (Full session)")
      );
      radarWinSel.value = c.news.alphai_radar_window === "24h" ? "24h" : "4h";
      radarWinSel.onchange = () => { c.news.alphai_radar_window = radarWinSel.value; };

      const radarRefreshSel = U.el("select", { id: "settings-alphai-radar-refresh" },
        U.el("option", { value: "tier" }, "Auto by tier (Free: manual · Basic: 5m · Pro: 1m — only while visible)"),
        U.el("option", { value: "manual" }, "Manual refresh only (0 background calls)")
      );
      radarRefreshSel.value = c.news.alphai_radar_refresh === "manual" ? "manual" : "tier";
      radarRefreshSel.onchange = () => { c.news.alphai_radar_refresh = radarRefreshSel.value; };

      const radarMinZSel = U.el("select", { id: "settings-alphai-radar-min-z" },
        U.el("option", { value: "0" }, "Any activity (z ≥ 0)"),
        U.el("option", { value: "1.5" }, "Elevated (z ≥ 1.5)"),
        U.el("option", { value: "2" }, "Strong (z ≥ 2.0)"),
        U.el("option", { value: "3" }, "Spikes (z ≥ 3.0)"),
        U.el("option", { value: "4" }, "Extreme spikes (z ≥ 4.0)")
      );
      const validMinZ = ["0", "1.5", "2", "3", "4"];
      const curMinZ = String(c.news.alphai_radar_min_z || 0);
      radarMinZSel.value = validMinZ.includes(curMinZ) ? curMinZ : "0";
      radarMinZSel.onchange = () => {
        const v = parseFloat(radarMinZSel.value);
        c.news.alphai_radar_min_z = Number.isFinite(v) && v >= 0 ? v : 0;
      };

      const manageAlphaiListBtn = U.el("button", {
        type: "button",
        class: "btn sm",
        title: "Open alphai.io/radar in your browser to add or edit symbols in your saved AlphAI Watchlist",
        onclick: () => App.api().open_url("https://alphai.io/radar"),
      }, "Manage AlphAI List ↗");

      const newsMinRelSel = U.el("select", { id: "settings-alphai-news-min-rel" },
        U.el("option", { value: "5" }, "5+ (Recommended — fetches broad set, filter 7+/8+/9+ locally at 0 quota)"),
        U.el("option", { value: "6" }, "6+ (Focused catalysts)"),
        U.el("option", { value: "7" }, "7+ (High relevance only)"),
        U.el("option", { value: "8" }, "8+ (Major market-moving catalysts only)")
      );
      const validNewsMin = ["5", "6", "7", "8"];
      const curNewsMin = String(c.news.alphai_news_min_relevance || 5);
      newsMinRelSel.value = validNewsMin.includes(curNewsMin) ? curNewsMin : "5";
      newsMinRelSel.onchange = () => {
        const v = parseInt(newsMinRelSel.value, 10);
        c.news.alphai_news_min_relevance = Number.isFinite(v) ? Math.max(1, Math.min(10, v)) : 5;
      };

      const newsCutoffSel = U.el("select", { id: "settings-alphai-news-local-cutoff" },
        U.el("option", { value: "5" }, "All fetched (5+)"),
        U.el("option", { value: "7" }, "7+ High relevance (Recommended)"),
        U.el("option", { value: "8" }, "8+ Strong catalysts"),
        U.el("option", { value: "9" }, "9+ Critical breaking catalysts")
      );
      const validCutoff = ["5", "7", "8", "9"];
      const curCutoff = String(c.news.alphai_news_local_cutoff || 7);
      newsCutoffSel.value = validCutoff.includes(curCutoff) ? curCutoff : "7";
      newsCutoffSel.onchange = () => {
        const v = parseInt(newsCutoffSel.value, 10);
        c.news.alphai_news_local_cutoff = Number.isFinite(v) ? Math.max(1, Math.min(10, v)) : 7;
      };

      const newsRefreshSel = U.el("select", { id: "settings-alphai-news-refresh" },
        U.el("option", { value: "tier" }, "Auto by tier (Free: manual · Basic: 5m · Pro: 1m — cursor backoff while visible)"),
        U.el("option", { value: "manual" }, "Manual refresh only (0 background calls)")
      );
      newsRefreshSel.value = c.news.alphai_news_refresh === "manual" ? "manual" : "tier";
      newsRefreshSel.onchange = () => { c.news.alphai_news_refresh = newsRefreshSel.value; };

      const earnModeSel = U.el("select", { id: "settings-alphai-earnings-mode" },
        U.el("option", { value: "manual" }, "On-Demand (✦ Enrich Earnings button — recommended for Free tier)"),
        U.el("option", { value: "auto" }, "Auto on ticker select (cached 2m per ticker)")
      );
      earnModeSel.value = c.news.alphai_earnings_mode === "auto" ? "auto" : "manual";
      earnModeSel.onchange = () => { c.news.alphai_earnings_mode = earnModeSel.value; };

      const insiderModeSel = U.el("select", { id: "settings-alphai-insider-mode" },
        U.el("option", { value: "manual" }, "On-Demand (✦ Enrich Form 4 / Load History — recommended for Free tier)"),
        U.el("option", { value: "auto" }, "Auto on ticker / Stock Info open (cached per ticker)")
      );
      insiderModeSel.value = c.news.alphai_insider_mode === "auto" ? "auto" : "manual";
      insiderModeSel.onchange = () => { c.news.alphai_insider_mode = insiderModeSel.value; };

      const insiderTtlInput = U.el("input", {
        type: "number",
        id: "settings-alphai-insider-cache-hours",
        min: "1",
        max: "24",
        step: "1",
        value: String(c.news.alphai_insider_cache_hours ?? 6),
        style: "width:100px",
      });
      insiderTtlInput.oninput = () => {
        const v = parseInt(insiderTtlInput.value, 10);
        c.news.alphai_insider_cache_hours = Number.isFinite(v) ? Math.max(1, Math.min(24, v)) : 6;
      };

      const syncAlphaiDisabled = () => {
        const ovOn = !!(enInput && enInput.checked);
        const radOn = !!(radarEnInput && radarEnInput.checked);
        const newsOn = !!(newsEnInput && newsEnInput.checked);
        const earnOn = !!(earnEnInput && earnEnInput.checked);
        const insOn = !!(insiderEnInput && insiderEnInput.checked);
        const anyOn = ovOn || radOn || newsOn || earnOn || insOn;
        [modeSel, ttlInput].forEach((el) => {
          el.disabled = !ovOn;
          el.style.opacity = ovOn ? "1" : "0.45";
        });
        [radarSourceSel, radarWinSel, radarRefreshSel, radarMinZSel].forEach((el) => {
          el.disabled = !radOn;
          el.style.opacity = radOn ? "1" : "0.45";
        });
        [newsMinRelSel, newsCutoffSel, newsRefreshSel].forEach((el) => {
          el.disabled = !newsOn;
          el.style.opacity = newsOn ? "1" : "0.45";
        });
        earnModeSel.disabled = !earnOn;
        earnModeSel.style.opacity = earnOn ? "1" : "0.45";
        [insiderModeSel, insiderTtlInput].forEach((el) => {
          el.disabled = !insOn;
          el.style.opacity = insOn ? "1" : "0.45";
        });
        capInput.disabled = !anyOn;
        capInput.style.opacity = anyOn ? "1" : "0.45";
      };

      const enChk = Settings.check(c.news, "alphai_enabled", "Enable optional AlphAI 8-K offering enrichment in BamSEC");
      const enInput = enChk.querySelector("input");
      enInput.id = "settings-alphai-enabled";
      enInput.addEventListener("change", syncAlphaiDisabled);

      const newsEnChk = Settings.check(c.news, "alphai_news_enabled", "Enable optional AlphAI AI News sub-tab (1–10 relevance & per-ticker insights)");
      const newsEnInput = newsEnChk.querySelector("input");
      newsEnInput.id = "settings-alphai-news-enabled";
      newsEnInput.addEventListener("change", syncAlphaiDisabled);

      const radarEnChk = Settings.check(c.news, "alphai_radar_enabled", "Enable optional AlphAI Radar sub-tab (unusual news volume & tone)");
      const radarEnInput = radarEnChk.querySelector("input");
      radarEnInput.id = "settings-alphai-radar-enabled";
      radarEnInput.addEventListener("change", syncAlphaiDisabled);

      const earnEnChk = Settings.check(c.news, "alphai_earnings_enabled", "Enable optional AlphAI filing-read Earnings analysis (verdict, guidance & verified numbers)");
      const earnEnInput = earnEnChk.querySelector("input");
      earnEnInput.id = "settings-alphai-earnings-enabled";
      earnEnInput.addEventListener("change", syncAlphaiDisabled);

      const insiderEnChk = Settings.check(c.news, "alphai_insider_enabled", "Enable optional AlphAI Form 4 Insider Tracker in BamSEC Ownership & Stock Info");
      const insiderEnInput = insiderEnChk.querySelector("input");
      insiderEnInput.id = "settings-alphai-insider-enabled";
      insiderEnInput.addEventListener("change", syncAlphaiDisabled);

      syncAlphaiDisabled();

      const keyInput = U.el("input", {
        type: "password",
        id: "settings-alphai-key",
        placeholder: (App.alphai_status && App.alphai_status.configured)
          ? `Stored in keys.toml (${App.alphai_status.key_masked}) — enter new key to replace`
          : "Paste ak_live_... key (saved to APP_DIR/keys.toml)",
        autocomplete: "off",
        style: "width:100%",
      });

      const saveKeyBtn = U.el("button", {
        type: "button",
        class: "btn sm primary",
        id: "settings-alphai-save-key",
        onclick: async () => {
          const val = keyInput.value.trim();
          if (!val) {
            U.toast("info", "AlphAI Key", "Enter an API key first, or click Clear Key to remove it.");
            return;
          }
          saveKeyBtn.disabled = true;
          try {
            const st = await App.api().save_alphai_key(val);
            if (st && st.ok) {
              App.alphai_status = st;
              keyInput.value = "";
              keyInput.placeholder = `Stored in keys.toml (${st.key_masked}) — enter new key to replace`;
              renderAlphaiStatus(st);
              U.toast("info", "✓ AlphAI Key Saved", "Saved atomically to keys.toml (never stored in config.json).");
            } else {
              U.toast("err", "⚠️ Save Failed", (st && st.error) || "Unable to save key.");
            }
          } catch (err) {
            U.toast("err", "⚠️ Save Failed", String(err));
          } finally {
            saveKeyBtn.disabled = false;
          }
        },
      }, "💾 Save to keys.toml");

      const clearKeyBtn = U.el("button", {
        type: "button",
        class: "btn sm",
        id: "settings-alphai-clear-key",
        onclick: async () => {
          clearKeyBtn.disabled = true;
          try {
            const st = await App.api().save_alphai_key("");
            if (st && st.ok) {
              App.alphai_status = st;
              keyInput.value = "";
              keyInput.placeholder = "Paste ak_live_... key (saved to APP_DIR/keys.toml)";
              renderAlphaiStatus(st);
              U.toast("info", "AlphAI Key Cleared", "Removed [alphai].api_key from keys.toml.");
            }
          } finally {
            clearKeyBtn.disabled = false;
          }
        },
      }, "Clear Key");

      const testKeyBtn = U.el("button", {
        type: "button",
        class: "btn sm",
        id: "settings-alphai-test-key",
        onclick: async () => {
          testKeyBtn.disabled = true;
          testKeyBtn.textContent = "Testing…";
          try {
            const res = await App.api().test_alphai(keyInput.value.trim());
            if (res && res.status) {
              App.alphai_status = res.status;
              renderAlphaiStatus(res.status);
            }
            if (res && res.ok) {
              U.toast("info", "✓ AlphAI Connected", res.message || "Key verified and tier calibrated.");
              testKeyBtn.textContent = "✓ Verified";
            } else {
              U.toast("err", "⚠️ AlphAI Validation Failed", (res && (res.message || res.error)) || "Unable to validate key.");
              testKeyBtn.textContent = "Failed";
            }
          } catch (err) {
            U.toast("err", "⚠️ AlphAI Error", String(err));
            testKeyBtn.textContent = "Error";
          }
          setTimeout(() => { testKeyBtn.disabled = false; testKeyBtn.textContent = "🔍 Test / Validate Key"; }, 2200);
        },
      }, "🔍 Test / Validate Key");

      const signupBtn = U.el("button", {
        type: "button",
        class: "btn sm",
        title: "Register on alphai.io to get a free API key",
        onclick: () => App.api().open_url("https://alphai.io/auth/register?returnUrl=%2Faccount%2Fapi-keys"),
      },
        U.el("img", { src: "img/alphai/alphai-icon-white.svg", alt: "", class: "alphai-btn-icon", width: "12", height: "12" }),
        " Get API Key ↗"
      );

      const docsBtn = U.el("button", {
        type: "button",
        class: "btn sm",
        title: "View AlphAI REST API & endpoints documentation",
        onclick: () => App.api().open_url("https://alphai.io/developers"),
      }, "API Docs ↗");

      const keyActions = U.el("div", { style: "display:flex;gap:8px;flex-wrap:wrap;margin-top:6px;" },
        saveKeyBtn, testKeyBtn, clearKeyBtn, signupBtn, docsBtn);

      g.append(
        ...Settings.field("Enable 8-K Overlay", enChk),
        ...Settings.field("8-K Trigger Mode", modeSel, "On-Demand keeps your 100/day Free quota untouched until you click ✦ Enrich 8-K in BamSEC."),
        ...Settings.field("8-K Cache (hours)", ttlInput, "Revisiting a cached symbol within this window spends 0 API calls (1–24 hours)."),
        ...Settings.field("Enable AI-Scored News", newsEnChk),
        ...Settings.field("AI News Server Min Score", newsMinRelSel, "Query floor sent to /api/news/?min_relevance=5 (cached 60s; 0 extra calls when toggling 7+/8+/9+ locally)."),
        ...Settings.field("AI News Default Filter", newsCutoffSel, "Initial local relevance score filter inside the AI News sub-tab."),
        ...Settings.field("AI News Auto-Refresh", newsRefreshSel, "Uses sort=ingested cursor pagination with backoff on empty pages while the AI News tab is visible."),
        ...Settings.field("Enable AlphAI Radar", radarEnChk),
        ...Settings.field("Radar Default Source", U.el("div", { style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap;" }, radarSourceSel, manageAlphaiListBtn),
          "Screener & Watchlist batch your NewsAlerts tickers in 1 call; AlphAI List reads your saved watchlist managed on alphai.io/radar."),
        ...Settings.field("Radar Window", radarWinSel, "Lookback window ending at AlphAI's snapshot cutoff (as_of)."),
        ...Settings.field("Radar Min Z Filter", radarMinZSel, "Default minimum news_z activity score passed to /api/signals/snapshot/ (adjustable live in the Radar top bar)."),
        ...Settings.field("Radar Auto-Refresh", radarRefreshSel, "Polls strictly while the Radar tab is open & visible. Free tier is always manual."),
        ...Settings.field("Enable AlphAI Earnings", earnEnChk),
        ...Settings.field("AlphAI Earnings Mode", earnModeSel, "On-Demand keeps your 100/day Free quota untouched until you click ✦ Enrich Earnings in the Earnings pane."),
        ...Settings.field("Enable Form 4 Insiders", insiderEnChk),
        ...Settings.field("Form 4 Trigger Mode", insiderModeSel, "On-Demand keeps your 100/day Free quota untouched until you click ✦ Enrich Form 4 in BamSEC or ✦ Load Insider History in Stock Info."),
        ...Settings.field("Form 4 Cache (hours)", insiderTtlInput, "Per-ticker cache for Form 4 overlay and insider history (1–24 hours; 0 calls on revisit)."),
        ...Settings.field("Shared Daily Cap", capInput, "0 = auto from calibrated tier (80 soft cap on Free; upstream cap on Basic/Pro). Shared across 8-K, Form 4 Insiders, AI News, Radar & Earnings."),
        ...Settings.field("AlphAI API Key", U.el("div", {}, keyInput, keyActions),
          "Stored exclusively in APP_DIR/keys.toml ([alphai] api_key). Test Key uses 1 probe call to auto-detect Free/Basic/Pro limits."),
        statusCard
      );

      // Optional Finnhub Earnings & Company News (BYOK, disabled by default)
      const fhHeader = U.el("div", { class: "finnhub-settings-head", style: "grid-column:1/-1;" },
        U.el("button", {
          type: "button",
          class: "finnhub-brand-pill",
          title: "Open Finnhub API Documentation (https://finnhub.io/docs/api)",
          onclick: () => App.api().open_url("https://finnhub.io/docs/api"),
        }, "📈 Finnhub"),
        U.el("span", { class: "alphai-settings-sub" }, "Earnings Consensus, 4Q Surprises & Company News (Optional · Opt-In)")
      );
      g.append(fhHeader);

      const fhDisclosure = U.el("div", { class: "alphai-disclosure", style: "grid-column:1/-1;" },
        "When enabled, NewsAlerts sends only the selected US ticker to ",
        U.el("code", {}, "finnhub.io"),
        " via the ",
        U.el("code", {}, "X-Finnhub-Token"),
        " header using your personal API key (stored locally in ",
        U.el("code", {}, "keys.toml"),
        " under ",
        U.el("code", {}, "[finnhub]"),
        ", never in ",
        U.el("code", {}, "config.json"),
        " or backups). Free tier: $0/mo email signup, 60 req/min paced client-side."
      );
      g.append(fhDisclosure);

      const fhStatusCard = U.el("div", { class: "alphai-status-box", id: "settings-finnhub-status", style: "grid-column:1/-1;" });
      const renderFinnhubStatus = (st) => {
        const s = st || App.finnhub_status || {};
        const keyBadge = s.configured
          ? U.el("span", { class: "alphai-badge ok" }, `Key in keys.toml (${s.key_masked || "configured"})`)
          : U.el("span", { class: "alphai-badge muted" }, "No [finnhub] api_key in keys.toml");
        const paceBadge = U.el("span", { class: "alphai-badge tier" }, `Pacing: ${s.burst_per_min || 60}/min`);
        const quotaText = `Window: ${s.calls_in_window ?? 0} / ${s.soft_burst_per_min || 55} calls in last 60s · Free-tier guard active`;
        const warnLine = s.cooldown_sec > 0
          ? U.el("div", { class: "alphai-warn" }, `⏳ Rate-limit cooldown (${s.cooldown_sec}s remaining)`)
          : (s.last_error ? U.el("div", { class: "alphai-warn" }, `⚠️ ${s.last_error}`) : null);
        fhStatusCard.replaceChildren(...[
          U.el("div", { class: "alphai-status-row" }, keyBadge, paceBadge),
          U.el("div", { class: "alphai-quota-line" }, quotaText),
          warnLine,
        ].filter(Boolean));
      };
      renderFinnhubStatus(App.finnhub_status);
      App.api().get_finnhub_status().then((st) => {
        if (st && typeof st === "object") {
          App.finnhub_status = st;
          renderFinnhubStatus(st);
        }
      }).catch(() => {});

      const fhEarnChk = Settings.check(c.news, "finnhub_earnings_enabled", "Enrich 📊 Earnings pane with Finnhub consensus EPS/Rev actuals & 4Q surprises");
      const fhEarnInput = fhEarnChk.querySelector("input");
      fhEarnInput.id = "settings-finnhub-earnings-enabled";

      const fhNewsChk = Settings.check(c.news, "finnhub_news_enabled", "Include Finnhub Company News headlines in Wire News feed");
      const fhNewsInput = fhNewsChk.querySelector("input");
      fhNewsInput.id = "settings-finnhub-news-enabled";

      const syncFinnhubDisabled = () => {
        const on = !!(fhEnInput && fhEnInput.checked);
        [fhEarnInput, fhNewsInput].forEach((el) => {
          el.disabled = !on;
        });
        [fhEarnChk, fhNewsChk].forEach((el) => {
          el.style.opacity = on ? "1" : "0.45";
        });
      };

      const fhEnChk = Settings.check(c.news, "finnhub_enabled", "Enable optional Finnhub integration (BYOK)");
      const fhEnInput = fhEnChk.querySelector("input");
      fhEnInput.id = "settings-finnhub-enabled";
      fhEnInput.addEventListener("change", syncFinnhubDisabled);
      syncFinnhubDisabled();

      const fhKeyInput = U.el("input", {
        type: "password",
        id: "settings-finnhub-key",
        placeholder: (App.finnhub_status && App.finnhub_status.configured)
          ? `Stored in keys.toml (${App.finnhub_status.key_masked}) — enter new key to replace`
          : "Paste Finnhub API key (saved to APP_DIR/keys.toml [finnhub])",
        autocomplete: "off",
        style: "width:100%",
      });

      const fhSaveBtn = U.el("button", {
        type: "button",
        class: "btn sm primary",
        id: "settings-finnhub-save-key",
        onclick: async () => {
          const val = fhKeyInput.value.trim();
          if (!val) {
            U.toast("info", "Finnhub Key", "Enter a Finnhub API key first, or click Clear Key to remove it.");
            return;
          }
          fhSaveBtn.disabled = true;
          try {
            const st = await App.api().save_finnhub_key(val);
            if (st && st.ok) {
              App.finnhub_status = st;
              fhKeyInput.value = "";
              fhKeyInput.placeholder = `Stored in keys.toml (${st.key_masked}) — enter new key to replace`;
              renderFinnhubStatus(st);
              U.toast("info", "✓ Finnhub Key Saved", "Saved atomically to keys.toml under [finnhub] (never stored in config.json).");
            } else {
              U.toast("err", "⚠️ Save Failed", (st && st.error) || "Unable to save Finnhub key.");
            }
          } catch (err) {
            U.toast("err", "⚠️ Save Failed", String(err));
          } finally {
            fhSaveBtn.disabled = false;
          }
        },
      }, "💾 Save to keys.toml");

      const fhClearBtn = U.el("button", {
        type: "button",
        class: "btn sm",
        id: "settings-finnhub-clear-key",
        onclick: async () => {
          fhClearBtn.disabled = true;
          try {
            const st = await App.api().save_finnhub_key("");
            if (st && st.ok) {
              App.finnhub_status = st;
              fhKeyInput.value = "";
              fhKeyInput.placeholder = "Paste Finnhub API key (saved to APP_DIR/keys.toml [finnhub])";
              renderFinnhubStatus(st);
              U.toast("info", "Finnhub Key Cleared", "Removed [finnhub].api_key from keys.toml.");
            }
          } finally {
            fhClearBtn.disabled = false;
          }
        },
      }, "Clear Key");

      const fhTestBtn = U.el("button", {
        type: "button",
        class: "btn sm",
        id: "settings-finnhub-test-key",
        onclick: async () => {
          fhTestBtn.disabled = true;
          fhTestBtn.textContent = "Testing…";
          try {
            const res = await App.api().test_finnhub(fhKeyInput.value.trim());
            if (res && res.status) {
              App.finnhub_status = res.status;
              renderFinnhubStatus(res.status);
            }
            if (res && res.ok) {
              U.toast("info", "✓ Finnhub Connected", res.message || "Finnhub API key verified.");
              fhTestBtn.textContent = "✓ Verified";
            } else {
              U.toast("err", "⚠️ Finnhub Validation Failed", (res && (res.message || res.error)) || "Unable to validate key.");
              fhTestBtn.textContent = "Failed";
            }
          } catch (err) {
            U.toast("err", "⚠️ Finnhub Error", String(err));
            fhTestBtn.textContent = "Error";
          }
          setTimeout(() => { fhTestBtn.disabled = false; fhTestBtn.textContent = "🔍 Test / Validate Key"; }, 2200);
        },
      }, "🔍 Test / Validate Key");

      const fhSignupBtn = U.el("button", {
        type: "button",
        class: "btn sm",
        id: "settings-finnhub-register",
        title: "Create a free Finnhub account & API key (https://finnhub.io/register)",
        onclick: () => App.api().open_url("https://finnhub.io/register"),
      }, "Get API Key ↗");

      const fhDocsBtn = U.el("button", {
        type: "button",
        class: "btn sm",
        id: "settings-finnhub-docs",
        title: "View Finnhub REST API documentation (https://finnhub.io/docs/api)",
        onclick: () => App.api().open_url("https://finnhub.io/docs/api"),
      }, "API Docs ↗");

      const fhKeyActions = U.el("div", { style: "display:flex;gap:8px;flex-wrap:wrap;margin-top:6px;" },
        fhSaveBtn, fhTestBtn, fhClearBtn, fhSignupBtn, fhDocsBtn);

      g.append(
        ...Settings.field("Enable Finnhub", fhEnChk),
        ...Settings.field("Finnhub Earnings", fhEarnChk, "Overlays real-time US earnings calendar actuals & last 4 quarters surprise history onto the Earnings pane."),
        ...Settings.field("Finnhub News", fhNewsChk, "Merges Finnhub company headlines into Wire News (deduplicated against TradingView/Benzinga)."),
        ...Settings.field("Finnhub API Key", U.el("div", {}, fhKeyInput, fhKeyActions),
          "Stored exclusively in APP_DIR/keys.toml ([finnhub] api_key). Sent strictly via X-Finnhub-Token header."),
        fhStatusCard
      );
      return g;
    },

    tab_tape(c) {
      const t = c.tape;
      const wrap = U.el("div", {});
      const g = U.el("div", { class: "form-grid" });
      g.append(U.el("h3", {}, "Tape universe (stocks watched for events)"),
        ...Settings.field("Price min / max", U.el("div", { class: "sound-row" }, Settings.num(t.universe, "price_min"), Settings.num(t.universe, "price_max"))),
        ...Settings.field("Min session chg %", Settings.num(t.universe, "chg_min")),
        ...Settings.field("Min session volume", Settings.num(t.universe, "vol_min", { big: 1 })),
        ...Settings.field("Max symbols", Settings.num(t.universe, "limit")),
        ...Settings.field("Cooldown per symbol/strategy (sec)", Settings.num(t, "cooldown_sec")),
        ...Settings.field("History retention (days)", Settings.num(t, "retention_days"), "Keeps tape alerts saved on disk for off-hours and weekend review (default: 4 days)."));

      const stratSection = U.el("div", { class: "strat-section", style: "margin-top:16px;" });

      const renderStrategies = () => {
        const stratHead = U.el("div", { style: "display:flex;align-items:center;justify-content:space-between;margin:0 0 10px;" },
          U.el("h3", { style: "margin:0;font-size:12px;text-transform:uppercase;letter-spacing:.6px;color:var(--text-2);" }, `Strategies (${t.strategies.length})`),
          U.el("div", { style: "display:flex;gap:8px;align-items:center;" },
            U.el("button", {
              class: "btn sm primary",
              onclick: () => {
                const newName = "Custom Strategy " + (t.strategies.length + 1);
                const s = {
                  name: newName,
                  family: "custom",
                  trigger: "hod",
                  float_min: null,
                  float_max: null,
                  relvol_min: null,
                  relvol_max: null,
                  price_min: null,
                  price_max: null,
                  hi52_ratio_min: null,
                  up_pct: null,
                  window_min: null,
                };
                t.strategies.push(s);
                if (!t.enabled.includes(s.name)) t.enabled.push(s.name);
                renderStrategies();
              }
            }, "+ Add Strategy"),
            U.el("button", {
              class: "btn sm",
              title: "Export strategies to JSON file",
              onclick: () => Settings.exportStrategies(t.strategies, t.enabled)
            }, "💾 Export"),
            U.el("button", {
              class: "btn sm",
              title: "Import strategies from JSON file",
              onclick: () => {
                Settings.readJsonFile((err, data, filename) => {
                  if (err) {
                    U.toast("alert", "⚠️ Import Failed", "Invalid JSON file: " + err.message);
                    return;
                  }
                  const res = Settings.importStrategiesData(t, data);
                  if (res.ok) {
                    renderStrategies();
                    U.toast("alert", "✓ Strategies Imported", `Successfully imported ${res.count} strategies from ${filename}.`);
                  } else {
                    U.toast("alert", "⚠️ Import Failed", res.error);
                  }
                });
              }
            }, "📂 Import")
          )
        );

        const tbl = U.el("table", { class: "strat" });
        tbl.append(U.el("tr", {},
          U.el("th", {}, "Name"),
          U.el("th", {}, "Trigger"),
          U.el("th", {}, "Family"),
          STRAT_COLS.map(([, h]) => U.el("th", {}, h)),
          U.el("th", { style: "width:36px;text-align:center;" }, "")
        ));

        t.strategies.forEach((s) => {
          const name = U.el("input", { type: "text", value: s.name });
          name.onchange = () => {
            const old = s.name; s.name = name.value.trim() || old;
            t.enabled = t.enabled.map((n) => (n === old ? s.name : n));
          };
          const trig = U.el("select", {}, [["hod", "New HOD"], ["52w", "52w breakout"], ["squeeze", "Up X% in N min"]].map(([v, l]) => U.el("option", { value: v }, l)));
          trig.value = s.trigger || "hod";
          trig.onchange = () => (s.trigger = trig.value);

          const fam = U.el("select", {}, [["low", "Low Float"], ["medium", "Med Float"], ["large", "Large Cap"], ["squeeze", "Squeeze"], ["custom", "Custom"]].map(([v, l]) => U.el("option", { value: v }, l)));
          fam.value = s.family || "custom";
          fam.onchange = () => (s.family = fam.value);

          const delBtn = U.el("button", {
            class: "icon-btn strat-del-btn",
            title: `Delete strategy "${s.name}"`,
            style: "color:var(--muted);width:26px;height:26px;border-radius:4px;display:grid;place-items:center;",
            onclick: () => {
              const idx = t.strategies.indexOf(s);
              if (idx >= 0) {
                t.deleted_strategies = t.deleted_strategies || [];
                if (!t.deleted_strategies.includes(s.name)) t.deleted_strategies.push(s.name);
                t.strategies.splice(idx, 1);
                t.enabled = t.enabled.filter((n) => n !== s.name);
                renderStrategies();
              }
            }
          }, "🗑️");

          tbl.append(U.el("tr", {},
            U.el("td", { class: "name" }, name),
            U.el("td", {}, trig),
            U.el("td", {}, fam),
            STRAT_COLS.map(([k]) => U.el("td", {}, Settings.num(s, k, { big: k.startsWith("float") }))),
            U.el("td", { style: "text-align:center;" }, delBtn)
          ));
        });

        const help = U.el("div", { class: "help muted", style: "margin-top:10px;font-size:12px" },
          "HOD strategies fire when a matching stock prints a new session high. Floats accept K/M suffixes. Blank = no limit. Deleting or importing updates the running tape immediately upon saving.");

        stratSection.replaceChildren(stratHead, tbl, help);
      };

      renderStrategies();
      wrap.append(g, stratSection);
      return wrap;
    },

    tab_borrow(c) {
      const b = c.borrow || (c.borrow = { alpaca_key_id: "", alpaca_secret_key: "", mode: "auto" });
      const g = U.el("div", { class: "form-grid" });
      const modeSel = U.el("select", {},
        U.el("option", { value: "auto" }, "Auto (Alpaca if keys set, else Float heuristic)"),
        U.el("option", { value: "alpaca" }, "Alpaca API (Live broker locates)"),
        U.el("option", { value: "heuristic" }, "Float-based Heuristic only"));
      modeSel.value = b.mode || "auto";
      modeSel.onchange = () => (b.mode = modeSel.value);
      const sourceDesc = App.has_keys_toml ? `external keys.toml (${App.secrets_file})` : "saved in config.json";
      const alpacaBanner = App.alpaca_active
        ? U.el("div", {
            style: "grid-column:1/-1;padding:9px 13px;background:rgba(74,222,128,0.12);border:1px solid rgba(74,222,128,0.3);border-radius:6px;color:#4ade80;font-size:12px;font-weight:500;display:flex;align-items:center;gap:8px;",
          }, `✓ Live Alpaca API Active · Loaded from ${sourceDesc} (${App.alpaca_key_masked})`)
        : null;

      const keyHelp = App.alpaca_active
        ? `Active (${sourceDesc}). Enter new keys here to update config.json.`
        : "Free at alpaca.markets (API Keys section). Stored in config.json.";

      if (alpacaBanner) g.append(alpacaBanner);
      g.append(
        U.el("h3", {}, "Borrow Indicator Colors (Per Spec)"),
        U.el("div", { style: "grid-column:1/-1;display:flex;gap:14px;align-items:center;padding:6px 0;" },
          U.el("span", { class: "tag-borrow easy" }, "ETB (Red: Easy)"),
          U.el("span", { class: "tag-borrow hard" }, "HTB (Yellow: Hard)"),
          U.el("span", { class: "tag-borrow none" }, "NO BORROW (Green: None)"),
          U.el("span", { class: "tag-borrow na" }, "N/A (Orange: No Data)")
        ),
        U.el("h3", {}, "Resolution Mode"),
        ...Settings.field("Borrow source", modeSel, "How shortability is determined for each ticker"),
        U.el("h3", {}, "Alpaca API Keys (Optional Override)"),
        ...Settings.field("Alpaca Key ID", Settings.text(b, "alpaca_key_id", "text", App.alpaca_key_masked || "PK..."), keyHelp),
        ...Settings.field("Alpaca Secret Key", Settings.text(b, "alpaca_secret_key", "password", App.alpaca_active ? "••••••••••••" : "Secret..."), keyHelp),
        ...Settings.field("Test Alpaca Connection", U.el("button", {
          class: "btn sm primary",
          style: "width:210px",
          onclick: async (e) => {
            const btn = e.target;
            btn.disabled = true;
            btn.textContent = "Testing…";
            try {
              const res = await App.api().test_alpaca({
                key_id: b.alpaca_key_id || "",
                secret_key: b.alpaca_secret_key || "",
              });
              if (res.ok) {
                U.toast("alert", "🦙 Alpaca Connected", res.message);
                btn.textContent = "✓ Connected!";
              } else {
                U.toast("alert", "⚠️ Alpaca Failed", res.message);
                btn.textContent = "Failed";
              }
            } catch (err) {
              U.toast("alert", "⚠️ Error", String(err));
              btn.textContent = "Error";
            }
            setTimeout(() => { btn.disabled = false; btn.textContent = "▶ Test Alpaca Connection"; }, 2500);
          }
        }, "▶ Test Alpaca Connection"), "Verifies account status and buying power with Alpaca API")
      );
      return g;
    },

    tab_banned(c) {
      c.banned_symbols = c.banned_symbols || [];
      const wrap = U.el("div", { class: "banned-pane" });

      const header = U.el("div", {},
        U.el("h3", { style: "margin:0 0 6px;font-size:14px;color:var(--text);" }, "🚫 Banned & Closing-Only Stocks (IB / Broker Filter)"),
        U.el("p", { class: "muted", style: "margin:0;font-size:12px;line-height:1.4;" },
          "Exclude stocks in 'closing-only' status (or un-tradeable penny stocks like YMAT) from both the Screener table and the Tape stream. Audio chimes and Telegram alerts are also automatically suppressed for banned tickers.")
      );

      // Active toggle switch
      const toggleWrap = U.el("div", { style: "display:flex;align-items:center;gap:10px;padding:8px 12px;background:rgba(239,68,68,0.08);border:1px solid rgba(239,68,68,0.25);border-radius:6px;" });
      const toggleCb = U.el("input", { type: "checkbox", id: "cfg-filter-banned", style: "cursor:pointer;width:16px;height:16px;" });
      toggleCb.checked = !!c.filter_banned;
      toggleCb.onchange = () => {
        c.filter_banned = toggleCb.checked;
      };
      const toggleLbl = U.el("label", { for: "cfg-filter-banned", style: "cursor:pointer;font-size:12.5px;font-weight:600;color:var(--text);" },
        "Enable Closing-Only Filter (Hide banned stocks on Screener & Tape)"
      );
      toggleWrap.append(toggleCb, toggleLbl);

      // Input row for adding symbols manually
      const addBar = U.el("div", { class: "banned-add-bar" });
      const input = U.el("input", {
        type: "text",
        class: "input banned-input",
        placeholder: "Enter symbol to ban (e.g. YMAT, GCT)...",
        maxlength: 10,
        spellcheck: "false",
        autocomplete: "off",
      });
      const addBtn = U.el("button", { class: "btn sm primary", style: "display:inline-flex;align-items:center;gap:4px;" }, "+ Add Symbol");

      const chipsWrap = U.el("div", { class: "banned-chips-wrap" });
      const countBadge = U.el("span", { class: "sub", style: "margin-left:8px;font-weight:normal;" });

      const renderChips = () => {
        chipsWrap.replaceChildren();
        const syms = c.banned_symbols || [];
        countBadge.textContent = `(${syms.length} symbol${syms.length === 1 ? "" : "s"})`;
        if (!syms.length) {
          chipsWrap.append(U.el("div", { class: "muted", style: "font-size:12px;padding:8px;" },
            "No symbols banned yet. Use the 🚫 icon in Screener or Tape rows, or add tickers above."));
          return;
        }
        syms.forEach((sym, idx) => {
          const chip = U.el("div", { class: "banned-chip" },
            U.el("span", {}, sym),
            U.el("button", {
              class: "banned-chip-remove",
              title: `Remove ${sym} from banned list`,
              onclick: () => {
                c.banned_symbols.splice(idx, 1);
                renderChips();
              }
            }, "✕")
          );
          chipsWrap.append(chip);
        });
      };

      const handleAdd = () => {
        const val = input.value.trim().toUpperCase().replace(/[^A-Z0-9.-]/g, "");
        if (!val) return;
        if (!c.banned_symbols.includes(val)) {
          c.banned_symbols.push(val);
          renderChips();
          input.value = "";
        } else {
          U.toast("info", `${val} already exists`, `Symbol is already in the banned list.`);
        }
        input.focus();
      };

      addBtn.onclick = handleAdd;
      input.onkeydown = (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          handleAdd();
        }
      };

      addBar.append(input, addBtn);

      const listHeader = U.el("div", { style: "display:flex;align-items:center;justify-content:space-between;" },
        U.el("div", { style: "font-size:12.5px;font-weight:600;color:var(--text);" }, "Banned Tickers List", countBadge),
        U.el("button", {
          class: "btn sm",
          style: "font-size:11px;",
          onclick: () => {
            if (c.banned_symbols.length && confirm("Clear all banned symbols from the list?")) {
              c.banned_symbols = [];
              renderChips();
            }
          }
        }, "Clear All")
      );

      renderChips();

      wrap.append(header, toggleWrap, addBar, listHeader, chipsWrap);
      return wrap;
    },

    tab_hotkeys(c) {
      if (!c.hotkeys) {
        c.hotkeys = {};
      }
      const DEFAULTS = {
        mute: "m",
        toggle_telegram: "Ctrl+Shift+T",
        popout_tape: "t",
        pause_tape: "Space",
        settings: "s",
        refresh: "r",
        close_modal: "Escape",
        focus_story: "Enter",
        preset_1: "1",
        preset_2: "2",
        preset_3: "3",
        preset_4: "4",
        preset_5: "5",
      };
      Object.keys(DEFAULTS).forEach((k) => {
        if (c.hotkeys[k] === undefined) c.hotkeys[k] = DEFAULTS[k];
      });

      const HOTKEY_ITEMS = [
        { key: "mute", label: "Mute In-App Audio Alerts", desc: "Instantly suppresses in-app audio chimes." },
        { key: "toggle_telegram", label: "Toggle Telegram Alerts", desc: "Toggles Telegram push notifications on or off." },
        { key: "popout_tape", label: "Pop-Out Tape Window", desc: "Launches the floating, detached running tape window." },
        { key: "pause_tape", label: "Pause / Resume Tape Stream", desc: "Holds incoming tape momentum alerts in buffer or resumes stream." },
        { key: "settings", label: "Open Settings Modal", desc: "Toggles this settings dialog for feeds, audio, and strategies." },
        { key: "refresh", label: "Force Refresh", desc: "Triggers an immediate screener re-scan and news headline fetch." },
        { key: "close_modal", label: "Dismiss Modals & Drawers", desc: "Closes open settings, drawer, or catalyst stories, or blurs active inputs." },
        { key: "focus_story", label: "Focus Latest Story", desc: "Expands the latest catalyst news story for the selected symbol." },
        { key: "preset_1", label: "Screener Preset 1", desc: "Switches to screener preset filter tab #1." },
        { key: "preset_2", label: "Screener Preset 2", desc: "Switches to screener preset filter tab #2." },
        { key: "preset_3", label: "Screener Preset 3", desc: "Switches to screener preset filter tab #3." },
        { key: "preset_4", label: "Screener Preset 4", desc: "Switches to screener preset filter tab #4." },
        { key: "preset_5", label: "Screener Preset 5", desc: "Switches to screener preset filter tab #5." },
      ];

      const wrap = U.el("div", { class: "hotkeys-pane" });

      const header = U.el("div", { class: "hotkeys-header" },
        U.el("div", { style: "display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;" },
          U.el("div", {},
            U.el("h3", { style: "margin:0 0 4px;font-size:14px;color:var(--text);font-weight:700;" }, "⚡ Keyboard Shortcuts & Hotkey Configuration"),
            U.el("div", { style: "font-size:12px;color:var(--muted);max-width:620px;line-height:1.4;" },
              "Customize keyboard shortcuts for rapid execution and seamless navigation. Click any shortcut input to record a new key, or customize key characters directly."
            )
          ),
          U.el("button", {
            class: "btn sm",
            id: "btn-reset-hotkeys",
            style: "white-space:nowrap;display:flex;align-items:center;gap:6px;",
            onclick: () => {
              Object.assign(c.hotkeys, DEFAULTS);
              U.toast("info", "Hotkeys Reset", "Restored institutional default keyboard shortcuts", null, 2500);
              const parent = wrap.parentElement;
              if (parent) {
                parent.replaceChildren(Settings.tab_hotkeys(c));
              }
            }
          }, "↺ Reset Defaults")
        )
      );

      const table = U.el("table", { class: "hotkeys-table" },
        U.el("thead", {},
          U.el("tr", {},
            U.el("th", { style: "width:34%;" }, "Action"),
            U.el("th", { style: "width:48%;" }, "Description"),
            U.el("th", { style: "width:18%;text-align:right;" }, "Shortcut Key")
          )
        )
      );

      const tbody = U.el("tbody");

      HOTKEY_ITEMS.forEach((item) => {
        const tr = U.el("tr", {});
        const tdName = U.el("td", { class: "hk-action" },
          U.el("strong", {}, item.label),
          U.el("span", { class: "hk-id-tag" }, item.key)
        );
        const tdDesc = U.el("td", { class: "hk-desc" }, item.desc);

        const currentVal = c.hotkeys[item.key] || DEFAULTS[item.key] || "";
        const keyBtn = U.el("input", {
          type: "text",
          class: "hotkey-key-input",
          value: currentVal,
          title: "Click to record a new keypress for this shortcut",
          readonly: true
        });

        keyBtn.onfocus = () => {
          keyBtn.classList.add("recording");
          keyBtn.value = "Press key...";
        };

        keyBtn.onblur = () => {
          keyBtn.classList.remove("recording");
          keyBtn.value = c.hotkeys[item.key] || DEFAULTS[item.key] || "";
        };

        keyBtn.onkeydown = (e) => {
          e.preventDefault();
          e.stopPropagation();

          if (["Control", "Alt", "Shift", "Meta"].includes(e.key)) return;

          const mods = [];
          if (e.ctrlKey) mods.push("Ctrl");
          if (e.altKey) mods.push("Alt");
          if (e.shiftKey) mods.push("Shift");
          if (e.metaKey) mods.push("Meta");

          let keyPart = e.key;
          if (keyPart === " ") keyPart = "Space";
          else if (keyPart.length === 1) keyPart = keyPart.toUpperCase();

          const captured = mods.length ? `${mods.join("+")}+${keyPart}` : keyPart;

          c.hotkeys[item.key] = captured;
          keyBtn.value = captured;
          keyBtn.classList.remove("recording");
          keyBtn.blur();

          U.toast("info", "Shortcut Assigned", `${item.label} bound to [ ${captured} ]`, null, 2000);
        };

        const tdKey = U.el("td", { style: "text-align:right;" }, keyBtn);
        tr.append(tdName, tdDesc, tdKey);
        tbody.append(tr);
      });

      // Fixed row for Reserved Row Navigation (ArrowUp / ArrowDown)
      const trNav = U.el("tr", { class: "reserved-row" },
        U.el("td", { class: "hk-action" },
          U.el("strong", {}, "Screener Row Selection"),
          U.el("span", { class: "hk-id-tag" }, "navigation")
        ),
        U.el("td", { class: "hk-desc" }, "Move active selection up or down across momentum screener table rows."),
        U.el("td", { style: "text-align:right;" },
          U.el("span", { class: "hotkey-key-badge" }, "▲ / ▼")
        )
      );
      tbody.append(trNav);

      table.append(tbody);

      const notice = U.el("div", { class: "hotkeys-notice" },
        "💡 Note: Keyboard shortcuts are active throughout the application and floating windows. When typing inside text input fields or search boxes, shortcuts automatically yield to prevent accidental triggers."
      );

      wrap.append(header, table, notice);
      return wrap;
    },

    tab_backup(c) {
      const wrap = U.el("div", { class: "backup-pane" });

      const header = U.el("div", { style: "margin-bottom:16px;" },
        U.el("h3", { style: "margin:0 0 6px;font-size:14px;color:var(--text);" }, "Configuration Backup & Strategy Sync"),
        U.el("p", { class: "muted", style: "margin:0;font-size:12px;line-height:1.4;" },
          "Export your full terminal settings or specific trading strategies as portable JSON files. Easily restore backups across machines or share strategies with other traders.")
      );

      const cardsWrap = U.el("div", { class: "backup-cards-grid" });

      // Storage Directory Transparency & Explorer Access
      const storageCard = U.el("div", { class: "backup-card", style: "grid-column: 1 / -1; background: #131722; border-color: rgba(59,130,246,0.25);" },
        U.el("div", { class: "backup-card-head" },
          U.el("div", { class: "backup-card-title", style: "display:flex;align-items:center;gap:6px;" }, "📁 Central Application Directory (APP_DIR)"),
          U.el("div", { class: "backup-card-badge", style: "background:rgba(59,130,246,0.15);color:var(--accent);border-color:rgba(59,130,246,0.3);" },
            App.has_keys_toml ? "keys.toml Active" : "config.json Unified"
          )
        ),
        U.el("div", { class: "backup-card-desc", style: "display:flex;flex-direction:column;gap:6px;" },
          U.el("div", {}, "Active storage path where terminal settings, API keys, session cookies, and rolling tape history reside:"),
          U.el("code", { style: "font-family:var(--mono);background:var(--bg, #0d111a);padding:6px 10px;border-radius:4px;border:1px solid var(--border-2);color:var(--accent);font-size:12px;word-break:break-all;user-select:all;" }, App.app_dir || "%APPDATA%\\NewsAlerts"),
          U.el("div", { class: "muted", style: "font-size:11.5px;" },
            "Manifest: config.json (Settings/Credentials), tape_history.json (Tape Cache), app.log (Diagnostics), optional keys.toml (Secret Override)."
          )
        ),
        U.el("div", { class: "backup-card-actions", style: "margin-top:8px;" },
          U.el("button", {
            class: "btn sm",
            style: "display:inline-flex;align-items:center;gap:6px;",
            onclick: async () => {
              const res = await App.api().open_app_dir().catch((e) => ({ ok: false, error: String(e) }));
              if (res && !res.ok) U.toast("err", "⚠️ Unable to Open Folder", res.error || "Failed to open settings folder.");
            }
          }, "📂 Open App Data Folder in Explorer / Finder")
        )
      );

      // Card 1: Full Configuration Backup
      const includeSecretsCb = U.el("input", { type: "checkbox", id: "backup-include-secrets", style: "cursor:pointer;" });
      const includeSecretsLbl = U.el("label", {
        for: "backup-include-secrets",
        style: "display:flex;align-items:center;gap:6px;font-size:11.5px;color:var(--muted);margin-bottom:8px;cursor:pointer;"
      }, includeSecretsCb, "Include API keys, Telegram tokens & TV cookies (sensitive)");

      const sanitizeBackupConfig = (rawCfg) => {
        const clean = JSON.parse(JSON.stringify(rawCfg));
        if (clean.tv) {
          clean.tv.sessionid = "";
          clean.tv.sessionid_sign = "";
        }
        if (clean.borrow) {
          clean.borrow.alpaca_key_id = "";
          clean.borrow.alpaca_secret_key = "";
        }
        if (clean.alerts) {
          clean.alerts.telegram_bot_token = "";
          clean.alerts.telegram_chat_id = "";
        }
        if (clean.news && "alphai_api_key" in clean.news) {
          delete clean.news.alphai_api_key;
        }
        if (clean.news && "finnhub_api_key" in clean.news) {
          delete clean.news.finnhub_api_key;
        }
        return clean;
      };

      const fullCard = U.el("div", { class: "backup-card" },
        U.el("div", { class: "backup-card-head" },
          U.el("div", { class: "backup-card-title" }, "💾 Full Application Backup"),
          U.el("div", { class: "backup-card-badge" }, "Complete State")
        ),
        U.el("div", { class: "backup-card-desc" },
          "Exports all screeners, sound alert configs, tape universe thresholds, hotkeys, and strategies into a single restore file (credentials stripped by default)."),
        includeSecretsLbl,
        U.el("div", { class: "backup-card-actions" },
          U.el("button", {
            class: "btn sm primary",
            onclick: () => {
              const dt = new Date().toISOString().slice(0, 10);
              const exportCfg = includeSecretsCb.checked ? c : sanitizeBackupConfig(c);
              const payload = {
                app: "NewsAlerts",
                type: "full_backup",
                version: App.version || "2.12.1",
                credentials_included: !!includeSecretsCb.checked,
                exported_at: new Date().toISOString(),
                config: exportCfg,
              };
              Settings.exportJson(`newsalerts_backup_${dt}.json`, payload);
              U.toast("alert", "✓ Backup Exported", `Saved configuration backup as newsalerts_backup_${dt}.json`);
            }
          }, "💾 Export Full Backup (.json)"),
          U.el("button", {
            class: "btn sm",
            onclick: () => {
              Settings.readJsonFile((err, data, filename) => {
                if (err) {
                  U.toast("alert", "⚠️ Import Failed", "Invalid JSON file: " + err.message);
                  return;
                }
                const cfg = data.config && typeof data.config === "object" ? data.config : data;
                if (!cfg || typeof cfg !== "object") {
                  U.toast("alert", "⚠️ Import Failed", "File does not contain valid NewsAlerts configuration.");
                  return;
                }
                // Update active working copy
                Object.assign(c, cfg);
                App.config = c;
                App.saveConfig(true);
                if (Settings._syncAllUi) Settings._syncAllUi();
                U.toast("alert", "✓ Backup Restored", `Successfully imported configuration from ${filename}.`);
                // Re-render current tab
                const body = U.$("#settings-body");
                if (body) body.replaceChildren(Settings.tab_backup(c));
              });
            }
          }, "📂 Import Backup File")
        )
      );

      // Card 2: Strategies Import & Export
      const stratCard = U.el("div", { class: "backup-card" },
        U.el("div", { class: "backup-card-head" },
          U.el("div", { class: "backup-card-title" }, "⚡ Tape Strategies Only"),
          U.el("div", { class: "backup-card-badge" }, `${c.tape.strategies.length} Active`)
        ),
        U.el("div", { class: "backup-card-desc" },
          "Export your multi-strategy rules engine definitions (HOD, 52w breakouts, squeezes) to share with other traders or import custom setups."),
        U.el("div", { class: "backup-card-actions" },
          U.el("button", {
            class: "btn sm primary",
            onclick: () => Settings.exportStrategies(c.tape.strategies, c.tape.enabled)
          }, "💾 Export Strategies (.json)"),
          U.el("button", {
            class: "btn sm",
            onclick: () => {
              Settings.readJsonFile((err, data, filename) => {
                if (err) {
                  U.toast("alert", "⚠️ Import Failed", "Invalid JSON file: " + err.message);
                  return;
                }
                const res = Settings.importStrategiesData(c.tape, data);
                if (res.ok) {
                  App.config = c;
                  App.saveConfig(true);
                  Tape.renderAll();
                  U.toast("alert", "✓ Strategies Imported", `Imported ${res.count} strategies from ${filename}.`);
                  const body = U.$("#settings-body");
                  if (body) body.replaceChildren(Settings.tab_backup(c));
                } else {
                  U.toast("alert", "⚠️ Import Failed", res.error);
                }
              });
            }
          }, "📂 Import Strategies")
        )
      );

      // Card 3: Reset / Factory Defaults
      const resetCard = U.el("div", { class: "backup-card danger" },
        U.el("div", { class: "backup-card-head" },
          U.el("div", { class: "backup-card-title" }, "↺ Factory Reset"),
          U.el("div", { class: "backup-card-badge danger" }, "Destructive")
        ),
        U.el("div", { class: "backup-card-desc" },
          "Restore all screener presets, sound chimes, hotkeys, and strategies back to original factory defaults. Secret keys in keys.toml will be preserved."),
        U.el("div", { class: "backup-card-actions" },
          U.el("button", {
            class: "btn sm",
            style: "color:var(--down);border-color:rgba(246,70,93,0.4);",
            onclick: async () => {
              if (!confirm("Are you sure you want to reset all terminal settings and strategies back to factory defaults?")) return;
              try {
                const fresh = await App.api().reset_config();
                if (fresh) {
                  Object.assign(c, fresh);
                  App.config = fresh;
                  if (Settings._syncAllUi) Settings._syncAllUi();
                  U.toast("alert", "↺ Factory Reset", "Terminal configuration successfully restored to factory defaults.");
                  const body = U.$("#settings-body");
                  if (body) body.replaceChildren(Settings.tab_backup(c));
                }
              } catch (e) {
                U.toast("alert", "⚠️ Reset Error", String(e));
              }
            }
          }, "↺ Restore Factory Defaults")
        )
      );

      cardsWrap.append(storageCard, fullCard, stratCard, resetCard);
      wrap.append(header, cardsWrap);
      return wrap;
    },

    exportJson(filename, data) {
      try {
        const str = JSON.stringify(data, null, 2);
        const blob = new Blob([str], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        setTimeout(() => {
          document.body.removeChild(a);
          URL.revokeObjectURL(url);
        }, 500);
        return true;
      } catch (err) {
        U.toast("alert", "⚠️ Export Error", String(err));
        return false;
      }
    },

    exportStrategies(strategies, enabled) {
      const dt = new Date().toISOString().slice(0, 10);
      const payload = {
        app: "NewsAlerts",
        type: "strategies",
        version: App.version || "2.7.0",
        exported_at: new Date().toISOString(),
        strategies: strategies || [],
        enabled: enabled || [],
      };
      Settings.exportJson(`newsalerts_strategies_${dt}.json`, payload);
      U.toast("alert", "✓ Strategies Exported", `Saved ${strategies.length} strategies as newsalerts_strategies_${dt}.json`);
    },

    importStrategiesData(tapeCfg, data) {
      let incoming = null;
      if (Array.isArray(data)) {
        incoming = data;
      } else if (data && Array.isArray(data.strategies)) {
        incoming = data.strategies;
      } else {
        return { ok: false, error: "JSON does not contain a 'strategies' array." };
      }
      let count = 0;
      incoming.forEach((s) => {
        if (!s || typeof s !== "object" || !s.name) return;
        const existingIdx = tapeCfg.strategies.findIndex((x) => x.name === s.name);
        if (existingIdx >= 0) {
          tapeCfg.strategies[existingIdx] = s;
        } else {
          tapeCfg.strategies.push(s);
        }
        if (!tapeCfg.enabled.includes(s.name)) {
          tapeCfg.enabled.push(s.name);
        }
        count++;
      });
      return { ok: true, count };
    },

    readJsonFile(callback) {
      const fileInput = document.createElement("input");
      fileInput.type = "file";
      fileInput.accept = ".json,application/json";
      fileInput.style.display = "none";
      document.body.appendChild(fileInput);
      const cleanup = () => {
        if (fileInput.parentNode) fileInput.parentNode.removeChild(fileInput);
      };
      fileInput.addEventListener("cancel", cleanup);
      fileInput.onchange = (e) => {
        const file = e.target.files && e.target.files[0];
        if (!file) {
          cleanup();
          return;
        }
        const reader = new FileReader();
        reader.onload = (event) => {
          try {
            const parsed = JSON.parse(event.target.result);
            callback(null, parsed, file.name);
          } catch (err) {
            callback(err, null, file.name);
          } finally {
            cleanup();
          }
        };
        reader.onerror = (err) => {
          callback(err, null, file.name);
          cleanup();
        };
        reader.readAsText(file);
      };
      fileInput.click();
    },

    tab_about(c) {
      if (!c.updates) c.updates = { check_on_startup: true, skipped_version: "" };
      const wrap = U.el("div", { class: "about-pane" });
      const ver = App.version || "";
      const sem = App.semver || { major: 0, minor: 0, patch: 0 };
      const hero = U.el("div", { class: "about-hero-wrap" },
        U.el("img", { src: "img/hero.jpg", class: "about-hero-img", alt: "NewsAlerts Hero Banner" }),
        U.el("div", { class: "about-hero-overlay" },
          U.el("div", { class: "about-title" }, "NewsAlerts — Momentum Intelligence"),
          U.el("div", { class: "about-ver" }, `v${ver} (SemVer 2.0.0)`)
        )
      );

      // Software Updates & Release Notes Card
      const updateStatusEl = U.el("div", { class: "about-update-status", id: "about-update-status" },
        U.el("span", { class: "muted" }, "Checking GitHub Releases for updates…")
      );
      const updateActionsEl = U.el("div", { class: "about-update-actions", id: "about-update-actions" });

      const btnCheck = U.el("button", {
        class: "btn sm",
        type: "button",
        id: "btn-about-check-update",
      }, "↻ Check for Updates");

      const btnWhatsNew = U.el("button", {
        class: "btn sm",
        type: "button",
        id: "btn-about-whats-new",
        onclick: () => {
          if (App.openWhatsNew) App.openWhatsNew();
        },
      }, "✨ What's New");

      const startupCb = U.el("input", {
        type: "checkbox",
        id: "about-check-on-startup",
      });
      startupCb.checked = c.updates.check_on_startup !== false;
      startupCb.onchange = () => {
        c.updates.check_on_startup = !!startupCb.checked;
      };
      const startupLbl = U.el("label", { class: "about-startup-check", for: "about-check-on-startup" },
        startupCb,
        U.el("span", {}, "Check for updates on startup")
      );

      const renderUpdateResult = (res) => {
        updateStatusEl.replaceChildren();
        updateActionsEl.replaceChildren();
        if (res && res.ok && res.update_available) {
          const latTag = res.latest_tag || `v${res.latest_version}`;
          updateStatusEl.append(
            U.el("span", { class: "update-status-pill available" }, `🚀 Update Available: ${latTag}`),
            res.skipped
              ? U.el("span", { class: "update-skipped-tag" }, "(Skipped on startup)")
              : null
          );
          const dlBtn = U.el("button", {
            class: "btn sm primary",
            type: "button",
            id: "btn-about-download-update",
            onclick: () => App.api().open_url(res.download_url || "https://mlgitdev.github.io/NewsAlerts/download"),
          }, `⬇ Download ${latTag}`);
          updateActionsEl.append(dlBtn, btnCheck, btnWhatsNew);
        } else if (res && res.ok) {
          updateStatusEl.append(
            U.el("span", { class: "update-status-pill uptodate" }, `✓ You're up to date (v${res.current_version || ver})`)
          );
          updateActionsEl.append(btnCheck, btnWhatsNew);
        } else {
          updateStatusEl.append(
            U.el("span", { class: "update-status-pill offline" }, "Unable to check for updates right now")
          );
          const dlFallback = U.el("button", {
            class: "btn sm",
            type: "button",
            onclick: () => App.api().open_url("https://mlgitdev.github.io/NewsAlerts/download"),
          }, "⬇ Download Page ↗");
          updateActionsEl.append(btnCheck, dlFallback, btnWhatsNew);
        }
      };

      const runUpdateCheck = async (force = false) => {
        btnCheck.disabled = true;
        btnCheck.textContent = "Checking…";
        if (force) {
          updateStatusEl.replaceChildren(U.el("span", { class: "muted" }, "Checking GitHub Releases…"));
        }
        try {
          const res = await App.api().check_update(force);
          renderUpdateResult(res);
        } catch (e) {
          renderUpdateResult({ ok: false, error: String(e) });
        } finally {
          btnCheck.disabled = false;
          btnCheck.textContent = "↻ Check for Updates";
        }
      };
      btnCheck.onclick = () => runUpdateCheck(true);

      updateActionsEl.append(btnCheck, btnWhatsNew);
      const updateCard = U.el("div", { class: "about-update-card", id: "about-update-card" },
        U.el("div", { class: "about-update-row" },
          U.el("div", { class: "about-update-left" },
            U.el("div", { class: "about-update-title" }, "Software Updates"),
            updateStatusEl
          ),
          updateActionsEl
        ),
        U.el("div", { class: "about-update-foot" }, startupLbl)
      );

      // Automatically check using cached startup result when About tab opens
      runUpdateCheck(false);

      const linkDownload = U.el("a", {
        href: "https://mlgitdev.github.io/NewsAlerts/download",
        target: "_blank",
        style: "color:var(--up);text-decoration:none;font-weight:600;display:inline-flex;align-items:center;gap:6px;"
      }, "mlgitdev.github.io/NewsAlerts/download ↗");

      const linkGh = U.el("a", {
        href: "https://github.com/mlgitdev/NewsAlerts",
        target: "_blank",
        style: "color:var(--accent);text-decoration:none;font-weight:600;display:inline-flex;align-items:center;gap:6px;"
      }, "github.com/mlgitdev/NewsAlerts ↗");

      const linkWiki = U.el("a", {
        href: "https://github.com/mlgitdev/NewsAlerts/wiki",
        target: "_blank",
        style: "color:var(--accent);text-decoration:none;font-weight:600;display:inline-flex;align-items:center;gap:6px;"
      }, "Project Documentation Wiki ↗");

      const linkLicense = U.el("a", {
        href: "https://github.com/mlgitdev/NewsAlerts/blob/main/LICENSE",
        target: "_blank",
        style: "color:var(--up);text-decoration:none;font-weight:600;display:inline-flex;align-items:center;gap:6px;"
      }, "Apache License 2.0 ↗");

      const linkSigning = U.el("a", {
        href: "https://mlgitdev.github.io/NewsAlerts/docs/CODE_SIGNING_POLICY",
        target: "_blank",
        style: "color:var(--accent);text-decoration:none;font-weight:600;display:inline-flex;align-items:center;gap:6px;"
      }, "Code Signing & Privacy Policy ↗");

      const publisherRow = U.el("div", { class: "about-publisher-wrap" },
        U.el("img", { src: "img/the_forging_company_mark.png", class: "about-publisher-mark", alt: "The Forging Company" }),
        U.el("span", { style: "color:var(--text);font-weight:700" }, "The Forging Company"),
        U.el("span", { class: "muted", style: "font-size:11.5px" }, "· Software built to endure")
      );

      const grid = U.el("div", { class: "form-grid", style: "margin-top:12px" });
      grid.append(
        U.el("h3", {}, "Project & Documentation"),
        ...Settings.field("Publisher", publisherRow, "Maintained by @mlgitdev · Free open-source momentum terminal"),
        ...Settings.field("License", linkLicense, "OSI-approved open-source license with zero proprietary code"),
        ...Settings.field("Code Signing Policy", linkSigning, "SignPath Foundation attribution, build provenance & zero-telemetry privacy policy"),
        ...Settings.field("Download Hub", linkDownload, "Official Windows, macOS, and Linux installers & portable bundles"),
        ...Settings.field("GitHub Repository", linkGh, "Source code, release downloads, and issue tracker"),
        ...Settings.field("Documentation Wiki", linkWiki, "Terminal manual, rules engine, and strategy guides"),
        U.el("h3", {}, "System & Storage Transparency"),
        ...Settings.field("Semantic Version", U.el("span", { style: "color:var(--up);font-family:var(--mono);font-weight:700" }, `v${ver} [Major: ${sem.major}, Minor: ${sem.minor}, Patch: ${sem.patch}]`), "Strictly conforms to SemVer 2.0.0 (MAJOR.MINOR.PATCH)"),
        ...Settings.field("Platform Engine", U.el("span", { style: "color:var(--text);font-family:var(--mono);font-size:12px" }, "Python 3.10+ · Native pywebview · Cross-Platform Audio")),
        ...Settings.field("Central App Directory",
          U.el("div", { style: "display:flex;align-items:center;gap:8px;flex-wrap:wrap;" },
            U.el("code", { style: "font-family:var(--mono);background:#131722;padding:4px 8px;border-radius:4px;border:1px solid var(--border-2);color:var(--accent);word-break:break-all;font-size:11.5px;user-select:all;" }, App.app_dir || "%APPDATA%\\NewsAlerts"),
            U.el("button", {
              class: "btn sm",
              style: "display:inline-flex;align-items:center;gap:4px;white-space:nowrap;",
              onclick: async () => {
                const res = await App.api().open_app_dir().catch((e) => ({ ok: false, error: String(e) }));
                if (res && !res.ok) U.toast("err", "⚠️ Unable to Open Folder", res.error || "Failed to open settings folder.");
              }
            }, "📂 Open Folder")
          ),
          "Active resolved OS directory storing config.json, tape_history.json, app.log, and optional keys.toml"
        ),
        ...Settings.field("Credential Storage",
          U.el("div", { style: "display:flex;align-items:center;gap:8px;font-size:12px;" },
            U.el("span", { style: "color:" + (App.has_keys_toml ? "var(--up)" : "var(--accent)") + ";font-weight:600;" },
              App.has_keys_toml ? "Override: keys.toml" : "Unified: config.json"
            ),
            U.el("span", { class: "muted" },
              App.has_keys_toml ? `(${App.secrets_file})` : "(Managed via In-App Settings)"
            )
          ),
          "Credentials (TradingView cookies, Alpaca keys, Telegram tokens) are password-masked and saved atomically"
        ),
        ...Settings.field("TradingView Feeds", U.el("span", { style: "color:var(--up);font-weight:600" }, c.tv?.sessionid ? "Connected (Real-Time)" : "Unauthenticated (15m Delay)")),
        ...Settings.field("Borrow Locates", U.el("span", { style: "color:var(--text)" }, "Alpaca API + Live TradingView Feeds")),
        ...Settings.field("Push Notifications", U.el("span", { style: "color:var(--text)" }, "Telegram Asynchronous Queue Worker"))
      );

      const studioFooter = U.el("div", { class: "about-studio-footer", id: "about-studio-footer" },
        U.el("a", {
          href: "https://app.theforgingcompany.lekars.com/NewsAlerts/",
          target: "_blank",
          rel: "noopener",
          class: "about-studio-link",
          title: "The Forging Company — Software built to endure"
        },
          U.el("img", {
            src: "img/the_forging_company_logo.png",
            class: "about-studio-logo",
            alt: "The Forging Company — Software built to endure"
          })
        )
      );

      wrap.append(hero, updateCard, grid, studioFooter);
      return wrap;
    },
  };
  window.Settings = Settings;
})();
