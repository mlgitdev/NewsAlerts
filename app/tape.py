"""Running tape: polls a momentum universe, keeps rolling history, emits strategy events."""
from __future__ import annotations

import collections
import json
import logging
import threading
import time
from pathlib import Path
from typing import Callable

from . import sessions as S
from .borrow import BorrowService
from .config import APP_DIR, Config
from .sounds import SoundPlayer
from .telegram import TelegramService
from .tv_client import TVClient, TVError

log = logging.getLogger(__name__)

HISTORY_SEC = 30 * 60
BARS_PER_DAY = 78  # 5-min bars in a regular session


class _SymState:
    __slots__ = ("hist", "high", "price", "day", "last_fire", "last_fire_price")

    def __init__(self) -> None:
        self.hist: collections.deque = collections.deque()  # (ts, price, volume)
        self.high = None
        self.price = None
        self.day = None
        self.last_fire: dict[str, float] = {}
        self.last_fire_price: dict[str, float] = {}


def _match(strat: dict, v: dict) -> bool:
    def rng(val, lo_key, hi_key):
        lo, hi = strat.get(lo_key), strat.get(hi_key)
        if lo is None and hi is None:
            return True
        if val is None:
            return False
        if lo is not None and val < lo:
            return False
        if hi is not None and val >= hi:
            return False
        return True

    if not (rng(v["float"], "float_min", "float_max") and rng(v["relvol"], "relvol_min", "relvol_max")
            and rng(v["price"], "price_min", "price_max")):
        return False
    ratio = strat.get("hi52_ratio_min")
    if ratio:
        if not v["hi52"] or not v["price"] or v["hi52"] < ratio * v["price"]:
            return False
    return True


