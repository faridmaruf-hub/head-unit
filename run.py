"""Jalankan server Head Unit (Bluetooth audio + antarmuka di 127.0.0.1).

  python run.py                  server di port 47800 (atau HEAD_UNIT_PORT)
  python run.py --port 8795      port lain (aplikasi desktop memakai 8795)
  python run.py --jendela        sekaligus buka jendela Edge mode aplikasi (pengembangan)
"""
import argparse
import os
import shutil
import subprocess
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def buka_jendela(url):
    for exe in (shutil.which("msedge"),
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"):
        if exe and os.path.exists(exe):
            subprocess.Popen([exe, f"--app={url}", "--window-size=1024,640"])
            return
    import webbrowser
    webbrowser.open(url)


def main():
    ap = argparse.ArgumentParser(description="Server Head Unit")
    ap.add_argument("--port", type=int, default=int(os.environ.get("HEAD_UNIT_PORT", 47800)))
    ap.add_argument("--jendela", action="store_true", help="buka jendela aplikasi (pengembangan)")
    args = ap.parse_args()
    if args.jendela:
        threading.Timer(1.0, buka_jendela, args=(f"http://127.0.0.1:{args.port}/",)).start()
    from head_unit.server import serve
    serve(args.port)


if __name__ == "__main__":
    main()
