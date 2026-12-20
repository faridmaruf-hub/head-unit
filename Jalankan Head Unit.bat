@echo off
rem Peluncur PENGEMBANGAN (dari folder kode, memakai Python komputer ini, port 47800).
rem Pemakaian sehari-hari: aplikasi terpasang "Head Unit" dari Start menu.
cd /d "%~dp0"
title Head Unit (pengembangan) - tutup jendela ini untuk berhenti
python run.py --jendela
pause
