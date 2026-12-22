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
    alphaiOverlay: null,
    alphaiLoading: false,
    alphaiReqId: 0,
    alphaiPanelOpen: false,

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
      News.subtabBamsec = U.$("#subtab-bamsec");
      News.tabBadge = U.$("#bamsec-tab-badge");
      News.splitToggleBtn = U.$("#btn-news-split-toggle");
      News.modeToggleBtn = U.$("#btn-bamsec-mode-toggle");
      News.drawer = U.$("#bamsec-drawer");
      News.splitHost = U.$("#news-split-host");
      News.wirePane = U.$("#news-wire-pane");
      News.splitBar = U.$("#news-info-split-bar");
      News.infoView = U.$("#stock-info-view");
      News.fullView = U.$("#bamsec-full-view");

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
      if (News.subtabBamsec) {
        News.subtabBamsec.onclick = () => News.switchSubtab("bamsec");
      }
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
      rec.onchange = () => { App.config.news.recency_hours = +rec.value; App.saveConfig(true); News.load(false); };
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
      if (News.fullView) News.fullView.style.display = "none";
      News.renderChips();
    },

    async select(ticker, info) {
      if (News.ticker !== ticker) {
        News.seen = new Set();
        News.open = new Set();
        News.bamsecData = null;
        News.bamsecSearchTerm = "";
        News.stockInfoData = null;
        News.stockInfoLoading = false;
        News.alphaiOverlay = null;
        News.alphaiLoading = false;
        News.alphaiPanelOpen = false;
      }
      // Always return to wire news tab when selecting any ticker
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

      News.list.replaceChildren(U.el("div", { class: "empty" }, "Loading news…"));
      if (News.isSplitView()) {
        News.loadStockInfo(ticker, false);
      }
      await News.load(false, true);

      // Trigger BamSEC filing load
      News.bamsecActiveTab = "wire";
      const cfg = App.config.news || {};
      if (cfg.bamsec_enabled !== false) {
        News.loadBamsec(ticker, false);
      } else {
        News.bamsecData = null;
        News.renderBamsec();
      }

      clearInterval(News.timer);
      News.timer = setInterval(() => {
        News.load(true);
        const c = App.config.news || {};
        if (c.bamsec_enabled !== false) {
          News.loadBamsec(News.ticker, false);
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
        if (News.bamsecActiveTab === "info" || News.isSplitView() || News.stockInfoData) News.loadStockInfo(News.ticker, true);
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
            U.el("div", { class: "name" }, sym, " ", addBtn, " ", banBtn,
              i.sp != null ? U.el("span", { class: "num", style: "font-weight:500;margin-left:6px" }, U.price(i.sp)) : null,
              i.sc != null ? U.el("span", { class: "num " + U.cls(i.sc), style: "font-weight:600;margin-left:6px;font-size:12.5px" }, U.pct(i.sc)) : null,
              bTag,
              bamsecBadge),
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
          // Non-blocking AlphAI overlay only triggers automatically when explicitly set to "auto"
          if (cfg.alphai_enabled && cfg.alphai_mode === "auto") {
            News.loadAlphai(ticker, false);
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

    getEffectiveBamsecData() {
      const base = News.bamsecData;
      if (!base) return null;
      const ov = News.alphaiOverlay;
      const matches = (ov && ov.ok && ov.matches_by_accession) ? ov.matches_by_accession : null;
      if (!matches || !Object.keys(matches).length) return base;

      const matchedAccs = new Set();
      const enrich = (item) => {
        if (!item || !item.accession || !matches[item.accession]) return item;
        matchedAccs.add(item.accession);
        const hit = matches[item.accession];
        const label = hit.label || (hit.stage ? `AlphAI · Offering (${hit.stage})` : "AlphAI · Offering");
        const prevReason = String(item.offering_reason || "").trim();
        const mergedReason = !prevReason
          ? label
          : (prevReason.toLowerCase().includes("alphai") ? prevReason : `${prevReason} · ${label}`);
        return Object.assign({}, item, {
          offering_related: true,
          alphai_enriched: true,
          alphai_stage: hit.stage || "",
          alphai_verified: !!hit.verified,
          alphai_items: hit.items || [],
          alphai_summary: hit.summary || "",
          offering_reason: mergedReason,
        });
      };

      const nextAll = (base.all_filings || []).map(enrich);
      const nextCats = {};
      if (base.categories && typeof base.categories === "object") {
        for (const [k, list] of Object.entries(base.categories)) {
          nextCats[k] = Array.isArray(list) ? list.map(enrich) : list;
        }
      }

      // Surface AlphAI offering 8-Ks beyond BamSEC's truncated top-N preview (deduplicated by accession)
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

    onConfigChanged() {
      const cfg = App.config.news || {};
      if (cfg.bamsec_enabled === false) {
        News.bamsecData = null;
        News.bamsecActiveTab = "wire";
        News.renderBamsec();
        News.renderHead();
      } else {
        News.renderBamsec();
        News.renderHead();
        if (News.ticker && !News.bamsecData) {
          News.loadBamsec(News.ticker, false);
        }
      }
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
      const mode = cfg.bamsec_mode || "drawer";
      const hasTicker = !!News.ticker;
      const splitOn = News.isSplitView();

      if (!hasTicker) {
        if (News.pane) News.pane.classList.remove("split-active");
        if (News.subtabs) News.subtabs.style.display = "none";
        if (News.drawer) News.drawer.style.display = "none";
        if (News.splitHost) {
          News.splitHost.style.display = "";
          News.splitHost.classList.remove("is-split");
        }
        if (News.wirePane) News.wirePane.style.display = "";
        if (News.splitBar) News.splitBar.style.display = "none";
        if (News.infoView) News.infoView.style.display = "none";
        if (News.fullView) News.fullView.style.display = "none";
        if (News.tools) News.tools.style.display = "";
        if (News.list) News.list.style.display = "";
        return;
      }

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
      const showingBamsecFull = bamsecEnabled && mode === "tabs" && active === "bamsec";
      if (News.pane) News.pane.classList.toggle("split-active", splitOn && !showingBamsecFull);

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

      News.infoView.replaceChildren(
        U.el("div", { class: "stock-info-stack" }, originCard, statsCard, compCard)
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
      return U.el("div", {
        class: "bamsec-filing-row" + (showOfferingSub ? " is-offering-news" : ""),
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

      const head = U.el("div", { class: "bamsec-drawer-head" },
        arrow, title, badge, summaryEl,
        U.el("div", { class: "spacer" }),
        alphaiBtn, extBtn, modeBtn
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

      const alphaiPanel = News.renderAlphaiFindingsPanel(data);
      const body = U.el("div", { class: "bamsec-drawer-body" }, alphaiPanel, pillsWrap, listWrap);
      News.drawer.replaceChildren(head, body);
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

      const fullHead = U.el("div", { class: "bamsec-full-head" },
        U.el("div", {},
          U.el("div", { class: "bamsec-full-company" }, data.company || data.ticker),
          U.el("div", { class: "muted", style: "font-size:11px;margin-top:2px;" }, `${total} official SEC filings indexed on BamSEC`)
        ),
        U.el("div", { style: "display:flex;align-items:center;gap:8px;flex-wrap:wrap" }, alphaiBtn, searchInput, extBtn)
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

      const alphaiPanel = News.renderAlphaiFindingsPanel(data);
      renderResults();
      News.fullView.replaceChildren(...[fullHead, alphaiPanel, pillsWrap, resultsWrap].filter(Boolean));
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
      if ((tab === "info" || News.isSplitView()) && News.ticker && !News.stockInfoData && !News.stockInfoLoading) {
        News.loadStockInfo(News.ticker, false);
      }
      if (News.isSplitView()) {
        if (tab === "info" && News.infoView) News.infoView.scrollTop = 0;
        if (tab === "wire" && News.list) News.list.scrollTop = 0;
      }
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
      const frag = document.createDocumentFragment();
      for (const it of items) {
        const hot = Date.now() / 1000 - it.published < 3600;
        const prov = it.provider === "benzinga" ? "benzinga" : (it.source || it.provider);
        const el = U.el("div", { class: "news-item" + (freshIds.has(it.id) ? " fresh" : "") + (News.open.has(it.id) ? " open" : ""), "data-id": it.id, "data-link": it.link },
          U.el("div", { class: "news-meta" },
            U.el("span", { class: "prov " + prov }, it.source || it.provider),
            U.el("span", { class: "num" }, U.timeET(it.published, false) + " ET"),
            U.el("span", { class: "age" + (hot ? " hot" : "") }, U.ago(it.published))),
          U.el("div", { class: "news-title" }, it.title),
          it.summary ? U.el("div", { class: "news-summary", style: "font-size:11.5px;color:var(--muted);margin-top:4px;line-height:1.4;" }, it.summary) : null);
        frag.append(el);
        if (News.open.has(it.id)) News.expand(el, it.id);
      }
      News.list.replaceChildren(frag);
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

    async expand(item, id) {
      const wrap = U.el("div", { class: "story-wrap" }, U.el("div", { class: "story muted" }, "Loading story…"));
      item.append(wrap);
      const s = await App.api().get_story(id);
      wrap.replaceChildren(
        U.el("div", { class: "story", html: (s && s.html) || "<i>No story text available — open the article.</i>" }),
        U.el("div", { class: "story-actions" }, U.el("button", { class: "btn sm", "data-act": "open" }, "Open article ↗")));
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
