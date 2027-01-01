@echo off
chcp 65001 >nul
cd /d "%~dp0"
title ZaatarLang
where py >nul 2>nul
if not errorlevel 1 (
  py zaatar.py examples\main.zt
  pause
  exit /b 0
)
where python >nul 2>nul
if not errorlevel 1 (
  python zaatar.py examples\main.zt
  pause
  exit /b 0
)
echo Python is not installed. Installing it with winget...
winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
echo.
echo Close this window and double-click RUN-ZAATAR.bat again.
pause
