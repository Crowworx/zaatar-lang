@echo off
cd /d "%~dp0"
title Build ZaatarLang-Setup.exe
echo [1/3] Installing PyInstaller...
where py >nul 2>nul
if not errorlevel 1 (set PY=py) else (set PY=python)
%PY% -m pip install --upgrade pyinstaller
if errorlevel 1 goto :fail
echo [2/3] Building zaatar.exe (standalone, no Python needed for users)...
%PY% -m PyInstaller --onefile --name zaatar --clean zaatar.py
if errorlevel 1 goto :fail
echo [3/3] Building ZaatarLang-Setup.exe with Inno Setup...
set "ISCC="
where ISCC >nul 2>nul
if not errorlevel 1 set "ISCC=ISCC"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" goto :install_inno
"%ISCC%" installer\zaatar.iss
if errorlevel 1 goto :fail
echo.
echo Done! Your installer is in dist-installer\ZaatarLang-Setup.exe
echo Share that single file - anyone can install ZaatarLang like Python.
start "" dist-installer
if not "%ZAATAR_NO_PAUSE%"=="1" pause
exit /b 0
:install_inno
echo Inno Setup not found. Installing it with winget...
winget install --id JRSoftware.InnoSetup -e --accept-source-agreements --accept-package-agreements
echo Close this window and run BUILD-EXE-INSTALLER.bat again.
if not "%ZAATAR_NO_PAUSE%"=="1" pause
exit /b 1
:fail
echo.
echo BUILD FAILED. Take a screenshot of the last lines and send it.
if not "%ZAATAR_NO_PAUSE%"=="1" pause
exit /b 1
