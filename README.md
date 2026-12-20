# Head Unit — speaker komputer untuk HP

_Dimulai 2026-12-20. Versi 0.1.0: toggle ON/OFF, pilih HP, volume, dialog Tentang, pembaruan otomatis, aplikasi desktop (Tauri). Konteks untuk Claude: `CLAUDE.md`; aplikasi desktop: `docs/APLIKASI-DESKTOP.md`._

## Cara pakai
1. Buka **Head Unit** dari Start menu (atau otomatis saat Windows menyala). Pembukaan pertama memasang komponen sekali (Python + pustaka, perlu internet).
2. Tombol bulat besar (atau **Spasi**): **ON** = suara HP keluar di speaker komputer; **OFF** = suara kembali ke HP.
3. Dropdown (muncul bila ada 2+ HP): pilih HP; bila sedang ON, sumber suara langsung pindah.
4. Bilah bawah: volume speaker dan tombol bisu. Pintasan: **↑/↓** volume, **M** bisu.
5. Tombol **ⓘ**: Tentang, pembaruan, dan sakelar "Buka Head Unit saat Windows menyala".
6. Menutup jendela = OFF: suara kembali ke HP.

Pengembangan dari folder kode: `Jalankan Head Unit.bat` (Python komputer ini, port 47800).

## Mekanisme
- API Windows `AudioPlaybackConnection` membuat komputer bisa **menerima** audio Bluetooth (peran *A2DP sink*), layaknya speaker Bluetooth.
- **ON:** aplikasi membuka koneksi audio ke HP yang sudah dipasangkan. **OFF:** koneksi audio ditutup, Android kehilangan "speaker"-nya, dan suara otomatis kembali ke HP. Pairing tidak terhapus.
- Bila koneksi diputus dari sisi HP (Bluetooth dimatikan, keluar jangkauan), toggle kembali ke OFF dengan sendirinya.
- HP terakhir yang dipakai disimpan di `config.json` di folder data.

## Berkas
| Berkas | Isi |
|---|---|
| `head_unit/server.py` | Server lokal: Bluetooth (winrt), volume (pycaw), Tentang/pembaruan/autostart |
| `head_unit/web/index.html` | Antarmuka head unit |
| `run.py` | Menjalankan server (`--port`, `--jendela`) |
| `desktop/` | Aplikasi desktop Tauri (installer, layar pembuka, pembaruan) |
| `Jalankan Head Unit.bat` | Peluncur pengembangan |

## Temuan
- **2026-12-20:** Di Windows, iQOO Z7 5G terpasang hanya sebagai perangkat dasar, tanpa layanan audio (A2DP/AVRCP). Akibatnya API belum melihatnya sebagai sumber audio. Dugaan: layanan tidak terdaftar saat pairing awal. Usulan: hapus lalu pasangkan ulang.
- **2026-12-20:** Setelah Farid memasangkan ulang, layanan iQOO terdaftar lengkap (A2DP SNK, AVRCP Transport, Hands-Free). API melihat HP sebagai sumber audio. Uji teknis lewat API: ON → `SUCCESS`, koneksi bertahan, OFF → tertutup normal. Uji dengar (musik benar-benar pindah) menunggu Farid.
- **2026-12-20:** Uji dengar oleh Farid: ON/OFF bekerja. Bug dropdown (pilihan tertimpa tiap detik oleh status berkala, dan terkunci saat ON) diperbaiki. Pilihan kini disimpan di server (`/api/select`); memilih HP lain saat ON langsung memindahkan sumber suara. HP kedua: Infinix HOT 70.
- **2026-12-20 (fakta):** Saat Infinix tersambung dan musik berbunyi, Windows menampilkan **0 sesi media** (GlobalSystemMediaTransportControls). Windows menerima audio, tetapi info lagu dan kontrol AVRCP tidak diteruskan ke aplikasi. Kontrol play/pause/next harus lewat jalur lain (KDE Connect, Wi-Fi).
- **2026-12-20:** Ditambahkan **volume** (speaker utama Windows "Speakers (High Definition Audio Device)", lewat `pycaw`) dan equalizer (via Equalizer APO). **Equalizer kemudian dibatalkan oleh Farid** (2026-12-20) dan kodenya dihapus; lihat Backlog.
- **2026-12-20 (fakta):** Tombol media keyboard (play/pause, dikirim lewat `keybd_event`) **tidak** diteruskan Windows ke HP saat ON (diuji 2x, Farid mendengarkan). Bersama temuan 0 sesi media, kesimpulannya: di Windows, aplikasi tidak bisa mengendalikan pemutar HP lewat Bluetooth. Catatan: Bluetooth sendiri mampu (AVRCP 1.3+ membawa info lagu, 1.6 cover; head unit mobil memakainya). Yang menutup akses adalah tumpukan Bluetooth Windows: saluran L2CAP/AVRCP tidak dibuka untuk aplikasi.
- **2026-12-20:** Keputusan Farid: kontrol lewat KDE Connect (Wi-Fi). Bila HP tidak satu jaringan, tombol tampil abu-abu dengan catatan bintang kuning transparan (situasi + cara mengaktifkan), tanpa galat.
- **2026-12-20:** Jaringan komputer: kabel (Ethernet), profil Windows "Public". Untuk KDE Connect, HP harus di Wi-Fi router yang sama.
- **2026-12-20:** Port 8765 dipakai program lain (`pythonw`, bukan bagian project ini), jadi aplikasi memakai port **47800**.

