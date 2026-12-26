"""Entry point: python -m app.main"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

import webview

try:
    from .alphai import AlphAIService
    from .api import Api, Bus
    from .bamsec import BamSECService
    from .borrow import BorrowService
    from .config import APP_DIR, Config
    from .earnings import EarningsService
    from .finnhub import FinnhubService
    from .news import AlpacaNews, CombinedNews, FinnhubNews, NewsService, TradingViewNews
    from .power import PowerManager
    from .profile import StockProfileService
    from .screener import ScreenerWorker
    from .server import start_server
    from .sounds import SoundPlayer
    from .tape import TapeWorker
    from .telegram import TelegramService
    from .tv_client import TVClient
    from .updates import UpdateService
    from .version import get_version
except ImportError:
    from app.alphai import AlphAIService
    from app.api import Api, Bus
    from app.bamsec import BamSECService
    from app.borrow import BorrowService
    from app.config import APP_DIR, Config
    from app.earnings import EarningsService
    from app.finnhub import FinnhubService
    from app.news import AlpacaNews, CombinedNews, FinnhubNews, NewsService, TradingViewNews
    from app.power import PowerManager
    from app.profile import StockProfileService
    from app.screener import ScreenerWorker
    from app.server import start_server
    from app.sounds import SoundPlayer
    from app.tape import TapeWorker
    from app.telegram import TelegramService
    from app.tv_client import TVClient
    from app.updates import UpdateService
    from app.version import get_version

if getattr(sys, "frozen", False):
    exe_dir = Path(sys.executable).resolve().parent
    meipass = getattr(sys, "_MEIPASS", None)
    candidates = []
    if meipass:
        candidates.append(Path(meipass) / "web")
        candidates.append(Path(meipass) / "_internal" / "web")
    candidates.append(exe_dir / "web")
    candidates.append(exe_dir / "_internal" / "web")
    WEB = next((p for p in candidates if p.exists()), exe_dir / "web")
    BASE_DIR = WEB.parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent
    WEB = BASE_DIR / "web"



def format_linux_webview_hint(os_release_text: str | None = None) -> str:
    """Return a concise, distro-matched WebKit2GTK install hint for Linux pywebview failures."""
    if os_release_text is None:
        try:
            os_release_text = Path("/etc/os-release").read_text(encoding="utf-8", errors="ignore")
        except OSError:
            os_release_text = ""

    distro_id = ""
    id_like: set[str] = set()
    for raw_line in os_release_text.splitlines():
        line = raw_line.strip()
        if line.startswith("ID="):
            distro_id = line.split("=", 1)[1].strip().strip('"').strip("'").lower()
        elif line.startswith("ID_LIKE="):
            val = line.split("=", 1)[1].strip().strip('"').strip("'").lower()
            id_like.update(val.split())

    tokens = ({distro_id} if distro_id else set()) | id_like
    if distro_id == "fedora":
        cmd = "  Fedora: sudo dnf install python3 python3-pip python3-gobject webkit2gtk4.1 gtk3"
    elif tokens & {"centos", "rhel", "rocky", "almalinux", "ol"}:
        cmd = "  CentOS / RHEL / Rocky / AlmaLinux 9: sudo dnf install python3 python3-pip python3-gobject webkit2gtk3 gtk3"
    elif tokens & {"arch", "bredos", "manjaro", "endeavouros", "cachyos"}:
        cmd = "  Arch / Arch ARM / BredOS: sudo pacman -S python python-gobject webkit2gtk-4.1 gtk3"
    elif tokens & {"opensuse", "opensuse-tumbleweed", "opensuse-leap", "suse", "sles"}:
        cmd = "  openSUSE (Tumbleweed / Leap): sudo zypper install python3 python3-gobject typelib-1_0-Gtk-3_0 typelib-1_0-WebKit2-4_1"
    elif tokens & {"ubuntu", "debian", "linuxmint", "pop", "raspbian"}:
        cmd = "  Ubuntu / Debian / Mint: sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-webkit2-4.1"
    else:
        cmd = "\n".join([
            "  Ubuntu / Debian / Mint:     sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-webkit2-4.1",
            "  Fedora:                     sudo dnf install python3 python3-pip python3-gobject webkit2gtk4.1 gtk3",
            "  CentOS/RHEL/Rocky/Alma 9:   sudo dnf install python3 python3-pip python3-gobject webkit2gtk3 gtk3",
            "  Arch / Arch ARM / BredOS:   sudo pacman -S python python-gobject webkit2gtk-4.1 gtk3",
            "  openSUSE (Tumbleweed/Leap): sudo zypper install python3 python3-gobject typelib-1_0-Gtk-3_0 typelib-1_0-WebKit2-4_1",
        ])

    return (
        "\n[NewsAlerts] Unable to start the Linux desktop window (GTK3 + WebKit2GTK + PyGObject required).\n"
        "Install the system WebKit2GTK runtime for your distribution:\n"
        f"{cmd}\n"
        "If running inside a Wayland VM/SBC and the window renders blank, try:\n"
        "  WEBKIT_DISABLE_DMABUF_RENDERER=1 newsalerts\n"
    )


class App:
    def __init__(self) -> None:
        self.cfg = Config()
        c = self.cfg.get()
        self.bus = Bus()
        self.client = TVClient(
            c["tv"]["sessionid"],
            c["tv"]["sessionid_sign"],
            on_auth_change=lambda info: self.bus.emit("tv_auth", info)
        )
        bc = c.get("borrow", {})
        self.borrow = BorrowService(bc.get("alpaca_key_id", ""), bc.get("alpaca_secret_key", ""), bc.get("mode", "auto"))
        tv_news = TradingViewNews(self.client)
        self.alp_news = AlpacaNews(self.borrow.key_id, self.borrow.secret_key)
        self.finnhub = FinnhubService(app_dir=APP_DIR)
        self.finnhub_news = FinnhubNews(
            self.finnhub,
            is_enabled=lambda: bool(self.cfg.get().get("news", {}).get("finnhub_enabled", False))
            and bool(self.cfg.get().get("news", {}).get("finnhub_news_enabled", False)),
        )
        self.news = NewsService(CombinedNews([self.alp_news, tv_news, self.finnhub_news]))
        self.bamsec = BamSECService()
        self.earnings = EarningsService(app_dir=APP_DIR)
        self.alphai = AlphAIService(app_dir=APP_DIR)
        self.profiles = StockProfileService(self.client, self.borrow)
        ac = c.get("alerts", {})
        is_paused = bool(ac.get("mute", False))
        self.telegram = TelegramService(
            bot_token=ac.get("telegram_bot_token", ""),
            chat_id=ac.get("telegram_chat_id", ""),
            enabled=bool(ac.get("telegram_enabled", True)),
            paused=False
        )
        self.sounds = SoundPlayer(volume=int(ac.get("volume", 80)))
        self.sounds.muted = is_paused
        self.power = PowerManager()
        self.power.apply_config(c)
        self.updates = UpdateService()
        self.screener = ScreenerWorker(self.cfg, self.client, self.news, self.sounds, self.bus.emit, self.borrow, self.telegram)
        self.tape = TapeWorker(self.cfg, self.client, self.sounds, self.bus.emit, self.borrow, self.telegram)
        self.api = Api(self)
        self.server_url, self.http_server = start_server(self.api, WEB)
        self.main_window = None
        self.tape_window = None

    def open_tape_window(self) -> None:
        if self.tape_window is not None:
            return
        w = webview.create_window(
            "Tape — Small Cap High of Day Momentum",
            f"{self.server_url}/tape.html",
            width=1100, height=700, background_color="#0b0e14"
        )
        self.tape_window = w

        def on_closed():
            self.tape_window = None
            self.bus.emit("tape_popped", False)

        w.events.closed += on_closed
        self.bus.emit("tape_popped", True)

    def run(self) -> None:
        c = self.cfg.get()
        self.main_window = webview.create_window(
            f"NewsAlerts v{get_version()} — Momentum Screener",
            f"{self.server_url}/index.html",
            width=1600, height=950, min_size=(640, 520), background_color="#0b0e14",
            on_top=bool(c["ui"]["always_on_top"])
        )

        def start_workers():
            self.screener.start()
            self.tape.start()
            uc = self.cfg.get().get("updates", {})
            if uc.get("check_on_startup", True):
                def _on_update(res):
                    if res and res.get("should_notify"):
                        self.bus.emit("update_available", res)
                self.updates.check_async(get_version(), uc.get("skipped_version", ""), _on_update)

        try:
            webview.start(start_workers, debug="--debug" in sys.argv, private_mode=False,
                          storage_path=str(APP_DIR / "webview"))
        except webview.errors.WebViewException as exc:
            if sys.platform.startswith("linux"):
                hint = format_linux_webview_hint()
                logging.getLogger(__name__).error("Linux WebKit2GTK backend unavailable: %s%s", exc, hint)
                if sys.stderr:
                    print(hint, file=sys.stderr)
                raise SystemExit(1) from exc
            raise
        finally:
            self.power.release()


def main() -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.FileHandler(APP_DIR / "app.log", encoding="utf-8"),
                  logging.StreamHandler()] if sys.stdout else
                 [logging.FileHandler(APP_DIR / "app.log", encoding="utf-8")])
    App().run()


if __name__ == "__main__":
    main()
