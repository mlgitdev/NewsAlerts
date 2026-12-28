/* News pane: recent headlines (Benzinga highlighted) + BamSEC SEC filings. */
(function () {
  const RECENCY = [
    [1, "1h"],
    [2, "2h"],
    [4, "4h"],
    [8, "8h"],
    [12, "12h"],
    [24, "24h"],
    [72, "3d"],
    [168, "7d"],
  ];

  const News = {
    ticker: null,
    info: null,
    seen: new Set(),
    timer: null,
    open: new Set(),
    storyCache: new Map(),
    reqId: 0,
    bamsecData: null,
    bamsecLoading: false,
    bamsecActiveTab: "wire",
    bamsecFilter: "all",
    bamsecDrawerFilter: "all",
    bamsecSearchTerm: "",
    stockInfoData: null,
    stockInfoLoading: false,
    stockInfoReqId: 0,
    earningsData: null,
    earningsLoading: false,
    earningsReqId: 0,
    earningsAlphaiData: null,
    earningsAlphaiLoading: false,
    earningsAlphaiReqId: 0,
    alphaiOverlay: null,
    alphaiLoading: false,
    alphaiReqId: 0,
    alphaiPanelOpen: false,
    alphaiInsiderOverlay: null,
    alphaiInsiderLoading: false,
    alphaiInsiderReqId: 0,
    alphaiInsiderPanelOpen: false,
    insiderTradesData: null,
    insiderTradesItems: [],
    insiderTradesNextCursor: null,
    insiderTradesLoading: false,
    insiderTradesReqId: 0,
    insiderTradesFilter: "all",
    insiderTradesPageError: "",
    radarData: null,
    radarLoading: false,
    radarReqId: 0,
    radarTimer: null,
    radarSource: null,
    radarWindow: null,
    radarMinZ: null,
    _lastCfgRadarSource: null,
    _lastCfgRadarWindow: null,
    _lastCfgRadarMinZ: null,
    radarSentiment: "all",
    radarDateFrom: "",
    radarDateTo: "",
    radarDatesOpen: false,
    radarExpanded: new Set(),
    radarTickerMap: new Map(),
    radarTickerReqId: 0,
    radarTickerLoading: null,
    aiNewsData: null,
    aiNewsItems: [],
    aiNewsNextCursor: null,
    aiNewsLoading: false,
    aiNewsReqId: 0,
    aiNewsTimer: null,
    aiNewsEmptyStreak: 0,
    aiNewsScope: "ticker",
    aiNewsLocalCutoff: null,
    _lastCfgAiNewsCutoff: null,
    aiNewsSentiment: "all",
    aiNewsTickerKey: "",
    aiNewsTickerTop: new Map(),

    mount() {
      News.pane = U.$("#news-pane");
      News.head = U.$("#news-head");
      News.tools = U.$("#news-tools");
      News.list = U.$("#news-list");
      News.symInput = U.$("#news-sym-input");
      News.symBtn = U.$("#news-sym-go");
      News.chips = U.$("#news-chips");

      // Sub-tabs & BamSEC / Stock Info elements
      News.subtabs = U.$("#news-subtabs");
      News.subtabWire = U.$("#subtab-wire");
      News.subtabInfo = U.$("#subtab-info");
      News.subtabEarnings = U.$("#subtab-earnings");
      News.earningsWinDot = U.$("#earnings-win-dot");
      News.earningsTabBadge = U.$("#earnings-tab-badge");
      News.subtabBamsec = U.$("#subtab-bamsec");
      News.subtabAiNews = U.$("#subtab-ai-news");
      News.subtabRadar = U.$("#subtab-radar");
      News.tabBadge = U.$("#bamsec-tab-badge");
      News.aiNewsTabBadge = U.$("#ai-news-tab-badge");
      News.radarTabBadge = U.$("#radar-tab-badge");
      News.splitToggleBtn = U.$("#btn-news-split-toggle");
      News.modeToggleBtn = U.$("#btn-bamsec-mode-toggle");
      News.drawer = U.$("#bamsec-drawer");
      News.splitHost = U.$("#news-split-host");
      News.wirePane = U.$("#news-wire-pane");
      News.splitBar = U.$("#news-info-split-bar");
      News.infoView = U.$("#stock-info-view");
      News.earningsView = U.$("#earnings-view");
      News.fullView = U.$("#bamsec-full-view");
      News.aiNewsView = U.$("#ai-news-view");
      News.radarView = U.$("#radar-view");

      if (News.symInput) {
        News.symInput.onkeydown = (e) => {
          if (e.key === "Enter") {
            e.preventDefault();
            News.submitCustomSymbol();
          }
        };
      }
      if (News.symBtn) {
        News.symBtn.onclick = () => News.submitCustomSymbol();
      }

      if (News.subtabWire) {
        News.subtabWire.onclick = () => News.switchSubtab("wire");
      }
      if (News.subtabInfo) {
        News.subtabInfo.onclick = () => News.switchSubtab("info");
      }
      if (News.subtabEarnings) {
        News.subtabEarnings.onclick = () => News.switchSubtab("earnings");
      }
      if (News.subtabBamsec) {
        News.subtabBamsec.onclick = () => News.switchSubtab("bamsec");
      }
      if (News.subtabAiNews) {
        News.subtabAiNews.onclick = () => News.switchSubtab("ai_news");
      }
      if (News.subtabRadar) {
        News.subtabRadar.onclick = () => News.switchSubtab("radar");
      }
      document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "visible") {
          if (News.isRadarVisible()) News.scheduleRadarPoll();
          if (News.isAiNewsVisible()) News.scheduleAiNewsPoll();
        } else {
          News.stopRadarPoll();
          News.stopAiNewsPoll();
        }
      });
      if (News.splitToggleBtn) {
        News.splitToggleBtn.onclick = () => News.toggleSplitView();
      }
      if (News.modeToggleBtn) {
        News.modeToggleBtn.onclick = () => News.toggleLayoutMode();
      }
      News.initSplitBar();

      const bz = U.el("input", { type: "checkbox", id: "news-bz-only" });
      const rec = U.el("select", { id: "news-recency" }, RECENCY.map(([v, t]) => U.el("option", { value: v }, t)));
      const statusDot = U.el("span", { class: "dot", id: "news-status-dot" });
      const statusText = U.el("span", { id: "news-status-text" }, "Ready");
      const statusPill = U.el("span", {
        class: "news-status-pill idle",
        id: "news-status-pill",
        title: "News wire status — waiting for feed check",
      }, statusDot, statusText);
      News.count = U.el("span", { class: "muted", style: "margin-left:auto" });
      News.tools.append(
        U.el("label", { class: "check", style: "display:flex;gap:6px;align-items:center;cursor:pointer" }, bz, "Benzinga only"),
        U.el("span", { class: "muted" }, "· last"),
        rec,
        statusPill,
        News.count
      );
      News.bz = bz;
      News.rec = rec;
      News.statusPill = statusPill;
      News.statusDot = statusDot;
      News.statusText = statusText;
      News.feedStatus = null;
      News.syncTools();
      bz.onchange = () => { App.config.news.benzinga_only = bz.checked; App.saveConfig(true); News.load(false); };
      rec.onchange = () => {
        App.config.news.recency_hours = +rec.value;
        App.saveConfig(true);
        News.load(false);
        if (News.ticker && News.isEarningsEnabled()) News.loadEarnings(News.ticker, false);
      };
      News.list.addEventListener("click", News.onClick);
      App.sub("select", (t) => { Screener.select(t); });
      App.sub("config", News.syncTools);
      News.renderChips();
      News.renderEmpty();
    },

    syncTools() {
      News.bz.checked = !!App.config.news.benzinga_only;
      const h = App.config.news.recency_hours;
      if (!RECENCY.some(([v]) => v === h)) {
        const lbl = h >= 24 && h % 24 === 0 ? `${h / 24}d` : `${h}h`;
        News.rec.append(U.el("option", { value: h }, lbl));
      }
      News.rec.value = h;
      News.renderChips();
      const cfg = App.config.news || {};
      if (News.modeToggleBtn) {
        News.modeToggleBtn.textContent = cfg.bamsec_mode === "tabs" ? "⊟ Drawer" : "⊞ Tabs";
      }
      const cfgSrc = cfg.alphai_radar_source || "screener";
      const cfgWin = cfg.alphai_radar_window === "24h" ? "24h" : "4h";
      const cfgMinZ = Number(cfg.alphai_radar_min_z || 0) || 0;
      if (!News.radarSource || (News._lastCfgRadarSource && News._lastCfgRadarSource !== cfgSrc)) {
        News.radarSource = cfgSrc;
        News.radarData = null;
      }
      if (!News.radarWindow || (News._lastCfgRadarWindow && News._lastCfgRadarWindow !== cfgWin)) {
        News.radarWindow = cfgWin;
        News.radarData = null;
      }
      if (News.radarMinZ == null || (News._lastCfgRadarMinZ != null && News._lastCfgRadarMinZ !== cfgMinZ)) {
        News.radarMinZ = cfgMinZ;
        News.radarData = null;
      }
      News._lastCfgRadarSource = cfgSrc;
      News._lastCfgRadarWindow = cfgWin;
      News._lastCfgRadarMinZ = cfgMinZ;
      if (!cfg.alphai_radar_enabled) {
        News.stopRadarPoll();
        if (News.bamsecActiveTab === "radar") News.bamsecActiveTab = "wire";
      }
      News.renderBamsec();
    },

    async submitCustomSymbol() {
      if (!News.symInput) return;
      const raw = News.symInput.value.trim().toUpperCase();
      if (!raw) return;
      const sym = raw.split(":").pop().replace(/[^A-Z0-9.\-]/g, "");
      if (!sym) return;

      News.symInput.disabled = true;
      if (News.symBtn) { News.symBtn.disabled = true; News.symBtn.textContent = "…"; }

      try {
        const q = await App.api().get_quote(sym);
        if (!q || !q.ticker) {
          U.toast("alert", "⚠️ Symbol Not Found", `Symbol "${sym}" was not found on US exchanges (AMEX, NASDAQ, NYSE).`, null, 5000);
          return;
        }

        const list = App.config.news.custom_symbols || (App.config.news.custom_symbols = []);
        const cleanSym = q.symbol || sym;
        const idx = list.indexOf(cleanSym);
        if (idx >= 0) list.splice(idx, 1);
        list.unshift(cleanSym);
        if (list.length > 15) list.length = 15;
        App.saveConfig(true);
        News.renderChips();

        News.symInput.value = "";
        await News.select(q.ticker, q);
      } catch (err) {
        U.toast("alert", "⚠️ Lookup Failed", String(err), null, 4000);
      } finally {
        News.symInput.disabled = false;
        if (News.symBtn) { News.symBtn.disabled = false; News.symBtn.textContent = "Inspect"; }
        News.symInput.focus();
      }
    },

    renderChips() {
      if (!News.chips) return;
      const list = App.config.news.custom_symbols || [];
      if (!list.length) {
        News.chips.replaceChildren();
        return;
      }
      const activeSym = News.ticker ? News.ticker.split(":").pop().toUpperCase() : "";
      const chips = list.map((s) => {
        const chip = U.el("span", {
          class: "news-chip" + (s.toUpperCase() === activeSym ? " active" : ""),
          title: `Inspect ${s} catalyst wire`
        }, s);
        const del = U.el("span", {
          class: "news-chip-del",
          title: `Remove ${s} from custom watchlist`,
          onclick: (e) => {
            e.stopPropagation();
            const arr = App.config.news.custom_symbols || [];
            const i = arr.indexOf(s);
            if (i >= 0) arr.splice(i, 1);
            App.saveConfig(true);
            News.renderChips();
          }
        }, "×");
        chip.append(del);
        chip.onclick = () => News.selectCustomSymbol(s);
        return chip;
      });
      News.chips.replaceChildren(...chips);
    },

    async selectCustomSymbol(sym) {
      if (!sym) return;
      try {
        const q = await App.api().get_quote(sym);
        if (q && q.ticker) {
          News.select(q.ticker, q);
        } else {
          News.select(sym, null);
        }
      } catch (e) {
        News.select(sym, null);
      }
      News.renderChips();
    },

    renderEmpty() {
      News.head.replaceChildren(U.el("div", { class: "pane-title" }, "📰 News"));
      News.list.replaceChildren(
        U.el("div", { class: "news-empty-hero" },
          U.el("img", { src: "img/hero.jpg", class: "news-hero-img", alt: "NewsAlerts Hero" }),
          U.el("div", { class: "news-hero-caption" },
            U.el("div", { class: "news-hero-title" }, "Real-Time Momentum Intelligence"),
            U.el("div", { class: "news-hero-sub" }, "Click any symbol from the Screener or Tape, or enter a custom US symbol above to inspect live catalyst news and BamSEC filings.")
          )
        )
      );
      if (News.subtabs) News.subtabs.style.display = "none";
      if (News.drawer) News.drawer.style.display = "none";
      if (News.splitHost) {
        News.splitHost.style.display = "";
        News.splitHost.classList.remove("is-split");
      }
      if (News.wirePane) News.wirePane.style.display = "";
      if (News.splitBar) News.splitBar.style.display = "none";
      if (News.infoView) News.infoView.style.display = "none";
      if (News.earningsView) News.earningsView.style.display = "none";
      if (News.fullView) News.fullView.style.display = "none";
      if (News.aiNewsView) News.aiNewsView.style.display = "none";
      if (News.radarView) News.radarView.style.display = "none";
      News.earningsData = null;
      News.aiNewsItems = [];
      News.aiNewsData = null;
      News.aiNewsNextCursor = null;
      News.updateEarningsTabHighlight();
      News.updateAiNewsBadge();
      News.renderChips();
      News.renderBamsec();
    },

    async select(ticker, info) {
      const isNewTicker = News.ticker !== ticker;
      if (isNewTicker) {
        News.seen = new Set();
        News.open = new Set();
        News.bamsecData = null;
        News.bamsecSearchTerm = "";
        News.stockInfoData = null;
        News.stockInfoLoading = false;
        News.earningsData = null;
        News.earningsLoading = false;
        News.alphaiOverlay = null;
        News.alphaiLoading = false;
        News.alphaiPanelOpen = false;
        News.alphaiInsiderOverlay = null;
        News.alphaiInsiderLoading = false;
        News.alphaiInsiderPanelOpen = false;
        News.insiderTradesData = null;
        News.insiderTradesItems = [];
        News.insiderTradesNextCursor = null;
        News.insiderTradesLoading = false;
        News.insiderTradesFilter = "all";
        News.insiderTradesPageError = "";
        News.aiNewsData = null;
        News.aiNewsItems = [];
        News.aiNewsNextCursor = null;
        News.aiNewsEmptyStreak = 0;
        News.aiNewsTickerKey = "";
        News.updateAiNewsBadge();
        if (News.list) News.list.scrollTop = 0;
        if (News.infoView) News.infoView.scrollTop = 0;
        if (News.earningsView) News.earningsView.scrollTop = 0;
        if (News.fullView) News.fullView.scrollTop = 0;
      }
      // Always return to wire news tab when selecting any ticker
      News.stopRadarPoll();
      News.stopAiNewsPoll();
      News.bamsecActiveTab = "wire";
      News.ticker = ticker;
      News.info = info || null;
      News.renderHead();
      News.renderChips();
      News.renderBamsec();

      App.api().get_quote(ticker).then((q) => {
        if (q && News.ticker === ticker) {
          News.info = Object.assign({}, News.info, q);
          News.renderHead();
        }
      });

      if (isNewTicker || !News.list.querySelector(".news-item")) {
        News.list.replaceChildren(U.el("div", { class: "empty" }, "Loading news…"));
      }
      if (News.isSplitView()) {
        News.loadStockInfo(ticker, false);
      }
      await News.load(false, isNewTicker);

      // Trigger BamSEC filing load (preserve active subtab if user switched while news loaded)
      const cfg = App.config.news || {};
      if (cfg.bamsec_enabled !== false) {
        News.loadBamsec(ticker, false);
      } else {
        News.bamsecData = null;
        News.renderBamsec();
      }

      // Trigger zero-key Earnings lookup (fuses cached Wire flashes + TV schedule + SEC 8-K 2.02)
      if (News.isEarningsEnabled()) {
        News.earningsAlphaiData = null;
        News.earningsAlphaiLoading = false;
        News.loadEarnings(ticker, false);
      } else {
        News.earningsData = null;
        News.earningsAlphaiData = null;
        News.updateEarningsTabHighlight();
      }

      // Focused-ticker AlphAI Radar lookup: cached locally per (symbol, window) until refreshed.
      // Auto-fetches on Basic/Pro tiers; on Free tier, user clicks the header "📡 Radar" pill to protect 100/day budget.
      if (cfg.alphai_radar_enabled) {
        const st = App.alphai_status || {};
        const win = News.getRadarWindow();
        if (st.configured && (st.tier || "free") !== "free" && !News.getCachedRadarTicker(ticker, win)) {
          News.loadFocusedTickerRadar(ticker, false);
        }
      }

      clearInterval(News.timer);
      News.timer = setInterval(() => {
        News.load(true);
        const c = App.config.news || {};
        if (c.bamsec_enabled !== false) {
          News.loadBamsec(News.ticker, false);
        }
        if (c.earnings_enabled !== false) {
          News.loadEarnings(News.ticker, false);
        }
      }, Math.max(10, App.config.poll.news_sec) * 1000);
    },

    renderHead() {
      const i = News.info || {};
      const sym = i.symbol || (News.ticker ? News.ticker.split(":").pop() : "");
      if (!sym) return;

      const cfg = App.config.news || {};
      const bamsecEnabled = cfg.bamsec_enabled !== false;

      const refresh = U.el("button", { class: "icon-btn", id: "news-refresh", title: "Refresh", html: U.icons.refresh });
      const chart = U.el("button", { class: "icon-btn", id: "news-chart", title: "Open chart on TradingView", html: U.icons.chart });
      refresh.onclick = () => {
        News.load(true);
        if (bamsecEnabled) News.loadBamsec(News.ticker, true);
        if (News.isEarningsEnabled()) News.loadEarnings(News.ticker, true);
        if (News.bamsecActiveTab === "info" || News.isSplitView() || News.stockInfoData) News.loadStockInfo(News.ticker, true);
        if (News.isRadarEnabled()) News.loadFocusedTickerRadar(News.ticker, true);
        if (News.isAiNewsEnabled() && News.bamsecActiveTab === "ai_news") News.loadAiNews({ force: true });
      };
      chart.onclick = () => App.api().open_chart(News.ticker);

      // Direct BamSEC external launch button (ONLY if BamSEC is enabled)
      let bamsecBtn = null;
      if (bamsecEnabled) {
        const bamsecUrl = (News.bamsecData && News.bamsecData.bamsec_url) ? News.bamsecData.bamsec_url : `https://www.bamsec.com/search?q=${sym}`;
        bamsecBtn = U.el("button", {
          class: "btn-bamsec-link",
          id: "news-bamsec-btn",
          title: `Open ${sym} filings directly on BamSEC in browser`,
          onclick: () => App.api().open_url(bamsecUrl)
        }, "📑 BamSEC ↗");
      }

      const b = i.borrow || { status: "na", label: "N/A" };
      const bTag = U.el("span", {
        class: "tag-borrow " + b.status,
        style: "margin-left:8px;vertical-align:middle;",
        title: `Borrow: ${b.label} (${b.status === "easy" ? "Easy to borrow" : b.status === "hard" ? "Hard to borrow" : b.status === "none" ? "No borrow available" : "N/A"})`
      }, b.label);

      // BamSEC filings badge in header (ONLY if BamSEC is enabled)
      let bamsecBadge = null;
      if (bamsecEnabled && News.bamsecData && News.bamsecData.total > 0) {
        bamsecBadge = U.el("span", {
          class: "tag-bamsec-count",
          title: `${News.bamsecData.total} SEC Filings found on BamSEC. Click to view.`,
          onclick: () => {
            if (cfg.bamsec_mode === "tabs") {
              News.switchSubtab("bamsec");
            } else {
              News.toggleDrawer(true);
            }
          }
        }, `📑 ${News.bamsecData.total} SEC`);
      }

      // Window-aware Earnings highlight badge in header when due or just released inside recency_hours
      let earningsBadge = null;
      if (News.isEarningsEnabled() && News.earningsData && News.earningsData.ok && News.earningsData.window && News.earningsData.window.highlight) {
        const ew = News.earningsData.window;
        const kind = ew.badge_kind || "released";
        earningsBadge = U.el("span", {
          class: `tag-earnings-win ${kind}`,
          title: `${ew.tooltip || "Earnings window active"} — Click to open Earnings pane`,
          onclick: () => News.switchSubtab("earnings"),
        }, `📊 ${ew.badge_text || "EARN"}`);
      }

      // Cached focused-ticker Radar z-score badge (populated by Radar scans or single-ticker lookup, kept until refreshed)
      let radarBadge = null;
      if (cfg.alphai_radar_enabled) {
        const bare = News.normRadarSym(sym);
        const win = News.getRadarWindow();
        const cacheKey = `${bare}|${win}`;
        const cached = News.getCachedRadarTicker(bare, win);
        if (cached && cached.row && cached.row.news_z != null) {
          const rHit = cached.row;
          const zNum = Number(rHit.news_z);
          const spikeCls = (rHit.candidate_news_spike || zNum >= 3.0) ? " spike" : (zNum >= 1.5 ? " elevated" : "");
          const asOfTxt = cached.as_of ? ` · as_of ${News.formatRadarAsOf(cached.as_of)}` : "";
          radarBadge = U.el("span", {
            class: "tag-radar-z" + spikeCls,
            title: `AlphAI Radar (${cached.window || win}${asOfTxt}): z=${zNum.toFixed(2)} · ${rHit.model_stories} vs ${rHit.stories_expected != null ? Number(rHit.stories_expected).toFixed(1) : "—"} exp (cached locally until ↻ Refresh) — Click to open Radar`,
            onclick: () => News.switchSubtab("radar"),
          }, `📡 z=${zNum.toFixed(1)}`);
        } else if (News.radarTickerLoading === cacheKey) {
          radarBadge = U.el("span", {
            class: "tag-radar-z quiet",
            title: `Fetching AlphAI Radar (${win}) for ${bare}…`,
          }, "📡 …");
        } else if (cached && cached.quiet) {
          radarBadge = U.el("span", {
            class: "tag-radar-z quiet",
            title: `No AlphAI Radar news activity for ${bare} in ${win} (cached locally) — Click to refresh`,
            onclick: () => News.loadFocusedTickerRadar(News.ticker || bare, true),
          }, "📡 —");
        } else if (App.alphai_status && App.alphai_status.configured) {
          radarBadge = U.el("span", {
            class: "tag-radar-z fetch",
            title: `Check AlphAI Radar z-score for ${bare} (${win}) — cached locally until refreshed`,
            onclick: () => News.loadFocusedTickerRadar(News.ticker || bare, false),
          }, "📡 Radar");
        }
      }

      // Cached per-ticker AI News top score badge (populated whenever AI News was loaded for this ticker)
      let aiNewsBadge = null;
      if (cfg.alphai_news_enabled) {
        const bareAi = News.normRadarSym(sym);
        const topInfo = News.aiNewsTickerTop.get(bareAi);
        if (topInfo && topInfo.topScore != null) {
          const scCls = topInfo.topScore >= 8 ? " high" : (topInfo.topScore >= 7 ? " mid" : "");
          aiNewsBadge = U.el("span", {
            class: "tag-ainews-score" + scCls,
            title: `AlphAI AI News (${bareAi}): top relevance ${topInfo.topScore}/10 across ${topInfo.count} scored articles — Click to open AI News`,
            onclick: () => News.switchSubtab("ai_news"),
          }, `✦ ${topInfo.topScore}/10`);
        }
      }

      // Snapshot & Market Data from Alpaca
      const snap = i.snapshot || {};
      const details = i.details || {};
      const metaParts = [];
      if (i.desc) metaParts.push(i.desc);
      if (i.float) metaParts.push("Float " + U.big(i.float));
      if (snap.bid != null && snap.ask != null && (snap.bid > 0 || snap.ask > 0)) {
        metaParts.push(`B/A: $${snap.bid.toFixed(2)} × ${snap.bid_size || 0} / $${snap.ask.toFixed(2)} × ${snap.ask_size || 0}`);
      }
      if (snap.vwap != null && snap.vwap > 0) {
        metaParts.push(`VWAP: $${snap.vwap.toFixed(2)}`);
      }
      if (details.marginable) {
        metaParts.push("Marginable");
      }

      const addBtn = U.el("button", {
        class: "btn-wl-add",
        title: `Add ${sym} to active TradingView watchlist`,
        onclick: (e) => {
          e.stopPropagation();
          if (window.App && App.handleAddToWatchlist) {
            App.handleAddToWatchlist(addBtn, News.ticker || sym);
          }
        }
      }, "+");
      const linkBtn = (window.App && App.makeTvLinkBtn) ? App.makeTvLinkBtn(News.ticker || sym) : null;

      const bannedList = (window.App && App.config && App.config.banned_symbols) ? App.config.banned_symbols.map((x) => x.toUpperCase()) : [];
      const isBanned = bannedList.includes((sym || "").toUpperCase()) || bannedList.includes((News.ticker || "").split(":").pop().toUpperCase());
      const banBtn = U.el("button", {
        class: "btn-ban-sym" + (isBanned ? " is-banned" : ""),
        title: isBanned ? `Symbol ${sym} is banned (closing-only). Click to unban.` : `Ban ${sym} (IB Closing-Only / Restricted)`,
        onclick: (e) => {
          e.stopPropagation();
          if (window.App) {
            if (isBanned) App.unbanSymbol(News.ticker || sym);
            else App.banSymbol(News.ticker || sym);
            News.renderHead();
          }
        }
      }, "🚫");

      News.head.replaceChildren(
        U.el("div", { class: "news-head" }, U.logo(i.logoid, sym),
          U.el("div", {},
            U.el("div", { class: "name" }, sym, " ", addBtn, linkBtn, " ", banBtn,
              i.sp != null ? U.el("span", { class: "num", style: "font-weight:500;margin-left:6px" }, U.price(i.sp)) : null,
              i.sc != null ? U.el("span", { class: "num " + U.cls(i.sc), style: "font-weight:600;margin-left:6px;font-size:12.5px" }, U.pct(i.sc)) : null,
              bTag,
              bamsecBadge,
              earningsBadge,
              aiNewsBadge,
              radarBadge),
            U.el("div", {
              class: "sub sub-clickable",
              title: (metaParts.join(" · ") ? metaParts.join(" · ") + " — " : "") + "Click to open Stock Info",
              onclick: () => News.switchSubtab("info"),
            }, metaParts.join(" · "))),
        ),
        U.el("div", { class: "spacer" }), bamsecBtn, chart, refresh);
    },

    updateStatus(st, syncing = false) {
      if (st) News.feedStatus = st;
      const cur = st || News.feedStatus;
      const pill = News.statusPill;
      const dot = News.statusDot;
      const txt = News.statusText;
      if (!pill || !dot || !txt) return;

      if (syncing) {
        pill.className = "news-status-pill syncing";
        dot.className = "dot warn";
        txt.textContent = "Syncing…";
        pill.title = "News wire syncing latest headlines…";
        return;
      }

      if (cur && cur.ok === true) {
        const srcs = (cur.sources && cur.sources.length) ? cur.sources.join(" + ") : "News Wire";
        const synced = cur.last_ok ? ` · Last sync ${U.timeET(cur.last_ok)} ET` : "";
        pill.className = "news-status-pill online";
        dot.className = "dot ok";
        txt.textContent = "Online";
        pill.title = `News Wire Online · ${srcs}${synced}`;
        return;
      }

      if (cur && cur.ok === false) {
        const err = String(cur.error || "Unable to reach news feed").replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
        pill.className = "news-status-pill err";
        dot.className = "dot err";
        txt.textContent = "Offline";
        pill.title = `News Wire Error: ${err}`;
        return;
      }

      pill.className = "news-status-pill idle";
      dot.className = "dot";
      txt.textContent = "Ready";
      pill.title = "News wire ready — waiting for first sync";
    },

    async load(force, first) {
      const t = News.ticker; if (!t) return;
      const id = ++News.reqId;
      News.updateStatus(null, true);
      try {
        const res = await App.api().get_news(t, !!force);
        if (id !== News.reqId || t !== News.ticker) return;
        if (res && res.error) {
          News.updateStatus({ ok: false, state: "error", error: res.error });
        } else if (res && res.status) {
          News.updateStatus(res.status);
        } else {
          News.updateStatus({ ok: true, state: "online", sources: ["News Wire"], last_ok: Date.now() / 1000, error: "" });
        }
        const items = res.items || [];
        const fresh = items.filter((i) => !News.seen.has(i.id));
        const isFirst = first || News.seen.size === 0;
        items.forEach((i) => News.seen.add(i.id));
        if (!isFirst && fresh.length) {
          App.api().play_alert("news");
          U.toast("news", `📰 ${t.split(":").pop()} — new headline`, fresh[0].title, null, 6000);
        }
        News.render(items, isFirst ? new Set() : new Set(fresh.map((f) => f.id)), res.total);
      } catch (err) {
        if (id !== News.reqId || t !== News.ticker) return;
        News.updateStatus({ ok: false, state: "error", error: String(err) });
        if (first) {
          News.list.replaceChildren(
            U.el("div", { class: "empty" },
              U.el("div", { class: "big" }, "⚠️"),
              "Unable to load news headlines right now."
            )
          );
        }
      }
    },

    async loadBamsec(ticker, force) {
      if (!ticker) return;
      const cfg = App.config.news || {};
      if (cfg.earnings_enabled === false) {
        News.earningsData = null;
        if (News.bamsecActiveTab === "earnings") News.bamsecActiveTab = "wire";
        News.updateEarningsTabHighlight();
      } else if (News.ticker && !News.earningsData && !News.earningsLoading) {
        News.loadEarnings(News.ticker, false);
      }
      if (cfg.bamsec_enabled === false) {
        News.bamsecData = null;
        News.renderBamsec();
        News.renderHead();
        return;
      }
      News.bamsecLoading = true;
      try {
        const res = await App.api().get_bamsec(ticker, !!force);
        if (News.ticker === ticker) {
          News.bamsecData = res;
          if (News.tabBadge) News.tabBadge.textContent = res.total || 0;
          News.renderBamsec();
          News.renderHead();
          // Non-blocking AlphAI overlays only trigger automatically when explicitly set to "auto"
          if (cfg.alphai_enabled && cfg.alphai_mode === "auto") {
            News.loadAlphai(ticker, false);
          }
          if (cfg.alphai_insider_enabled && cfg.alphai_insider_mode === "auto") {
            News.loadBamsecInsider(ticker, false);
          }
        }
      } catch (err) {
        console.warn("BamSEC load failed:", err);
      } finally {
        News.bamsecLoading = false;
      }
    },

    async loadAlphai(ticker, force = false) {
      const target = ticker || News.ticker;
      if (!target) return;
      const cfg = App.config.news || {};
      if (cfg.bamsec_enabled === false || !cfg.alphai_enabled) return;
      const normSym = (s) => String(s || "").split(":").pop().trim().toUpperCase();
      const targetSym = normSym(target);
      const reqId = ++News.alphaiReqId;
      News.alphaiLoading = true;
      News.renderBamsec();
      try {
        const res = await App.api().get_bamsec_alphai(targetSym, !!force);
        if (reqId !== News.alphaiReqId || normSym(News.ticker) !== targetSym) return;
        News.alphaiOverlay = res || { ok: false, error: "Empty response", matches_by_accession: {} };
        if (res && res.status) App.alphai_status = res.status;
        const cnt = res && res.ok ? (res.match_count || Object.keys(res.matches_by_accession || {}).length) : 0;
        News.alphaiPanelOpen = cnt > 0;
      } catch (err) {
        if (reqId !== News.alphaiReqId || normSym(News.ticker) !== targetSym) return;
        News.alphaiOverlay = { ok: false, error_kind: "network", error: String(err), matches_by_accession: {} };
      } finally {
        if (reqId === News.alphaiReqId) {
          News.alphaiLoading = false;
          News.renderBamsec();
        }
      }
    },

    extractAccessionDigits(raw) {
      if (typeof raw !== "string" || !raw.trim()) return null;
      const s = raw.trim();
      const dashed = s.match(/(\d{10})-(\d{2})-(\d{6})/);
      if (dashed) return `${dashed[1]}${dashed[2]}${dashed[3]}`;
      const edgar = s.match(/\/Archives\/edgar\/data\/\d+\/(\d{18})(?:\/|$)/i);
      if (edgar) return edgar[1].padStart(18, "0");
      const bam = s.match(/\/filing\/(\d{9,18})(?:\/|[?#]|$)/i);
      if (bam) return bam[1].padStart(18, "0");
      if (/^[0-9\-]{9,20}$/.test(s)) {
        const digits = s.replace(/[^0-9]/g, "");
        if (digits.length >= 9 && digits.length <= 18) return digits.padStart(18, "0");
      }
      return null;
    },

    formatUsdCompact(val) {
      if (val == null || !Number.isFinite(Number(val))) return "—";
      const n = Number(val);
      const abs = Math.abs(n);
      const sign = n < 0 ? "-" : "";
      if (abs >= 1e9) return `${sign}$${(abs / 1e9).toFixed(2)}B`;
      if (abs >= 1e6) return `${sign}$${(abs / 1e6).toFixed(2)}M`;
      if (abs >= 1e3) return `${sign}$${(abs / 1e3).toFixed(abs >= 1e4 ? 0 : 1)}K`;
      return `${sign}$${Math.round(abs).toLocaleString("en-US")}`;
    },

    insiderCodeLabel(code) {
      const c = String(code || "").toUpperCase();
      if (c === "P") return { cls: "buy", short: "BUY P", full: "Purchase (P)" };
      if (c === "S") return { cls: "sell", short: "SELL S", full: "Sale (S)" };
      if (c === "D") return { cls: "disp", short: "DISP D", full: "Disposition to Issuer (D)" };
      return { cls: "other", short: c || "FORM 4", full: c ? `Code ${c}` : "Form 4" };
    },

    insiderRoleCompact(ev) {
      if (!ev) return "";
      const bits = [];
      if (ev.is_officer) bits.push(ev.officer_title ? String(ev.officer_title).slice(0, 18) : "Officer");
      if (ev.is_director) bits.push("Dir");
      if (ev.is_ten_percent_owner) bits.push("10%");
      return bits.join(" · ");
    },

    rejoinInsiderTradesScores() {
      const ov = News.alphaiInsiderOverlay;
      const scoresMap = (ov && ov.ok && ov.scores_by_uid && typeof ov.scores_by_uid === "object")
        ? ov.scores_by_uid
        : null;
      if (!scoresMap || !Array.isArray(News.insiderTradesItems) || !News.insiderTradesItems.length) return;
      let changed = false;
      for (const it of News.insiderTradesItems) {
        if (!it || !it.news_uid) continue;
        const hit = scoresMap[it.news_uid];
        if (hit && hit.relevance_score != null && it.relevance_score !== hit.relevance_score) {
          it.relevance_score = hit.relevance_score;
          it.score_joined = true;
          if (!it.news_title && hit.title) it.news_title = hit.title;
          if (!it.url && hit.url) it.url = hit.url;
          changed = true;
        }
      }
      if (changed && (News.bamsecActiveTab === "info" || News.isSplitView())) {
        News.renderStockInfo();
      }
    },

    async loadBamsecInsider(ticker, force = false) {
      const target = ticker || News.ticker;
      if (!target) return;
      const cfg = App.config.news || {};
      if (cfg.bamsec_enabled === false || !cfg.alphai_insider_enabled) return;
      const normSym = (s) => String(s || "").split(":").pop().trim().toUpperCase();
      const targetSym = normSym(target);
      const reqId = ++News.alphaiInsiderReqId;
      News.alphaiInsiderLoading = true;
      News.renderBamsec();
      try {
        const res = await App.api().get_bamsec_insider(targetSym, !!force);
        if (reqId !== News.alphaiInsiderReqId || normSym(News.ticker) !== targetSym) return;
        News.alphaiInsiderOverlay = res || { ok: false, error: "Empty response", events_by_accession: {}, scores_by_uid: {}, events: [] };
        if (res && res.status) App.alphai_status = res.status;
        const cnt = res && res.ok ? (res.event_count || (res.events || []).length) : 0;
        News.alphaiInsiderPanelOpen = cnt > 0;
        News.rejoinInsiderTradesScores();
      } catch (err) {
        if (reqId !== News.alphaiInsiderReqId || normSym(News.ticker) !== targetSym) return;
        News.alphaiInsiderOverlay = { ok: false, error_kind: "network", error: String(err), events_by_accession: {}, scores_by_uid: {}, events: [] };
      } finally {
        if (reqId === News.alphaiInsiderReqId) {
          News.alphaiInsiderLoading = false;
          News.renderBamsec();
        }
      }
    },

    async loadInsiderTrades(ticker, opts = {}) {
      const target = ticker || News.ticker;
      if (!target) return;
      const cfg = App.config.news || {};
      if (!cfg.alphai_insider_enabled) return;
      const append = !!opts.append;
      const force = !!opts.force;
      const normSym = (s) => String(s || "").split(":").pop().trim().toUpperCase();
      const targetSym = normSym(target);
      const reqId = ++News.insiderTradesReqId;
      News.insiderTradesLoading = true;
      News.insiderTradesPageError = "";
      if (News.bamsecActiveTab === "info" || News.isSplitView()) News.renderStockInfo();
      try {
        const res = await App.api().get_alphai_insider_trades(targetSym, {
          page_size: 200,
          cursor: append ? (News.insiderTradesNextCursor || "") : "",
          force,
        });
        if (reqId !== News.insiderTradesReqId || normSym(News.ticker) !== targetSym) return;
        if (res && res.status) App.alphai_status = res.status;
        if (res && res.ok) {
          News.insiderTradesData = res;
          const incoming = Array.isArray(res.results) ? res.results : [];
          News.insiderTradesItems = append
            ? News.insiderTradesItems.concat(incoming)
            : incoming.slice();
          News.insiderTradesNextCursor = res.next_cursor || null;
          News.rejoinInsiderTradesScores();
        } else if (append && News.insiderTradesItems.length) {
          News.insiderTradesPageError = (res && (res.error || res.message)) || "Unable to load next page.";
        } else {
          News.insiderTradesData = res || { ok: false, error: "Empty response", results: [] };
        }
      } catch (err) {
        if (reqId !== News.insiderTradesReqId || normSym(News.ticker) !== targetSym) return;
        if (append && News.insiderTradesItems.length) {
          News.insiderTradesPageError = String(err);
        } else {
          News.insiderTradesData = { ok: false, error_kind: "network", error: String(err), results: [] };
        }
      } finally {
        if (reqId === News.insiderTradesReqId) {
          News.insiderTradesLoading = false;
          if (News.bamsecActiveTab === "info" || News.isSplitView()) News.renderStockInfo();
        }
      }
    },

    getEffectiveBamsecData() {
      const base = News.bamsecData;
      if (!base) return null;
      const cfg = (App.config && App.config.news) || {};
      const ov = cfg.alphai_enabled ? News.alphaiOverlay : null;
      const matches = (ov && ov.ok && ov.matches_by_accession) ? ov.matches_by_accession : null;
      const insOv = cfg.alphai_insider_enabled ? News.alphaiInsiderOverlay : null;
      const insByAcc = (insOv && insOv.ok && insOv.events_by_accession) ? insOv.events_by_accession : null;
      const has8k = !!(matches && Object.keys(matches).length);
      const hasIns = !!(insByAcc && Object.keys(insByAcc).length);
      if (!has8k && !hasIns) return base;

      const matchedAccs = new Set();
      const enrich = (item) => {
        if (!item) return item;
        let next = item;
        if (has8k && item.accession && matches[item.accession]) {
          matchedAccs.add(item.accession);
          const hit = matches[item.accession];
          const label = hit.label || (hit.stage ? `AlphAI · Offering (${hit.stage})` : "AlphAI · Offering");
          const prevReason = String(item.offering_reason || "").trim();
          const mergedReason = !prevReason
            ? label
            : (prevReason.toLowerCase().includes("alphai") ? prevReason : `${prevReason} · ${label}`);
          next = Object.assign({}, next, {
            offering_related: true,
            alphai_enriched: true,
            alphai_stage: hit.stage || "",
            alphai_verified: !!hit.verified,
            alphai_items: hit.items || [],
            alphai_summary: hit.summary || "",
            offering_reason: mergedReason,
          });
        }
        if (hasIns) {
          const accDigits = News.extractAccessionDigits(next.accession) || News.extractAccessionDigits(next.url);
          if (accDigits && Array.isArray(insByAcc[accDigits]) && insByAcc[accDigits].length) {
            const evs = insByAcc[accDigits];
            const scores = evs.map((e) => e.relevance_score).filter((s) => s != null);
            next = Object.assign({}, next, {
              alphai_insider_enriched: true,
              alphai_insider_events: evs,
              alphai_insider_top_score: scores.length ? Math.max(...scores) : null,
            });
          }
        }
        return next;
      };

      const nextAll = (base.all_filings || []).map(enrich);
      const nextCats = {};
      if (base.categories && typeof base.categories === "object") {
        for (const [k, list] of Object.entries(base.categories)) {
          nextCats[k] = Array.isArray(list) ? list.map(enrich) : list;
        }
      }

      // Surface AlphAI offering 8-Ks beyond BamSEC's truncated top-N preview (deduplicated by accession)
      if (has8k) {
        const orderedHits = (Array.isArray(ov.matches) && ov.matches.length)
          ? ov.matches
          : Object.entries(matches).map(([acc, h]) => Object.assign({ accession: acc }, h));

        for (const hit of orderedHits) {
          if (!hit || !hit.accession || matchedAccs.has(hit.accession)) continue;
          matchedAccs.add(hit.accession);
          const itemsTxt = Array.isArray(hit.items) && hit.items.length ? `Items ${hit.items.join(", ")}` : "Form 8-K";
          const synth = {
            category: "News",
            form: "8-K",
            group: "news",
            title: hit.title || `${itemsTxt} — Securities Offering`,
            date: hit.date || (hit.event_date || hit.filed_at || "").slice(0, 10),
            url: hit.url || hit.exhibit_url || `https://www.bamsec.com/search?q=${encodeURIComponent(base.ticker || "")}`,
            accession: hit.accession,
            offering_related: true,
            offering_reason: hit.label || (hit.stage ? `AlphAI · Offering (${hit.stage})` : "AlphAI · Offering"),
            alphai_enriched: true,
            alphai_only: true,
            alphai_stage: hit.stage || "",
            alphai_verified: !!hit.verified,
            alphai_items: hit.items || [],
            alphai_summary: hit.summary || "",
          };
          nextAll.push(synth);
          if (!Array.isArray(nextCats.News)) nextCats.News = [];
          nextCats.News.push(Object.assign({}, synth));
        }
      }

      return Object.assign({}, base, { all_filings: nextAll, categories: nextCats, total: nextAll.length });
    },

    renderAlphaiControl(ticker) {
      const cfg = (App.config && App.config.news) || {};
      if (!cfg.alphai_enabled) return null;
      const ov = News.alphaiOverlay;
      const st = (ov && ov.status) || App.alphai_status || {};
      const remLabel = st.remaining_today != null ? `${Number(st.remaining_today).toLocaleString("en-US")}/${Number(st.daily_limit || 100).toLocaleString("en-US")} left` : "";
      const cnt = (ov && ov.ok) ? (ov.match_count || Object.keys(ov.matches_by_accession || {}).length) : 0;

      let label = "Enrich 8-K";
      let extraCls = "";
      let title = `Query AlphAI for SEC Form 8-K securities offerings on ${ticker}${remLabel ? ` (${remLabel})` : ""}`;

      if (News.alphaiLoading) {
        label = "Enriching…";
        extraCls = " loading";
      } else if (ov && ov.ok) {
        label = cnt > 0 ? `AlphAI +${cnt} ${News.alphaiPanelOpen ? "▴" : "▾"}` : "AlphAI 0";
        extraCls = cnt > 0 ? " hit" : " ok";
        title = cnt > 0
          ? `${cnt} offering 8-K hit(s) via AlphAI (${ov.cached ? "cached · 0 quota" : "live"}${remLabel ? ` · ${remLabel}` : ""}) — Click to ${News.alphaiPanelOpen ? "hide" : "view"} findings`
          : `No offering 8-Ks found via AlphAI (${ov.cached ? "cached · 0 quota" : "live"}${remLabel ? ` · ${remLabel}` : ""}) — Click to refresh`;
      } else if (ov && ov.rate_limited) {
        const isDaily = ov.error_kind === "daily_exhausted" || ov.error_kind === "local_daily_cap";
        label = isDaily ? `Cap (${ov.reset_utc || "00:00 UTC"})` : `429 (${ov.retry_after || 60}s)`;
        extraCls = " warn";
        title = ov.error || ov.message || "AlphAI rate limit active";
      } else if (ov && ov.error) {
        label = "AlphAI !";
        extraCls = " err";
        title = ov.error || "AlphAI enrichment error — click to retry";
      }

      const iconImg = U.el("img", {
        src: "img/alphai/alphai-icon-white.svg",
        alt: "AlphAI",
        class: "alphai-btn-icon",
        width: "12",
        height: "12",
      });

      const mainBtn = U.el("button", {
        type: "button",
        class: "bamsec-alphai-btn" + extraCls,
        disabled: News.alphaiLoading,
        title,
        onclick: (e) => {
          e.stopPropagation();
          if (ov && ov.ok && cnt > 0) {
            News.alphaiPanelOpen = !News.alphaiPanelOpen;
            News.renderBamsec();
          } else {
            News.loadAlphai(ticker, !!(ov && ov.ok));
          }
        },
      }, iconImg, U.el("span", {}, label));

      if (ov && ov.ok && cnt > 0) {
        const refBtn = U.el("button", {
          type: "button",
          class: "bamsec-alphai-refresh",
          disabled: News.alphaiLoading,
          title: `Force refresh AlphAI 8-K lookup for ${ticker} (spends 1 call)`,
          onclick: (e) => {
            e.stopPropagation();
            News.loadAlphai(ticker, true);
          },
        }, "↻");
        return U.el("span", { class: "bamsec-alphai-group" }, mainBtn, refBtn);
      }
      return mainBtn;
    },

    renderAlphaiFindingsPanel(data) {
      const cfg = (App.config && App.config.news) || {};
      const ov = News.alphaiOverlay;
      if (!cfg.alphai_enabled || !ov || !ov.ok || !News.alphaiPanelOpen) return null;
      const hits = (Array.isArray(ov.matches) && ov.matches.length)
        ? ov.matches
        : Object.values(ov.matches_by_accession || {});
      if (!hits.length) return null;

      const baseAccs = new Set((News.bamsecData && News.bamsecData.all_filings || []).map((f) => f.accession).filter(Boolean));
      const rows = hits.map((h) => {
        const inBamsec = !!(h.accession && baseAccs.has(h.accession));
        const stageTxt = h.stage ? String(h.stage).toUpperCase() : "OFFERING";
        const itemsTxt = Array.isArray(h.items) && h.items.length ? `Item ${h.items.join(", ")}` : "8-K";
        const url = h.url || h.exhibit_url || `https://www.bamsec.com/search?q=${encodeURIComponent(data.ticker || "")}`;
        return U.el("div", {
          class: "alphai-finding-row",
          title: `${h.title || "8-K Offering"}${h.summary ? ` — ${h.summary}` : ""} (${h.accession || ""}) — Click to open filing`,
          onclick: (e) => {
            e.stopPropagation();
            App.api().open_url(url);
          },
        },
          U.el("span", { class: "tag-form news" }, "8-K"),
          U.el("span", { class: "tag-form-sub offering" }, stageTxt),
          U.el("span", { class: "tag-form-sub alphai" }, itemsTxt),
          U.el("div", { class: "alphai-finding-text" },
            U.el("div", { class: "alphai-finding-title" }, h.title || `${itemsTxt} — Securities Offering`),
            h.summary ? U.el("div", { class: "alphai-finding-summary" }, h.summary) : null
          ),
          U.el("span", { class: "alphai-finding-meta" },
            h.date || "",
            !inBamsec ? U.el("span", { class: "alphai-archive-tag", title: "Found in AlphAI 8-K archive beyond BamSEC's latest preview" }, "Archive") : null
          ),
          U.el("span", { class: "bamsec-filing-link" }, "↗")
        );
      });

      const hdr = U.el("div", { class: "alphai-panel-head" },
        U.el("img", { src: "img/alphai/alphai-icon-white.svg", alt: "AlphAI", class: "alphai-btn-icon", width: "12", height: "12" }),
        U.el("span", { class: "alphai-panel-title" }, `AlphAI 8-K Offering Findings (${hits.length})`),
        U.el("span", { class: "muted", style: "font-size:10.5px;" }, ov.cached ? "cached · 0 quota" : "live · also added to Offerings & Dilution"),
        U.el("div", { class: "spacer" }),
        U.el("button", {
          type: "button",
          class: "alphai-panel-close",
          title: "Hide AlphAI findings strip",
          onclick: (e) => {
            e.stopPropagation();
            News.alphaiPanelOpen = false;
            News.renderBamsec();
          },
        }, "✕")
      );
      return U.el("div", { class: "bamsec-alphai-panel", "data-alphai-panel": "1" }, hdr, ...rows);
    },

    renderAlphaiInsiderControl(ticker) {
      const cfg = (App.config && App.config.news) || {};
      if (!cfg.alphai_insider_enabled) return null;
      const ov = News.alphaiInsiderOverlay;
      const st = (ov && ov.status) || App.alphai_status || {};
      const remLabel = st.remaining_today != null ? `${Number(st.remaining_today).toLocaleString("en-US")}/${Number(st.daily_limit || 100).toLocaleString("en-US")} left` : "";
      const cnt = (ov && ov.ok) ? (ov.event_count || (ov.events || []).length) : 0;

      let label = "Enrich Form 4";
      let extraCls = "";
      let title = `Query AlphAI scored SEC Form 4 insider filings (P/S/D) for ${ticker}${remLabel ? ` (${remLabel})` : ""}`;

      if (News.alphaiInsiderLoading) {
        label = "Form 4…";
        extraCls = " loading";
      } else if (ov && ov.ok) {
        label = cnt > 0 ? `Form 4 +${cnt} ${News.alphaiInsiderPanelOpen ? "▴" : "▾"}` : "Form 4 · 0";
        extraCls = cnt > 0 ? " hit" : " ok";
        title = cnt > 0
          ? `${cnt} scored Form 4 event(s) via AlphAI (${ov.cached ? "cached · 0 quota" : "live"}${remLabel ? ` · ${remLabel}` : ""}) — Click to ${News.alphaiInsiderPanelOpen ? "hide" : "view"} findings`
          : `No scored Form 4 events returned by AlphAI (${ov.cached ? "cached · 0 quota" : "live"}) — Unmatched BamSEC Ownership rows remain visible`;
      } else if (ov && ov.rate_limited) {
        const isDaily = ov.error_kind === "daily_exhausted" || ov.error_kind === "local_daily_cap";
        label = isDaily ? `Cap (${ov.reset_utc || "00:00 UTC"})` : `429 (${ov.retry_after || 60}s)`;
        extraCls = " warn";
        title = ov.error || ov.message || "AlphAI rate limit active";
      } else if (ov && ov.error) {
        label = "Form 4 !";
        extraCls = " err";
        title = ov.error || "AlphAI Form 4 lookup error — click to retry";
      }

      const iconImg = U.el("img", {
        src: "img/alphai/alphai-icon-white.svg",
        alt: "AlphAI",
        class: "alphai-btn-icon",
        width: "12",
        height: "12",
      });

      const mainBtn = U.el("button", {
        type: "button",
        class: "bamsec-alphai-btn bamsec-insider-btn" + extraCls,
        disabled: News.alphaiInsiderLoading,
        title,
        onclick: (e) => {
          e.stopPropagation();
          if (ov && ov.ok && cnt > 0) {
            News.alphaiInsiderPanelOpen = !News.alphaiInsiderPanelOpen;
            News.renderBamsec();
          } else {
            News.loadBamsecInsider(ticker, !!(ov && ov.ok));
          }
        },
      }, iconImg, U.el("span", {}, label));

      if (ov && ov.ok && cnt > 0) {
        const refBtn = U.el("button", {
          type: "button",
          class: "bamsec-alphai-refresh",
          disabled: News.alphaiInsiderLoading,
          title: `Force refresh AlphAI Form 4 lookup for ${ticker} (spends 1 call)`,
          onclick: (e) => {
            e.stopPropagation();
            News.loadBamsecInsider(ticker, true);
          },
        }, "↻");
        return U.el("span", { class: "bamsec-alphai-group" }, mainBtn, refBtn);
      }
      return mainBtn;
    },

    renderAlphaiInsiderFindingsPanel(data) {
      const cfg = (App.config && App.config.news) || {};
      const ov = News.alphaiInsiderOverlay;
      if (!cfg.alphai_insider_enabled || !ov || !ov.ok || !News.alphaiInsiderPanelOpen) return null;
      const events = Array.isArray(ov.events) ? ov.events : [];
      if (!events.length) return null;

      const rows = events.map((ev) => {
        const codeInfo = News.insiderCodeLabel(ev.transaction_code);
        const roleTxt = News.insiderRoleCompact(ev);
        const valTxt = ev.total_value_usd != null ? News.formatUsdCompact(ev.total_value_usd) : "";
        const ownTxt = ev.ownership_type ? ` (${ev.ownership_type})` : "";
        const sc = ev.relevance_score;
        const scTier = sc != null ? (sc >= 8 ? "high" : (sc >= 5 ? "mid" : "low")) : "low";
        const url = (ev.url && /^https?:\/\//i.test(ev.url))
          ? ev.url
          : `https://www.bamsec.com/search?q=${encodeURIComponent(data.ticker || "")}`;
        return U.el("div", {
          class: "alphai-finding-row insider-finding-row",
          title: `${ev.insider_name || "Insider"}${roleTxt ? ` · ${roleTxt}` : ""} — ${codeInfo.full}${valTxt ? ` ${valTxt}` : ""}${ownTxt} (${ev.accession || ""}) — Click to open filing`,
          onclick: (e) => {
            e.stopPropagation();
            App.api().open_url(url);
          },
        },
          U.el("span", { class: `tag-insider-code ${codeInfo.cls}` }, codeInfo.short),
          sc != null ? U.el("span", { class: `tag-insider-score ${scTier}`, title: `AlphAI relevance score ${sc}/10` }, `${sc}/10`) : null,
          U.el("div", { class: "alphai-finding-text" },
            U.el("div", { class: "alphai-finding-title" },
              ev.insider_name || ev.title || "Form 4 Insider Transaction",
              roleTxt ? U.el("span", { class: "insider-role-inline" }, ` · ${roleTxt}`) : null,
              ownTxt ? U.el("span", { class: "muted", style: "font-weight:400;" }, ownTxt) : null
            ),
            valTxt ? U.el("div", { class: "alphai-finding-summary num" }, `${valTxt}${ev.shares ? ` · ${U.big(ev.shares, 1)} sh` : ""}${ev.price_per_share ? ` @ $${Number(ev.price_per_share).toFixed(2)}` : ""}`) : null
          ),
          U.el("span", { class: "alphai-finding-meta" }, ev.date || ""),
          U.el("span", { class: "bamsec-filing-link" }, "↗")
        );
      });

      const hdr = U.el("div", { class: "alphai-panel-head" },
        U.el("img", { src: "img/alphai/alphai-icon-white.svg", alt: "AlphAI", class: "alphai-btn-icon", width: "12", height: "12" }),
        U.el("span", { class: "alphai-panel-title" }, `AlphAI Form 4 Insider Events (${events.length})`),
        U.el("span", { class: "muted", style: "font-size:10.5px;" }, ov.cached ? "cached · 0 quota" : "live · P/S/D grouped by accession"),
        U.el("div", { class: "spacer" }),
        U.el("button", {
          type: "button",
          class: "alphai-panel-close",
          title: "Hide Form 4 findings strip",
          onclick: (e) => {
            e.stopPropagation();
            News.alphaiInsiderPanelOpen = false;
            News.renderBamsec();
          },
        }, "✕")
      );
      return U.el("div", { class: "bamsec-alphai-panel bamsec-insider-panel", "data-alphai-insider-panel": "1" }, hdr, ...rows);
    },

    onConfigChanged() {
      const cfg = App.config.news || {};
      if (!cfg.alphai_insider_enabled) {
        News.alphaiInsiderOverlay = null;
        News.alphaiInsiderPanelOpen = false;
        News.insiderTradesData = null;
        News.insiderTradesItems = [];
        News.insiderTradesNextCursor = null;
        News.insiderTradesPageError = "";
      }
      if (!cfg.alphai_news_enabled) {
        News.stopAiNewsPoll();
        News.aiNewsData = null;
        News.aiNewsItems = [];
        if (News.bamsecActiveTab === "ai_news") News.bamsecActiveTab = "wire";
      } else {
        const cfgCutoff = Math.max(1, Math.min(10, Number(cfg.alphai_news_local_cutoff || 7) || 7));
        if (News.aiNewsLocalCutoff == null || News._lastCfgAiNewsCutoff !== cfgCutoff) {
          News.aiNewsLocalCutoff = cfgCutoff;
        }
        News._lastCfgAiNewsCutoff = cfgCutoff;
      }
      if (!cfg.alphai_radar_enabled) {
        News.stopRadarPoll();
        if (News.bamsecActiveTab === "radar") News.bamsecActiveTab = "wire";
      } else {
        const cfgSrc = cfg.alphai_radar_source || "screener";
        const cfgWin = cfg.alphai_radar_window === "24h" ? "24h" : "4h";
        const cfgMinZ = Number(cfg.alphai_radar_min_z || 0) || 0;
        if (!News.radarSource || News._lastCfgRadarSource !== cfgSrc) {
          News.radarSource = cfgSrc;
          News.radarData = null;
        }
        if (!News.radarWindow || News._lastCfgRadarWindow !== cfgWin) {
          News.radarWindow = cfgWin;
          News.radarData = null;
        }
        if (News.radarMinZ == null || News._lastCfgRadarMinZ !== cfgMinZ) {
          News.radarMinZ = cfgMinZ;
          News.radarData = null;
        }
        News._lastCfgRadarSource = cfgSrc;
        News._lastCfgRadarWindow = cfgWin;
        News._lastCfgRadarMinZ = cfgMinZ;
      }
      if (cfg.earnings_enabled === false) {
        News.earningsData = null;
        if (News.bamsecActiveTab === "earnings") News.bamsecActiveTab = "wire";
        News.updateEarningsTabHighlight();
      } else if (News.ticker && !News.earningsData && !News.earningsLoading) {
        News.loadEarnings(News.ticker, false);
      }
      if (cfg.bamsec_enabled === false) {
        News.bamsecData = null;
        if (News.bamsecActiveTab === "bamsec") News.bamsecActiveTab = "wire";
        News.renderBamsec();
        News.renderHead();
      } else {
        News.renderBamsec();
        News.renderHead();
        if (News.ticker && !News.bamsecData) {
          News.loadBamsec(News.ticker, false);
        }
      }
      if (News.isRadarVisible()) {
        News.renderRadar();
        News.scheduleRadarPoll();
      }
      if (News.isAiNewsVisible()) {
        News.renderAiNews();
        News.scheduleAiNewsPoll();
      }
    },

    onAlphaiStatus(st) {
      if (st && typeof st === "object") App.alphai_status = st;
      if (News.isRadarVisible()) {
        News.renderRadar();
        News.scheduleRadarPoll();
      }
      if (News.isAiNewsVisible()) {
        News.renderAiNews();
        News.scheduleAiNewsPoll();
      }
    },

    // --------------------------------------------------- AlphAI AI-Scored News
    isAiNewsEnabled() {
      const cfg = (App.config && App.config.news) || {};
      return !!cfg.alphai_news_enabled;
    },

    isAiNewsVisible() {
      return !!(
        News.isAiNewsEnabled()
        && News.bamsecActiveTab === "ai_news"
        && document.visibilityState === "visible"
      );
    },

    getAiNewsMinRelevance() {
      const cfg = (App.config && App.config.news) || {};
      const v = parseInt(cfg.alphai_news_min_relevance, 10);
      return Number.isFinite(v) ? Math.max(1, Math.min(10, v)) : 5;
    },

    getAiNewsLocalCutoff() {
      if (News.aiNewsLocalCutoff != null) return News.aiNewsLocalCutoff;
      const cfg = (App.config && App.config.news) || {};
      const v = parseInt(cfg.alphai_news_local_cutoff, 10);
      return Number.isFinite(v) ? Math.max(1, Math.min(10, v)) : 7;
    },

    stopAiNewsPoll() {
      if (News.aiNewsTimer) {
        clearTimeout(News.aiNewsTimer);
        News.aiNewsTimer = null;
      }
    },

    getAiNewsPollDelaySec() {
      const cfg = (App.config && App.config.news) || {};
      if (cfg.alphai_news_refresh === "manual") return 0;
      const st = App.alphai_status || {};
      const baseSec = Number(st.recommended_news_poll_sec ?? st.recommended_radar_poll_sec ?? 0);
      if (!baseSec || baseSec <= 0) return 0;
      const streak = Math.min(3, Math.max(0, Number(News.aiNewsEmptyStreak || 0)));
      return Math.min(300, baseSec * Math.pow(2, streak));
    },

    scheduleAiNewsPoll() {
      News.stopAiNewsPoll();
      if (!News.isAiNewsVisible()) return;
      const st = App.alphai_status || {};
      if (!st.configured || st.daily_paused) return;
      const delaySec = News.getAiNewsPollDelaySec();
      if (!delaySec || delaySec <= 0) return;
      News.aiNewsTimer = setTimeout(() => {
        if (!News.isAiNewsVisible()) return;
        News.loadAiNews({ force: true, poll: true });
      }, delaySec * 1000);
    },

    mergeAiNewsItems(existing, incoming, prepend = false) {
      const byUid = new Map();
      const ordered = [];
      const addItem = (it) => {
        if (!it || typeof it !== "object") return;
        const uid = String(it.uid || it.url || it.title || "");
        if (!uid) return;
        if (byUid.has(uid)) {
          const prev = byUid.get(uid);
          Object.assign(prev, it);
          return;
        }
        const copy = Object.assign({}, it);
        byUid.set(uid, copy);
        ordered.push(copy);
      };
      if (prepend) {
        for (const it of (incoming || [])) addItem(it);
        for (const it of (existing || [])) addItem(it);
      } else {
        for (const it of (existing || [])) addItem(it);
        for (const it of (incoming || [])) addItem(it);
      }
      return ordered.slice(0, 200);
    },

    updateAiNewsBadge() {
      if (!News.aiNewsTabBadge) return;
      const cutoff = News.getAiNewsLocalCutoff();
      const shown = (News.aiNewsItems || []).filter((it) => {
        const sc = Number(it.relevance_score ?? 0);
        return sc >= cutoff;
      }).length;
      if (shown > 0) {
        News.aiNewsTabBadge.textContent = String(shown);
        News.aiNewsTabBadge.style.display = "";
      } else {
        News.aiNewsTabBadge.style.display = "none";
      }
    },

    async loadAiNews(opts = {}) {
      if (!News.isAiNewsEnabled()) return;
      const force = !!opts.force;
      const append = !!opts.append;
      const isPoll = !!opts.poll;
      const activeBare = News.ticker ? News.normRadarSym(News.ticker) : "";
      const scope = (News.aiNewsScope === "market" || !activeBare) ? "market" : "ticker";
      const targetTicker = scope === "ticker" ? activeBare : "";
      const minRel = News.getAiNewsMinRelevance();
      const scopeKey = `${scope}|${targetTicker}|${minRel}`;

      if (News.aiNewsTickerKey !== scopeKey && !append) {
        News.aiNewsItems = [];
        News.aiNewsNextCursor = null;
        News.aiNewsEmptyStreak = 0;
        News.aiNewsTickerKey = scopeKey;
      }

      // Decouple live head polling (cursor="" -> prepend newest ingested items) from
      // older-page pagination (append: true -> fetch next older page via aiNewsNextCursor).
      const cursorToUse = append ? (News.aiNewsNextCursor || "") : "";
      const reqId = ++News.aiNewsReqId;
      News.aiNewsLoading = true;
      if (!isPoll) News.renderAiNews();

      try {
        const res = await App.api().get_alphai_news({
          ticker: targetTicker,
          min_relevance: minRel,
          sort: "ingested",
          cursor: cursorToUse,
          force: force || isPoll,
        });
        if (reqId !== News.aiNewsReqId) return;
        News.aiNewsLoading = false;
        if (res && res.status) App.alphai_status = res.status;
        News.aiNewsData = res;

        if (res && res.ok) {
          const incoming = Array.isArray(res.results) ? res.results : [];
          const prevCount = News.aiNewsItems.length;
          if (append) {
            News.aiNewsItems = News.mergeAiNewsItems(News.aiNewsItems, incoming, false);
          } else if (isPoll) {
            News.aiNewsItems = News.mergeAiNewsItems(News.aiNewsItems, incoming, true);
          } else {
            News.aiNewsItems = News.mergeAiNewsItems([], incoming, false);
          }
          // Only advance pagination cursor on initial load or explicit "Load Older Page" append;
          // live head polling never clobbers older-page pagination state.
          if (!isPoll) {
            News.aiNewsNextCursor = res.next_cursor || null;
          } else if (!News.aiNewsNextCursor && res.next_cursor) {
            News.aiNewsNextCursor = res.next_cursor;
          }
          const addedNew = isPoll ? (News.aiNewsItems.length > prevCount) : incoming.length > 0;
          News.aiNewsEmptyStreak = addedNew ? 0 : (News.aiNewsEmptyStreak + 1);

          if (targetTicker && News.aiNewsItems.length) {
            const topScore = News.aiNewsItems.reduce((mx, it) => {
              const s = Number(it.relevance_score || 0);
              return s > mx ? s : mx;
            }, 0);
            if (topScore > 0) {
              if (News.aiNewsTickerTop.has(targetTicker)) {
                News.aiNewsTickerTop.delete(targetTicker);
              }
              News.aiNewsTickerTop.set(targetTicker, { topScore, count: News.aiNewsItems.length });
              if (News.aiNewsTickerTop.size > 160) {
                const oldestKey = News.aiNewsTickerTop.keys().next().value;
                if (oldestKey) News.aiNewsTickerTop.delete(oldestKey);
              }
              News.renderHead();
            }
          }
        }
        News.updateAiNewsBadge();
        News.renderAiNews();
        News.scheduleAiNewsPoll();
      } catch (e) {
        if (reqId !== News.aiNewsReqId) return;
        News.aiNewsLoading = false;
        News.aiNewsData = { ok: false, error: String(e), results: [] };
        News.renderAiNews();
      }
    },

    formatAiNewsTime(iso) {
      if (!iso) return "";
      const ms = Date.parse(iso);
      if (!Number.isFinite(ms)) return String(iso).slice(0, 16);
      const sec = Math.floor(ms / 1000);
      return `${U.timeET(sec, false)} ET · ${U.ago(sec)}`;
    },

    renderAiNews() {
      const host = News.aiNewsView;
      if (!host) return;
      const st = App.alphai_status || {};
      const activeBare = News.ticker ? News.normRadarSym(News.ticker) : "";
      const effectiveScope = (News.aiNewsScope === "market" || !activeBare) ? "market" : "ticker";
      const minRel = News.getAiNewsMinRelevance();
      const cutoff = News.getAiNewsLocalCutoff();
      const sentFilter = News.aiNewsSentiment || "all";

      // Sticky top bar
      const scopeSeg = U.el("div", { class: "radar-seg" });
      if (activeBare) {
        scopeSeg.append(U.el("button", {
          type: "button",
          class: "radar-seg-btn" + (effectiveScope === "ticker" ? " active" : ""),
          onclick: () => {
            News.aiNewsScope = "ticker";
            News.loadAiNews({ force: false });
          },
        }, activeBare));
      }
      scopeSeg.append(U.el("button", {
        type: "button",
        class: "radar-seg-btn" + (effectiveScope === "market" ? " active" : ""),
        onclick: () => {
          News.aiNewsScope = "market";
          News.loadAiNews({ force: false });
        },
      }, "All Market"));

      const refreshBtn = U.el("button", {
        type: "button",
        class: "btn sm radar-refresh-btn",
        disabled: News.aiNewsLoading ? "disabled" : null,
        title: "Force refresh AI-scored news from AlphAI (/api/news/)",
        onclick: () => News.loadAiNews({ force: true }),
      }, News.aiNewsLoading ? "⟳ Fetching…" : "↻ Refresh");

      const row1 = U.el("div", { class: "radar-controls-row" },
        scopeSeg,
        U.el("div", { class: "spacer" }),
        refreshBtn
      );

      // Local zero-quota score cutoff pills (5+ / 7+ / 8+ / 9+)
      const scoreSeg = U.el("div", { class: "radar-seg", title: "Local relevance score filter (0 extra API calls)" });
      const cutoffs = [
        [minRel, `All (${minRel}+)`],
        [7, "7+"],
        [8, "8+"],
        [9, "9+"],
      ];
      const seenCutoffs = new Set();
      for (const [val, lbl] of cutoffs) {
        if (val < minRel || seenCutoffs.has(val)) continue;
        seenCutoffs.add(val);
        scoreSeg.append(U.el("button", {
          type: "button",
          class: "radar-seg-btn" + (cutoff === val ? " active" : ""),
          onclick: () => {
            News.aiNewsLocalCutoff = val;
            News.updateAiNewsBadge();
            News.renderAiNews();
          },
        }, lbl));
      }

      const sentSeg = U.el("div", { class: "radar-seg", title: "Filter by AI impact sentiment (0 extra API calls)" });
      for (const [val, lbl] of [["all", "All"], ["positive", "Pos"], ["negative", "Neg"], ["neutral", "Neut"]]) {
        sentSeg.append(U.el("button", {
          type: "button",
          class: "radar-seg-btn" + (sentFilter === val ? " active" : ""),
          onclick: () => {
            News.aiNewsSentiment = val;
            News.renderAiNews();
          },
        }, lbl));
      }

      const row2 = U.el("div", { class: "radar-controls-row" },
        scoreSeg,
        U.el("div", { class: "spacer" }),
        sentSeg
      );

      const d = News.aiNewsData;
      const pollDelay = News.getAiNewsPollDelaySec();
      const pollPill = pollDelay > 0
        ? U.el("span", { class: "radar-meta-pill" },
          News.aiNewsEmptyStreak > 0 ? `Backoff ${Math.round(pollDelay / 60)}m` : `Auto ${pollDelay >= 60 ? `${Math.round(pollDelay / 60)}m` : `${pollDelay}s`}`)
        : U.el("span", { class: "radar-meta-pill" }, "Manual (0 bg calls)");
      const cachePill = d && d.ok
        ? U.el("span", { class: "radar-meta-pill" + (d.cached ? "" : " live") }, d.cached ? "Cached 60s" : "Live")
        : null;
      const quotaTxt = st.daily_limit
        ? `${Number(st.remaining_today ?? st.daily_limit).toLocaleString("en-US")}/${Number(st.daily_limit).toLocaleString("en-US")}`
        : "";
      const metaBar = U.el("div", { class: "radar-meta-bar ai-news-meta-bar" },
        cachePill,
        pollPill,
        U.el("div", { class: "spacer" }),
        quotaTxt ? U.el("span", { class: "radar-meta-pill", title: `Shared AlphAI quota (resets ${st.reset_utc || "00:00 UTC"})` }, quotaTxt) : null
      );

      const stickyTop = U.el("div", { class: "radar-sticky-top ai-news-sticky-top", id: "ai-news-sticky-top" },
        row1,
        row2,
        metaBar
      );

      // Scrollable body
      const scrollBody = U.el("div", { class: "radar-scroll-body ai-news-scroll-body" });

      if (!st.configured) {
        scrollBody.append(U.el("div", { class: "radar-notice" },
          U.el("div", { class: "radar-notice-title" }, "🔑 AlphAI API Key Required"),
          U.el("div", { class: "radar-notice-msg" }, "Enter your personal AlphAI API key in Settings → News (saved locally to keys.toml) to load AI-scored headlines with 1–10 relevance ratings and per-ticker impact summaries."),
          U.el("div", { style: "margin-top:6px;" },
            U.el("button", {
              type: "button",
              class: "btn sm primary",
              onclick: () => window.Settings && Settings.open("news"),
            }, "Open Settings → News")
          )
        ));
      } else if (d && !d.ok && !News.aiNewsItems.length) {
        scrollBody.append(U.el("div", { class: "radar-notice " + (d.rate_limited ? "warn" : "err") },
          U.el("div", { class: "radar-notice-title" }, d.rate_limited ? "⏳ AlphAI Rate Limit Active" : "⚠️ Unable to Load AI News"),
          U.el("div", { class: "radar-notice-msg" }, d.error || d.message || "Request failed."),
          U.el("div", { style: "margin-top:6px;" },
            U.el("button", {
              type: "button",
              class: "btn sm",
              onclick: () => News.loadAiNews({ force: true }),
            }, "↻ Retry")
          )
        ));
      } else if (News.aiNewsLoading && !News.aiNewsItems.length) {
        scrollBody.append(U.el("div", { class: "empty" }, `Loading AlphAI AI-scored news${effectiveScope === "ticker" ? ` for ${activeBare}` : ""}…`));
      } else if (!d && !News.aiNewsItems.length) {
        scrollBody.append(U.el("div", { class: "radar-notice" },
          U.el("div", { class: "radar-notice-title" }, `✦ AlphAI AI-Scored News${effectiveScope === "ticker" ? ` (${activeBare})` : ""}`),
          U.el("div", { class: "radar-notice-msg" }, `On-demand Free-tier protection: click Fetch below to query /api/news/?min_relevance=${minRel} (cached 60s; switching 7+/8+/9+ filters locally costs 0 extra calls).`),
          U.el("div", { style: "margin-top:6px;" },
            U.el("button", {
              type: "button",
              class: "btn sm primary",
              onclick: () => News.loadAiNews({ force: false }),
            }, `✦ Fetch AI News${effectiveScope === "ticker" ? ` (${activeBare})` : ""}`)
          )
        ));
      } else {
        const filtered = (News.aiNewsItems || []).filter((it) => {
          const sc = Number(it.relevance_score ?? 0);
          if (sc < cutoff) return false;
          if (sentFilter !== "all") {
            const s = (it.sentiment || "").toLowerCase();
            if (sentFilter === "neutral") {
              if (s !== "neutral" && s !== "mixed" && s !== "") return false;
            } else if (s !== sentFilter) {
              return false;
            }
          }
          return true;
        });

        const summaryStrip = U.el("div", { class: "radar-summary-strip" },
          U.el("span", {}, `Showing `, U.el("strong", {}, String(filtered.length)), ` of ${News.aiNewsItems.length} fetched (cutoff ${cutoff}+)`),
          d && !d.ok ? U.el("span", { class: "ainews-warn-inline" }, ` · ${d.error || "Last refresh failed"}`) : null
        );
        scrollBody.append(summaryStrip);

        if (!filtered.length) {
          scrollBody.append(U.el("div", { class: "radar-notice" },
            U.el("div", { class: "radar-notice-title" }, `No articles scored ${cutoff}+${sentFilter !== "all" ? ` (${sentFilter})` : ""}`),
            U.el("div", { class: "radar-notice-msg" }, News.aiNewsItems.length
              ? `${News.aiNewsItems.length} lower-scoring articles are cached locally — switch to All (${minRel}+) above at 0 API cost.`
              : `No AlphAI articles met min_relevance=${minRel} for ${effectiveScope === "ticker" ? activeBare : "the market"}.`),
            News.aiNewsItems.length && cutoff > minRel ? U.el("div", { style: "margin-top:6px;" }, U.el("button", {
              type: "button",
              class: "btn sm",
              onclick: () => {
                News.aiNewsLocalCutoff = minRel;
                News.aiNewsSentiment = "all";
                News.updateAiNewsBadge();
                News.renderAiNews();
              },
            }, `Show All (${minRel}+)`)) : null
          ));
        } else {
          for (const it of filtered) {
            const sc = it.relevance_score != null ? Number(it.relevance_score) : null;
            const scTier = sc != null ? (sc >= 8 ? "high" : (sc >= 7 ? "mid" : "low")) : "low";
            const scoreBadge = U.el("span", {
              class: `ainews-score ${scTier}`,
              title: `AlphAI relevance score: ${sc != null ? `${sc}/10` : "N/A"}`,
            }, sc != null ? `${sc}/10` : "—");

            const sentVal = (it.sentiment || "").toLowerCase();
            let sentBadge = null;
            if (sentVal === "positive") {
              sentBadge = U.el("span", { class: "ainews-sent pos" }, "▲ Pos");
            } else if (sentVal === "negative") {
              sentBadge = U.el("span", { class: "ainews-sent neg" }, "▼ Neg");
            } else if (sentVal === "mixed") {
              sentBadge = U.el("span", { class: "ainews-sent mix" }, "● Mixed");
            } else if (sentVal === "neutral") {
              sentBadge = U.el("span", { class: "ainews-sent neut" }, "● Neutral");
            }

            const confBadge = (it.confidence != null && Number.isFinite(Number(it.confidence)))
              ? U.el("span", { class: "ainews-conf", title: "AI impact confidence" }, `${Math.round(Number(it.confidence) * 100)}% conf`)
              : null;

            const catBadge = it.category
              ? U.el("span", { class: "ainews-cat" }, it.category)
              : null;

            const validUrl = (it.url && /^https?:\/\//i.test(it.url)) ? it.url : "";
            const titleEl = validUrl
              ? U.el("button", {
                type: "button",
                class: "ainews-title link",
                title: `Open source article (${it.source || it.source_domain || "external"})`,
                onclick: () => App.api().open_url(validUrl),
              }, it.title, " ↗")
              : U.el("div", { class: "ainews-title" }, it.title);

            const metaLine = U.el("div", { class: "ainews-meta" },
              it.source ? U.el("span", { class: "ainews-source" }, it.source) : null,
              it.published_at ? U.el("span", {}, News.formatAiNewsTime(it.published_at)) : null
            );

            const summaryBox = it.summary
              ? U.el("div", { class: "ainews-summary" },
                U.el("span", { class: "ainews-summary-label" }, it.ticker ? `${it.ticker} AI Impact:` : "AI Summary:"),
                " ",
                it.summary
              )
              : null;

            let tickerRow = null;
            if (Array.isArray(it.mentioned_tickers) && it.mentioned_tickers.length) {
              const chips = it.mentioned_tickers.slice(0, 6).map((tk) => U.el("button", {
                type: "button",
                class: "ainews-tk-chip" + (tk === activeBare ? " active" : ""),
                title: `Inspect ${tk}`,
                onclick: () => News.selectCustomSymbol(tk),
              }, tk));
              tickerRow = U.el("div", { class: "ainews-tickers" }, ...chips);
            }

            scrollBody.append(U.el("article", { class: "ainews-card" },
              U.el("div", { class: "ainews-card-head" }, scoreBadge, sentBadge, confBadge, catBadge),
              titleEl,
              summaryBox,
              U.el("div", { class: "ainews-foot" }, metaLine, tickerRow)
            ));
          }
        }

        if (News.aiNewsNextCursor) {
          scrollBody.append(U.el("div", { class: "ainews-more-wrap" },
            U.el("button", {
              type: "button",
              class: "btn sm",
              disabled: News.aiNewsLoading ? "disabled" : null,
              onclick: () => News.loadAiNews({ append: true }),
            }, News.aiNewsLoading ? "Loading more…" : "Load Older Page")
          ));
        }
      }

      const prevScroll = host.querySelector(".ai-news-scroll-body");
      const savedScrollTop = prevScroll ? prevScroll.scrollTop : 0;
      host.replaceChildren(stickyTop, scrollBody);
      if (savedScrollTop > 0) scrollBody.scrollTop = savedScrollTop;
    },

    isRadarEnabled() {
      return !!(App.config && App.config.news && App.config.news.alphai_radar_enabled);
    },

    isRadarVisible() {
      return News.isRadarEnabled() && News.bamsecActiveTab === "radar";
    },

    normRadarSym(sym) {
      return String(sym || "").split(":").pop().trim().toUpperCase().replace(/\./g, "-");
    },

    getRadarWindow() {
      const cfg = (App.config && App.config.news) || {};
      return News.radarWindow || (cfg.alphai_radar_window === "24h" ? "24h" : "4h");
    },

    cacheRadarRow(sym, row, asOf, win, quiet = false) {
      const bare = News.normRadarSym(sym);
      if (!bare) return;
      const w = win === "24h" ? "24h" : "4h";
      const key = `${bare}|${w}`;
      if (News.radarTickerMap.has(key)) News.radarTickerMap.delete(key);
      News.radarTickerMap.set(key, {
        row: row || null,
        window: w,
        as_of: asOf || "",
        quiet: !!quiet,
        fetchedAt: Date.now(),
      });
      while (News.radarTickerMap.size > 160) {
        const oldest = News.radarTickerMap.keys().next().value;
        if (oldest === undefined) break;
        News.radarTickerMap.delete(oldest);
      }
    },

    getCachedRadarTicker(sym, win) {
      const bare = News.normRadarSym(sym);
      if (!bare) return null;
      const w = win === "24h" ? "24h" : "4h";
      const key = `${bare}|${w}`;
      const hit = News.radarTickerMap.get(key);
      if (hit) return hit;
      // Fallback: warm from currently loaded Radar snapshot if same window
      const d = News.radarData;
      if (d && d.ok && (d.window || "4h") === w && Array.isArray(d.results)) {
        const rHit = d.results.find((r) => r && News.normRadarSym(r.ticker) === bare);
        if (rHit) {
          News.cacheRadarRow(bare, rHit, d.as_of, w, false);
          return News.radarTickerMap.get(key);
        }
      }
      return null;
    },

    async loadFocusedTickerRadar(ticker, force = false) {
      if (!News.isRadarEnabled() || !ticker) return;
      const st = App.alphai_status || {};
      if (!st.configured) return;
      if (!force && (st.daily_paused || Number(st.burst_cooldown_sec || 0) > 0)) return;
      const bare = News.normRadarSym(ticker);
      if (!bare) return;
      const win = News.getRadarWindow();
      const key = `${bare}|${win}`;
      if (!force && News.radarTickerMap.has(key)) {
        if (News.normRadarSym(News.ticker) === bare) News.renderHead();
        return;
      }
      const reqId = ++News.radarTickerReqId;
      News.radarTickerLoading = key;
      if (News.normRadarSym(News.ticker) === bare) News.renderHead();
      try {
        const res = await App.api().get_alphai_radar({
          scope: "market",
          window: win,
          market: "us_equity",
          ticker: bare,
          limit: 1,
          force: !!force,
        });
        if (res && res.status) App.alphai_status = res.status;
        if (res && res.ok) {
          const rows = Array.isArray(res.results) ? res.results : [];
          const hit = rows.find((r) => r && News.normRadarSym(r.ticker) === bare) || rows[0] || null;
          News.cacheRadarRow(bare, hit, res.as_of || "", res.window || win, !hit);
        }
      } catch (err) {
        console.warn("Focused-ticker AlphAI Radar lookup failed:", err);
      } finally {
        if (reqId === News.radarTickerReqId) {
          News.radarTickerLoading = null;
          if (News.normRadarSym(News.ticker) === bare) News.renderHead();
        }
      }
    },

    stopRadarPoll() {
      if (News.radarTimer) {
        clearTimeout(News.radarTimer);
        News.radarTimer = null;
      }
    },

    getRadarAutoPollSec() {
      const cfg = (App.config && App.config.news) || {};
      if (!cfg.alphai_radar_enabled) return 0;
      if (cfg.alphai_radar_refresh === "manual") return 0;
      const st = (News.radarData && News.radarData.status) || App.alphai_status || {};
      if (st.daily_paused || Number(st.burst_cooldown_sec || 0) > 0) return 0;
      const rec = Number(
        (News.radarData && News.radarData.recommended_poll_sec != null)
          ? News.radarData.recommended_poll_sec
          : (st.recommended_radar_poll_sec || 0)
      );
      return Number.isFinite(rec) && rec > 0 ? rec : 0;
    },

    scheduleRadarPoll() {
      News.stopRadarPoll();
      if (!News.isRadarVisible()) return;
      if (document.visibilityState && document.visibilityState !== "visible") return;
      const sec = News.getRadarAutoPollSec();
      if (sec <= 0) return;
      News.radarTimer = setTimeout(() => {
        if (News.isRadarVisible() && (!document.visibilityState || document.visibilityState === "visible")) {
          News.loadRadar(true);
        }
      }, sec * 1000);
    },

    collectRadarQuery() {
      const cfg = (App.config && App.config.news) || {};
      const source = News.radarSource || cfg.alphai_radar_source || "screener";
      const win = News.radarWindow || (cfg.alphai_radar_window === "24h" ? "24h" : "4h");
      const sent = News.radarSentiment || "all";
      const minZ = Number(News.radarMinZ != null ? News.radarMinZ : (cfg.alphai_radar_min_z || 0)) || 0;

      if (source === "alphai_watchlist") {
        return { source, scope: "watchlist", window: win, market: "all", tickers: [], sentiment: sent, min_z: minZ > 0 ? minZ : null, limit: 50 };
      }
      if (source === "market") {
        return { source, scope: "market", window: win, market: "us_equity", tickers: [], sentiment: sent, min_z: minZ > 0 ? minZ : null, limit: 50 };
      }

      let syms = [];
      if (source === "screener") {
        const rows = (window.Screener && Screener.data && Array.isArray(Screener.data.rows)) ? Screener.data.rows : [];
        syms = rows.map((r) => String((r && (r.symbol || r.ticker)) || "").split(":").pop().trim().toUpperCase()).filter(Boolean);
      } else if (source === "watchlist") {
        const activeId = (U.$("#watchlist-select") && U.$("#watchlist-select").value) || (App.config && App.config.watchlist && App.config.watchlist.active_id) || "";
        const lists = Array.isArray(App.watchlists) ? App.watchlists : [];
        const match = lists.find((w) => w && String(w.id) === String(activeId)) || lists[0];
        if (match && Array.isArray(match.symbols) && match.symbols.length) {
          syms = match.symbols.map((s) => String(s || "").split(":").pop().trim().toUpperCase()).filter(Boolean);
        }
        if (!syms.length && Array.isArray(cfg.custom_symbols)) {
          syms = cfg.custom_symbols.map((s) => String(s || "").split(":").pop().trim().toUpperCase()).filter(Boolean);
        }
      }

      const unique = Array.from(new Set(syms));
      return { source, scope: "market", window: win, market: "us_equity", tickers: unique, sentiment: sent, min_z: minZ > 0 ? minZ : null, limit: 50 };
    },

    async loadRadar(force = false) {
      if (!News.isRadarEnabled()) return;
      const q = News.collectRadarQuery();

      // If Screener or Watchlist source has 0 local symbols, show helpful empty state without spending API quota
      if ((q.source === "screener" || q.source === "watchlist") && !q.tickers.length) {
        News.stopRadarPoll();
        News.radarLoading = false;
        News.radarData = {
          ok: true,
          empty_source: q.source,
          results: [],
          total: 0,
          window: q.window,
          scope: q.scope,
          status: App.alphai_status || {},
        };
        News.updateRadarBadge();
        News.renderRadar();
        return;
      }

      const reqId = ++News.radarReqId;
      News.radarLoading = true;
      News.renderRadar();
      try {
        const res = await App.api().get_alphai_radar({
          scope: q.scope,
          window: q.window,
          market: q.market,
          tickers: q.tickers,
          sentiment: q.sentiment,
          min_z: q.min_z,
          sort: "score",
          order: "desc",
          limit: q.limit,
          force: !!force,
        });
        if (reqId !== News.radarReqId) return;
        News.radarData = res || { ok: false, error: "Empty response from Radar endpoint", results: [] };
        if (res && res.status) App.alphai_status = res.status;
        if (res && res.ok) {
          const resWin = res.window || q.window;
          const seenSyms = new Set();
          for (const row of (Array.isArray(res.results) ? res.results : [])) {
            if (row && row.ticker) {
              seenSyms.add(News.normRadarSym(row.ticker));
              News.cacheRadarRow(row.ticker, row, res.as_of || "", resWin, false);
            }
          }
          const quietList = (res.watchlist_coverage && Array.isArray(res.watchlist_coverage.no_recent_news))
            ? res.watchlist_coverage.no_recent_news
            : [];
          for (const sym of quietList) {
            const norm = News.normRadarSym(sym);
            if (norm && !seenSyms.has(norm)) {
              News.cacheRadarRow(norm, null, res.as_of || "", resWin, true);
            }
          }
        }
      } catch (err) {
        if (reqId !== News.radarReqId) return;
        News.radarData = { ok: false, error_kind: "network", error: String(err), results: [] };
      } finally {
        if (reqId === News.radarReqId) {
          News.radarLoading = false;
          News.updateRadarBadge();
          if (News.ticker) News.renderHead();
          if (News.isRadarVisible()) {
            News.renderRadar();
            News.scheduleRadarPoll();
          }
        }
      }
    },

    updateRadarBadge() {
      if (!News.radarTabBadge) return;
      const d = News.radarData;
      if (!News.isRadarEnabled() || !d || !d.ok || !Array.isArray(d.results)) {
        News.radarTabBadge.style.display = "none";
        return;
      }
      const elevated = (d.summary && d.summary.elevated_tickers != null)
        ? Number(d.summary.elevated_tickers)
        : d.results.filter((r) => r && r.news_z != null && Number(r.news_z) >= 1.5).length;
      const count = elevated > 0 ? elevated : d.results.length;
      if (count > 0) {
        News.radarTabBadge.textContent = String(count);
        News.radarTabBadge.style.display = "";
        News.radarTabBadge.classList.toggle("hot", elevated > 0);
      } else {
        News.radarTabBadge.style.display = "none";
      }
    },

    formatRadarAsOf(isoStr) {
      if (!isoStr) return "";
      const ts = Date.parse(isoStr);
      if (!Number.isFinite(ts)) return String(isoStr).slice(0, 19).replace("T", " ");
      try {
        return U.timeET(ts / 1000, false) + " ET";
      } catch (e) {
        return new Date(ts).toISOString().slice(11, 16) + " UTC";
      }
    },

    todayLocalISO() {
      const d = new Date();
      const pad = (n) => String(n).padStart(2, "0");
      return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
    },

    filterRadarRowsByDate(rows) {
      const fromStr = (News.radarDateFrom || "").trim();
      const toStr = (News.radarDateTo || "").trim();
      if (!fromStr && !toStr) return rows;
      let fromMs = fromStr ? Date.parse(`${fromStr}T00:00:00`) : -Infinity;
      let toMs = toStr ? Date.parse(`${toStr}T23:59:59.999`) : Infinity;
      if (Number.isFinite(fromMs) && Number.isFinite(toMs) && fromMs > toMs) {
        const swappedFrom = Date.parse(`${toStr}T00:00:00`);
        const swappedTo = Date.parse(`${fromStr}T23:59:59.999`);
        fromMs = swappedFrom;
        toMs = swappedTo;
      }
      const out = [];
      for (const row of rows) {
        const evList = Array.isArray(row.evidence) ? row.evidence : [];
        if (!evList.length) continue;
        const matchedEv = evList.filter((ev) => {
          const ms = ev && ev.time_published ? Date.parse(ev.time_published) : NaN;
          if (!Number.isFinite(ms)) return false;
          return ms >= fromMs && ms <= toMs;
        });
        if (matchedEv.length) {
          out.push(Object.assign({}, row, { evidence: matchedEv }));
        }
      }
      return out;
    },

    renderRadar() {
      const host = News.radarView;
      if (!host) return;
      const prevScroll = host.querySelector(".radar-scroll-body") ? host.querySelector(".radar-scroll-body").scrollTop : 0;
      const cfg = (App.config && App.config.news) || {};
      const source = News.radarSource || cfg.alphai_radar_source || "screener";
      const win = News.radarWindow || (cfg.alphai_radar_window === "24h" ? "24h" : "4h");
      const sent = News.radarSentiment || "all";
      const minZ = Number(News.radarMinZ != null ? News.radarMinZ : (cfg.alphai_radar_min_z || 0)) || 0;
      const d = News.radarData;
      const st = (d && d.status) || App.alphai_status || {};

      // Row 1: Source switcher + Refresh button
      const sourceDefs = [
        ["screener", "Screener", "Batch active Screener tickers in 1 call (scope=market&tickers=...)"],
        ["watchlist", "Watchlist", "Batch active NewsAlerts Watchlist / Custom Chips in 1 call"],
        ["alphai_watchlist", "AlphAI List", "Read your saved watchlist managed on alphai.io/radar (scope=watchlist)"],
        ["market", "US Market", "Scan all US equities on AlphAI (scope=market&market=us_equity)"],
      ];
      const sourceBar = U.el("div", { class: "radar-seg", role: "group", "aria-label": "Radar source" },
        ...sourceDefs.map(([val, lbl, tip]) => U.el("button", {
          type: "button",
          class: "radar-seg-btn" + (source === val ? " active" : ""),
          title: tip,
          onclick: () => {
            if (News.radarSource === val) return;
            News.radarSource = val;
            News.loadRadar(false);
          },
        }, lbl))
      );

      const winBar = U.el("div", { class: "radar-seg", role: "group", "aria-label": "Radar window" },
        ...[["4h", "4h"], ["24h", "24h"]].map(([val, lbl]) => U.el("button", {
          type: "button",
          class: "radar-seg-btn" + (win === val ? " active" : ""),
          title: `Lookback window: ${lbl} ending at as_of`,
          onclick: () => {
            if (News.radarWindow === val) return;
            News.radarWindow = val;
            News.loadRadar(false);
          },
        }, lbl))
      );

      // Min Z activity filter level (passed directly to AlphAI /api/signals/snapshot/?min_z=...)
      const minZSel = U.el("select", {
        class: "radar-minz-select",
        id: "radar-min-z",
        title: "Minimum news_z activity level (passed to AlphAI /api/signals/snapshot/?min_z=...)",
        "aria-label": "Minimum z-score filter",
        onchange: () => {
          const next = parseFloat(minZSel.value);
          News.radarMinZ = Number.isFinite(next) && next > 0 ? next : 0;
          News.loadRadar(false);
        },
      },
        U.el("option", { value: "0" }, "z: Any"),
        U.el("option", { value: "1.5" }, "z ≥ 1.5"),
        U.el("option", { value: "2" }, "z ≥ 2.0"),
        U.el("option", { value: "3" }, "z ≥ 3.0"),
        U.el("option", { value: "4" }, "z ≥ 4.0")
      );
      minZSel.value = ["0", "1.5", "2", "3", "4"].includes(String(minZ)) ? String(minZ) : "0";

      const hasDateFilter = !!(News.radarDateFrom || News.radarDateTo);
      const datesToggleBtn = U.el("button", {
        type: "button",
        class: "radar-seg-btn radar-dates-btn" + ((News.radarDatesOpen || hasDateFilter) ? " active" : ""),
        id: "radar-dates-toggle",
        title: "Filter snapshot evidence by custom calendar From/To dates (with Today/Now quick buttons)",
        onclick: () => {
          News.radarDatesOpen = !News.radarDatesOpen;
          News.renderRadar();
        },
      }, hasDateFilter ? "📅 Dates ●" : "📅 Dates");

      const sentBar = U.el("div", { class: "radar-seg", role: "group", "aria-label": "Radar tone filter" },
        ...[["all", "All"], ["positive", "Pos"], ["negative", "Neg"], ["mixed", "Mixed"]].map(([val, lbl]) => U.el("button", {
          type: "button",
          class: "radar-seg-btn" + (sent === val ? " active" : ""),
          title: `Filter Radar by tone: ${lbl}`,
          onclick: () => {
            if (News.radarSentiment === val) return;
            News.radarSentiment = val;
            News.loadRadar(false);
          },
        }, lbl))
      );

      const refreshBtn = U.el("button", {
        type: "button",
        class: "btn sm radar-refresh-btn",
        id: "btn-radar-refresh",
        disabled: !!News.radarLoading,
        title: "Refresh AlphAI Radar snapshot (spends 1 shared AlphAI API call)",
        onclick: () => News.loadRadar(true),
      }, News.radarLoading ? "Syncing…" : "↻ Refresh");

      // Custom calendar From / To date bar with Today/Now quick buttons in both
      let dateBar = null;
      if (News.radarDatesOpen || hasDateFilter) {
        const fromInput = U.el("input", {
          type: "date",
          id: "radar-date-from",
          class: "radar-date-input",
          value: News.radarDateFrom || "",
          title: "Filter evidence headlines published on or after this date",
          onchange: () => {
            News.radarDateFrom = fromInput.value || "";
            News.renderRadar();
          },
        });
        const fromNowBtn = U.el("button", {
          type: "button",
          class: "radar-now-btn",
          id: "radar-date-from-now",
          title: "Set From date to Today (Now)",
          onclick: () => {
            News.radarDateFrom = News.todayLocalISO();
            News.renderRadar();
          },
        }, "Today");

        const toInput = U.el("input", {
          type: "date",
          id: "radar-date-to",
          class: "radar-date-input",
          value: News.radarDateTo || "",
          title: "Filter evidence headlines published on or before this date",
          onchange: () => {
            News.radarDateTo = toInput.value || "";
            News.renderRadar();
          },
        });
        const toNowBtn = U.el("button", {
          type: "button",
          class: "radar-now-btn",
          id: "radar-date-to-now",
          title: "Set To date to Today (Now)",
          onclick: () => {
            News.radarDateTo = News.todayLocalISO();
            News.renderRadar();
          },
        }, "Today");

        const clearDateBtn = U.el("button", {
          type: "button",
          class: "radar-now-btn clear",
          id: "radar-date-clear",
          title: "Clear custom date filter",
          onclick: () => {
            News.radarDateFrom = "";
            News.radarDateTo = "";
            News.radarDatesOpen = false;
            News.renderRadar();
          },
        }, "✕");

        dateBar = U.el("div", { class: "radar-date-bar", id: "radar-date-bar" },
          U.el("label", { class: "radar-date-field" }, U.el("span", {}, "From"), fromInput, fromNowBtn),
          U.el("label", { class: "radar-date-field" }, U.el("span", {}, "To"), toInput, toNowBtn),
          clearDateBtn
        );
      }

      const controls = U.el("div", { class: "radar-controls" },
        U.el("div", { class: "radar-controls-row" }, sourceBar, refreshBtn),
        U.el("div", { class: "radar-controls-row" },
          U.el("div", { class: "radar-filter-cluster" }, winBar, minZSel, datesToggleBtn),
          sentBar
        ),
        dateBar
      );

      // Meta / Freshness / Quota telemetry bar
      const metaItems = [];
      if (d && d.ok && d.as_of) {
        metaItems.push(U.el("span", {
          class: "radar-meta-pill",
          title: `Snapshot cutoff (as_of): ${d.as_of}`,
        }, `as_of ${News.formatRadarAsOf(d.as_of)}`));
      }
      const delaySec = (d && d.ok && d.delay_seconds != null) ? Number(d.delay_seconds) : null;
      if (delaySec != null) {
        const delayLbl = delaySec <= 0 ? "Live" : `${Math.round(delaySec / 60)}m delay`;
        metaItems.push(U.el("span", {
          class: "radar-meta-pill" + (delaySec <= 0 ? " live" : ""),
          title: `Tier snapshot delay: ${delaySec}s`,
        }, delayLbl));
      }
      const pollSec = News.getRadarAutoPollSec();
      const pollLbl = cfg.alphai_radar_refresh === "manual"
        ? "Manual"
        : (pollSec >= 300 ? "Auto 5m" : (pollSec > 0 ? "Auto 1m" : "Manual (Free)"));
      metaItems.push(U.el("span", {
        class: "radar-meta-pill",
        title: pollSec > 0
          ? `Auto-refreshing every ${pollSec}s only while Radar tab is open & visible`
          : "Manual refresh only (click Refresh to fetch latest snapshot)",
      }, pollLbl));
      if (source === "alphai_watchlist") {
        metaItems.push(U.el("button", {
          type: "button",
          class: "radar-manage-link",
          id: "btn-manage-alphai-list",
          title: "Your saved AlphAI Watchlist (scope=watchlist) is managed on alphai.io/radar — click to open",
          onclick: () => App.api().open_url("https://alphai.io/radar"),
        }, "Manage AlphAI List ↗"));
      }
      if (st.remaining_today != null && st.daily_limit != null) {
        metaItems.push(U.el("span", {
          class: "radar-meta-pill muted",
          style: "margin-left:auto;",
          title: `Shared AlphAI daily quota (8-K + Radar) · Resets ${st.reset_utc || "00:00 UTC"}`,
        }, `${Number(st.remaining_today).toLocaleString("en-US")}/${Number(st.daily_limit).toLocaleString("en-US")}`));
      }
      const metaBar = U.el("div", { class: "radar-meta-bar" }, ...metaItems);

      const stickyTop = U.el("div", { class: "radar-sticky-top", id: "radar-sticky-top" }, controls, metaBar);
      const scrollParts = [];

      // Loading initial state
      if (News.radarLoading && (!d || !d.results || !d.results.length)) {
        scrollParts.push(U.el("div", { class: "empty" },
          U.el("div", { class: "big" }, "📡"),
          "Fetching AlphAI News-Activity Radar snapshot…"
        ));
        host.replaceChildren(stickyTop, U.el("div", { class: "radar-scroll-body" }, ...scrollParts));
        return;
      }

      // Error / Quota / Auth states
      if (d && !d.ok) {
        const isMissingKey = d.error_kind === "missing_key" || d.error_kind === "auth";
        const isRate = !!d.rate_limited;
        const actionBtn = isMissingKey
          ? U.el("button", {
              type: "button",
              class: "btn sm primary",
              style: "margin-top:10px;",
              onclick: () => Settings.open("news"),
            }, "⚙️ Configure AlphAI Key")
          : U.el("button", {
              type: "button",
              class: "btn sm",
              style: "margin-top:10px;",
              onclick: () => News.loadRadar(true),
            }, "↻ Try Again");
        scrollParts.push(U.el("div", { class: "radar-notice" + (isRate ? " warn" : " err") },
          U.el("div", { class: "radar-notice-title" },
            isMissingKey ? "🔑 AlphAI API Key Required"
              : (isRate ? "⏳ AlphAI Rate Limit / Quota Guard" : "⚠️ Radar Snapshot Unavailable")
          ),
          U.el("div", { class: "radar-notice-msg" }, d.error || d.message || "Unable to load Radar snapshot."),
          actionBtn
        ));
        host.replaceChildren(stickyTop, U.el("div", { class: "radar-scroll-body" }, ...scrollParts));
        return;
      }

      // Empty local source (Screener or Watchlist has 0 symbols loaded)
      if (d && d.empty_source) {
        const srcName = d.empty_source === "screener" ? "Active Screener" : "Active Watchlist";
        scrollParts.push(U.el("div", { class: "radar-notice" },
          U.el("div", { class: "radar-notice-title" }, `📡 ${srcName} has no tickers yet`),
          U.el("div", { class: "radar-notice-msg" },
            "Wait for Screener results, add symbols to your Watchlist / custom chips, or switch to US Market scan."
          ),
          U.el("button", {
            type: "button",
            class: "btn sm primary",
            style: "margin-top:10px;",
            onclick: () => {
              News.radarSource = "market";
              News.loadRadar(false);
            },
          }, "Scan US Market")
        ));
        host.replaceChildren(stickyTop, U.el("div", { class: "radar-scroll-body" }, ...scrollParts));
        return;
      }

      // Initial idle prompt before first fetch (should auto-fetch on tab open, fallback safeguard)
      if (!d) {
        scrollParts.push(U.el("div", { class: "empty" },
          U.el("div", { class: "big" }, "📡"),
          "Click Refresh to load the latest AlphAI Radar snapshot."
        ));
        host.replaceChildren(stickyTop, U.el("div", { class: "radar-scroll-body" }, ...scrollParts));
        return;
      }

      const rawRows = Array.isArray(d.results) ? d.results : [];
      const rows = News.filterRadarRowsByDate(rawRows);
      if (d.summary) {
        const sum = d.summary;
        const sumTip = (d.filtered_view && sum.market_active_tickers != null)
          ? `Filtered view (${rawRows.length} matched) · Market-wide (${win}): ${sum.market_active_tickers} active, ${sum.market_elevated_tickers ?? 0} elevated`
          : `Snapshot summary (${win})`;
        scrollParts.push(U.el("div", { class: "radar-summary-strip", title: sumTip },
          U.el("span", {}, `Active: ${sum.active_tickers ?? rawRows.length}`),
          U.el("span", { class: "sep" }, "·"),
          U.el("span", { class: "elev" }, `Elevated: ${sum.elevated_tickers ?? 0}`),
          U.el("span", { class: "sep" }, "·"),
          U.el("span", { class: "spike" }, `Spikes: ${sum.verified_candidates ?? 0}`),
          hasDateFilter ? U.el("span", { class: "sep" }, "·") : null,
          hasDateFilter ? U.el("span", { class: "radar-date-match" }, `Shown: ${rows.length}`) : null,
          d.cached ? U.el("span", { class: "radar-cached-tag" }, "cached") : null
        ));
      }

      if (!rows.length) {
        if (source === "alphai_watchlist" && !hasDateFilter) {
          scrollParts.push(U.el("div", { class: "radar-notice" },
            U.el("div", { class: "radar-notice-title" }, "📡 No active tickers in your saved AlphAI List"),
            U.el("div", { class: "radar-notice-msg" },
              "AlphAI List reads the watchlist saved on your alphai.io account (scope=watchlist). Add tickers on alphai.io/radar or switch to Watchlist / Screener to scan your NewsAlerts symbols."
            ),
            U.el("button", {
              type: "button",
              class: "btn sm primary",
              style: "margin-top:8px;",
              onclick: () => App.api().open_url("https://alphai.io/radar"),
            }, "Manage AlphAI List on alphai.io ↗")
          ));
        } else {
          scrollParts.push(U.el("div", { class: "empty" },
            U.el("div", { class: "big" }, "🌙"),
            hasDateFilter
              ? "No Radar evidence headlines matched your selected date range."
              : `No unusual news activity matched in the last ${win}${minZ > 0 ? ` (z ≥ ${minZ})` : ""}.`
          ));
        }
      } else {
        const bannedSet = new Set(((App.config && App.config.banned_symbols) || []).map((x) => String(x).toUpperCase()));
        const cards = rows.map((row) => {
          const sym = row.ticker;
          const zVal = row.news_z != null ? Number(row.news_z) : null;
          const isSpike = !!row.candidate_news_spike || (zVal != null && zVal >= 3.0);
          const isElev = !isSpike && zVal != null && zVal >= 1.5;
          const zCls = isSpike ? "spike" : (isElev ? "elev" : "norm");
          const zText = zVal != null ? `z ${zVal >= 0 ? "+" : ""}${zVal.toFixed(2)}` : "z —";

          const expStr = row.stories_expected != null ? Number(row.stories_expected).toFixed(1) : "—";
          const volPill = U.el("span", {
            class: "radar-vol-pill",
            title: `Model stories: ${row.model_stories} vs expected baseline: ${expStr} (${row.stories} total stories · ${row.outlets} outlets)`,
          }, `${row.model_stories} vs ${expStr} exp`);

          // Tone badge: strictly left blank when sent.value is null (e.g. too_few_analyzed_stories)
          let toneEl = null;
          const sentObj = row.sent || {};
          if (sentObj.value != null && row.tone) {
            const sv = Number(sentObj.value);
            const arrow = row.tone === "positive" ? "▲" : (row.tone === "negative" ? "▼" : "●");
            const lbl = row.tone === "positive" ? "Pos" : (row.tone === "negative" ? "Neg" : "Mixed");
            const deltaTxt = (row.sent_delta != null && Math.abs(Number(row.sent_delta)) >= 0.05)
              ? ` (${Number(row.sent_delta) > 0 ? "+" : ""}${Number(row.sent_delta).toFixed(2)})`
              : "";
            toneEl = U.el("span", {
              class: `radar-tone ${row.tone}`,
              title: `Tone: ${lbl} (${sv >= 0 ? "+" : ""}${sv.toFixed(2)}) · ${sentObj.usable_stories || 0} analyzed stories`,
            }, `${arrow} ${lbl} ${sv >= 0 ? "+" : ""}${sv.toFixed(2)}${deltaTxt}`);
          }

          const addBtn = U.el("button", {
            type: "button",
            class: "btn-wl-add",
            title: `Add ${sym} to active TradingView watchlist`,
            onclick: (e) => {
              e.stopPropagation();
              if (window.App && App.handleAddToWatchlist) App.handleAddToWatchlist(addBtn, sym);
            },
          }, "+");
          const linkBtn = (window.App && App.makeTvLinkBtn) ? App.makeTvLinkBtn(sym) : null;

          const isBanned = bannedSet.has(sym.toUpperCase());
          const banBtn = U.el("button", {
            type: "button",
            class: "btn-ban-sym" + (isBanned ? " is-banned" : ""),
            title: isBanned ? `Unban ${sym}` : `Ban ${sym}`,
            onclick: (e) => {
              e.stopPropagation();
              if (window.App) {
                if (isBanned) App.unbanSymbol(sym);
                else App.banSymbol(sym);
                News.renderRadar();
              }
            },
          }, "🚫");

          const symBtn = U.el("button", {
            type: "button",
            class: "radar-sym-btn",
            title: `Inspect ${sym} in Wire News, Stock Info & BamSEC`,
            onclick: () => News.selectCustomSymbol(sym),
          }, sym);

          const topLine = U.el("div", { class: "radar-card-head" },
            U.el("div", { class: "radar-card-left" },
              symBtn,
              addBtn,
              linkBtn,
              banBtn,
              row.name ? U.el("span", { class: "radar-company", title: row.name }, row.name) : null
            ),
            U.el("div", { class: "radar-card-metrics" },
              U.el("span", {
                class: `radar-z-pill ${zCls}`,
                title: isSpike ? "Candidate news activity spike (ranked by news_z)" : "News-activity z-score vs baseline",
              }, isSpike ? `⚡ ${zText}` : zText)
            )
          );

          const subLine = U.el("div", { class: "radar-card-sub" },
            volPill,
            toneEl,
            row.sector ? U.el("span", { class: "radar-sector" }, row.sector) : null
          );

          // Driving headlines from evidence[]
          const evList = Array.isArray(row.evidence) ? row.evidence : [];
          const expanded = News.radarExpanded.has(sym);
          const shownEv = expanded ? evList : evList.slice(0, 2);
          const evNodes = shownEv.map((ev) => {
            const ageTxt = ev.time_published ? (() => {
              const ms = Date.parse(ev.time_published);
              return Number.isFinite(ms) ? U.ago(ms / 1000) : "";
            })() : "";
            const metaBits = [ev.source_domain, ageTxt].filter(Boolean).join(" · ");
            const hasUrl = !!(ev.url && /^https?:\/\//i.test(ev.url));
            return U.el("div", { class: "radar-ev-row" },
              hasUrl
                ? U.el("button", {
                    type: "button",
                    class: "radar-ev-link",
                    title: `Open article (${ev.source_domain || ev.url})`,
                    onclick: (e) => {
                      e.stopPropagation();
                      App.api().open_url(ev.url);
                    },
                  }, ev.title)
                : U.el("span", { class: "radar-ev-text" }, ev.title),
              metaBits ? U.el("span", { class: "radar-ev-meta" }, metaBits) : null
            );
          });

          const moreBtn = evList.length > 2
            ? U.el("button", {
                type: "button",
                class: "radar-ev-more",
                onclick: () => {
                  if (News.radarExpanded.has(sym)) News.radarExpanded.delete(sym);
                  else News.radarExpanded.add(sym);
                  News.renderRadar();
                },
              }, expanded ? "Show fewer headlines" : `+${evList.length - 2} more headline${evList.length - 2 > 1 ? "s" : ""}`)
            : null;

          return U.el("div", {
            class: "radar-card" + (isSpike ? " is-spike" : ""),
            "data-radar-ticker": sym,
          },
            topLine,
            subLine,
            evNodes.length ? U.el("div", { class: "radar-ev-list" }, ...evNodes, moreBtn) : null
          );
        });
        scrollParts.push(U.el("div", { class: "radar-list" }, ...cards));
      }

      // Quiet tickers coverage footer
      const cov = d.watchlist_coverage;
      if (cov && ((cov.no_recent_news && cov.no_recent_news.length) || (cov.not_in_snapshot && cov.not_in_snapshot.length))) {
        const parts = [];
        if (cov.no_recent_news && cov.no_recent_news.length) {
          const slice = cov.no_recent_news.slice(0, 14);
          const extra = cov.no_recent_news.length > 14 ? ` +${cov.no_recent_news.length - 14}` : "";
          parts.push(`Quiet in ${win}: ${slice.join(", ")}${extra}`);
        }
        if (cov.not_in_snapshot && cov.not_in_snapshot.length) {
          const slice = cov.not_in_snapshot.slice(0, 10);
          const extra = cov.not_in_snapshot.length > 10 ? ` +${cov.not_in_snapshot.length - 10}` : "";
          parts.push(`Not in snapshot: ${slice.join(", ")}${extra}`);
        }
        scrollParts.push(U.el("div", { class: "radar-coverage-foot" }, parts.join(" · ")));
      }

      const scrollBody = U.el("div", { class: "radar-scroll-body" }, ...scrollParts);
      const existingTop = host.querySelector("#radar-sticky-top");
      const activeEl = document.activeElement;
      const interactingInTop = !!(
        existingTop && activeEl && existingTop.contains(activeEl) &&
        (activeEl.tagName === "INPUT" || activeEl.tagName === "SELECT")
      );
      if (interactingInTop) {
        const oldMeta = existingTop.querySelector(".radar-meta-bar");
        if (oldMeta) oldMeta.replaceWith(metaBar);
        const oldScroll = host.querySelector(".radar-scroll-body");
        if (oldScroll) oldScroll.replaceWith(scrollBody);
        else host.append(scrollBody);
      } else {
        host.replaceChildren(stickyTop, scrollBody);
      }
      if (prevScroll > 0) scrollBody.scrollTop = prevScroll;
    },

    isSplitView() {
      return !!(App.config && App.config.news && App.config.news.stock_info_split);
    },

    getSplitPct() {
      const raw = Number(App.config && App.config.news && App.config.news.stock_info_split_pct);
      return Number.isFinite(raw) ? Math.max(20, Math.min(80, Math.round(raw))) : 55;
    },

    applySplitPct(pct) {
      const clamped = Math.max(20, Math.min(80, Math.round(Number(pct) || 55)));
      if (News.splitHost) {
        News.splitHost.style.setProperty("--news-split-pct", clamped + "%");
      }
      return clamped;
    },

    initSplitBar() {
      const bar = News.splitBar;
      const host = News.splitHost;
      if (!bar || !host) return;

      bar.addEventListener("mousedown", (e) => {
        e.preventDefault();
        const rect = host.getBoundingClientRect();
        if (!rect.height) return;
        bar.classList.add("dragging");
        document.body.style.cursor = "row-resize";

        const calcPct = (clientY) => {
          const ratio = ((clientY - rect.top) / rect.height) * 100;
          return News.applySplitPct(ratio);
        };

        let lastPct = calcPct(e.clientY);
        const onMove = (ev) => {
          lastPct = calcPct(ev.clientY);
        };
        const onUp = () => {
          window.removeEventListener("mousemove", onMove);
          window.removeEventListener("mouseup", onUp);
          bar.classList.remove("dragging");
          document.body.style.cursor = "";
          if (App.config) {
            if (!App.config.news) App.config.news = {};
            App.config.news.stock_info_split_pct = lastPct;
            App.saveConfig(true);
          }
        };
        window.addEventListener("mousemove", onMove);
        window.addEventListener("mouseup", onUp);
      });

      bar.addEventListener("dblclick", (e) => {
        e.preventDefault();
        const pct = News.applySplitPct(50);
        if (App.config) {
          if (!App.config.news) App.config.news = {};
          App.config.news.stock_info_split_pct = pct;
          App.saveConfig(true);
        }
      });
    },

    toggleSplitView() {
      if (!App.config) return;
      if (!App.config.news) App.config.news = {};
      const next = !News.isSplitView();
      App.config.news.stock_info_split = next;
      if (next) {
        News.bamsecActiveTab = "wire";
      }
      App.saveConfig(true);
      News.renderBamsec();
      if (next && News.ticker && !News.stockInfoData && !News.stockInfoLoading) {
        News.loadStockInfo(News.ticker, false);
      }
    },

    renderBamsec() {
      const cfg = App.config.news || {};
      const bamsecEnabled = cfg.bamsec_enabled !== false;
      const earningsEnabled = cfg.earnings_enabled !== false;
      const aiNewsEnabled = !!cfg.alphai_news_enabled;
      const radarEnabled = !!cfg.alphai_radar_enabled;
      const mode = cfg.bamsec_mode || "drawer";
      const hasTicker = !!News.ticker;
      const splitOn = News.isSplitView();

      if (!radarEnabled && News.bamsecActiveTab === "radar") {
        News.bamsecActiveTab = "wire";
        News.stopRadarPoll();
      }
      if (!aiNewsEnabled && News.bamsecActiveTab === "ai_news") {
        News.bamsecActiveTab = "wire";
        News.stopAiNewsPoll();
      }
      if (!earningsEnabled && News.bamsecActiveTab === "earnings") {
        News.bamsecActiveTab = "wire";
      }

      if (News.subtabAiNews) {
        News.subtabAiNews.style.display = aiNewsEnabled ? "" : "none";
      }
      if (News.subtabRadar) {
        News.subtabRadar.style.display = radarEnabled ? "" : "none";
      }

      if (!hasTicker) {
        if (News.pane) News.pane.classList.remove("split-active");
        if (News.subtabs) News.subtabs.style.display = (radarEnabled || aiNewsEnabled) ? "" : "none";
        if (News.subtabInfo) News.subtabInfo.style.display = "none";
        if (News.subtabEarnings) News.subtabEarnings.style.display = "none";
        if (News.subtabBamsec) News.subtabBamsec.style.display = "none";
        if (News.splitToggleBtn) News.splitToggleBtn.style.display = "none";
        if (News.modeToggleBtn) News.modeToggleBtn.style.display = "none";
        if (News.drawer) News.drawer.style.display = "none";
        if (News.splitBar) News.splitBar.style.display = "none";
        if (News.infoView) News.infoView.style.display = "none";
        if (News.earningsView) News.earningsView.style.display = "none";
        if (News.fullView) News.fullView.style.display = "none";

        const showingRadarNoTicker = radarEnabled && News.bamsecActiveTab === "radar";
        const showingAiNewsNoTicker = aiNewsEnabled && News.bamsecActiveTab === "ai_news";
        if (News.subtabWire) News.subtabWire.classList.toggle("active", !showingRadarNoTicker && !showingAiNewsNoTicker);
        if (News.subtabAiNews) News.subtabAiNews.classList.toggle("active", showingAiNewsNoTicker);
        if (News.subtabRadar) News.subtabRadar.classList.toggle("active", showingRadarNoTicker);

        if (showingRadarNoTicker) {
          News.stopAiNewsPoll();
          if (News.aiNewsView) News.aiNewsView.style.display = "none";
          if (News.splitHost) {
            News.splitHost.style.display = "none";
            News.splitHost.classList.remove("is-split");
          }
          if (News.radarView) {
            News.radarView.style.display = "";
            News.renderRadar();
          }
        } else if (showingAiNewsNoTicker) {
          News.stopRadarPoll();
          if (News.radarView) News.radarView.style.display = "none";
          if (News.splitHost) {
            News.splitHost.style.display = "none";
            News.splitHost.classList.remove("is-split");
          }
          if (News.aiNewsView) {
            News.aiNewsView.style.display = "";
            News.renderAiNews();
          }
        } else {
          News.stopRadarPoll();
          News.stopAiNewsPoll();
          if (News.radarView) News.radarView.style.display = "none";
          if (News.aiNewsView) News.aiNewsView.style.display = "none";
          if (News.splitHost) {
            News.splitHost.style.display = "";
            News.splitHost.classList.remove("is-split");
          }
          if (News.wirePane) News.wirePane.style.display = "";
          if (News.tools) News.tools.style.display = "";
          if (News.list) News.list.style.display = "";
        }
        return;
      }

      if (News.subtabInfo) News.subtabInfo.style.display = "";
      if (News.subtabEarnings) News.subtabEarnings.style.display = earningsEnabled ? "" : "none";
      if (News.splitToggleBtn) News.splitToggleBtn.style.display = "";

      if (!bamsecEnabled && News.bamsecActiveTab === "bamsec") {
        News.bamsecActiveTab = "wire";
      }
      if (bamsecEnabled && mode !== "tabs" && News.bamsecActiveTab === "bamsec") {
        News.bamsecActiveTab = "wire";
      }

      // Always display sub-tabs bar whenever a symbol is selected so Stock Info & Split View are always reachable
      if (News.subtabs) News.subtabs.style.display = "";
      if (News.subtabBamsec) {
        News.subtabBamsec.style.display = (bamsecEnabled && mode === "tabs") ? "" : "none";
      }
      if (News.splitToggleBtn) {
        News.splitToggleBtn.classList.toggle("active", splitOn);
        News.splitToggleBtn.setAttribute("aria-pressed", splitOn ? "true" : "false");
        News.splitToggleBtn.title = splitOn
          ? "Split View ON (Wire News + Stock Info visible together) — Click to return to Tabbed view"
          : "Split View OFF — Click to show Wire News and Stock Info simultaneously with a resizable splitter";
      }
      if (News.tabBadge) {
        const eff = News.getEffectiveBamsecData();
        News.tabBadge.textContent = (eff && eff.total) ? eff.total : 0;
      }
      if (News.modeToggleBtn) {
        News.modeToggleBtn.style.display = bamsecEnabled ? "" : "none";
        News.modeToggleBtn.textContent = mode === "tabs" ? "⊟ Drawer" : "⊞ Tabs";
      }

      const active = News.bamsecActiveTab || "wire";
      const showingRadar = radarEnabled && active === "radar";
      const showingAiNews = aiNewsEnabled && active === "ai_news";
      const showingEarnings = earningsEnabled && active === "earnings";
      const showingBamsecFull = bamsecEnabled && mode === "tabs" && active === "bamsec";
      if (News.pane) News.pane.classList.toggle("split-active", splitOn && !showingBamsecFull && !showingRadar && !showingAiNews && !showingEarnings);

      if (showingRadar) {
        News.stopAiNewsPoll();
        if (News.subtabWire) News.subtabWire.classList.remove("active");
        if (News.subtabInfo) News.subtabInfo.classList.remove("active");
        if (News.subtabEarnings) News.subtabEarnings.classList.remove("active");
        if (News.subtabBamsec) News.subtabBamsec.classList.remove("active");
        if (News.subtabAiNews) News.subtabAiNews.classList.remove("active");
        if (News.subtabRadar) News.subtabRadar.classList.add("active");
        if (News.drawer) News.drawer.style.display = "none";
        if (News.earningsView) News.earningsView.style.display = "none";
        if (News.fullView) News.fullView.style.display = "none";
        if (News.aiNewsView) News.aiNewsView.style.display = "none";
        if (News.splitHost) {
          News.splitHost.style.display = "none";
          News.splitHost.classList.remove("is-split");
        }
        if (News.radarView) {
          News.radarView.style.display = "";
          News.renderRadar();
        }
        return;
      }

      News.stopRadarPoll();
      if (News.radarView) News.radarView.style.display = "none";
      if (News.subtabRadar) News.subtabRadar.classList.remove("active");

      if (showingAiNews) {
        if (News.subtabWire) News.subtabWire.classList.remove("active");
        if (News.subtabInfo) News.subtabInfo.classList.remove("active");
        if (News.subtabEarnings) News.subtabEarnings.classList.remove("active");
        if (News.subtabBamsec) News.subtabBamsec.classList.remove("active");
        if (News.subtabAiNews) News.subtabAiNews.classList.add("active");
        if (News.drawer) News.drawer.style.display = "none";
        if (News.earningsView) News.earningsView.style.display = "none";
        if (News.fullView) News.fullView.style.display = "none";
        if (News.splitHost) {
          News.splitHost.style.display = "none";
          News.splitHost.classList.remove("is-split");
        }
        if (News.aiNewsView) {
          News.aiNewsView.style.display = "";
          News.renderAiNews();
        }
        return;
      }

      News.stopAiNewsPoll();
      if (News.aiNewsView) News.aiNewsView.style.display = "none";
      if (News.subtabAiNews) News.subtabAiNews.classList.remove("active");

      if (showingEarnings) {
        if (News.subtabWire) News.subtabWire.classList.remove("active");
        if (News.subtabInfo) News.subtabInfo.classList.remove("active");
        if (News.subtabEarnings) News.subtabEarnings.classList.add("active");
        if (News.subtabBamsec) News.subtabBamsec.classList.remove("active");
        if (News.drawer) News.drawer.style.display = "none";
        if (News.fullView) News.fullView.style.display = "none";
        if (News.splitHost) {
          News.splitHost.style.display = "none";
          News.splitHost.classList.remove("is-split");
        }
        if (News.earningsView) {
          News.earningsView.style.display = "";
          News.renderEarnings();
        }
        return;
      }

      if (News.earningsView) News.earningsView.style.display = "none";
      if (News.subtabEarnings) News.subtabEarnings.classList.remove("active");

      if (showingBamsecFull) {
        if (News.subtabWire) News.subtabWire.classList.remove("active");
        if (News.subtabInfo) News.subtabInfo.classList.remove("active");
        if (News.subtabBamsec) News.subtabBamsec.classList.add("active");
        if (News.drawer) News.drawer.style.display = "none";
        if (News.splitHost) {
          News.splitHost.style.display = "none";
          News.splitHost.classList.remove("is-split");
        }
        if (News.fullView) {
          News.fullView.style.display = "";
          News.renderBamsecFullView();
        }
        return;
      }

      if (News.fullView) News.fullView.style.display = "none";
      if (News.splitHost) News.splitHost.style.display = "";

      // Split View: Wire News (top) + draggable splitter + Stock Info (bottom)
      if (splitOn) {
        if (News.subtabWire) News.subtabWire.classList.add("active");
        if (News.subtabInfo) News.subtabInfo.classList.add("active");
        if (News.subtabBamsec) News.subtabBamsec.classList.remove("active");
        if (News.splitHost) {
          News.splitHost.classList.add("is-split");
          News.applySplitPct(News.getSplitPct());
        }
        if (News.wirePane) News.wirePane.style.display = "";
        if (News.tools) News.tools.style.display = "";
        if (News.list) News.list.style.display = "";
        if (News.splitBar) News.splitBar.style.display = "";
        if (News.infoView) {
          News.infoView.style.display = "";
          News.renderStockInfo();
        }
        if (bamsecEnabled && mode !== "tabs") {
          News.renderBamsecDrawer();
        } else if (News.drawer) {
          News.drawer.style.display = "none";
        }
        return;
      }

      // Standard Tabbed View (Wire News OR Stock Info)
      if (News.splitHost) News.splitHost.classList.remove("is-split");
      if (News.splitBar) News.splitBar.style.display = "none";
      if (News.subtabWire) News.subtabWire.classList.toggle("active", active === "wire");
      if (News.subtabInfo) News.subtabInfo.classList.toggle("active", active === "info");
      if (News.subtabBamsec) News.subtabBamsec.classList.toggle("active", false);

      if (active === "info") {
        if (News.drawer) News.drawer.style.display = "none";
        if (News.wirePane) News.wirePane.style.display = "none";
        if (News.infoView) {
          News.infoView.style.display = "";
          News.renderStockInfo();
        }
        return;
      }

      // Wire News active
      if (News.infoView) News.infoView.style.display = "none";
      if (News.wirePane) News.wirePane.style.display = "";
      if (News.tools) News.tools.style.display = "";
      if (News.list) News.list.style.display = "";
      if (bamsecEnabled && mode !== "tabs") {
        News.renderBamsecDrawer();
      } else if (News.drawer) {
        News.drawer.style.display = "none";
      }
    },

    isEarningsEnabled() {
      return !!(App.config && App.config.news && App.config.news.earnings_enabled !== false);
    },

    async loadEarnings(ticker, force = false) {
      if (!ticker || !News.isEarningsEnabled()) return;
      const reqId = ++News.earningsReqId;
      News.earningsLoading = true;
      if (News.bamsecActiveTab === "earnings") News.renderEarnings();
      try {
        const res = await App.api().get_earnings(ticker, !!force);
        if (reqId !== News.earningsReqId || News.ticker !== ticker) return;
        News.earningsData = res || { ok: false, error: "Empty earnings response" };
        const cfg = (App.config && App.config.news) || {};
        if (cfg.alphai_earnings_enabled && cfg.alphai_earnings_mode === "auto") {
          News.loadEarningsAlphai(ticker, !!force);
        }
      } catch (err) {
        if (reqId !== News.earningsReqId || News.ticker !== ticker) return;
        News.earningsData = { ok: false, error: String(err) };
      } finally {
        if (reqId === News.earningsReqId) {
          News.earningsLoading = false;
          News.updateEarningsTabHighlight();
          if (News.ticker === ticker) News.renderHead();
          if (News.bamsecActiveTab === "earnings") News.renderEarnings();
        }
      }
    },

    async loadEarningsAlphai(ticker, force = false) {
      if (!ticker) return;
      const cfg = (App.config && App.config.news) || {};
      if (!cfg.alphai_earnings_enabled) return;
      const reqId = ++News.earningsAlphaiReqId;
      News.earningsAlphaiLoading = true;
      if (News.bamsecActiveTab === "earnings") News.renderEarnings();
      try {
        const res = await App.api().get_earnings_alphai(ticker, !!force);
        if (reqId !== News.earningsAlphaiReqId || News.ticker !== ticker) return;
        News.earningsAlphaiData = res || { ok: false, error: "Empty AlphAI earnings response" };
      } catch (err) {
        if (reqId !== News.earningsAlphaiReqId || News.ticker !== ticker) return;
        News.earningsAlphaiData = { ok: false, error: String(err) };
      } finally {
        if (reqId === News.earningsAlphaiReqId) {
          News.earningsAlphaiLoading = false;
          if (News.bamsecActiveTab === "earnings") News.renderEarnings();
        }
      }
    },

    updateEarningsTabHighlight() {
      const dot = News.earningsWinDot;
      const badge = News.earningsTabBadge;
      const tab = News.subtabEarnings;
      const d = News.earningsData;
      const win = (News.isEarningsEnabled() && d && d.ok && d.window) ? d.window : null;
      const active = !!(win && win.highlight && win.badge_text);
      const kind = (win && win.badge_kind) ? win.badge_kind : "";
      if (dot) {
        dot.className = "earnings-win-dot" + (active && kind ? " " + kind : "");
        dot.style.display = active ? "" : "none";
      }
      if (badge) {
        badge.className = "subtab-badge earnings-badge" + (active && kind ? " " + kind : "");
        badge.textContent = active ? win.badge_text : "";
        badge.style.display = active ? "" : "none";
      }
      if (tab) {
        tab.title = (win && win.tooltip)
          ? win.tooltip
          : "Earnings Schedule, Wire Flashes & SEC 8-K Item 2.02 (zero-key)";
      }
    },

    renderEarnings() {
      const host = News.earningsView;
      if (!host) return;
      if (!News.ticker) {
        host.replaceChildren();
        return;
      }
      if (!News.earningsData && !News.earningsLoading) {
        News.loadEarnings(News.ticker, false);
        return;
      }
      if (News.earningsLoading && !News.earningsData) {
        host.replaceChildren(
          U.el("div", { class: "empty" }, U.el("div", { class: "big" }, "📊"), "Loading zero-key Earnings (TV schedule · Wire flash · SEC 8-K 2.02)…")
        );
        return;
      }
      const d = News.earningsData || {};
      if (!d.ok) {
        host.replaceChildren(
          U.el("div", { class: "empty" },
            U.el("div", { class: "big" }, "⚠️"),
            U.el("div", { style: "color:var(--text);font-weight:600;margin-bottom:4px" }, "Earnings Data Unavailable"),
            U.el("div", { class: "muted", style: "font-size:12px" }, d.error || "Unable to fetch earnings data right now."),
            U.el("button", {
              type: "button",
              class: "btn sm primary",
              style: "margin-top:10px",
              onclick: () => News.loadEarnings(News.ticker, true),
            }, "↻ Retry")
          )
        );
        return;
      }

      const fmtEps = (v) => (v == null || !Number.isFinite(Number(v))) ? "—" : `${Number(v) < 0 ? "-" : ""}$${Math.abs(Number(v)).toFixed(2)}`;
      const fmtRev = (v) => (v == null || !Number.isFinite(Number(v))) ? "—" : `$${U.big(Number(v), 2)}`;
      const fmtSurp = (v) => (v == null || !Number.isFinite(Number(v))) ? "—" : `${Number(v) > 0 ? "+" : ""}${Number(v).toFixed(2)}%`;
      const outcomeCls = (o) => o === "beat" ? "up" : (o === "miss" ? "down" : "");

      const win = d.window || {};
      const latest = d.latest || {};
      const sched = d.schedule || {};
      const flashes = Array.isArray(d.wire_flashes) ? d.wire_flashes : [];
      const secFilings = Array.isArray(d.sec_filings) ? d.sec_filings : [];
      const sources = Array.isArray(d.sources) ? d.sources : [];

      const cfgNews = (App.config && App.config.news) || {};
      const aiEarnEnabled = !!cfgNews.alphai_earnings_enabled;
      const aiEarnBtn = aiEarnEnabled
        ? U.el("button", {
            type: "button",
            class: "btn sm",
            id: "btn-earnings-alphai-enrich",
            disabled: !!News.earningsAlphaiLoading,
            title: "Fetch AlphAI structured filing-read earnings analysis (verdict, guidance & verified numbers)",
            onclick: () => News.loadEarningsAlphai(News.ticker, true),
          }, News.earningsAlphaiLoading ? "Analyzing…" : (News.earningsAlphaiData ? "↻ AlphAI" : "✦ Enrich Earnings"))
        : null;

      // Top telemetry bar
      const topBar = U.el("div", { class: "earn-top-bar" },
        ...sources.map((s) => U.el("span", { class: "earn-src-pill" }, s)),
        U.el("span", { class: "earn-src-pill", title: "Window synced to Wire News recency_hours" }, `Window: ${win.recency_hours || App.config.news.recency_hours || 12}h`),
        d.cached ? U.el("span", { class: "earn-src-pill" }, "cached") : null,
        U.el("div", { class: "spacer" }),
        aiEarnBtn,
        U.el("button", {
          type: "button",
          class: "btn sm",
          id: "btn-earnings-refresh",
          disabled: !!News.earningsLoading,
          onclick: () => News.loadEarnings(News.ticker, true),
        }, News.earningsLoading ? "Syncing…" : "↻ Refresh")
      );

      // Hero Latest Earnings Card
      const heroCls = "earn-card" + (win.highlight && win.badge_kind ? ` highlight-${win.badge_kind}` : "");
      const relMeta = [];
      if (latest.release_date) relMeta.push(latest.release_date);
      if (latest.session) relMeta.push(latest.session);
      if (latest.release_ts) relMeta.push(`Reported ${U.ago(latest.release_ts)}`);
      if (latest.actuals_source) relMeta.push(`via ${latest.actuals_source}`);

      const kpis = [
        { k: "EPS Actual", v: latest.actual_reported && latest.eps_actual != null ? fmtEps(latest.eps_actual) : (latest.tv_actuals_stale ? "Pending" : "—"), cls: outcomeCls(latest.eps_outcome) || (latest.tv_actuals_stale ? "muted" : "") },
        { k: "EPS Est", v: fmtEps(latest.eps_estimate), cls: "" },
        { k: "EPS Surprise", v: latest.actual_reported ? fmtSurp(latest.eps_surprise_pct) : "—", cls: outcomeCls(latest.eps_outcome) },
        { k: "Rev Actual", v: latest.actual_reported && latest.revenue_actual != null ? fmtRev(latest.revenue_actual) : (latest.tv_actuals_stale ? "Pending" : "—"), cls: outcomeCls(latest.revenue_outcome) || (latest.tv_actuals_stale ? "muted" : "") },
        { k: "Rev Est", v: fmtRev(latest.revenue_estimate), cls: "" },
        { k: "Rev Surprise", v: latest.actual_reported ? fmtSurp(latest.revenue_surprise_pct) : "—", cls: outcomeCls(latest.revenue_outcome) },
      ];

      const actions = [];
      const latestSec = latest.sec_filing || null;
      if (latestSec && latestSec.ex99_url && /^https?:\/\//i.test(latestSec.ex99_url)) {
        actions.push(U.el("button", {
          type: "button",
          class: "earn-link-btn",
          title: "Open official SEC EX-99.1 earnings press release exhibit",
          onclick: () => App.api().open_url(latestSec.ex99_url),
        }, "📄 EX-99.1 Press Release ↗"));
      }
      if (latestSec && latestSec.sec_url && /^https?:\/\//i.test(latestSec.sec_url)) {
        actions.push(U.el("button", {
          type: "button",
          class: "btn sm",
          title: `Open ${latestSec.form || "8-K"} filing on SEC EDGAR`,
          onclick: () => App.api().open_url(latestSec.sec_url),
        }, `🏛️ ${latestSec.form || "8-K"} SEC ↗`));
      }
      if (d.bamsec_url && /^https?:\/\//i.test(d.bamsec_url)) {
        actions.push(U.el("button", {
          type: "button",
          class: "btn sm",
          title: "Open filings on BamSEC",
          onclick: () => App.api().open_url(d.bamsec_url),
        }, "📑 BamSEC ↗"));
      }

      const heroCard = U.el("div", { class: heroCls, id: "earnings-hero-card" },
        U.el("div", { class: "earn-card-head" },
          U.el("span", { class: "earn-card-title" }, "📊 Latest Earnings Release"),
          win.highlight && win.badge_text ? U.el("span", { class: `subtab-badge earnings-badge ${win.badge_kind || "released"}` }, win.badge_text) : null,
          U.el("span", { class: "earn-card-sub", style: "margin-left:auto" }, relMeta.join(" · ") || "No recent print recorded")
        ),
        U.el("div", { class: "earn-kpi-grid" },
          ...kpis.map((item) => U.el("div", { class: "earn-kpi" },
            U.el("span", { class: "earn-kpi-k" }, item.k),
            U.el("span", { class: `earn-kpi-v ${item.cls}` }, item.v)
          ))
        ),
        latest.tv_actuals_stale
          ? U.el("div", { class: "earn-note" }, "⏳ Fresh SEC 8-K Item 2.02 detected ahead of TradingView fundamentals backfill — open EX-99.1 or Wire Flashes below for immediate headline numbers.")
          : null,
        actions.length ? U.el("div", { class: "earn-actions" }, ...actions) : null
      );

      // Next Scheduled Earnings Card
      const schedMeta = [];
      if (sched.next_report_date) schedMeta.push(sched.next_report_date);
      if (sched.next_session) schedMeta.push(sched.next_session);
      const schedCard = U.el("div", { class: "earn-card", id: "earnings-schedule-card" },
        U.el("div", { class: "earn-card-head" },
          U.el("span", { class: "earn-card-title" }, "📅 Upcoming Earnings Schedule"),
          U.el("span", { class: "earn-card-sub", style: "margin-left:auto" }, schedMeta.join(" · ") || "Not scheduled yet")
        ),
        U.el("div", { class: "earn-kpi-grid" },
          U.el("div", { class: "earn-kpi" },
            U.el("span", { class: "earn-kpi-k" }, "Next Date"),
            U.el("span", { class: "earn-kpi-v" }, sched.next_report_date || "—")
          ),
          U.el("div", { class: "earn-kpi" },
            U.el("span", { class: "earn-kpi-k" }, "Session"),
            U.el("span", { class: "earn-kpi-v" }, sched.next_session || "TBD")
          ),
          U.el("div", { class: "earn-kpi" },
            U.el("span", { class: "earn-kpi-k" }, "Next EPS Est"),
            U.el("span", { class: "earn-kpi-v" }, fmtEps(sched.eps_estimate_next))
          ),
          U.el("div", { class: "earn-kpi" },
            U.el("span", { class: "earn-kpi-k" }, "Next Rev Est"),
            U.el("span", { class: "earn-kpi-v" }, fmtRev(sched.revenue_estimate_next))
          )
        )
      );

      // Wire Earnings Flashes Card (0-ms sub-minute release layer)
      let flashCard = null;
      if (flashes.length) {
        flashCard = U.el("div", { class: "earn-card", id: "earnings-wire-card" },
          U.el("div", { class: "earn-card-head" },
            U.el("span", { class: "earn-card-title" }, `⚡ Wire Earnings Flashes (${flashes.length})`),
            U.el("span", { class: "earn-card-sub", style: "margin-left:auto" }, "Sub-minute wire extraction")
          ),
          U.el("div", { class: "earn-list" },
            ...flashes.map((f) => {
              const hasUrl = !!(f.url && /^https?:\/\//i.test(f.url));
              const bits = [f.provider, f.quarter, f.published ? U.ago(f.published) : ""].filter(Boolean);
              if (f.eps_actual != null) bits.push(`EPS ${fmtEps(f.eps_actual)}${f.eps_estimate != null ? ` vs ${fmtEps(f.eps_estimate)}` : ""}`);
              if (f.revenue_actual != null) bits.push(`Rev ${fmtRev(f.revenue_actual)}${f.revenue_estimate != null ? ` vs ${fmtRev(f.revenue_estimate)}` : ""}`);
              return U.el("div", { class: "earn-row" },
                U.el("div", { class: "earn-row-main" },
                  hasUrl
                    ? U.el("button", { type: "button", class: "earn-row-title", onclick: () => App.api().open_url(f.url) }, f.title)
                    : U.el("div", { class: "earn-row-title", style: "cursor:default" }, f.title),
                  U.el("div", { class: "earn-row-meta" }, bits.join(" · "))
                ),
                f.eps_outcome
                  ? U.el("span", { class: `subtab-badge earnings-badge ${f.eps_outcome === "beat" ? "beat" : (f.eps_outcome === "miss" ? "miss" : "released")}` }, f.eps_outcome.toUpperCase())
                  : null
              );
            })
          )
        );
      }

      // SEC EDGAR 8-K Item 2.02 / 6-K Timeline Card
      const secCard = U.el("div", { class: "earn-card", id: "earnings-sec-card" },
        U.el("div", { class: "earn-card-head" },
          U.el("span", { class: "earn-card-title" }, `🏛️ SEC EDGAR Earnings Releases (${secFilings.length})`),
          U.el("span", { class: "earn-card-sub", style: "margin-left:auto" }, "Official 8-K Item 2.02 & 6-K primary filings")
        ),
        secFilings.length
          ? U.el("div", { class: "earn-list" },
              ...secFilings.map((f) => {
                const when = f.acceptance_ts ? `${f.filing_date} · ${U.timeET(f.acceptance_ts, false)} ET` : (f.filing_date || "—");
                const ex99Ok = !!(f.ex99_url && /^https?:\/\//i.test(f.ex99_url));
                const secOk = !!(f.sec_url && /^https?:\/\//i.test(f.sec_url));
                return U.el("div", { class: "earn-row" },
                  U.el("div", { class: "earn-row-main" },
                    U.el("div", { class: "earn-row-title", style: "cursor:default" }, `${f.form} · ${f.description || "Earnings Release"}`),
                    U.el("div", { class: "earn-row-meta" }, `${when} · Acc ${f.accession || "—"}`)
                  ),
                  U.el("div", { class: "earn-actions" },
                    ex99Ok ? U.el("button", { type: "button", class: "btn sm primary", onclick: () => App.api().open_url(f.ex99_url) }, "EX-99.1 ↗") : null,
                    secOk ? U.el("button", { type: "button", class: "btn sm", onclick: () => App.api().open_url(f.sec_url) }, "SEC ↗") : null
                  )
                );
              })
            )
          : U.el("div", { class: "earn-note" }, "No SEC Form 8-K Item 2.02 or Form 6-K earnings releases found for this symbol (normal for ETFs or newly listed issuers).")
      );

      // Optional Finnhub 4-Quarter Surprises Card (only when Finnhub enrichment is active)
      let finnhubCard = null;
      const fh = d.finnhub || null;
      if (fh && fh.active) {
        if (!fh.ok) {
          finnhubCard = U.el("div", { class: "earn-card", id: "earnings-finnhub-card" },
            U.el("div", { class: "earn-card-head" },
              U.el("span", { class: "earn-card-title" }, "📈 Finnhub 4-Quarter Surprises"),
              U.el("span", { class: "earn-card-sub", style: "margin-left:auto" }, "Opt-In BYOK")
            ),
            U.el("div", { class: "earn-note" }, `⚠️ ${fh.error || "Finnhub earnings temporarily unavailable."}`)
          );
        } else if (Array.isArray(fh.surprises) && fh.surprises.length) {
          finnhubCard = U.el("div", { class: "earn-card", id: "earnings-finnhub-card" },
            U.el("div", { class: "earn-card-head" },
              U.el("span", { class: "earn-card-title" }, `📈 Finnhub 4-Quarter Surprises (${fh.surprises.length}Q)`),
              U.el("span", { class: "earn-card-sub", style: "margin-left:auto" }, fh.cached ? "Finnhub · cached" : "Finnhub · live")
            ),
            U.el("table", { class: "earn-fh-table" },
              U.el("thead", {},
                U.el("tr", {},
                  U.el("th", {}, "Quarter"),
                  U.el("th", {}, "Actual"),
                  U.el("th", {}, "Est."),
                  U.el("th", {}, "Diff"),
                  U.el("th", {}, "Surprise")
                )
              ),
              U.el("tbody", {},
                ...fh.surprises.map((q) => {
                  const cls = outcomeCls(q.outcome);
                  const diffStr = q.surprise != null && Number.isFinite(Number(q.surprise))
                    ? `${Number(q.surprise) > 0 ? "+" : ""}${Number(q.surprise).toFixed(2)}`
                    : "—";
                  return U.el("tr", {},
                    U.el("td", {}, q.label || q.period || "—"),
                    U.el("td", { class: cls }, fmtEps(q.actual)),
                    U.el("td", {}, fmtEps(q.estimate)),
                    U.el("td", { class: cls }, diffStr),
                    U.el("td", { class: cls }, fmtSurp(q.surprise_pct))
                  );
                })
              )
            )
          );
        }
      }

      // Optional AlphAI Filing-Read Analysis Card (visually separate from consensus Beat/Miss)
      let alphaiCard = null;
      if (aiEarnEnabled) {
        const ae = News.earningsAlphaiData;
        const parseIsoAge = (iso) => {
          if (!iso) return "";
          const ms = Date.parse(iso);
          if (!Number.isFinite(ms)) return "";
          return `Filed ${U.ago(ms / 1000)}`;
        };
        if (News.earningsAlphaiLoading && !ae) {
          alphaiCard = U.el("div", { class: "earn-card earn-ai-card", id: "earnings-alphai-card" },
            U.el("div", { class: "earn-card-head" },
              U.el("span", { class: "earn-card-title" }, "✦ AlphAI Filing-Read Analysis"),
              U.el("span", { class: "earn-card-sub", style: "margin-left:auto" }, "Reading 8-K / 6-K…")
            )
          );
        } else if (!ae) {
          alphaiCard = U.el("div", { class: "earn-card earn-ai-card", id: "earnings-alphai-card" },
            U.el("div", { class: "earn-card-head" },
              U.el("span", { class: "earn-card-title" }, "✦ AlphAI Filing-Read Analysis"),
              U.el("span", { class: "earn-card-sub", style: "margin-left:auto" }, "On-Demand (0 quota spent)")
            ),
            U.el("div", { class: "earn-note" }, "Click ✦ Enrich Earnings above to load AlphAI's structured filing verdict, guidance comparison, and document verification (separate from consensus Beat/Miss).")
          );
        } else if (ae.disabled) {
          alphaiCard = null;
        } else if (!ae.ok) {
          alphaiCard = U.el("div", { class: "earn-card earn-ai-card", id: "earnings-alphai-card" },
            U.el("div", { class: "earn-card-head" },
              U.el("span", { class: "earn-card-title" }, "✦ AlphAI Filing-Read Analysis"),
              U.el("span", { class: "earn-card-sub", style: "margin-left:auto" }, "Opt-In BYOK")
            ),
            U.el("div", { class: "earn-note" }, `⚠️ ${ae.error || ae.message || "AlphAI earnings unavailable."}`)
          );
        } else if (ae.empty) {
          alphaiCard = U.el("div", { class: "earn-card earn-ai-card", id: "earnings-alphai-card" },
            U.el("div", { class: "earn-card-head" },
              U.el("span", { class: "earn-card-title" }, "✦ AlphAI Filing-Read Analysis"),
              U.el("span", { class: "earn-card-sub", style: "margin-left:auto" }, "No filing read")
            ),
            U.el("div", { class: "earn-note" }, "No AlphAI earnings filing analysis available for this symbol (HTTP 204 / no reports).")
          );
        } else {
          const metaBits = [];
          if (ae.matched_report_period) metaBits.push(ae.matched_report_period);
          if (ae.matched_report_form) metaBits.push(ae.matched_report_form);
          if (ae.matched_report_session) {
            metaBits.push(ae.matched_report_session);
          } else if (ae.matched_report_at) {
            const filedAge = parseIsoAge(ae.matched_report_at);
            if (filedAge) metaBits.push(filedAge);
          }
          if (ae.cached) metaBits.push("cached");

          const badges = [];
          if (ae.verdict) {
            badges.push(U.el("span", { class: `earn-verdict ${ae.verdict}`, title: "AlphAI filing-read verdict (separate from consensus Beat/Miss)" }, `Filing Verdict: ${ae.verdict.toUpperCase()}`));
          }
          if (ae.vs_prior_guidance) {
            badges.push(U.el("span", { class: "earn-guidance-pill", title: "Performance vs. company's prior guidance" }, `vs Guidance: ${ae.vs_prior_guidance}`));
          }
          if (ae.numbers_verified === true) {
            badges.push(U.el("span", { class: "earn-verified-pill", title: "Numbers cross-checked directly against the SEC filing document" }, "✓ Verified from Filing"));
          }

          const staleWarn = ae.stale_read_mismatch
            ? U.el("div", { class: "earn-stale-banner" },
                `⚠️ Latest filing read matches prior report${ae.matched_report_period ? ` (${ae.matched_report_period})` : ""} — analysis for the newest filing is still pending.`
              )
            : null;

          const bullets = Array.isArray(ae.highlights) && ae.highlights.length
            ? U.el("ul", { class: "earn-ai-bullets" }, ...ae.highlights.map((h) => U.el("li", {}, h)))
            : null;

          alphaiCard = U.el("div", { class: "earn-card earn-ai-card", id: "earnings-alphai-card" },
            U.el("div", { class: "earn-card-head" },
              U.el("span", { class: "earn-card-title" }, "✦ AlphAI Filing-Read Analysis"),
              U.el("span", { class: "earn-card-sub", style: "margin-left:auto" }, metaBits.join(" · ") || "Filing Analysis")
            ),
            staleWarn,
            badges.length ? U.el("div", { class: "earn-ai-badges" }, ...badges) : null,
            ae.summary ? U.el("div", { class: "earn-ai-summary" }, ae.summary) : null,
            bullets
          );
        }
      }

      const errNote = (Array.isArray(d.errors) && d.errors.length)
        ? U.el("div", { class: "earn-note" }, `⚠️ Partial source warning: ${d.errors.join(" · ")}`)
        : null;

      const prevScrollTop = host.scrollTop;
      host.replaceChildren(...[topBar, heroCard, finnhubCard, alphaiCard, flashCard, schedCard, secCard, errNote].filter(Boolean));
      if (prevScrollTop > 0) host.scrollTop = prevScrollTop;
    },

    async loadStockInfo(ticker, force = false) {
      if (!ticker) return;
      const reqId = ++News.stockInfoReqId;
      News.stockInfoLoading = true;
      if (News.bamsecActiveTab === "info" || News.isSplitView()) News.renderStockInfo();
      try {
        const res = await App.api().get_stock_info(ticker, !!force);
        if (reqId !== News.stockInfoReqId || News.ticker !== ticker) return;
        News.stockInfoData = res || { ok: false, error: "Empty response" };
      } catch (err) {
        if (reqId !== News.stockInfoReqId || News.ticker !== ticker) return;
        News.stockInfoData = { ok: false, error: String(err) };
      } finally {
        if (reqId === News.stockInfoReqId) {
          News.stockInfoLoading = false;
          if (News.bamsecActiveTab === "info" || News.isSplitView()) News.renderStockInfo();
        }
      }
    },

    renderStockInfo() {
      if (!News.infoView) return;
      if (!News.ticker) {
        News.infoView.replaceChildren();
        return;
      }
      if (!News.stockInfoData && !News.stockInfoLoading) {
        News.loadStockInfo(News.ticker, false);
        return;
      }
      if (News.stockInfoLoading && !News.stockInfoData) {
        News.infoView.replaceChildren(
          U.el("div", { class: "empty" }, U.el("div", { class: "big" }, "🏢"), "Loading company & origin profile…")
        );
        return;
      }

      const d = News.stockInfoData || {};
      if (!d.ok) {
        const retryBtn = U.el("button", {
          type: "button",
          class: "btn sm primary",
          style: "margin-top:10px",
          onclick: () => News.loadStockInfo(News.ticker, true),
        }, "↻ Retry");
        News.infoView.replaceChildren(
          U.el("div", { class: "empty" },
            U.el("div", { class: "big" }, "⚠️"),
            U.el("div", { style: "color:var(--text);font-weight:600;margin-bottom:4px" }, "Unable to load Stock Info"),
            U.el("div", { class: "muted", style: "font-size:12px" }, d.error || "Profile unavailable right now."),
            retryBtn
          )
        );
        return;
      }

      const fmtNum = (n) => (n == null || !Number.isFinite(Number(n))) ? "—" : Number(n).toLocaleString("en-US");
      const kv = (label, val, extraClass = "") => U.el("div", { class: "si-kv" },
        U.el("span", { class: "si-k" }, label),
        U.el("span", { class: "si-v " + extraClass }, val || "—")
      );

      // 1. Origin & Listing Card
      const countryText = d.country || d.location || "Unknown";
      const originBadge = U.el("span", {
        class: "origin-badge " + (d.is_foreign ? "origin-foreign" : "origin-us"),
        title: d.is_foreign
          ? `Non-US issuer origin (${countryText}${d.jurisdiction && d.jurisdiction !== countryText ? ` · Incorporated in ${d.jurisdiction}` : ""})`
          : "United States domestic issuer",
      }, d.is_foreign ? `🌍 ${countryText} · Foreign Issuer` : `🇺🇸 ${countryText}`);

      const exBadge = U.el("span", { class: "si-exchange-badge" }, d.exchange || "US");

      const originRows = [
        kv("Exchange", d.exchange_name && d.exchange_name !== d.exchange ? `${d.exchange} (${d.exchange_name})` : (d.exchange || "—")),
        kv("Country / Origin", countryText, d.is_foreign ? "si-warn" : ""),
        d.location && d.location !== countryText ? kv("Headquarters", d.location) : null,
        d.jurisdiction && d.jurisdiction !== countryText ? kv("Incorporated", `${d.jurisdiction}${d.isin ? ` (${d.isin.slice(0, 2)})` : ""}`, d.is_foreign ? "si-warn" : "") : null,
        kv("Security Type", d.security_type || "Equity"),
        d.founded ? kv("Founded", d.founded) : null,
        d.listed_date ? kv("Listed / IPO", d.listed_date, "num") : null,
        d.isin ? kv("ISIN", d.isin, "num") : null,
        d.cusip ? kv("CUSIP", d.cusip, "num") : null,
      ].filter(Boolean);

      const originCard = U.el("div", { class: "si-card" },
        U.el("div", { class: "si-card-head" },
          U.el("span", {}, "🌐 Origin & Exchange Listing"),
          U.el("div", { class: "spacer" }),
          exBadge,
          originBadge
        ),
        U.el("div", { class: "si-grid" }, ...originRows)
      );

      // 2. Trading & Float Snapshot Card
      const snap = d.snapshot || (News.info && News.info.snapshot) || {};
      const det = d.details || (News.info && News.info.details) || {};
      const b = d.borrow || (News.info && News.info.borrow) || { status: "na", label: "N/A" };
      const bidAsk = (snap.bid != null && snap.ask != null && (snap.bid > 0 || snap.ask > 0))
        ? `$${Number(snap.bid).toFixed(2)}×${snap.bid_size || 0} / $${Number(snap.ask).toFixed(2)}×${snap.ask_size || 0}`
        : "—";
      const range52 = (d.low_52w != null && d.high_52w != null)
        ? `${U.price(d.low_52w)} – ${U.price(d.high_52w)}`
        : "—";
      const floatVal = d.float != null
        ? (d.float_pct != null ? `${U.big(d.float)} (${d.float_pct}%)` : U.big(d.float))
        : "—";

      const statsCard = U.el("div", { class: "si-card" },
        U.el("div", { class: "si-card-head" },
          U.el("span", {}, "📊 Trading & Float Snapshot"),
          U.el("div", { class: "spacer" }),
          U.el("span", { class: "tag-borrow " + b.status }, b.label)
        ),
        U.el("div", { class: "si-grid" },
          kv("Market Cap", U.big(d.mcap), "num"),
          kv("Float", floatVal, "num"),
          kv("Shares Out", U.big(d.shares_outstanding), "num"),
          kv("52W Range", range52, "num"),
          kv("Avg Vol (10d)", U.big(d.avg_vol_10d), "num"),
          kv("Avg Vol (30d)", U.big(d.avg_vol_30d), "num"),
          kv("Bid / Ask", bidAsk, "num"),
          kv("VWAP", snap.vwap > 0 ? U.price(snap.vwap) : "—", "num"),
          kv("Beta (1Y)", d.beta != null ? U.dec(d.beta) : "—", "num"),
          kv("Marginable", det.marginable === true ? "Yes" : (det.marginable === false ? "No" : "—"))
        )
      );

      // 3. Company Profile Card
      let websiteEl = null;
      if (d.website && /^https?:\/\//i.test(d.website)) {
        websiteEl = U.el("button", {
          type: "button",
          class: "btn sm si-web-btn",
          title: `Open ${d.website} in browser`,
          onclick: () => App.api().open_url(d.website),
        }, "🔗 Website ↗");
      }

      const compCard = U.el("div", { class: "si-card" },
        U.el("div", { class: "si-card-head" },
          U.el("span", {}, "🏢 Company Overview"),
          U.el("div", { class: "spacer" }),
          websiteEl
        ),
        U.el("div", { class: "si-company-name" }, d.name || d.symbol),
        U.el("div", { class: "si-grid" },
          kv("Sector", d.sector || "—"),
          kv("Industry", d.industry || "—"),
          kv("Employees", d.employees != null ? fmtNum(d.employees) : "—", "num"),
          kv("CEO", d.ceo || "—")
        ),
        d.summary
          ? U.el("p", { class: "si-summary" }, d.summary)
          : U.el("div", { class: "muted", style: "font-size:11.5px;margin-top:8px" }, "No extended business summary returned for this symbol.")
      );

      // 4. Optional AlphAI Form 4 Insider Trading History Card (Opt-In, disabled by default)
      let insiderCard = null;
      const cfgNews = (App.config && App.config.news) || {};
      if (cfgNews.alphai_insider_enabled) {
        insiderCard = News.renderStockInfoInsiderCard();
      }

      const prevScrollTop = News.infoView.scrollTop;
      News.infoView.replaceChildren(
        U.el("div", { class: "stock-info-stack" }, ...[originCard, statsCard, compCard, insiderCard].filter(Boolean))
      );
      if (prevScrollTop > 0) News.infoView.scrollTop = prevScrollTop;
    },

    renderStockInfoInsiderCard() {
      const st = App.alphai_status || {};
      const sym = News.ticker ? News.ticker.split(":").pop().toUpperCase() : "";
      const td = News.insiderTradesData;
      const items = Array.isArray(News.insiderTradesItems) ? News.insiderTradesItems : [];
      const curFilter = News.insiderTradesFilter || "all";

      const refreshBtn = U.el("button", {
        type: "button",
        class: "btn sm",
        id: "btn-si-insider-refresh",
        disabled: !!News.insiderTradesLoading,
        title: `Fetch full Form 4 insider trade history for ${sym} (up to 200 events/page on all AlphAI plans)`,
        onclick: () => News.loadInsiderTrades(News.ticker, { force: !!td }),
      }, News.insiderTradesLoading ? "Loading…" : (td ? "↻ Refresh" : "✦ Load Insider History"));

      const head = U.el("div", { class: "si-card-head" },
        U.el("img", { src: "img/alphai/alphai-icon-white.svg", alt: "", class: "alphai-btn-icon", width: "12", height: "12" }),
        U.el("span", {}, "🏛️ Insider Trading (Form 4)"),
        U.el("div", { class: "spacer" }),
        td && td.ok && td.cached ? U.el("span", { class: "earn-src-pill" }, "cached") : null,
        refreshBtn
      );

      if (!st.configured) {
        return U.el("div", { class: "si-card si-insider-card", id: "si-insider-card" },
          head,
          U.el("div", { class: "earn-note" }, "Configure your personal AlphAI API key in Settings → News (keys.toml) to load Form 4 insider transaction history."),
          U.el("div", { style: "margin-top:6px;" },
            U.el("button", { type: "button", class: "btn sm primary", onclick: () => window.Settings && Settings.open("news") }, "Open Settings → News")
          )
        );
      }

      if (News.insiderTradesLoading && !items.length) {
        return U.el("div", { class: "si-card si-insider-card", id: "si-insider-card" },
          head,
          U.el("div", { class: "earn-note" }, `Fetching AlphAI Form 4 insider history for ${sym} (up to 200 events/page)…`)
        );
      }

      if (!td) {
        const cfg = (App.config && App.config.news) || {};
        if (cfg.alphai_insider_mode === "auto" && !News.insiderTradesLoading) {
          setTimeout(() => {
            if (!News.insiderTradesData && !News.insiderTradesLoading && News.ticker) {
              News.loadInsiderTrades(News.ticker, { force: false });
            }
          }, 0);
        }
        return U.el("div", { class: "si-card si-insider-card", id: "si-insider-card" },
          head,
          U.el("div", { class: "earn-note" }, "On-demand quota guard: click ✦ Load Insider History above to fetch up to 200 Form 4 P/S/D events per page (joins relevance scores from BamSEC Form 4 when available).")
        );
      }

      if (!td.ok) {
        return U.el("div", { class: "si-card si-insider-card", id: "si-insider-card" },
          head,
          U.el("div", { class: "earn-note" }, `⚠️ ${td.error || td.message || "Unable to load insider trade history."}`)
        );
      }

      // Compute summary KPIs across all loaded rows
      let buyC = 0, sellC = 0, dispC = 0, scoredC = 0, buyVal = 0, sellVal = 0;
      for (const r of items) {
        const tc = String(r.transaction_code || "").toUpperCase();
        const v = Number(r.total_value_usd || 0);
        if (tc === "P") { buyC++; buyVal += Number.isFinite(v) ? v : 0; }
        else if (tc === "S") { sellC++; sellVal += Number.isFinite(v) ? v : 0; }
        else if (tc === "D") { dispC++; }
        if (r.relevance_score != null) scoredC++;
      }

      const kpiBar = U.el("div", { class: "si-insider-kpis" },
        U.el("div", { class: "si-insider-kpi" },
          U.el("span", { class: "si-k" }, "Buys (P)"),
          U.el("span", { class: "si-v num up" }, buyC ? `${buyC} · ${News.formatUsdCompact(buyVal)}` : "0")
        ),
        U.el("div", { class: "si-insider-kpi" },
          U.el("span", { class: "si-k" }, "Sells (S)"),
          U.el("span", { class: "si-v num down" }, sellC ? `${sellC} · ${News.formatUsdCompact(sellVal)}` : "0")
        ),
        U.el("div", { class: "si-insider-kpi" },
          U.el("span", { class: "si-k" }, "Disp (D)"),
          U.el("span", { class: "si-v num" }, String(dispC))
        ),
        U.el("div", { class: "si-insider-kpi" },
          U.el("span", { class: "si-k" }, "Scored"),
          U.el("span", { class: "si-v num" }, String(scoredC))
        )
      );

      // Zero-quota local filter pills
      const filterDefs = [
        ["all", `All (${items.length})`],
        ["P", `Buys P (${buyC})`],
        ["S", `Sells S (${sellC})`],
        ["D", `Disp D (${dispC})`],
        ["scored", `Scored (${scoredC})`],
      ];
      const filterBar = U.el("div", { class: "si-insider-filters" },
        ...filterDefs.map(([val, lbl]) => U.el("button", {
          type: "button",
          class: "bamsec-pill" + (curFilter === val ? " active" : ""),
          onclick: () => {
            News.insiderTradesFilter = val;
            News.renderStockInfo();
          },
        }, lbl))
      );

      const filtered = items.filter((r) => {
        if (curFilter === "all") return true;
        if (curFilter === "scored") return r.relevance_score != null;
        return String(r.transaction_code || "").toUpperCase() === curFilter;
      });

      let bodyNode;
      if (!items.length) {
        bodyNode = U.el("div", { class: "earn-note" }, `No Form 4 non-derivative P/S/D insider transactions found for ${sym}.`);
      } else if (!filtered.length) {
        bodyNode = U.el("div", { class: "earn-note" }, "No loaded insider events match this filter.");
      } else {
        const tbody = U.el("tbody", {},
          ...filtered.map((r) => {
            const ci = News.insiderCodeLabel(r.transaction_code);
            const roleTxt = News.insiderRoleCompact(r);
            const sc = r.relevance_score;
            const scTier = sc != null ? (sc >= 8 ? "high" : (sc >= 5 ? "mid" : "low")) : "low";
            const validUrl = (r.url && /^https?:\/\//i.test(r.url)) ? r.url : "";
            const nameCell = validUrl
              ? U.el("button", {
                  type: "button",
                  class: "si-insider-link",
                  title: `Open Form 4 filing (${r.accession || sym})`,
                  onclick: () => App.api().open_url(validUrl),
                }, r.insider_name || "Insider", " ↗")
              : U.el("span", { class: "si-insider-name" }, r.insider_name || "Insider");

            return U.el("tr", {},
              U.el("td", { class: "num muted" }, r.date || (r.transaction_date || "").slice(0, 10) || "—"),
              U.el("td", {},
                nameCell,
                roleTxt ? U.el("div", { class: "si-insider-role" }, roleTxt, r.ownership_type ? ` · ${r.ownership_type}` : "") : null
              ),
              U.el("td", {}, U.el("span", { class: `tag-insider-code ${ci.cls}` }, ci.short)),
              U.el("td", { class: "num" },
                News.formatUsdCompact(r.total_value_usd),
                r.shares ? U.el("div", { class: "si-insider-sub num" }, `${U.big(r.shares, 1)} sh${r.price_per_share ? ` @ $${Number(r.price_per_share).toFixed(2)}` : ""}`) : null
              ),
              U.el("td", { class: "num" },
                sc != null
                  ? U.el("span", { class: `tag-insider-score ${scTier}`, title: r.score_joined ? `Joined via news_uid (${sc}/10)` : `Relevance ${sc}/10` }, `${sc}/10`)
                  : U.el("span", { class: "muted" }, "—")
              )
            );
          })
        );
        bodyNode = U.el("div", { class: "si-insider-table-wrap" },
          U.el("table", { class: "si-insider-table" },
            U.el("thead", {},
              U.el("tr", {},
                U.el("th", {}, "Date"),
                U.el("th", {}, "Insider / Role"),
                U.el("th", {}, "Type"),
                U.el("th", {}, "Value"),
                U.el("th", {}, "Score")
              )
            ),
            tbody
          )
        );
      }

      const pageErrBanner = News.insiderTradesPageError
        ? U.el("div", { class: "earn-note", style: "margin-top:6px;" }, `⚠️ ${News.insiderTradesPageError}`)
        : null;

      const moreBtn = News.insiderTradesNextCursor
        ? U.el("div", { style: "margin-top:8px;text-align:center;" },
            U.el("button", {
              type: "button",
              class: "btn sm",
              disabled: !!News.insiderTradesLoading,
              onclick: () => News.loadInsiderTrades(News.ticker, { append: true }),
            }, News.insiderTradesLoading ? "Loading page…" : "Load Next Page")
          )
        : null;

      return U.el("div", { class: "si-card si-insider-card", id: "si-insider-card" },
        head,
        kpiBar,
        filterBar,
        bodyNode,
        pageErrBanner,
        moreBtn
      );
    },

    matchesBamsecFilter(filing, filter) {
      if (!filing) return false;
      if (!filter || filter === "all") return true;
      if (filing.group === filter) return true;
      if (filter === "offering" && filing.offering_related) return true;
      return false;
    },

    renderBamsecRow(f, hintVerb = "open") {
      const showOfferingSub = f.group !== "offering" && !!f.offering_related;
      const reasonSuffix = showOfferingSub && f.offering_reason ? ` · ${f.offering_reason}` : "";
      const insEvents = Array.isArray(f.alphai_insider_events) ? f.alphai_insider_events : [];
      const insBadges = insEvents.map((ev) => {
        const ci = News.insiderCodeLabel(ev.transaction_code);
        const valTxt = ev.total_value_usd != null ? ` ${News.formatUsdCompact(ev.total_value_usd)}` : "";
        const scTxt = ev.relevance_score != null ? ` · ${ev.relevance_score}/10` : "";
        const ownTxt = ev.ownership_type ? ` (${ev.ownership_type})` : "";
        const roleTxt = News.insiderRoleCompact(ev);
        return U.el("span", {
          class: `tag-insider-code ${ci.cls}`,
          title: `${ev.insider_name || "Insider"}${roleTxt ? ` · ${roleTxt}` : ""}${ownTxt}: ${ci.full}${valTxt}${scTxt}`,
        }, `${ci.short}${valTxt}${scTxt}`);
      });

      return U.el("div", {
        class: "bamsec-filing-row" + (showOfferingSub ? " is-offering-news" : "") + (insBadges.length ? " is-insider-enriched" : ""),
        title: `[${f.form}] ${f.title} (${f.date})${reasonSuffix} — Click to ${hintVerb} on BamSEC`,
        onclick: () => App.api().open_url(f.url)
      },
        U.el("span", { class: `tag-form ${f.group}` }, f.form),
        showOfferingSub
          ? U.el("span", {
            class: "tag-form-sub offering",
            title: f.offering_reason ? `Offering disclosure (${f.offering_reason})` : "Offering-related disclosure"
          }, "OFFERING")
          : null,
        f.alphai_enriched
          ? U.el("span", {
            class: "tag-form-sub alphai",
            title: f.alphai_stage ? `Enriched via AlphAI (${f.alphai_stage})` : "Enriched via AlphAI"
          },
            U.el("img", { src: "img/alphai/alphai-icon-white.svg", alt: "", class: "alphai-pill-icon", width: "9", height: "9" }),
            f.alphai_stage ? `ALPHAI·${String(f.alphai_stage).toUpperCase()}` : "ALPHAI"
          )
          : null,
        ...insBadges,
        U.el("span", { class: "bamsec-filing-title" }, f.title),
        U.el("span", { class: "bamsec-filing-date" }, f.date),
        U.el("span", { class: "bamsec-filing-link" }, "↗")
      );
    },

    renderBamsecDrawer() {
      if (!News.drawer) return;
      const cfg = App.config.news || {};
      if (cfg.bamsec_enabled === false || cfg.bamsec_mode === "tabs") {
        News.drawer.style.display = "none";
        return;
      }

      const data = News.getEffectiveBamsecData();
      if (!data || !data.ticker) {
        News.drawer.style.display = "none";
        return;
      }

      News.drawer.style.display = "";
      const total = data.total || 0;
      const isOpen = cfg.bamsec_drawer_open !== false;
      News.drawer.classList.toggle("collapsed", !isOpen);

      const all = data.all_filings || [];
      const newsCount = all.filter((f) => News.matchesBamsecFilter(f, "news")).length;
      const offeringCount = all.filter((f) => News.matchesBamsecFilter(f, "offering")).length;
      const ownCount = all.filter((f) => News.matchesBamsecFilter(f, "ownership")).length;
      const finCount = all.filter((f) => News.matchesBamsecFilter(f, "financial")).length;

      const arrow = U.el("span", { class: "bamsec-drawer-arrow" }, "▼");
      const title = U.el("span", { class: "bamsec-drawer-title" }, "⚡ BamSEC SEC Filings");
      const badge = U.el("span", { class: "bamsec-drawer-badge" }, `${total} Filings`);

      const summaryParts = [];
      if (newsCount) summaryParts.push(`News: ${newsCount}`);
      if (offeringCount) summaryParts.push(`Dilution: ${offeringCount}`);
      if (ownCount) summaryParts.push(`Insiders: ${ownCount}`);
      const summaryText = summaryParts.length ? `(${summaryParts.join(" · ")})` : "";
      const summaryEl = U.el("span", { class: "bamsec-drawer-summary" }, summaryText);

      const extBtn = U.el("button", {
        class: "bamsec-ext-btn",
        title: "Open full company filings page on BamSEC.com",
        onclick: (e) => {
          e.stopPropagation();
          App.api().open_url(data.bamsec_url || `https://www.bamsec.com/search?q=${data.ticker}`);
        }
      }, "BamSEC ↗");

      const modeBtn = U.el("button", {
        class: "btn-mode-toggle",
        title: "Switch layout to Sub-Tabs mode",
        onclick: (e) => {
          e.stopPropagation();
          News.toggleLayoutMode();
        }
      }, "⊞ Tabs");

      const alphaiBtn = News.renderAlphaiControl(data.ticker);
      const insiderBtn = News.renderAlphaiInsiderControl(data.ticker);

      const head = U.el("div", { class: "bamsec-drawer-head" },
        arrow, title, badge, summaryEl,
        U.el("div", { class: "spacer" }),
        alphaiBtn, insiderBtn, extBtn, modeBtn
      );
      head.onclick = () => News.toggleDrawer();

      // Drawer body with category pills & filings list
      const currentFilter = News.bamsecDrawerFilter || "all";
      const pillFilters = [
        ["all", `All (${total})`],
        ["news", `News 8-K/6-K (${newsCount})`],
        ["offering", `Offerings & Dilution (${offeringCount})`],
        ["ownership", `Ownership (${ownCount})`],
        ["financial", `Financials (${finCount})`],
      ];

      const pillsWrap = U.el("div", { class: "bamsec-pills" },
        pillFilters.map(([fVal, fLabel]) => {
          const p = U.el("button", {
            class: "bamsec-pill" + (currentFilter === fVal ? " active" : ""),
            onclick: (e) => {
              e.stopPropagation();
              News.bamsecDrawerFilter = fVal;
              News.renderBamsecDrawer();
            }
          }, fLabel);
          return p;
        })
      );

      const filteredFilings = currentFilter === "all"
        ? all
        : all.filter((f) => News.matchesBamsecFilter(f, currentFilter));
      const rows = filteredFilings.map((f) => News.renderBamsecRow(f, "open"));

      const listWrap = U.el("div", { class: "bamsec-filing-list" },
        rows.length ? rows : U.el("div", { class: "muted", style: "padding:8px 4px;font-size:11.5px" }, "No filings in this category.")
      );

      const prevList = News.drawer.querySelector(".bamsec-filing-list");
      const prevScrollTop = prevList ? prevList.scrollTop : 0;
      const alphaiPanel = News.renderAlphaiFindingsPanel(data);
      const insiderPanel = News.renderAlphaiInsiderFindingsPanel(data);
      const body = U.el("div", { class: "bamsec-drawer-body" }, alphaiPanel, insiderPanel, pillsWrap, listWrap);
      News.drawer.replaceChildren(head, body);
      if (prevScrollTop > 0) listWrap.scrollTop = prevScrollTop;
    },

    renderBamsecFullView() {
      if (!News.fullView) return;
      const data = News.getEffectiveBamsecData();
      if (!data || !data.ticker) {
        News.fullView.replaceChildren(
          U.el("div", { class: "empty" },
            News.bamsecLoading ? "Loading BamSEC filings…" : "No BamSEC filings available for this symbol.")
        );
        return;
      }

      const total = data.total || 0;
      const all = data.all_filings || [];

      const searchInput = U.el("input", {
        type: "text",
        class: "bamsec-search-input",
        placeholder: "Filter filings (e.g. shelf, dividend)...",
        value: News.bamsecSearchTerm || ""
      });

      const extBtn = U.el("button", {
        class: "btn-bamsec-link",
        onclick: () => App.api().open_url(data.bamsec_url || `https://www.bamsec.com/search?q=${data.ticker}`)
      }, "Open Company Page ↗");

      const alphaiBtn = News.renderAlphaiControl(data.ticker);
      const insiderBtn = News.renderAlphaiInsiderControl(data.ticker);

      const fullHead = U.el("div", { class: "bamsec-full-head" },
        U.el("div", {},
          U.el("div", { class: "bamsec-full-company" }, data.company || data.ticker),
          U.el("div", { class: "muted", style: "font-size:11px;margin-top:2px;" }, `${total} official SEC filings indexed on BamSEC`)
        ),
        U.el("div", { style: "display:flex;align-items:center;gap:8px;flex-wrap:wrap" }, alphaiBtn, insiderBtn, searchInput, extBtn)
      );

      const newsCount = all.filter((f) => News.matchesBamsecFilter(f, "news")).length;
      const offeringCount = all.filter((f) => News.matchesBamsecFilter(f, "offering")).length;
      const ownCount = all.filter((f) => News.matchesBamsecFilter(f, "ownership")).length;
      const finCount = all.filter((f) => News.matchesBamsecFilter(f, "financial")).length;

      const pillFilters = [
        ["all", `All (${total})`],
        ["news", `News 8-K/6-K (${newsCount})`],
        ["offering", `Offerings & Dilution (${offeringCount})`],
        ["ownership", `Ownership (${ownCount})`],
        ["financial", `Financials (${finCount})`],
      ];

      const pillsWrap = U.el("div", { class: "bamsec-pills" });
      const resultsWrap = U.el("div", { class: "bamsec-results-body" });

      const renderResults = () => {
        const currentFilter = News.bamsecFilter || "all";
        pillsWrap.replaceChildren(
          ...pillFilters.map(([fVal, fLabel]) => U.el("button", {
            class: "bamsec-pill" + (currentFilter === fVal ? " active" : ""),
            onclick: () => {
              News.bamsecFilter = fVal;
              renderResults();
            }
          }, fLabel))
        );

        const term = (News.bamsecSearchTerm || "").toLowerCase().trim();
        let matched = all;
        if (currentFilter !== "all") {
          matched = matched.filter((f) => News.matchesBamsecFilter(f, currentFilter));
        }
        if (term) {
          matched = matched.filter((f) => (
            f.title.toLowerCase().includes(term) ||
            f.form.toLowerCase().includes(term) ||
            (f.category && f.category.toLowerCase().includes(term)) ||
            (f.offering_reason && f.offering_reason.toLowerCase().includes(term))
          ));
        }

        const sections = [];
        const cats = data.categories || {};
        const catNames = Object.keys(cats);

        if (catNames.length && currentFilter === "all" && !term) {
          for (const cName of catNames) {
            const cItems = cats[cName] || [];
            if (!cItems.length) continue;
            const cRows = cItems.map((f) => News.renderBamsecRow(f, "view"));

            sections.push(U.el("div", { class: "bamsec-cat-section" },
              U.el("div", { class: "bamsec-cat-head" },
                U.el("span", {}, cName),
                U.el("span", { class: "muted num" }, `${cItems.length}`)
              ),
              U.el("div", {}, ...cRows)
            ));
          }
        } else {
          const rows = matched.map((f) => News.renderBamsecRow(f, "view"));

          sections.push(U.el("div", { class: "bamsec-cat-section" },
            rows.length ? rows : U.el("div", { class: "muted", style: "padding:12px 4px;font-size:12px" }, "No matching filings found.")
          ));
        }

        resultsWrap.replaceChildren(...sections);
      };

      searchInput.oninput = () => {
        News.bamsecSearchTerm = searchInput.value;
        renderResults();
      };

      const prevScrollTop = News.fullView.scrollTop;
      const activeEl = document.activeElement;
      const wasSearching = !!(activeEl && activeEl.classList && activeEl.classList.contains("bamsec-search-input") && News.fullView.contains(activeEl));
      const selStart = wasSearching ? activeEl.selectionStart : null;
      const selEnd = wasSearching ? activeEl.selectionEnd : null;
      const alphaiPanel = News.renderAlphaiFindingsPanel(data);
      const insiderPanel = News.renderAlphaiInsiderFindingsPanel(data);
      renderResults();
      News.fullView.replaceChildren(...[fullHead, alphaiPanel, insiderPanel, pillsWrap, resultsWrap].filter(Boolean));
      if (wasSearching) {
        try { searchInput.focus({ preventScroll: true }); } catch (e) { searchInput.focus(); }
        if (selStart != null && selEnd != null) {
          try { searchInput.setSelectionRange(selStart, selEnd); } catch (e) {}
        }
      }
      if (prevScrollTop > 0) News.fullView.scrollTop = prevScrollTop;
    },

    toggleDrawer(forceOpen) {
      const cfg = App.config.news || {};
      const willOpen = forceOpen != null ? forceOpen : !cfg.bamsec_drawer_open;
      cfg.bamsec_drawer_open = willOpen;
      App.saveConfig(true);
      if (News.drawer) {
        News.drawer.classList.toggle("collapsed", !willOpen);
      }
    },

    toggleLayoutMode() {
      const cfg = App.config.news || {};
      const newMode = (cfg.bamsec_mode === "tabs") ? "drawer" : "tabs";
      cfg.bamsec_mode = newMode;
      App.saveConfig(true);
      U.toast("info", "Layout Updated", `BamSEC view switched to ${newMode === "tabs" ? "Sub-Tabs" : "Collapsible Drawer"}.`);
      if (News.modeToggleBtn) {
        News.modeToggleBtn.textContent = newMode === "tabs" ? "⊟ Drawer" : "⊞ Tabs";
      }
      News.renderBamsec();
    },

    switchSubtab(tab) {
      News.bamsecActiveTab = tab;
      News.renderBamsec();
      if (tab === "radar") {
        News.stopAiNewsPoll();
        if (!News.radarData && !News.radarLoading) {
          News.loadRadar(false);
        } else {
          News.scheduleRadarPoll();
        }
        return;
      }
      News.stopRadarPoll();
      if (tab === "ai_news") {
        const st = App.alphai_status || {};
        // Auto-load on Basic/Pro when opening AI News; on Free tier, user clicks Fetch to protect 100/day budget
        if (st.configured && (st.tier || "free") !== "free" && !News.aiNewsData && !News.aiNewsLoading) {
          News.loadAiNews({ force: false });
        } else {
          News.scheduleAiNewsPoll();
        }
        return;
      }
      News.stopAiNewsPoll();
      if ((tab === "info" || News.isSplitView()) && News.ticker && !News.stockInfoData && !News.stockInfoLoading) {
        News.loadStockInfo(News.ticker, false);
      }
      if (tab === "earnings" && News.ticker && News.isEarningsEnabled() && !News.earningsData && !News.earningsLoading) {
        News.loadEarnings(News.ticker, false);
      }
      if (News.isSplitView()) {
        if (tab === "info" && News.infoView) News.infoView.scrollTop = 0;
        if (tab === "wire" && News.list) News.list.scrollTop = 0;
      }
    },

    captureWireScrollAnchor() {
      const list = News.list;
      if (!list) return null;
      const scrollTop = list.scrollTop;
      if (scrollTop <= 2) return { atTop: true, scrollTop: 0, id: null, offset: 0 };
      const listRect = list.getBoundingClientRect();
      const items = list.querySelectorAll(".news-item[data-id]");
      let anchorEl = null;
      // Prefer an expanded article currently intersecting the top of the viewport
      for (const el of items) {
        const r = el.getBoundingClientRect();
        if (r.bottom > listRect.top + 1) {
          anchorEl = el;
          break;
        }
      }
      if (!anchorEl) return { atTop: false, scrollTop, id: null, offset: 0 };
      return {
        atTop: false,
        scrollTop,
        id: anchorEl.dataset.id || null,
        offset: anchorEl.getBoundingClientRect().top - listRect.top,
      };
    },

    restoreWireScrollAnchor(anchor) {
      const list = News.list;
      if (!list || !anchor) return;
      if (anchor.atTop) {
        list.scrollTop = 0;
        return;
      }
      if (anchor.id) {
        const items = list.querySelectorAll(".news-item[data-id]");
        let targetEl = null;
        for (const el of items) {
          if (el.dataset.id === anchor.id) {
            targetEl = el;
            break;
          }
        }
        if (targetEl) {
          const listRect = list.getBoundingClientRect();
          const newOffset = targetEl.getBoundingClientRect().top - listRect.top;
          const delta = newOffset - anchor.offset;
          if (Math.abs(delta) >= 0.5) {
            list.scrollTop = Math.max(0, list.scrollTop + delta);
          }
          return;
        }
      }
      list.scrollTop = anchor.scrollTop;
    },

    render(items, freshIds, total) {
      const h = App.config.news.recency_hours;
      const recLbl = h >= 24 && h % 24 === 0 ? `${h / 24}d` : `${h}h`;
      News.count.textContent = `${items.length} of ${total}`;
      if (!items.length) {
        News.list.replaceChildren(U.el("div", { class: "empty" }, U.el("div", { class: "big" }, "🌙"),
          `No ${App.config.news.benzinga_only ? "Benzinga " : ""}news in the last ${recLbl}.`));
        return;
      }

      const anchor = News.captureWireScrollAnchor();

      // Index existing .news-item nodes by data-id so expanded .story-wrap bodies and selections stay mounted in place
      const existingMap = new Map();
      News.list.querySelectorAll(":scope > .news-item[data-id]").forEach((node) => {
        if (node.dataset.id) existingMap.set(node.dataset.id, node);
      });

      const desired = [];
      const nowSec = Date.now() / 1000;
      for (const it of items) {
        const hot = nowSec - it.published < 3600;
        const isOpen = News.open.has(it.id);
        const isFresh = freshIds.has(it.id);
        let el = existingMap.get(it.id);
        if (el) {
          el.classList.toggle("fresh", isFresh);
          el.classList.toggle("open", isOpen);
          el.dataset.link = it.link || "";
          const ageEl = el.querySelector(":scope > .news-meta > .age");
          if (ageEl) {
            ageEl.textContent = U.ago(it.published);
            ageEl.classList.toggle("hot", hot);
          }
          const hasStoryWrap = !!el.querySelector(":scope > .story-wrap");
          if (isOpen && !hasStoryWrap) {
            News.expand(el, it.id);
          } else if (!isOpen && hasStoryWrap) {
            el.querySelector(":scope > .story-wrap").remove();
          }
        } else {
          const prov = it.provider === "benzinga" ? "benzinga" : (it.provider === "finnhub" ? "finnhub" : (it.source || it.provider));
          const provLabel = it.provider === "finnhub"
            ? ((it.source && it.source.toLowerCase() !== "finnhub") ? `${it.source} · Finnhub` : "Finnhub")
            : (it.source || it.provider);
          el = U.el("div", { class: "news-item" + (isFresh ? " fresh" : "") + (isOpen ? " open" : ""), "data-id": it.id, "data-link": it.link },
            U.el("div", { class: "news-meta" },
              U.el("span", { class: "prov " + prov }, provLabel),
              U.el("span", { class: "num" }, U.timeET(it.published, false) + " ET"),
              U.el("span", { class: "age" + (hot ? " hot" : "") }, U.ago(it.published))),
            U.el("div", { class: "news-title" }, it.title),
            it.summary ? U.el("div", { class: "news-summary", style: "font-size:11.5px;color:var(--muted);margin-top:4px;line-height:1.4;" }, it.summary) : null);
          if (isOpen) News.expand(el, it.id);
        }
        desired.push(el);
      }

      // Reconcile children in place without detaching already-ordered nodes
      const desiredSet = new Set(desired);
      Array.from(News.list.children).forEach((child) => {
        if (!desiredSet.has(child)) child.remove();
      });
      let cursor = News.list.firstElementChild;
      for (const node of desired) {
        if (node === cursor) {
          cursor = cursor.nextElementSibling;
        } else {
          News.list.insertBefore(node, cursor);
        }
      }

      News.restoreWireScrollAnchor(anchor);
    },

    onClick(e) {
      const act = e.target.closest("[data-act]");
      const item = e.target.closest(".news-item");
      if (!item) return;
      if (act) {
        e.stopPropagation();
        if (act.dataset.act === "open") App.api().open_url(item.dataset.link);
        return;
      }
      if (e.target.closest(".story")) return;
      const id = item.dataset.id;
      if (News.open.has(id)) { News.open.delete(id); item.classList.remove("open"); const s = U.$(".story-wrap", item); s && s.remove(); }
      else { News.open.add(id); item.classList.add("open"); News.expand(item, id); }
    },

    _renderStoryWrap(wrap, story) {
      wrap.replaceChildren(
        U.el("div", { class: "story", html: (story && story.html) || "<i>No story text available — open the article.</i>" }),
        U.el("div", { class: "story-actions" }, U.el("button", { class: "btn sm", "data-act": "open" }, "Open article ↗"))
      );
    },

    async expand(item, id) {
      const existing = item.querySelector(":scope > .story-wrap");
      if (existing) return;
      const cached = News.storyCache.get(id);
      if (cached !== undefined) {
        // Refresh LRU recency on hit
        News.storyCache.delete(id);
        News.storyCache.set(id, cached);
        const wrap = U.el("div", { class: "story-wrap" });
        News._renderStoryWrap(wrap, cached);
        item.append(wrap);
        return;
      }
      const wrap = U.el("div", { class: "story-wrap" }, U.el("div", { class: "story muted" }, "Loading story…"));
      item.append(wrap);
      const s = await App.api().get_story(id);
      if (s && s.html) {
        if (News.storyCache.size >= 50) {
          const oldest = News.storyCache.keys().next().value;
          if (oldest !== undefined) News.storyCache.delete(oldest);
        }
        News.storyCache.set(id, s);
      }
      if (!News.open.has(id) || !wrap.isConnected) return;
      News._renderStoryWrap(wrap, s);
    },

    closeAllStories() {
      News.open.clear();
      if (News.list) {
        U.$$(".news-item.open", News.list).forEach((item) => {
          item.classList.remove("open");
          const s = item.querySelector(".story-wrap");
          if (s) s.remove();
        });
      }
    },

    openFirstStory() {
      if (!News.list) return false;
      const firstItem = News.list.querySelector(".news-item");
      if (firstItem) {
        firstItem.click();
        firstItem.scrollIntoView({ block: "nearest", behavior: "smooth" });
        return true;
      }
      return false;
    },
  };
  window.News = News;
})();
