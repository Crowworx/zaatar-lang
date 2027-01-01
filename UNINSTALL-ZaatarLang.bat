@echo off
title Uninstall ZaatarLang
set "DEST=%LOCALAPPDATA%\Programs\ZaatarLang"
echo Removing ZaatarLang...
powershell -NoProfile -ExecutionPolicy Bypass -File "%DEST%\uninstall.ps1" "%DEST%"
cd /d "%TEMP%"
start /b cmd /c "timeout /t 1 >nul & rmdir /s /q "%DEST%""
echo ZaatarLang removed.
pause
