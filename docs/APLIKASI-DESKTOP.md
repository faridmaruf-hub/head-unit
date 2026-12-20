# Aplikasi desktop Head Unit (Tauri): installer EXE, MSI, dan portable

Folder `desktop/` membungkus Head Unit menjadi aplikasi Windows. Polanya sama dengan Si Latat
(`..\Penulis Notula`) dan Modem Suite (`..\modem-sms-app`): tiga keluaran tiap rilis, yaitu
installer NSIS (`.exe`), installer MSI, dan zip portable.

## Cara kerja

```
Head Unit.exe (Tauri)
 ├─ layar pembuka (desktop/ui): periksa komponen → [Pasang sekarang] → tawaran pembaruan
 ├─ resources/bin/uv.exe        pemasang Python & pustaka (dibundel)
 └─ resources/app/              kode Python Head Unit (salinan berkas yang dilacak git)

%LOCALAPPDATA%\Head Unit\        folder pemasangan (NSIS per pengguna) sekaligus data
 ├─ runtime\python, runtime\venv  Python 3.12 + winrt, pycaw
 └─ data\                         config.json (HP terakhir), server.log, server.pid
```

- Saat dibuka, aplikasi memeriksa **Python 3.12** dan **pustaka** (isi `requirements.txt`
  dibandingkan dengan yang terakhir terpasang). Jika kurang: peringatan ⚠, tombol
  **Pasang sekarang** dengan kemajuan dan log, serta perintah manual.
- Python dipasang oleh `uv` ke folder aplikasi sendiri: tanpa hak admin, tidak mengubah Python lain.
- Server (`run.py --port 8795`, lewat `pythonw`) hanya mendengar di `127.0.0.1`. POST wajib header
  `X-HeadUnit: 1` dan Host localhost.

### Server berhenti bersama jendela
Server Python memegang koneksi audio Bluetooth. Saat jendela ditutup, Rust mengirim
`POST /api/keluar`: koneksi audio ditutup (suara kembali ke HP), lalu server berhenti.
Server dinyalakan sebagai proses lepas (seperti Modem Suite, bukan Job Object seperti Si Latat),
jadi bila aplikasi berhenti mendadak, peluncuran berikutnya cukup menyambung lagi ke port 8795
(dicek lewat `/api/tentang`, harus berisi "Head Unit").

### Buka saat Windows menyala
Sakelar di dialog **Tentang (ⓘ)** → "Buka Head Unit saat Windows menyala". Nilainya
`HKCU\Software\Microsoft\Windows\CurrentVersion\Run\Head Unit` = `"<...>\Head Unit.exe"`
(membuka jendela, bukan mode latar). Dihapus otomatis saat aplikasi dicopot (kait NSIS).

## Membuat build

