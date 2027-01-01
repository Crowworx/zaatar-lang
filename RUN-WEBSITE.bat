@echo off
chcp 65001 >nul
cd /d "%~dp0"
title ZaatarLang
where py >nul 2>nul
if not errorlevel 1 (
  py zaatar.py examples\website_en.zt
  pause
  exit /b 0
)
python zaatar.py examples\website_en.zt
pause
