@echo off
cd /d "%~dp0"
title Install ZaatarLang 3.1.0
set "DEST=%LOCALAPPDATA%\Programs\ZaatarLang"
echo ============================================
echo   Installing ZaatarLang 3.1.0
echo   To: %DEST%
echo ============================================
echo.
where py >nul 2>nul
if not errorlevel 1 goto :python_ok
where python >nul 2>nul
if not errorlevel 1 goto :python_ok
echo Python is required and was not found. Installing it with winget...
winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
echo.
echo Close this window and run INSTALL-ZaatarLang.bat again.
pause
exit /b 1
:python_ok
if not exist "%DEST%" mkdir "%DEST%"
copy /y zaatar.py "%DEST%\zaatar.py" >nul
copy /y README.md "%DEST%\README.md" >nul
xcopy /e /i /y examples "%DEST%\examples" >nul
copy /y installer\zaatar.cmd "%DEST%\zaatar.cmd" >nul
copy /y installer\UNINSTALL-ZaatarLang.bat "%DEST%\UNINSTALL-ZaatarLang.bat" >nul
copy /y installer\uninstall.ps1 "%DEST%\uninstall.ps1" >nul
powershell -NoProfile -ExecutionPolicy Bypass -File installer\setup.ps1 "%DEST%"
echo.
echo ZaatarLang installed successfully!
echo.
echo Open a NEW terminal and try:
echo   zaatar --version
echo   zaatar repl
echo   zaatar run examples\main.zt
echo.
echo You can also double-click any .zt file to run it.
pause
