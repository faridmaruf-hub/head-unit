; Kait pemasang NSIS Head Unit (bundle.windows.nsis.installerHooks di tauri.conf.json).
; Pola sama dengan Si Latat dan Modem Suite.
;
; Pemasang NSIS hanya menimpa berkas; berkas versi lama yang tidak ada lagi di versi baru
; tertinggal. Karena itu kode Python yang dikemas dikosongkan dulu, sehingga isi folder aplikasi
; selalu persis sama dengan installer-nya.
;
; Server Head Unit (pythonw resources\app\run.py milik folder ini) biasanya berhenti bersama
; jendela. Untuk berjaga-jaga (mis. aplikasi berhenti mendadak), server itu dihentikan dulu
; sebelum memasang atau mencopot. Proses Python lain di komputer tidak tersentuh.
;
; Tidak tersentuh: runtime\ (Python & pustaka) dan data\ (pengaturan, log).

!macro HEAD_UNIT_HENTIKAN_SERVER
  nsExec::Exec `powershell -NoProfile -NonInteractive -WindowStyle Hidden -Command "Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe' OR Name='python.exe'\" | Where-Object { $$_.CommandLine -like '*$INSTDIR\resources\app\run.py*' } | ForEach-Object { Stop-Process -Id $$_.ProcessId -Force }"`
  Pop $0
!macroend

!macro NSIS_HOOK_PREINSTALL
  ; Kait ini berjalan SEBELUM pemasang memeriksa apakah aplikasi masih terbuka. Periksa dulu
  ; di sini: bila pengguna membatalkan, jangan sampai kodenya sudah terhapus.
  !insertmacro CheckIfAppIsRunning "$INSTDIR\${MAINBINARYNAME}.exe" "${PRODUCTNAME}"
  !insertmacro HEAD_UNIT_HENTIKAN_SERVER
  RMDir /r "$INSTDIR\resources\app"
  RMDir /r "$INSTDIR\resources\bin"
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  !insertmacro HEAD_UNIT_HENTIKAN_SERVER
  ; Autostart dibuat dari dialog Tentang (HKCU\...\Run); dihapus bersama aplikasinya.
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "Head Unit"
!macroend
