"""Server Head Unit: koneksi audio Bluetooth (A2DP sink), volume speaker, dan antarmuka di
127.0.0.1.

Mekanisme:
- Windows (sejak 10 v2004) punya API AudioPlaybackConnection: komputer bisa MENERIMA audio
  Bluetooth dari HP, layaknya speaker Bluetooth.
- ON  = buka koneksi audio ke HP  -> Android menganggap komputer sebagai speaker.
- OFF = tutup koneksi audio       -> Android kehilangan "speaker", suara kembali ke HP.
  Pairing tetap ada, jadi ON lagi cukup satu klik.

Arsitektur:
- Satu event loop asyncio (thread terpisah) memegang semua objek WinRT.
- Volume lewat pycaw (COM) di satu thread khusus.
- Server HTTP (stdlib) hanya mendengar di 127.0.0.1. POST wajib header X-HeadUnit: 1 dan Host
  localhost (anti-CSRF / DNS rebinding).

Env dari aplikasi desktop: HEAD_UNIT_DATA (folder data), HEAD_UNIT_EXE (untuk autostart),
HEAD_UNIT_LAYAR_PEMBUKA (tombol "Perbarui sekarang"). Uji: HEAD_UNIT_PEMBARUAN_URL.
"""

import asyncio
import json
import os
import re
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from winrt.windows.devices.enumeration import DeviceInformation
from winrt.windows.media.audio import (
    AudioPlaybackConnection,
    AudioPlaybackConnectionOpenResultStatus as OpenStatus,
    AudioPlaybackConnectionState as ConnState,
)

from . import __version__

HOST = "127.0.0.1"
PKG_DIR = Path(__file__).resolve().parent
REPO_DIR = PKG_DIR.parent
UI_DIR = PKG_DIR / "web"
DATA_DIR = Path(os.environ.get("HEAD_UNIT_DATA") or (REPO_DIR / "data"))
CONFIG = DATA_DIR / "config.json"

DESKTOP_EXE = os.environ.get("HEAD_UNIT_EXE", "")
LAYAR_PEMBUKA = os.environ.get("HEAD_UNIT_LAYAR_PEMBUKA", "")
REPO_GH = "faridmaruf-hub/head-unit"
HALAMAN_RILIS = "https://github.com/%s/releases/latest" % REPO_GH
PEMBARUAN_URL = os.environ.get("HEAD_UNIT_PEMBARUAN_URL",
                               "https://github.com/%s/releases/latest/download/latest.json" % REPO_GH)

OPEN_STATUS_TEXT = {
    OpenStatus.SUCCESS: "Tersambung",
    OpenStatus.REQUEST_TIMED_OUT: "HP tidak menjawab (timeout). Pastikan Bluetooth HP menyala dan dekat.",
    OpenStatus.DENIED_BY_SYSTEM: "Ditolak Windows. Cek izin Bluetooth atau coba pairing ulang.",
    OpenStatus.UNKNOWN_FAILURE: "Gagal tersambung (penyebab tidak diketahui).",
}


# ---------------- pengaturan ----------------
_cfg_lock = threading.Lock()


def load_config():
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_config(cfg):
    with _cfg_lock:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------- Bluetooth (A2DP sink) ----------------
