@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Cai thu vien cho NCKH Nhom 20 ===
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv 2>nul
  if errorlevel 1 python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
  echo LOI: Chua co Python hoac khong tao duoc moi truong .venv.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" generate_demo.py
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pytest -q
if errorlevel 1 goto :fail
echo DA CAI DAT THANH CONG. Mo Chay_Dashboard.bat de xem website.
pause
exit /b 0
:fail
echo Co loi, hay chup man hinh Terminal gui de kiem tra.
pause
exit /b 1
