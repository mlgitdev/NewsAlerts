"""Telegram Bot Alert Service.

Sends push notifications when a new symbol pops up on the screener table.
Reads bot_token and admin_chat_id from secrets/keys.toml (or app config).
Runs asynchronously in a background queue.
"""
from __future__ import annotations

import html
import logging
from pathlib import Path
import queue
import threading
import time
import urllib.parse

import requests

try:
    import tomllib
except ImportError:  # pragma: no cover
    import tomli as tomllib  # type: ignore

log = logging.getLogger(__name__)

from .config import find_secrets_file

ROOT_DIR = Path(__file__).resolve().parent.parent

BORROW_EMOJI = {
    "easy": "🔴 ETB (Easy to borrow)",
    "hard": "🟡 HTB (Hard to borrow)",
    "none": "🟢 NO BORROW",
    "na": "🟠 N/A",
}


def load_secrets() -> dict:
    p = find_secrets_file()
    if p and p.exists():
        try:
            with open(p, "rb") as f:
                data = tomllib.load(f)
                return data.get("telegram", {})
        except Exception:
            try:
                res = {}
                in_tg = False
                for line in p.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if line.startswith("["):
                        in_tg = line.lower() == "[telegram]"
                        continue
                    if in_tg and "=" in line and not line.startswith("#"):
                        k, v = line.split("=", 1)
                        res[k.strip()] = v.strip().strip('"\'')
                return res
            except Exception as e:
                log.warning("Failed to parse %s: %s", p, e)
    return {}