class TapeWorker(threading.Thread):
    def __init__(self, cfg: Config, client: TVClient, sounds: SoundPlayer,
                 emit: Callable[[str, object], None], borrow: BorrowService | None = None,
                 telegram: TelegramService | None = None) -> None:
        super().__init__(daemon=True, name="tape")
        self.cfg = cfg
        self.client = client
        self.sounds = sounds
        self.emit = emit
        self.borrow = borrow
        self.telegram = telegram
        self.state: dict[str, _SymState] = {}
        self._tg_last_alert: dict[str, float] = {}
        self._history_file = APP_DIR / "tape_history.json"
        self._save_lock = threading.RLock()
        self.events: list[dict] = self._load_history()
        self._session = None
        self._seeded = False
        self._last_save_ts = 0.0
        self._dirty = False

    def _load_history(self) -> list[dict]:
        try:
            if not self._history_file.exists():
                return []
            with open(self._history_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, list):
                return []
            c = self.cfg.get()
            retention_days = max(float(c.get("tape", {}).get("retention_days", 4)), 1.0)
            retention_sec = retention_days * 86400
            now = time.time()
            cutoff = now - retention_sec
            valid = [e for e in data if isinstance(e, dict) and float(e.get("ts", 0)) >= cutoff]
            valid.sort(key=lambda e: float(e.get("ts", 0)), reverse=True)
            log.info("Loaded %d historical tape alerts from %s (pruned %d older than %.1f days)",
                     len(valid), self._history_file, len(data) - len(valid), retention_days)
            return valid
        except Exception as e:
            log.warning("Failed to load tape history from %s: %s", self._history_file, e)
            return []

    def _save_history(self) -> None:
        try:
            with self._save_lock:
                APP_DIR.mkdir(parents=True, exist_ok=True)
                c = self.cfg.get()
                retention_days = max(float(c.get("tape", {}).get("retention_days", 4)), 1.0)
                retention_sec = retention_days * 86400
                max_events = max(int(c.get("tape", {}).get("max_events", 5000)), 100)
                now = time.time()
                cutoff = now - retention_sec

                events_to_save = [e for e in self.events if float(e.get("ts", 0)) >= cutoff][:max_events]
                tmp = self._history_file.with_suffix(".tmp")
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(events_to_save, f, separators=(",", ":"))
                tmp.replace(self._history_file)
                self._last_save_ts = now
                self._dirty = False
        except Exception as e:
            log.warning("Failed to save tape history to %s: %s", self._history_file, e)

    def snapshot(self) -> list[dict]:
        with self._save_lock:
            return list(self.events)

    def clear(self) -> None:
        with self._save_lock:
            self.events = []
            try:
                if self._history_file.exists():
                    self._history_file.unlink()
            except Exception:
                pass

    def run(self) -> None:
        while True:
            t0 = time.time()
            try:
                self.tick()
            except TVError as e:
                log.info("tape: %s", e)
            except Exception:
                log.exception("tape tick")
            interval = max(1.0, float(self.cfg["poll"]["tape_sec"]))
            time.sleep(max(0.2, interval - (time.time() - t0)))

    def tick(self) -> None:
        c = self.cfg.get()
        tc = c["tape"]
        u = tc["universe"]
        session = S.current_session()
        if session != self._session:  # new session: reset HOD tracking & re-seed silently
            self.state.clear()
            self._session = session
            self._seeded = False
        if S.market_state() == "closed":
            if self._dirty and (time.time() - self._last_save_ts >= 10.0):
                self._save_history()
            return
        f = lambda k: S.tv_field(k, session)  # noqa: E731
        p_min = u.get("price_min", 1)
        p_max = u.get("price_max")
        filters = []
        if p_max:
            filters.append({"left": f("price"), "operation": "in_range", "right": [p_min, p_max]})
        else:
            filters.append({"left": f("price"), "operation": "egreater", "right": p_min})
        if u.get("chg_min") is not None:
            filters.append({"left": f("chg"), "operation": "egreater", "right": u["chg_min"]})
        if u.get("vol_min") is not None:
            filters.append({"left": f("vol"), "operation": "egreater", "right": u["vol_min"]})
        rows = self.client.scan(filters, f("chg"), True, limit=int(u.get("limit", 400)))
        now = time.time()
        enabled = set(tc["enabled"])
        cooldown = float(tc["cooldown_sec"])
        was_seeded = self._seeded
        new_events = []
        for r in rows:
            ev = self._process(r, session, now, tc["strategies"], cooldown)
            if was_seeded:
                new_events.extend(ev)
        if not was_seeded:
            self._seeded = True
            return
        if new_events:
            with self._save_lock:
                retention_days = max(float(tc.get("retention_days", 4)), 1.0)
                retention_sec = retention_days * 86400
                max_events = max(int(tc.get("max_events", 5000)), 100)
                cutoff = now - retention_sec

                combined = new_events + self.events
                self.events = [e for e in combined if float(e.get("ts", 0)) >= cutoff][:max_events]
                self._dirty = True
                if (now - self._last_save_ts >= 10.0) or len(new_events) >= 20:
                    self._save_history()

            self.emit("tape", new_events)
            filter_banned = bool(c.get("filter_banned", False))
            banned_syms = set(s.upper() for s in c.get("banned_symbols", [])) if filter_banned else set()
            unbanned_events = [e for e in new_events if (str(e.get("symbol") or e.get("ticker", "")).split(":")[-1].upper() not in banned_syms)] if banned_syms else new_events

            is_paused = bool(c["alerts"].get("mute", False))
            if c["alerts"]["tape_sound_enabled"] and not is_paused and any(e["strategy"] in enabled for e in unbanned_events):
                self.sounds.play(c["alerts"]["sound_tape"])

            # Send Telegram push alert for matching tape momentum events
            tg_on = c["alerts"].get("telegram_enabled", True) and c["alerts"].get("telegram_tape_enabled", True)
            if self.telegram and tg_on:
                tg_cd = float(c["alerts"].get("telegram_tape_cooldown_sec", 60))
                if len(self._tg_last_alert) > 2000:
                    self._tg_last_alert = {k: v for k, v in self._tg_last_alert.items() if now - v < max(tg_cd * 2, 600)}
                for ev in unbanned_events:
                    if ev.get("strategy") in enabled:
                        sym = str(ev.get("symbol") or ev.get("ticker", ""))
                        last_t = self._tg_last_alert.get(sym, 0)
                        if now - last_t >= tg_cd:
                            self._tg_last_alert[sym] = now
                            self.telegram.send_tape_alert(ev, session=session)
        elif self._dirty and (now - self._last_save_ts >= 10.0):
            self._save_history()

    def _process(self, r: dict, session: str, now: float, strategies: list, cooldown: float) -> list:
        lg = S.logical_row(r, session)
        price, vol = lg["price"], lg["vol"]
        if price is None:
            return []
        st = self.state.setdefault(r["ticker"], _SymState())
        high = lg["high"] if lg["high"] is not None else price
        high = max(high, price)

        # 5-min relative volume (%) from our own history vs average 5-min volume
        relvol5 = None
        avg = r.get("average_volume_10d_calc")
        if st.hist and vol is not None and avg:
            past = next((h for h in st.hist if h[0] >= now - 300), st.hist[0])
            span = max(now - past[0], 30)
            dv = max(0, vol - (past[2] or 0))
            relvol5 = dv / (avg / BARS_PER_DAY) * (300 / span) * 100

        hi52, lo52 = r.get("price_52_week_high"), r.get("price_52_week_low")
        low = lg["low"]
        atr = r.get("ATR")
        v = {
            "price": price, "float": lg["float"], "relvol": lg["relvol"], "hi52": hi52,
        }
        prev_price, prev_high = st.price, st.high
        triggers = []
        if prev_high is not None and high > prev_high and price >= high * 0.999:
            triggers.append("hod")
        if hi52 and prev_price is not None and prev_price < hi52 <= price:
            triggers.append("52w")

        events = []
        for strat in strategies:
            trig = strat.get("trigger", "hod")
            name = strat["name"]
            fired = False
            if trig in ("hod", "52w"):
                fired = trig in triggers and _match(strat, v)
            elif trig == "squeeze":
                window_sec = float(strat.get("window_min", 5)) * 60
                up_pct = float(strat.get("up_pct", 5))
                is_reg_session = session in ("reg", "regular")
                chg5 = r.get("change|5")
                chg15 = r.get("change|15")

                surge = False
                # 1. Historical rolling window check (tick-by-tick real-time history)
                if st.hist:
                    win = now - window_sec
                    pts = [(t, p) for t, p, _ in st.hist if t >= win and p is not None and p > 0]
                    pts_with_curr = pts + [(now, price)]
                    if len(pts_with_curr) >= 2 and (now - pts_with_curr[0][0] >= 15 or len(pts_with_curr) >= 3):
                        min_p = min(p for _, p in pts_with_curr)
                        max_p = max(p for _, p in pts_with_curr)
                        t_min = min(t for t, p in pts_with_curr if p == min_p)
                        t_max = max(t for t, p in pts_with_curr if p == max_p)

                        # Upward momentum requirements:
                        # a) Low occurred before high (strictly upward trajectory, never declining)
                        # b) Surge gain from window low to current price is at least up_pct
                        # c) Current price is actively near the peak of the surge (>= 97.5% of peak, not dumping)
                        if t_min < t_max and min_p > 0:
                            surge_pct = (price - min_p) / min_p * 100
                            if surge_pct >= up_pct and price >= max_p * 0.975:
                                surge = True

                # 2. Server-side velocity: ONLY valid during regular session (TradingView change|5 / change|15)
                # In premarket/postmarket, TradingView change|5 is static against regular close and must not be used.
                if not surge and is_reg_session and not st.hist:
                    server_chg = chg5 if window_sec <= 300 else (chg15 or chg5)
                    if server_chg is not None and server_chg >= up_pct:
                        if high is not None and price >= high * 0.975:
                            surge = True

                # 3. New entry velocity on freshly entering universe:
                # Only allowed if price is actively AT or near high of day (never on stocks falling back)
                if not surge and not st.hist:
                    session_chg = lg.get("chg")
                    if session_chg is not None and session_chg >= up_pct:
                        if high is not None and price >= high * 0.975:
                            surge = True

                if surge and _match(strat, v):
                    last_t = st.last_fire.get(name, 0)
                    last_p = st.last_fire_price.get(name)

                    if last_p is None or last_t == 0:
                        fired = True
                    else:
                        # Anti-spam & progression rules:
                        # Once alerted at last_p, NEVER re-alert at the same or lower price.
                        # Require at least +1% advance above last_p during ongoing run,
                        # OR if previous window has elapsed, require a new low followed by a new surge.
                        if price >= last_p * 1.01:
                            fired = True
                        elif now - last_t >= window_sec and st.hist:
                            pts_after = [(t, p) for t, p, _ in st.hist if t >= last_t and p is not None and p > 0]
                            if pts_after:
                                new_min = min(p for _, p in pts_after)
                                t_new_min = min(t for t, p in pts_after if p == new_min)
                                if (now > t_new_min and new_min > 0 and
                                        (price - new_min) / new_min * 100 >= up_pct and
                                        price > last_p):
                                    fired = True

            if fired and now - st.last_fire.get(name, 0) >= cooldown:
                st.last_fire[name] = now
                st.last_fire_price[name] = price
                borrow_info = self.borrow.get_status(r["ticker"], lg["float"]) if self.borrow else {"status": "na", "label": "N/A"}
                events.append({
                    "ts": now, "ticker": r["ticker"], "symbol": r.get("name"),
                    "price": price, "volume": vol, "float": lg["float"],
                    "relvol": lg["relvol"], "relvol5": relvol5, "chg": lg["chg"],
                    "gap": lg["gap"],
                    "borrow": borrow_info,
                    "pos52": ((price - lo52) / (hi52 - lo52) * 100) if hi52 and lo52 is not None
                    and hi52 > lo52 else None,
                    "range": ((high - low) / atr * 100) if atr and low is not None else None,
                    "strategy": name, "family": strat.get("family", "low"),
                })

        st.price, st.high = price, high
        st.hist.append((now, price, vol))
        while st.hist and st.hist[0][0] < now - HISTORY_SEC:
            st.hist.popleft()
        return events