Prasyarat (sekali): Rust (MSVC), Visual Studio Build Tools (C++), Node.js.
`uv.exe` di `desktop/.cache/uv.exe` (rilis resmi https://github.com/astral-sh/uv/releases).
PowerShell di komputer ini memblokir skrip `.ps1`: pakai `npm.cmd` / `npx.cmd`.

Folder proyek di `C:\Humas` bertanda *read-only* (menurun ke folder baru): arahkan folder kerja
Cargo ke luar proyek. RAM komputer ini kecil: 2 job.

```powershell
$env:CARGO_TARGET_DIR = "$env:USERPROFILE\.cargo-build\head-unit"
$env:CARGO_BUILD_JOBS = "2"
cd desktop
npm.cmd install
npm.cmd run build:lokal     # installer NSIS + MSI tanpa berkas pembaruan (.sig); tanpa kunci
npm.cmd run build           # installer + berkas pembaruan bertanda tangan (butuh kunci)
npm.cmd run build:portable  # dist-portable/Head Unit <versi> (portable).zip
npm.cmd run rilis           # rilis lengkap: installer bertanda tangan + latest.json + portable
```

Installer ada di `%USERPROFILE%\.cargo-build\head-unit\release\bundle\{nsis,msi}\`.

`beforeBuildCommand` (`scripts/siapkan-sumber.mjs`) menyalin kode Python yang dilacak git
(`git ls-files`, cukup `git add`) ke `src-tauri/resources/app/`.

Versi dinaikkan di `desktop/src-tauri/tauri.conf.json`, `desktop/src-tauri/Cargo.toml`,
`desktop/package.json`, dan `head_unit/__init__.py` (ditampilkan di dialog Tentang;
`tests/test_versi.py` gagal bila keempatnya tidak sama).

## Rilis & pembaruan otomatis

Aplikasi yang terpasang memeriksa pembaruan setiap kali dibuka: layar pembuka mengambil
`latest.json` dari rilis GitHub terbaru `faridmaruf-hub/head-unit` (batas waktu 5 dtk; tanpa
internet atau tanpa rilis langsung lanjut). Bila ada versi baru: **Perbarui sekarang** (hentikan
server, unduh, periksa tanda tangan, pasang dengan NSIS mode *passive*, buka lagi) atau
**Nanti saja**. Versi portable (penanda `resources/PORTABLE`) hanya diberi tombol ke halaman unduhan.

Di halaman aplikasi, dialog **Tentang (ⓘ)** punya **Periksa pembaruan** (server membaca
`latest.json` yang sama, `/api/pembaruan`, disimpan sejam) dan titik merah di tombol ⓘ bila ada
versi baru (dicek diam-diam 30 dtk setelah dibuka lalu tiap 6 jam). **Perbarui sekarang** membawa
jendela ke layar pembuka (`?perbarui=1`; alamatnya diteruskan Rust lewat `HEAD_UNIT_LAYAR_PEMBUKA`).

**Kunci tanda tangan.** Kunci publik ada di `tauri.conf.json` (`plugins.updater.pubkey`).
Kunci rahasia (`%USERPROFILE%\.tauri\head-unit.key`, dibuat pemilik 2026-12-20) dan kata sandinya hanya
dipegang pemilik: tidak pernah masuk repo atau percakapan; simpan di dua tempat. Hilang = semua
komputer harus dipasang ulang manual dengan kunci baru. Saat build rilis:
```powershell
$env:TAURI_SIGNING_PRIVATE_KEY = "$env:USERPROFILE\.tauri\head-unit.key"
$env:TAURI_SIGNING_PRIVATE_KEY_PASSWORD = "<kata sandi kunci>"
npm.cmd run rilis
```

Langkah rilis: naikkan versi (empat berkas), tulis `desktop/catatan-rilis/<versi>.md` (tampil di
layar "versi baru tersedia"), commit & push, `npm.cmd run rilis`, periksa
`desktop/dist-rilis/v<versi>/`, lalu `node scripts/rilis.mjs --terbitkan`.

Uji tanpa menyentuh aplikasi terpasang: jalankan dengan `HEAD_UNIT_PEMBARUAN_URL=<latest.json
lain>` dan `HEAD_UNIT_PEMBARUAN_UJI=1` (unduh + periksa tanda tangan, pemasangan dilewati).

Versi yang dipasang sebelum kunci dibuat (build lokal) tidak bisa memperbarui diri: versi
bertanda tangan pertama dipasang manual sekali di setiap komputer.

## Catatan rilis pertama (2026-12-20)
Kata sandi kunci diisi tanpa tampil di layar/riwayat:
```powershell
$p = Read-Host "Kata sandi kunci Head Unit" -AsSecureString
$env:TAURI_SIGNING_PRIVATE_KEY = "$env:USERPROFILE\.tauri\head-unit.key"
$env:TAURI_SIGNING_PRIVATE_KEY_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($p))
npm.cmd run rilis
```
Lalu (setelah isi `dist-rilis\vX.Y.Z\` diperiksa dan pemilik setuju): `node scripts/rilis.mjs --terbitkan`.