class BluetoothAudio:
    """Semua method async dijalankan di event loop milik kelas ini."""

    def __init__(self, loop: asyncio.AbstractEventLoop):
        self.loop = loop
        self.devices: dict[str, str] = {}  # id -> nama
        self.conn = None
        self.conn_device_id = None
        self.state = "off"  # off | connecting | on | error
        self.message = "Siap."
        self.cfg = load_config()
        self.watcher = None
        self.enumerated = False
        self.selected_id = None  # pilihan di dropdown
        self._lock = asyncio.Lock()

    # ---------- daftar perangkat (live) ----------
    def start_watcher(self):
        selector = AudioPlaybackConnection.get_device_selector()
        self.watcher = DeviceInformation.create_watcher_aqs_filter(selector)
        self.watcher.add_added(lambda s, info: self._safe(self._on_added, info.id, info.name))
        self.watcher.add_removed(lambda s, upd: self._safe(self._on_removed, upd.id))
        self.watcher.add_enumeration_completed(lambda s, a: self._safe(self._on_enum_done))
        self.watcher.start()

    def _safe(self, fn, *args):
        # Event WinRT datang dari thread lain; pindahkan ke event loop.
        self.loop.call_soon_threadsafe(fn, *args)

    def _on_added(self, dev_id, name):
        self.devices[dev_id] = name

    def _on_removed(self, dev_id):
        self.devices.pop(dev_id, None)

    def _on_enum_done(self):
        self.enumerated = True

    # ---------- koneksi ----------
    def pick_device(self, requested=None):
        if requested and requested in self.devices:
            return requested
        if self.selected_id in self.devices:
            return self.selected_id
        last = self.cfg.get("last_device_id")
        if last in self.devices:
            return last
        if self.devices:
            return next(iter(self.devices))
        return None

    async def turn_on(self, requested=None):
        async with self._lock:
            dev_id = self.pick_device(requested)
            if not dev_id:
                self.state = "error"
                self.message = "Belum ada HP yang bisa dipakai sebagai sumber audio. Lihat panduan di bawah."
                return
            if self.conn and self.conn_device_id == dev_id and self.state == "on":
                return
            await self._close()

            self.state = "connecting"
            self.message = f"Menyambungkan ke {self.devices.get(dev_id, 'HP')}…"
            conn = AudioPlaybackConnection.try_create_from_id(dev_id)
            if conn is None:
                self.state = "error"
                self.message = "Windows tidak bisa membuat koneksi audio untuk perangkat ini."
                return
            conn.add_state_changed(lambda s, a: self._safe(self._on_conn_state, s))
            try:
                await conn.start_async()
                result = await conn.open_async()
            except Exception as e:  # noqa: BLE001
                conn.close()
                self.state = "error"
                self.message = f"Gagal: {e}"
                return

            if result.status == OpenStatus.SUCCESS:
                self.conn = conn
                self.conn_device_id = dev_id
                self.selected_id = dev_id
                self.state = "on"
                self.message = f"Suara {self.devices.get(dev_id, 'HP')} keluar di speaker komputer."
                self.cfg["last_device_id"] = dev_id
                save_config(self.cfg)
            else:
                conn.close()
                self.state = "error"
                self.message = OPEN_STATUS_TEXT.get(result.status, "Gagal tersambung.")

    async def select(self, dev_id):
        """Pilih HP. Bila sedang ON, langsung pindah ke HP itu."""
        if dev_id not in self.devices:
            return
        self.selected_id = dev_id
        if self.state in ("on", "connecting") and dev_id != self.conn_device_id:
            await self.turn_on(dev_id)
        elif self.state == "error":
            self.state, self.message = "off", f"Dipilih: {self.devices[dev_id]}."

    async def turn_off(self):
        async with self._lock:
            await self._close()
            self.state = "off"
            self.message = "Suara dikembalikan ke HP."

    async def _close(self):
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:
                pass
        self.conn = None
        self.conn_device_id = None

    def _on_conn_state(self, conn):
        # Koneksi putus dari sisi HP (Bluetooth dimatikan, keluar jangkauan, dll.)
        if conn is self.conn and conn.state == ConnState.CLOSED:
            self.conn = None
            self.conn_device_id = None
            self.state = "off"
            self.message = "Koneksi diputus dari sisi HP."

    def status(self):
        return {
            "state": self.state,
            "message": self.message,
            "device_id": self.conn_device_id or self.pick_device(),
            "connected_id": self.conn_device_id,
            "devices": [{"id": k, "name": v} for k, v in self.devices.items()],
            "enumerated": self.enumerated,
        }


loop = asyncio.new_event_loop()
bt = BluetoothAudio(loop)


def _run_loop():
    asyncio.set_event_loop(loop)
    loop.call_soon(bt.start_watcher)
    loop.run_forever()


def call(coro, timeout=30):
    return asyncio.run_coroutine_threadsafe(coro, loop).result(timeout)


# ---------------- volume Windows (speaker utama) ----------------
def _com_init():
    import comtypes
    comtypes.CoInitialize()


_com = ThreadPoolExecutor(max_workers=1, initializer=_com_init)


def _speakers():
    from pycaw.pycaw import AudioUtilities
    return AudioUtilities.GetSpeakers()


def volume_get():
    def f():
        d = _speakers()
        v = d.EndpointVolume
        return {"level": round(v.GetMasterVolumeLevelScalar() * 100), "mute": bool(v.GetMute()),
                "device": d.FriendlyName}
    try:
        return _com.submit(f).result(5)
    except Exception as e:  # noqa: BLE001
        return {"level": 0, "mute": False, "device": None, "error": str(e)}


def volume_set(level=None, mute=None):
    def f():
        v = _speakers().EndpointVolume
        if level is not None:
            v.SetMasterVolumeLevelScalar(max(0, min(100, float(level))) / 100, None)
        if mute is not None:
            v.SetMute(1 if mute else 0, None)
    _com.submit(f).result(5)


# ---------------- Tentang & pembaruan (konvensi Si Latat) ----------------
def api_tentang():
    return {"app": "Head Unit", "version": __version__, "desktop": bool(DESKTOP_EXE),
            "autostart": autostart_aktif()}


_PEMBARUAN = {"t": 0.0, "data": None}