- **2026-12-20:** KDE Connect dibangun (protokol v8, pairing, MPRIS). Pause berhasil, lalu koneksi putus. Farid mendapati kontrol hilang bila aplikasi KDE Connect di HP ditutup. **Keputusan Farid: kontrol pemutar dibatalkan ("terima tanpa tombol untuk sekarang")**; kode KDE dihapus. Catatan: aturan firewall Windows "python.exe" (Inbound, Allow, Private+Public) yang dibuat saat uji KDE masih ada; tidak dipakai lagi.
- **2026-12-20:** Kode ditata ulang mengikuti konvensi Si Latat / Modem Suite (paket `head_unit/`, `desktop/` Tauri, dialog Tentang, pembaruan otomatis, autostart HKCU Run).
- **2026-12-20:** Build Tauri gagal acak 3 kali (galat rustc berbeda-beda, crash) karena memori commit habis: Google Drive (GoogleDriveFS.exe) memakan ±14 GB. Setelah Google Drive dibuka ulang, build lancar (±14 menit build pertama). Bila build gagal aneh lagi, cek memori dulu.
- **2026-12-20:** Zip portable gagal karena `uv.exe` dikunci proses lain (dugaan: antivirus); skrip kini mencoba ulang hingga 5 kali. Rilis pertama: variabel kata sandi sempat berisi teks contoh, pakai `Read-Host -AsSecureString` (lihat docs).

## Rencana
1. ~~Tahap 1: toggle ON/OFF audio Bluetooth, pilih HP~~ (selesai, diuji Farid)
2. ~~Tahap 2: volume~~ (selesai). Kontrol pemutar & equalizer: backlog.
3. ~~Tahap 3: aplikasi desktop 0.1.0 (Tauri)~~ (selesai 2026-12-20): repo publik dibuat, kunci tanda tangan dibuat pemilik, rilis bertanda tangan v0.1.0 terbit di GitHub, dipasang di komputer Humas dari installer rilis, buka saat Windows menyala aktif, cek pembaruan menjawab "versi terbaru". Diuji Farid: semua bekerja.
4. **Titik lanjut:** Farid memakai beberapa hari lalu mengevaluasi. Belum terbukti: pembaruan otomatis sungguhan (unduh + cek tanda tangan + pasang); uji bersama rilis perbaikan pertama (0.1.1). Titipan untuk 0.1.1: buang field `data` yang tak terpakai di `desktop/src-tauri/src/lib.rs` (peringatan build). Sisa bersih-bersih opsional: aturan firewall "python.exe" (perlu admin), `Jalankan Head Unit.bat`.

## Backlog
- **Kontrol pemutar (play/pause/next/prev) dan info lagu** (dibatalkan untuk sekarang, 2026-12-20, keputusan Farid).
  - *Mekanisme:* head unit mobil memakai AVRCP (profil Bluetooth) karena memiliki tumpukan Bluetooth sendiri. Windows memegang tumpukan Bluetooth-nya dan tidak membuka AVRCP untuk aplikasi (diuji: 0 sesi media, tombol media tidak sampai ke HP).
  - *Jalur yang sempat dicoba:* KDE Connect lewat Wi-Fi (berfungsi sebagian; ditolak karena tiap pengguna harus memasang dan membuka KDE Connect, serta harus satu jaringan).
  - *Bila dibuka lagi:* uji kelayakan tumpukan Bluetooth sendiri, mis. Google **Bumble** (Python, open source, status alpha) dengan **dongle USB kedua** ber-driver WinUSB, menjalankan A2DP sink + AVRCP controller seperti head unit. Konsekuensi: dongle itu tidak bisa dipakai Windows, suara (SBC) diurai sendiri, pemasangan driver sekali di awal.
- **Equalizer** (dibatalkan untuk sekarang, 2026-12-20, keputusan Farid).
  - *Mekanisme:* suara Bluetooth tidak melewati aplikasi; Windows memutarnya langsung ke speaker. Mengubah suara itu hanya bisa lewat komponen efek audio tingkat sistem (APO), misalnya **Equalizer APO** (gratis, GPL).
  - *Alasan batal:* aplikasi direncanakan bisa didistribusikan publik. Equalizer APO menjadi dependensi tingkat sistem, bukan pustaka yang bisa dibungkus. Pola "pasang semua dependensi sekali di awal" baru sebagian terbukti: pemasangan senyap kemungkinan bisa (penginstal NSIS, satu konfirmasi admin), tetapi pemilihan perangkat speaker secara otomatis (biasanya lewat Configurator) belum terbukti dan rawan berubah. Equalizer APO juga memengaruhi semua suara di speaker itu dan bisa bentrok dengan driver tertentu.
  - *Pengganti sementara:* equalizer bawaan HP (iQOO, Infinix) atau aplikasi musik (mis. Spotify); hasilnya tetap terdengar di speaker komputer.
  - *Bila dibuka lagi:* uji dulu di komputer Humas apakah pemasangan + pemilihan speaker bisa otomatis penuh. Rancangan yang sempat dibuat: aplikasi menulis `eq.txt` (format `Preamp:` + `GraphicEQ:` 10 band ±12 dB, preset Datar/Bass/Vokal/Treble/Bass + Treble/Malam), lalu `config.txt` Equalizer APO memuat `Include:` ke file itu.
