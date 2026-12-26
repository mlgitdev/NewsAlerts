"""Local HTTP API and static file server for NewsAlerts UI."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from socketserver import ThreadingMixIn
import threading
from urllib.parse import urlparse
from wsgiref.simple_server import WSGIServer, make_server

from bottle import Bottle, abort, request, response, static_file

log = logging.getLogger(__name__)


class ThreadingWSGIServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True
    allow_reuse_address = False


def make_app(api, web_dir: Path) -> Bottle:
    app = Bottle()

    def json_resp(data):
        response.content_type = "application/json; charset=utf-8"
        return json.dumps(data)

    def _is_local_origin(val: str) -> bool:
        try:
            host = (urlparse(val).hostname or "").lower()
            return host in ("127.0.0.1", "localhost", "::1")
        except Exception:
            return False

    @app.hook("before_request")
    def guard_local_csrf():
        if request.method == "POST" and request.path.startswith("/api/"):
            origin = request.get_header("Origin")
            if origin and not _is_local_origin(origin):
                abort(403, "Forbidden: cross-origin API request blocked")
            if not origin:
                referer = request.get_header("Referer")
                if referer and not _is_local_origin(referer):
                    abort(403, "Forbidden: cross-origin API request blocked")

    @app.hook("after_request")
    def no_cache():
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"

    # ------------------------------------------------------------- Static Files
    @app.route("/")
    @app.route("/index.html")
    def index():
        return static_file("index.html", root=str(web_dir))

    @app.route("/tape.html")
    def tape():
        return static_file("tape.html", root=str(web_dir))

    @app.route("/css/<filepath:path>")
    def css(filepath):
        return static_file(filepath, root=str(web_dir / "css"))

    @app.route("/js/<filepath:path>")
    def js(filepath):
        return static_file(filepath, root=str(web_dir / "js"))

    @app.route("/img/<filepath:path>")
    def img(filepath):
        if (web_dir / "img" / filepath).exists():
            return static_file(filepath, root=str(web_dir / "img"))
        if (web_dir.parent / "assets" / filepath).exists():
            return static_file(filepath, root=str(web_dir.parent / "assets"))
        return static_file(filepath, root=str(web_dir / "img"))

    @app.route("/assets/<filepath:path>")
    def assets(filepath):
        if (web_dir.parent / "assets" / filepath).exists():
            return static_file(filepath, root=str(web_dir.parent / "assets"))
        return static_file(filepath, root=str(web_dir / "img"))

    @app.route("/favicon.ico")
    def favicon():
        return static_file("favicon.ico", root=str(web_dir))

    @app.route("/icon.png")
    def icon():
        return static_file("icon.png", root=str(web_dir))

    @app.route("/<filename:re:[a-zA-Z0-9_\\-\\.]+\\.(png|ico|jpg|jpeg|svg|webp)>")
    def static_image(filename):
        if (web_dir / filename).exists():
            return static_file(filename, root=str(web_dir))
        if (web_dir / "img" / filename).exists():
            return static_file(filename, root=str(web_dir / "img"))
        if (web_dir.parent / "assets" / filename).exists():
            return static_file(filename, root=str(web_dir.parent / "assets"))
        return static_file(filename, root=str(web_dir))

    # ---------------------------------------------------------------- API Routes
    @app.route("/api/state", method=["GET"])
    def get_state():
        try:
            return json_resp(api.get_state())
        except Exception as e:
            log.exception("Error in /api/state: %s", e)
            return json_resp({"error": str(e)})

    @app.route("/api/events", method=["GET"])
    def get_events():
        try:
            after = request.query.get("after", 0)
            try:
                after_id = int(after)
            except ValueError:
                after_id = 0
            return json_resp(api.poll_events(after_id))
        except Exception as e:
            log.exception("Error in /api/events: %s", e)
            return json_resp([])

    @app.route("/api/config", method=["POST"])
    def save_config():
        try:
            data = request.json or {}
            ok = api.save_config(data)
            return json_resp({"ok": ok})
        except Exception as e:
            log.exception("Error in /api/config: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/test_telegram", method=["POST"])
    def test_telegram():
        try:
            data = request.json if request.json and isinstance(request.json, dict) else {}
            bot_token = data.get("bot_token", "")
            chat_id = data.get("chat_id", "")
            return json_resp(api.send_telegram_test(bot_token=bot_token, chat_id=chat_id))
        except Exception as e:
            log.exception("Error in /api/test_telegram: %s", e)
            return json_resp({"ok": False, "message": str(e)})

    @app.route("/api/test_alpaca", method=["POST"])
    def test_alpaca():
        try:
            data = request.json if request.json and isinstance(request.json, dict) else {}
            key_id = data.get("key_id", "")
            secret_key = data.get("secret_key", "")
            return json_resp(api.test_alpaca(key_id=key_id, secret_key=secret_key))
        except Exception as e:
            log.exception("Error in /api/test_alpaca: %s", e)
            return json_resp({"ok": False, "message": str(e)})

    @app.route("/api/tv_watchlists", method=["GET"])
    def get_tv_watchlists():
        try:
            return json_resp(api.get_watchlists())
        except Exception as e:
            log.exception("Error in /api/tv_watchlists: %s", e)
            return json_resp({"ok": False, "message": str(e), "watchlists": []})

    @app.route("/api/tv_watchlist/select", method=["POST"])
    def select_tv_watchlist():
        try:
            data = request.json if request.json and isinstance(request.json, dict) else {}
            list_id = data.get("list_id", "")
            title = data.get("title", "")
            return json_resp(api.select_watchlist(list_id=list_id, title=title))
        except Exception as e:
            log.exception("Error in /api/tv_watchlist/select: %s", e)
            return json_resp({"ok": False, "message": str(e)})

    @app.route("/api/tv_watchlist/add", method=["POST"])
    def add_to_tv_watchlist():
        try:
            data = request.json if request.json and isinstance(request.json, dict) else {}
            list_id = data.get("list_id", "")
            symbol = data.get("symbol", "")
            return json_resp(api.add_to_watchlist(list_id=list_id, symbol=symbol))
        except Exception as e:
            log.exception("Error in /api/tv_watchlist/add: %s", e)
            return json_resp({"ok": False, "message": str(e)})

    @app.route("/api/set_volume", method=["POST"])
    def set_volume():
        try:
            data = request.json or {}
            vol = int(data.get("volume", 80))
            return json_resp(api.set_volume(vol))
        except Exception as e:
            log.exception("Error in /api/set_volume: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/set_focused", method=["POST"])
    def set_focused():
        try:
            data = request.json or {}
            focused = bool(data.get("focused", False))
            api.set_focused(focused)
            return json_resp({"ok": True})
        except Exception as e:
            log.exception("Error in /api/set_focused: %s", e)
            return json_resp({"ok": False})

    @app.route("/api/news", method=["GET"])
    def get_news():
        ticker = request.query.get("ticker", "")
        force = request.query.get("force", "0") in ("1", "true", "True")
        try:
            return json_resp(api.get_news(ticker, force=force))
        except Exception as e:
            log.exception("Error in /api/news: %s", e)
            return json_resp({"ticker": ticker, "items": [], "total": 0, "error": str(e)})

    @app.route("/api/story", method=["GET"])
    def get_story():
        story_id = request.query.get("id", "")
        try:
            return json_resp(api.get_story(story_id))
        except Exception as e:
            log.exception("Error in /api/story: %s", e)
            return json_resp({"id": story_id, "title": "", "body": f"Error: {e}"})

    @app.route("/api/quote", method=["GET"])
    def get_quote():
        ticker = request.query.get("ticker", "")
        try:
            return json_resp(api.get_quote(ticker))
        except Exception as e:
            log.exception("Error in /api/quote: %s", e)
            return json_resp(None)

    @app.route("/api/bamsec", method=["GET"])
    def get_bamsec():
        ticker = request.query.get("ticker", "")
        force = request.query.get("force", "0") in ("1", "true", "True")
        try:
            return json_resp(api.get_bamsec(ticker, force=force))
        except Exception as e:
            log.exception("Error in /api/bamsec: %s", e)
            return json_resp({"ticker": ticker, "company": ticker, "bamsec_url": "", "categories": {}, "all_filings": [], "total": 0, "error": str(e)})

    @app.route("/api/earnings", method=["GET"])
    def get_earnings():
        ticker = request.query.get("ticker", "")
        force = request.query.get("force", "0") in ("1", "true", "True")
        try:
            return json_resp(api.get_earnings(ticker, force=force))
        except Exception as e:
            log.exception("Error in /api/earnings: %s", e)
            return json_resp({"ok": False, "ticker": ticker, "error": str(e)})

    @app.route("/api/bamsec/alphai", method=["GET"])
    def get_bamsec_alphai():
        ticker = request.query.get("ticker", "")
        force = request.query.get("force", "0") in ("1", "true", "True")
        try:
            return json_resp(api.get_bamsec_alphai(ticker, force=force))
        except Exception as e:
            log.exception("Error in /api/bamsec/alphai: %s", e)
            return json_resp({"ok": False, "ticker": ticker, "matches_by_accession": {}, "error": str(e)})

    @app.route("/api/bamsec/alphai_insider", method=["GET"])
    def get_bamsec_insider():
        ticker = request.query.get("ticker", "")
        force = request.query.get("force", "0") in ("1", "true", "True")
        try:
            return json_resp(api.get_bamsec_insider(ticker, force=force))
        except Exception as e:
            log.exception("Error in /api/bamsec/alphai_insider: %s", e)
            return json_resp({"ok": False, "ticker": ticker, "events_by_accession": {}, "scores_by_uid": {}, "events": [], "event_count": 0, "error": str(e)})

    @app.route("/api/alphai/insider_trades", method=["GET"])
    def get_alphai_insider_trades():
        ticker = request.query.get("ticker", "")
        cursor = request.query.get("cursor", "")
        force = request.query.get("force", "0") in ("1", "true", "True")
        raw_ps = request.query.get("page_size", "200").strip()
        try:
            page_size = int(raw_ps)
        except ValueError:
            page_size = 200
        try:
            return json_resp(api.get_alphai_insider_trades(ticker, page_size=page_size, cursor=cursor, force=force))
        except Exception as e:
            log.exception("Error in /api/alphai/insider_trades: %s", e)
            return json_resp({"ok": False, "ticker": ticker, "results": [], "total": 0, "next_cursor": None, "summary": {}, "error": str(e)})

    @app.route("/api/alphai/status", method=["GET"])
    def get_alphai_status():
        try:
            return json_resp(api.get_alphai_status())
        except Exception as e:
            log.exception("Error in /api/alphai/status: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/earnings/alphai", method=["GET"])
    def get_earnings_alphai():
        ticker = request.query.get("ticker", "")
        force = request.query.get("force", "0") in ("1", "true", "True")
        try:
            return json_resp(api.get_earnings_alphai(ticker, force=force))
        except Exception as e:
            log.exception("Error in /api/earnings/alphai: %s", e)
            return json_resp({"ok": False, "ticker": ticker, "error": str(e)})

    @app.route("/api/finnhub/status", method=["GET"])
    def get_finnhub_status():
        try:
            return json_resp(api.get_finnhub_status())
        except Exception as e:
            log.exception("Error in /api/finnhub/status: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/finnhub/key", method=["POST"])
    def save_finnhub_key():
        try:
            data = request.json if request.json and isinstance(request.json, dict) else {}
            api_key = str(data.get("api_key", ""))
            return json_resp(api.save_finnhub_key(api_key))
        except Exception as e:
            log.exception("Error in /api/finnhub/key: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/test_finnhub", method=["POST"])
    def test_finnhub():
        try:
            data = request.json if request.json and isinstance(request.json, dict) else {}
            api_key = str(data.get("api_key", ""))
            return json_resp(api.test_finnhub(api_key))
        except Exception as e:
            log.exception("Error in /api/test_finnhub: %s", e)
            return json_resp({"ok": False, "message": str(e)})

    @app.route("/api/alphai/news", method=["GET"])
    def get_alphai_news():
        ticker = request.query.get("ticker", "")
        sort = request.query.get("sort", "ingested")
        cursor = request.query.get("cursor", "")
        force = request.query.get("force", "0") in ("1", "true", "True")
        raw_min_rel = request.query.get("min_relevance", "").strip()
        min_rel = None
        if raw_min_rel:
            try:
                min_rel = int(raw_min_rel)
            except ValueError:
                min_rel = None
        raw_ps = request.query.get("page_size", "").strip()
        page_size = None
        if raw_ps:
            try:
                page_size = int(raw_ps)
            except ValueError:
                page_size = None
        try:
            return json_resp(api.get_alphai_news(
                ticker=ticker,
                min_relevance=min_rel,
                page_size=page_size,
                sort=sort,
                cursor=cursor,
                force=force,
            ))
        except Exception as e:
            log.exception("Error in /api/alphai/news: %s", e)
            return json_resp({"ok": False, "results": [], "total": 0, "next_cursor": None, "error": str(e)})

    @app.route("/api/alphai/radar", method=["GET"])
    def get_alphai_radar():
        scope = request.query.get("scope", "market")
        window = request.query.get("window", "4h")
        market = request.query.get("market", "us_equity")
        ticker = request.query.get("ticker", "")
        tickers = request.query.get("tickers", "")
        search = request.query.get("search", "")
        sentiment = request.query.get("sentiment", "all")
        sort = request.query.get("sort", "score")
        order = request.query.get("order", "desc")
        cursor = request.query.get("cursor", "")
        force = request.query.get("force", "0") in ("1", "true", "True")
        raw_min_z = request.query.get("min_z", "").strip()
        min_z = None
        if raw_min_z:
            try:
                min_z = float(raw_min_z)
            except ValueError:
                min_z = None
        raw_limit = request.query.get("limit", "50").strip()
        try:
            limit = int(raw_limit)
        except ValueError:
            limit = 50
        try:
            return json_resp(api.get_alphai_radar(
                scope=scope,
                window=window,
                market=market,
                ticker=ticker,
                tickers=tickers,
                search=search,
                sentiment=sentiment,
                min_z=min_z,
                sort=sort,
                order=order,
                limit=limit,
                cursor=cursor,
                force=force,
            ))
        except Exception as e:
            log.exception("Error in /api/alphai/radar: %s", e)
            return json_resp({"ok": False, "results": [], "total": 0, "error": str(e)})

    @app.route("/api/alphai/key", method=["POST"])
    def save_alphai_key():
        try:
            data = request.json if request.json and isinstance(request.json, dict) else {}
            api_key = data.get("api_key", "")
            return json_resp(api.save_alphai_key(api_key=api_key))
        except Exception as e:
            log.exception("Error in /api/alphai/key: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/test_alphai", method=["POST"])
    def test_alphai():
        try:
            data = request.json if request.json and isinstance(request.json, dict) else {}
            api_key = data.get("api_key", "")
            return json_resp(api.test_alphai(api_key=api_key))
        except Exception as e:
            log.exception("Error in /api/test_alphai: %s", e)
            return json_resp({"ok": False, "message": str(e)})

    @app.route("/api/stock_info", method=["GET"])
    def get_stock_info():
        ticker = request.query.get("ticker", "")
        force = request.query.get("force", "0") in ("1", "true", "True")
        try:
            return json_resp(api.get_stock_info(ticker, force=force))
        except Exception as e:
            log.exception("Error in /api/stock_info: %s", e)
            return json_resp({"ok": False, "ticker": ticker, "error": str(e)})

    @app.route("/api/play_sound", method=["POST"])
    def play_sound():
        try:
            data = request.json or {}
            path = data.get("path", "")
            return json_resp({"ok": api.play_sound(path)})
        except Exception as e:
            log.exception("Error in /api/play_sound: %s", e)
            return json_resp({"ok": False})

    @app.route("/api/play_alert", method=["POST"])
    def play_alert():
        try:
            data = request.json or {}
            kind = data.get("kind", "")
            return json_resp({"ok": api.play_alert(kind)})
        except Exception as e:
            log.exception("Error in /api/play_alert: %s", e)
            return json_resp({"ok": False})

    @app.route("/api/open_url", method=["POST"])
    def open_url():
        try:
            data = request.json or {}
            url = data.get("url", "")
            return json_resp({"ok": api.open_url(url)})
        except Exception as e:
            log.exception("Error in /api/open_url: %s", e)
            return json_resp({"ok": False})

    @app.route("/api/open_chart", method=["POST"])
    def open_chart():
        try:
            data = request.json or {}
            ticker = data.get("ticker", "")
            return json_resp({"ok": api.open_chart(ticker)})
        except Exception as e:
            log.exception("Error in /api/open_chart: %s", e)
            return json_resp({"ok": False})

    @app.route("/api/pop_tape", method=["POST"])
    def pop_tape():
        try:
            return json_resp({"ok": api.pop_tape()})
        except Exception as e:
            log.exception("Error in /api/pop_tape: %s", e)
            return json_resp({"ok": False})

    @app.route("/api/refresh", method=["POST"])
    def refresh():
        try:
            return json_resp({"ok": api.refresh()})
        except Exception as e:
            log.exception("Error in /api/refresh: %s", e)
            return json_resp({"ok": False})

    @app.route("/api/clear_tape", method=["POST"])
    def clear_tape():
        try:
            return json_resp({"ok": api.clear_tape()})
        except Exception as e:
            log.exception("Error in /api/clear_tape: %s", e)
            return json_resp({"ok": False})

    @app.route("/api/select_symbol", method=["POST"])
    def select_symbol():
        try:
            data = request.json or {}
            ticker = data.get("ticker", "")
            return json_resp({"ok": api.select_symbol(ticker)})
        except Exception as e:
            log.exception("Error in /api/select_symbol: %s", e)
            return json_resp({"ok": False})

    @app.route("/api/set_on_top", method=["POST"])
    def set_on_top():
        try:
            data = request.json or {}
            on = bool(data.get("on", False))
            return json_resp({"ok": api.set_on_top(on)})
        except Exception as e:
            log.exception("Error in /api/set_on_top: %s", e)
            return json_resp({"ok": False})

    @app.route("/api/ban_symbol", method=["POST"])
    def ban_symbol():
        try:
            data = request.json or {}
            symbol = data.get("symbol", "")
            return json_resp(api.ban_symbol(symbol))
        except Exception as e:
            log.exception("Error in /api/ban_symbol: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/unban_symbol", method=["POST"])
    def unban_symbol():
        try:
            data = request.json or {}
            symbol = data.get("symbol", "")
            return json_resp(api.unban_symbol(symbol))
        except Exception as e:
            log.exception("Error in /api/unban_symbol: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/toggle_filter_banned", method=["POST"])
    def toggle_filter_banned():
        try:
            data = request.json or {}
            enabled = data.get("enabled", None)
            return json_resp(api.toggle_filter_banned(enabled))
        except Exception as e:
            log.exception("Error in /api/toggle_filter_banned: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/set_power", method=["POST"])
    def set_power():
        try:
            data = request.json if isinstance(request.json, dict) else {}
            return json_resp(api.set_power(
                prevent_lock=data.get("prevent_lock"),
                prevent_sleep=data.get("prevent_sleep"),
                prevent_display_off=data.get("prevent_display_off"),
            ))
        except Exception as e:
            log.exception("Error in /api/set_power: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/open_app_dir", method=["POST"])
    def open_app_dir():
        try:
            return json_resp(api.open_app_dir())
        except Exception as e:
            log.exception("Error in /api/open_app_dir: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/reset_config", method=["POST"])
    def reset_config():
        try:
            return json_resp(api.reset_config())
        except Exception as e:
            log.exception("Error in /api/reset_config: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/version", method=["GET"])
    def get_version():
        try:
            return json_resp(api.get_version())
        except Exception as e:
            log.exception("Error in /api/version: %s", e)
            return json_resp({"error": str(e)})

    @app.route("/api/whats_new", method=["GET"])
    def get_whats_new():
        try:
            return json_resp(api.get_whats_new())
        except Exception as e:
            log.exception("Error in /api/whats_new: %s", e)
            return json_resp({"should_show": False, "error": str(e)})

    @app.route("/api/mark_whats_new_seen", method=["POST"])
    def mark_whats_new_seen():
        try:
            data = request.json if isinstance(request.json, dict) else {}
            ver = data.get("version", "")
            return json_resp(api.mark_whats_new_seen(ver))
        except Exception as e:
            log.exception("Error in /api/mark_whats_new_seen: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/check_update", method=["GET"])
    def check_update():
        force = request.query.get("force", "0") in ("1", "true", "True")
        try:
            return json_resp(api.check_update(force=force))
        except Exception as e:
            log.exception("Error in /api/check_update: %s", e)
            return json_resp({"ok": False, "update_available": False, "should_notify": False, "error": str(e)})

    @app.route("/api/skip_update_version", method=["POST"])
    def skip_update_version():
        try:
            data = request.json if isinstance(request.json, dict) else {}
            ver = data.get("version", "")
            return json_resp(api.skip_update_version(ver))
        except Exception as e:
            log.exception("Error in /api/skip_update_version: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/tv_link/windows", method=["GET"])
    def tv_link_windows():
        try:
            return json_resp(api.list_tv_windows())
        except Exception as e:
            log.exception("Error in /api/tv_link/windows: %s", e)
            return json_resp({"ok": False, "windows": [], "error": str(e)})

    @app.route("/api/tv_link/status", method=["GET"])
    def tv_link_status():
        try:
            return json_resp(api.get_tv_link_status())
        except Exception as e:
            log.exception("Error in /api/tv_link/status: %s", e)
            return json_resp({"ok": False, "colors": [], "error": str(e)})

    @app.route("/api/tv_link/push", method=["POST"])
    def tv_link_push():
        try:
            data = request.json if isinstance(request.json, dict) else {}
            symbol = str(data.get("symbol") or "")
            color = str(data.get("color") or "")
            return json_resp(api.push_tv_link(symbol=symbol, color=color))
        except Exception as e:
            log.exception("Error in /api/tv_link/push: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/tv_link/bind", method=["POST"])
    def tv_link_bind():
        try:
            data = request.json if isinstance(request.json, dict) else {}
            return json_resp(
                api.bind_tv_link(
                    color=str(data.get("color") or ""),
                    hwnd=data.get("hwnd", 0),
                    layout=str(data.get("layout") or ""),
                    title_hint=str(data.get("title_hint") or ""),
                    monitor=data.get("monitor", 1),
                    tab=data.get("tab", 0),
                    clear=bool(data.get("clear", False)),
                )
            )
        except Exception as e:
            log.exception("Error in /api/tv_link/bind: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    @app.route("/api/tv_link/active", method=["POST"])
    def tv_link_active():
        try:
            data = request.json if isinstance(request.json, dict) else {}
            return json_resp(api.set_tv_link_active(color=str(data.get("color") or "")))
        except Exception as e:
            log.exception("Error in /api/tv_link/active: %s", e)
            return json_resp({"ok": False, "error": str(e)})

    return app



def start_server(api, web_dir: Path, port: int = 49281) -> tuple[str, ThreadingWSGIServer]:
    """Finds an open port starting from `port` and starts ThreadingWSGIServer in a daemon thread."""
    app = make_app(api, web_dir)
    cur_port = port
    server = None
    for attempt in range(25):
        try:
            server = make_server("127.0.0.1", cur_port, app, server_class=ThreadingWSGIServer)
            break
        except OSError:
            cur_port += 1

    if server is None:
        raise RuntimeError("Could not find an available port for local server")

    url = f"http://127.0.0.1:{cur_port}"
    th = threading.Thread(target=server.serve_forever, daemon=True, name="HttpServerThread")
    th.start()
    log.info("Local HTTP server running at %s", url)
    return url, server