def _versi(v):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def api_pembaruan(paksa=False):
    """Apakah ada versi baru di rilis GitHub? Hanya membaca latest.json (tanpa data apa pun
    dari komputer ini). Hasil disimpan sejam agar pengecekan berkala tidak membebani."""
    if paksa or time.time() - _PEMBARUAN["t"] > 3600 or _PEMBARUAN["data"] is None:
        try:
            req = urllib.request.Request(PEMBARUAN_URL, headers={"User-Agent": "Head-Unit"})
            with urllib.request.urlopen(req, timeout=6) as r:
                rilis = json.loads(r.read())
            _PEMBARUAN["data"] = {"terbaru": str(rilis["version"]), "catatan": rilis.get("notes", "")}
            _PEMBARUAN["t"] = time.time()
        except Exception:  # noqa: BLE001
            return {"sekarang": __version__, "ada": False,
                    "galat": "Tidak bisa menghubungi server pembaruan. Periksa sambungan internet."}
    d = _PEMBARUAN["data"]
    ada = _versi(d["terbaru"]) > _versi(__version__)
    return {"sekarang": __version__, "terbaru": d["terbaru"], "ada": ada,
            "catatan": d["catatan"] if ada else "",
            "perbarui_url": ("%s?perbarui=1" % LAYAR_PEMBUKA) if ada and LAYAR_PEMBUKA else None,
            "halaman": HALAMAN_RILIS}


# ---------------- autostart (HKCU\...\Run): buka jendela saat Windows menyala ----------------
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "Head Unit"


def _autostart_cmd():
    if DESKTOP_EXE:
        return '"%s"' % DESKTOP_EXE
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return '"%s" "%s" --jendela' % (pyw, REPO_DIR / "run.py")


def autostart_aktif():
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, RUN_NAME)
            return True
    except OSError:
        return False


def set_autostart(on):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, _autostart_cmd())
        else:
            try:
                winreg.DeleteValue(k, RUN_NAME)
            except OSError:
                pass


# ---------------- HTTP ----------------
MIME = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png"}
_server = None


def get_status():
    async def _s():
        return bt.status()
    s = call(_s())
    s["volume"] = volume_get()
    return s


def _keluar():
    """Kembalikan suara ke HP, lalu hentikan server (dipanggil saat jendela aplikasi ditutup)."""
    try:
        call(bt.turn_off(), timeout=5)
    except Exception:  # noqa: BLE001
        pass
    if _server:
        threading.Thread(target=_server.shutdown, daemon=True).start()


class Handler(BaseHTTPRequestHandler):
    server_version = "HeadUnit/1.0"

    def log_message(self, *a):
        pass

    def _host_ok(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, {"error": "forbidden"})
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/api/status":
            return self._send(200, get_status())
        if u.path == "/api/tentang":
            return self._send(200, api_tentang())
        if u.path == "/api/pembaruan":
            return self._send(200, api_pembaruan(q.get("paksa") in ("1", "true")))
        rel = "index.html" if u.path in ("/", "") else u.path.lstrip("/")
        f = (UI_DIR / rel).resolve()
        if UI_DIR not in f.parents or not f.is_file():
            return self._send(404, {"error": "not found"})
        self._send(200, f.read_bytes(), MIME.get(f.suffix, "application/octet-stream"))

    def do_POST(self):
        # Header khusus wajib: halaman web lain tidak bisa mengirimnya tanpa izin CORS.
        if not self._host_ok() or self.headers.get("X-HeadUnit") != "1":
            return self._send(403, {"error": "forbidden"})
        n = int(self.headers.get("Content-Length") or 0)
        try:
            p = json.loads(self.rfile.read(n) or b"{}") if n else {}
        except ValueError:
            return self._send(400, {"error": "JSON tidak valid"})
        path = urlparse(self.path).path
        if path == "/api/on":
            call(bt.turn_on(p.get("device_id")), timeout=45)
        elif path == "/api/off":
            call(bt.turn_off())
        elif path == "/api/toggle":
            if bt.state in ("on", "connecting"):
                call(bt.turn_off())
            else:
                call(bt.turn_on(p.get("device_id")), timeout=45)
        elif path == "/api/select":
            call(bt.select(p.get("device_id")), timeout=45)
        elif path == "/api/volume":
            volume_set(p.get("level"), p.get("mute"))
        elif path == "/api/autostart":
            if sys.platform == "win32":
                set_autostart(bool(p.get("on")))
            return self._send(200, api_tentang())
        elif path == "/api/keluar":
            self._send(200, {"ok": True})
            _keluar()
            return
        else:
            return self._send(404, {"error": "not found"})
        self._send(200, get_status())


def serve(port):
    global _server
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=_run_loop, daemon=True).start()
    ThreadingHTTPServer.allow_reuse_address = False  # di Windows, True bisa "berbagi" port
    _server = ThreadingHTTPServer((HOST, port), Handler)
    (DATA_DIR / "server.pid").write_text(str(os.getpid()))
    print(f"Head Unit {__version__} berjalan di http://{HOST}:{port}/", flush=True)
    try:
        _server.serve_forever()
    finally:
        try:
            call(bt.turn_off(), timeout=5)
        except Exception:  # noqa: BLE001
            pass
        try:
            (DATA_DIR / "server.pid").unlink()
        except OSError:
            pass
