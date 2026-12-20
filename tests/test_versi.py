"""Versi harus sama di empat berkas (konvensi Si Latat / Modem Suite)."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestVersi(unittest.TestCase):
    def test_empat_berkas_sama(self):
        py = re.search(r'__version__ = "([^"]+)"', (ROOT / "head_unit" / "__init__.py").read_text(encoding="utf-8")).group(1)
        conf = json.loads((ROOT / "desktop" / "src-tauri" / "tauri.conf.json").read_text(encoding="utf-8"))["version"]
        pkg = json.loads((ROOT / "desktop" / "package.json").read_text(encoding="utf-8"))["version"]
        cargo = re.search(r'^version = "([^"]+)"', (ROOT / "desktop" / "src-tauri" / "Cargo.toml").read_text(encoding="utf-8"), re.M).group(1)
        self.assertEqual({py, conf, pkg, cargo}, {py}, f"py={py} conf={conf} pkg={pkg} cargo={cargo}")


if __name__ == "__main__":
    unittest.main()
