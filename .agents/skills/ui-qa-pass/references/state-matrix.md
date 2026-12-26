# NewsAlerts UI QA State Matrix

Use this matrix before starting an integrated browser QA pass to ensure changed terminal surfaces are verified thoroughly.

## 1. Terminal Viewports

### Default Delivery Viewports
Verify every UI change across these four standard desktop viewports:
| Viewport (CSS px) | Purpose |
| :--- | :--- |
| `3840 x 2160` | 4K / 2160p ultra-wide / high-DPI trading display (verifies scaling, table column balance, and crisp panel spacing) |
| `2560 x 1440` | QHD / 1440p high-DPI trading monitor (multi-tab topbar, full Screener + News + Tape density; **sole canonical resolution for Docs, Hero, Pages, and Issue evidence screenshots**) |
| `1920 x 1080` | FHD / 1080p standard full-HD desktop monitor (maximized terminal layout) |
| `1600 x 900` | Default 900p institutional desktop layout (wide topbar, Screener + News + Tape splitters) |

### Narrow / Overflow Debugging Viewports (On-Demand Only)
Skip these viewports during routine feature delivery; use them only when specifically debugging narrow-window or overflow bugs:
| Viewport (CSS px) | Purpose |
| :--- | :--- |
| `1024 x 768` | Compact laptop / side-by-side monitor layout |
| `820 x 900` | Narrow docked window (triggers `#topbar.has-overflow` left/right scroll arrows) |
| `640 x 520` | Minimum native `pywebview` window size (`min_size=(640, 520)`) |

## 2. Core Terminal Surfaces
- **Topbar (`#topbar`, `#topbar-track`)**: Brand + version badge, Screener tabs (`+`, `⧉`, `×`, bell, rename), Session selector, Banned filter pill, TradingView & Scanner status pills, Volume triangle scrubber, Prevent Lock toggle, Audio Mute bell, Telegram bell, Alerts Log drawer button, Settings button, Left/Right scroll arrows.
- **Filter Bar (`#filters`)**: Active filter chips, edit popovers, `✕` removal, `+ Add filter`.
- **Screener Pane (`#screener-pane`)**: Empty/loading state, sorted headers, row selection, `+` watchlist quick-add, `🚫` ban button.
- **News & BamSEC Pane (`#news-pane`)**: Watchlist selector bar, custom symbol search, Wire News headlines, BamSEC Drawer vs Sub-Tabs mode, BamSEC disabled opt-out state.
- **Tape Pane (`#tape-host` & `web/tape.html`)**: Embedded vs pop-out parity, strategy quick-filter dropdown, pause/clear controls.
- **Settings Modal (`#settings`)**: All tabs (`general`, `borrow`, `alerts`, `news`, `tape`, `banned`, `hotkeys`, `backup`, `about`), Save sync to topbar/panes, Cancel discarding edits.

## 3. States & Paths to Exercise
| Category | Checks |
| :--- | :--- |
| **Initial / Empty** | Clean `NEWSALERTS_DIR` boot, default values, no `undefined`/`NaN` text |
| **Interactive / Sync** | Topbar toggle updates Settings modal and vice versa without reload |
| **Limits & Guards** | Last screener tab cannot be closed; many tabs trigger scroll arrows cleanly; rapid clicks produce unique IDs |
| **Reload Persistence** | Full page reload preserves saved settings, tabs, and toggle states |
| **Layout & Overlap** | `getBoundingClientRect()` confirms buttons do not overlap scroll arrows or clip off-screen |
| **Console & Network** | `0` JS console errors, `0` uncaught exceptions, `0` unexpected HTTP 4xx/5xx |
