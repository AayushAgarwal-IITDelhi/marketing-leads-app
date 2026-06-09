@echo off
cd /d "%~dp0"
if not exist "venv\" (
  echo ERROR: venv not found. Run: python setup.py
  pause
  exit /b 1
)
call venv\Scripts\activate.bat
python run.py
pause
