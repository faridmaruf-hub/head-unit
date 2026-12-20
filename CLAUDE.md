# CLAUDE.md: Head Unit

Aplikasi Windows yang menjadikan komputer **speaker Bluetooth untuk HP**, seperti head unit
mobil: satu tombol ON/OFF memindahkan suara HP ke speaker komputer dan mengembalikannya ke HP.
Dimulai 2026-12-20. Repo: https://github.com/faridmaruf-hub/head-unit (publik, MIT; dibuat 2026-12-20 atas
permintaan pemilik). Bahasa UI, dokumen, komentar kode: **Indonesia**.

**Status 2026-12-20:** v0.1.0 bertanda tangan terbit dan terpasang di komputer Humas (autostart aktif).
Farid mengevaluasi beberapa hari. Titik lanjut: bagian **Rencana** di README.md.

Konvensi installer, pembaruan otomatis, dan dialog Tentang mengikuti **Si Latat** (`..\Penulis Notula`)
dan **Modem Suite** (`..\modem-sms-app`); lihat `docs/APLIKASI-DESKTOP.md`. Kredit pembuat (wajib):
Farid Ma'ruf | faridmaruf.com | https://github.com/faridmaruf-hub, di dialog **Tentang** (tombol ⓘ
kanan atas) dan metadata installer. Layar pembuka: "© Farid Ma'ruf". **Tanpa bagian "Untuk"**
(keputusan Farid 2026-12-20: aplikasi ini tidak spesifik untuk UMBJM; beda dengan Si Latat/Modem
Suite). "Hak" = lisensi MIT. Kunci rahasia tanda tangan hanya
dipegang pemilik (`%USERPROFILE%\.tauri\head-unit.key`, dibuat pemilik 2026-12-20; pubkey di tauri.conf.json); jangan pernah meminta atau
menyimpannya/kata sandinya.

## Perangkat (komputer Humas)
- Speaker eksternal lewat jack 3,5 mm = "Speakers (High Definition Audio Device)" (output utama).
- Bluetooth: dongle USB "Generic Bluetooth Adapter".
- HP uji: Farid's iQOO Z7 5G, Infinix HOT 70 (keduanya Android). iQOO harus dipasangkan ulang
  sekali karena pairing awal tidak mendaftarkan layanan A2DP.
- Jaringan: kabel (Ethernet), profil Windows "Public".

## Mekanisme
- Audio: API Windows `AudioPlaybackConnection` (A2DP sink, sejak Windows 10 2004). ON = buka
  koneksi; OFF = tutup koneksi → Android mengembalikan suara ke speaker HP. Pairing tetap.
- Volume: pycaw (Core Audio) pada perangkat output utama.

## Keputusan & temuan penting (rinci di README.md)
- **Kontrol pemutar (play/pause/next/prev) dan info lagu: TIDAK ADA** (keputusan Farid 2026-12-20).
  Windows tidak membuka AVRCP ke aplikasi (0 sesi media; tombol media keyboard tidak sampai ke HP).
  KDE Connect (Wi-Fi) sempat dibangun dan berfungsi sebagian, lalu dibatalkan: tiap pengguna harus
  memasang & membuka KDE Connect. Satu-satunya jalur Bluetooth = tumpukan Bluetooth sendiri (mis.
  Google Bumble + dongle khusus WinUSB); di backlog.
- **Equalizer: dibatalkan** (2026-12-20): butuh Equalizer APO (komponen sistem) → dependensi publik
  yang tidak bisa dipasang otomatis penuh. Di backlog.
- Port: desktop 8795; `run.py` dari folder kode 47800 (8765 dipakai program lain di komputer ini).

## Struktur
- `run.py`: server (`--port`, bawaan 47800; desktop 8795); `--jendela` = buka jendela Edge (dev).
  `Jalankan Head Unit.bat` = peluncur pengembangan.
- `head_unit/server.py`: Bluetooth (event loop asyncio + WinRT), volume (pycaw, thread COM),
  HTTP 127.0.0.1, `/api/tentang`, `/api/pembaruan`, `/api/autostart`, `/api/keluar`.
  Env dari aplikasi desktop: `HEAD_UNIT_DATA`, `HEAD_UNIT_EXE`, `HEAD_UNIT_LAYAR_PEMBUKA`;
  uji: `HEAD_UNIT_PEMBARUAN_URL`.
- `head_unit/web/`: index.html (toggle, pilih HP, volume, dialog Tentang ⓘ), ikon.png.
- `desktop/`: Tauri (lihat `docs/APLIKASI-DESKTOP.md`).
- `tests/`: `python -m unittest discover tests` (versi empat berkas sama).
- `data/` (gitignored): data saat dijalankan dari folder kode. Versi terpasang:
  `%LOCALAPPDATA%\Head Unit\data`.

## Pelajaran teknis
- Build Tauri: `CARGO_TARGET_DIR=%USERPROFILE%\.cargo-build\head-unit`, `CARGO_BUILD_JOBS=2`.
- PowerShell memblokir `.ps1`: pakai `npm.cmd` / `npx.cmd`.
- Screenshot UI: Edge headless `--screenshot` ke URL http lokal (file:// gagal diam-diam di sini).
- Python 3.14 komputer ini: winrt + pycaw terpasang (untuk `run.py` dev). Versi terpasang memakai
  Python 3.12 milik aplikasi.
