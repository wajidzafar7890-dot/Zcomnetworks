@echo off
cd /d "%~dp0"
echo ======================================
echo        ZCOM NETWORKS WEBSITE
echo ======================================
where py >nul 2>nul
if errorlevel 1 (
  echo Python is not installed. Install Python 3.10+ from python.org first.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  py -m venv .venv
  if errorlevel 1 goto error
)
echo Installing required packages...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
echo Starting Zcom website...
echo Open this address in your browser: http://127.0.0.1:5000
echo Keep this black window open while using the website.
".venv\Scripts\python.exe" app.py
pause
exit /b 0
:error
echo Setup failed. Check your internet connection and Python installation.
pause
exit /b 1