class TelegramService:
    def __init__(self, bot_token: str = "", chat_id: str = "", enabled: bool = True, paused: bool = False) -> None:
        self._lock = threading.Lock()
        secrets = load_secrets()
        self.bot_token = (bot_token or secrets.get("bot_token") or "").strip()
        self.chat_id = str(chat_id or secrets.get("admin_chat_id") or "").strip()
        self.enabled = enabled and bool(self.bot_token and self.chat_id)
        self.paused = bool(paused)
        self._queue: "queue.Queue[str]" = queue.Queue()
        self._thread = threading.Thread(target=self._worker, daemon=True, name="tg-alerts")
        self._thread.start()

    def update(self, bot_token: str = "", chat_id: str = "", enabled: bool = True, paused: bool | None = None) -> None:
        with self._lock:
            secrets = load_secrets()
            self.bot_token = (bot_token or secrets.get("bot_token") or "").strip()
            self.chat_id = str(chat_id or secrets.get("admin_chat_id") or "").strip()
            self.enabled = enabled and bool(self.bot_token and self.chat_id)
            if paused is not None:
                self.paused = bool(paused)

    def set_paused(self, paused: bool) -> None:
        with self._lock:
            self.paused = bool(paused)

    def is_configured(self) -> bool:
        with self._lock:
            return bool(self.bot_token and self.chat_id)

    def send_raw(self, text: str) -> None:
        with self._lock:
            if not self.enabled or self.paused:
                return
        self._queue.put(text)

    def send_test_message(self, bot_token: str = "", chat_id: str = "") -> tuple[bool, str]:
        with self._lock:
            token = (bot_token or "").strip() or self.bot_token
            cid = str(chat_id or "").strip() or self.chat_id
        if not (token and cid):
            return False, "Telegram bot_token or admin_chat_id not configured. Enter them in Settings -> Alerts or put a keys.toml file in %APPDATA%\\NewsAlerts\\keys.toml"
        msg = (
            "🔔 <b>NewsAlerts Test Notification</b>\n\n"
            "Your Telegram alert bot is configured and connected successfully!\n"
            "You will receive push notifications here whenever a new momentum symbol pops up."
        )
        try:
            r = requests.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": cid, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True},
                timeout=8,
            )
            d = r.json()
            if d.get("ok"):
                return True, "Test alert sent to Telegram successfully!"
            return False, f"Telegram error: {d.get('description', r.text)}"
        except Exception as e:
            return False, f"Request failed: {e}"

    def send_new_symbol_alert(self, screen_name: str, session: str, row: dict, latest_news: str = "") -> None:
        with self._lock:
            if not self.enabled or self.paused:
                return

        sym = html.escape(str(row.get("symbol") or row.get("ticker", "")))
        desc = html.escape(str(row.get("desc") or ""))
        sp = row.get("sp")
        sc = row.get("sc")
        vol = row.get("sv") or row.get("volume")
        flt = row.get("float")
        relvol = row.get("relvol")
        sector = html.escape(str(row.get("sector") or "—"))

        # Format helpers
        price_str = f"${sp:.2f}" if sp is not None else "—"
        chg_sign = "+" if (sc or 0) > 0 else ""
        chg_str = f"{chg_sign}{sc:.2f}%" if sc is not None else "—"

        def fmt_big(v):
            if not v:
                return "—"
            if v >= 1e9:
                return f"{v / 1e9:.2f}B"
            if v >= 1e6:
                return f"{v / 1e6:.2f}M"
            if v >= 1e3:
                return f"{v / 1e3:.2f}K"
            return str(v)

        borrow = row.get("borrow") or {}
        bst = borrow.get("status", "na")
        borrow_str = BORROW_EMOJI.get(bst, f"🟠 {html.escape(str(borrow.get('label', 'N/A')))}")

        sess_label = {"pre": "Pre-Market", "regular": "Regular Hours", "post": "Post-Market"}.get(session, session.upper())
        ticker = str(row.get("ticker") or row.get("symbol") or "")

        lines = [
            f"🚨 <b>New Symbol Alert: {sym}</b> ({sess_label})",
            f"Screen: <i>{html.escape(screen_name)}</i>",
            f"Company: <b>{desc}</b>",
            "",
            f"💵 <b>Price:</b> {price_str} ({chg_str})",
            f"📊 <b>Volume:</b> {fmt_big(vol)}",
            f"🌊 <b>Float:</b> {fmt_big(flt)}",
            f"⚡ <b>Rel Vol:</b> {f'{relvol:.2f}' if relvol else '—'}",
            f"🩳 <b>Borrow:</b> {borrow_str}",
            f"🏢 <b>Sector:</b> {sector}",
        ]

        if latest_news:
            lines.append(f"\n📰 <b>News:</b> {html.escape(latest_news)}")

        safe_tkr = urllib.parse.quote(ticker, safe=":")
        chart_url = html.escape(f"https://www.tradingview.com/chart/?symbol={safe_tkr}", quote=True)
        lines.append(f"\n🔗 <a href=\"{chart_url}\">Open TradingView Chart</a>")

        self.send_raw("\n".join(lines))

    def send_tape_alert(self, event: dict, session: str = "") -> None:
        with self._lock:
            if not self.enabled or self.paused:
                return

        sym = html.escape(str(event.get("symbol") or event.get("ticker", "")))
        ticker = str(event.get("ticker") or event.get("symbol") or "")
        strat = html.escape(str(event.get("strategy") or "Momentum Alert"))
        fam = str(event.get("family") or "low")
        price = event.get("price")
        chg = event.get("chg")
        vol = event.get("volume")
        flt = event.get("float")
        relvol = event.get("relvol")
        relvol5 = event.get("relvol5")
        borrow = event.get("borrow") or {}
        bst = borrow.get("status", "na")
        borrow_str = BORROW_EMOJI.get(bst, f"🟠 {html.escape(str(borrow.get('label', 'N/A')))}")
        pos52 = event.get("pos52")

        price_str = f"${price:.2f}" if price is not None else "—"
        chg_sign = "+" if (chg or 0) > 0 else ""
        chg_str = f"{chg_sign}{chg:.2f}%" if chg is not None else "—"

        def fmt_big(v):
            if not v:
                return "—"
            if v >= 1e9:
                return f"{v / 1e9:.2f}B"
            if v >= 1e6:
                return f"{v / 1e6:.2f}M"
            if v >= 1e3:
                return f"{v / 1e3:.2f}K"
            return str(v)

        sess_label = {"pre": "Pre-Market", "regular": "Regular Hours", "post": "Post-Market"}.get(session, session.upper()) if session else ""
        sess_part = f" ({sess_label})" if sess_label else ""
        fam_icon = {"low": "⚡", "medium": "🌊", "squeeze": "🚀"}.get(fam, "⚡")

        lines = [
            f"{fam_icon} <b>TAPE MOMENTUM ALERT: {sym}</b>{sess_part}",
            f"🎯 <b>Strategy:</b> <i>{strat}</i>",
            "",
            f"💵 <b>Price:</b> {price_str} ({chg_str})",
            f"📊 <b>Volume:</b> {fmt_big(vol)}",
            f"🌊 <b>Float:</b> {fmt_big(flt)}",
            f"⚡ <b>Rel Vol:</b> {f'{relvol:.2f}' if relvol else '—'}" + (f" (5m: {relvol5:.0f}%)" if relvol5 is not None else ""),
            f"🩳 <b>Borrow:</b> {borrow_str}",
        ]
        if pos52 is not None:
            lines.append(f"📈 <b>52w Range:</b> {pos52:.1f}%")

        safe_tkr = urllib.parse.quote(ticker, safe=":")
        chart_url = html.escape(f"https://www.tradingview.com/chart/?symbol={safe_tkr}", quote=True)
        lines.append(f"\n🔗 <a href=\"{chart_url}\">Open TradingView Chart</a>")

        self.send_raw("\n".join(lines))

    def _worker(self) -> None:
        while True:
            text = self._queue.get()
            with self._lock:
                active = self.enabled and not self.paused
                token = self.bot_token
                cid = self.chat_id
            if not active or not (token and cid):
                continue
            try:
                r = requests.post(
                    f"https://api.telegram.org/bot{token}/sendMessage",
                    json={"chat_id": cid, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True},
                    timeout=8,
                )
                if r.status_code == 429:
                    retry_after = 5.0
                    try:
                        retry_after = min(30.0, float(r.json().get("parameters", {}).get("retry_after", 5)))
                    except Exception:
                        pass
                    log.warning("Telegram rate limited (HTTP 429); backing off %.1fs", retry_after)
                    time.sleep(retry_after)
                elif r.status_code != 200:
                    log.warning("Telegram send returned HTTP %s: %s", r.status_code, r.text[:200])
                else:
                    try:
                        data = r.json()
                        if not data.get("ok", True):
                            log.warning("Telegram API error: %s", data.get("description", r.text[:200]))
                    except Exception:
                        pass
            except Exception as e:
                log.warning("Telegram send failed: %s", e)
            time.sleep(0.3)
