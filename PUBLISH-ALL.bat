@echo off
cd /d "%~dp0"
title Publish ZaatarLang - everything in one click
set "VERSION=3.1.0"
set "REPO=Crowworx/zaatar-lang"
echo ============================================
echo   Publishing ZaatarLang %VERSION% to GitHub
echo ============================================
echo.
where git >nul 2>nul
if not errorlevel 1 goto :git_ok
echo Installing Git...
winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements
echo Close this window and run PUBLISH-ALL.bat again.
pause
exit /b 1
:git_ok
where gh >nul 2>nul
if not errorlevel 1 goto :gh_ok
echo Installing GitHub CLI...
winget install --id GitHub.cli -e --accept-source-agreements --accept-package-agreements
echo Close this window and run PUBLISH-ALL.bat again.
pause
exit /b 1
:gh_ok
gh auth status >nul 2>nul
if not errorlevel 1 goto :auth_ok
echo Sign in to GitHub in the browser window that opens...
gh auth login --web --git-protocol https
if errorlevel 1 goto :fail
:auth_ok
echo [1/5] Building ZaatarLang-Setup.exe if needed...
if exist "dist-installer\ZaatarLang-Setup.exe" goto :setup_ok
set "ZAATAR_NO_PAUSE=1"
call BUILD-EXE-INSTALLER.bat
set "ZAATAR_NO_PAUSE="
if not exist "dist-installer\ZaatarLang-Setup.exe" goto :fail
:setup_ok
echo [2/5] Packaging ZaatarLang-%VERSION%-Windows.zip...
set "STAGE=%TEMP%\zaatar-lang-stage"
if exist "%STAGE%" rmdir /s /q "%STAGE%"
mkdir "%STAGE%\zaatar-lang"
robocopy "%CD%" "%STAGE%\zaatar-lang" /E /XD build dist dist-installer __pycache__ .git /XF zaatar.spec *.exe >nul
if errorlevel 8 goto :fail
if not exist dist-installer mkdir dist-installer
powershell -NoProfile -Command "Compress-Archive -Path '%STAGE%\zaatar-lang' -DestinationPath 'dist-installer\ZaatarLang-%VERSION%-Windows.zip' -Force"
if errorlevel 1 goto :fail
echo [3/5] Pushing the code and folder structure...
set "CLONE=%TEMP%\zaatar-lang-repo"
if exist "%CLONE%" rmdir /s /q "%CLONE%"
git clone https://github.com/%REPO%.git "%CLONE%"
if errorlevel 1 goto :fail
robocopy "%CD%" "%CLONE%" /E /XD build dist dist-installer __pycache__ .git /XF zaatar.spec *.exe >nul
if errorlevel 8 goto :fail
for %%F in (app.zt app_en.zt database.zt game.zt game_en.zt hello.zt import-test.zt main.zt power.zt race.zt tools.zt website.zt website_en.zt announcement.txt download-instructions.txt github-release-notes.md index.html itch-page.txt language-configuration.json package.json run_tests.py setup.ps1 uninstall.ps1 UNINSTALL-ZaatarLang.bat zaatar.cmd zaatar.iss) do (
  if exist "%CLONE%\%%F" del "%CLONE%\%%F"
)
cd /d "%CLONE%"
git config user.name "Crowworx"
git config user.email "crowworx@users.noreply.github.com"
git add -A
if errorlevel 1 goto :fail
git diff --cached --quiet
if not errorlevel 1 goto :push_done
git commit -m "ZaatarLang %VERSION%"
if errorlevel 1 goto :fail
git push origin main
if errorlevel 1 goto :fail
:push_done
cd /d "%~dp0"
echo [4/5] Creating the GitHub Release v%VERSION%...
gh release view "v%VERSION%" --repo %REPO% >nul 2>nul
if errorlevel 1 goto :create_release
gh release upload "v%VERSION%" "dist-installer\ZaatarLang-Setup.exe" "dist-installer\ZaatarLang-%VERSION%-Windows.zip" --repo %REPO% --clobber
if errorlevel 1 goto :fail
goto :pages
:create_release
gh release create "v%VERSION%" "dist-installer\ZaatarLang-Setup.exe" "dist-installer\ZaatarLang-%VERSION%-Windows.zip" --repo %REPO% --title "ZaatarLang %VERSION%" --notes-file "publish\github-release-notes.md"
if errorlevel 1 goto :fail
:pages
echo [5/5] Enabling the GitHub Pages website...
gh api -X POST "repos/%REPO%/pages" -f "source[branch]=main" -f "source[path]=/docs" >nul 2>nul
gh api "repos/%REPO%/pages" >nul 2>nul
if not errorlevel 1 goto :pages_ok
echo WARNING: GitHub Pages is not enabled yet. The Release below is still the download page.
goto :verify
:pages_ok
echo GitHub Pages is enabled.
:verify
echo Verifying the Release and its files on GitHub...
gh release view "v%VERSION%" --repo %REPO% --json assets --jq ".assets[].name" > "%TEMP%\zaatar-assets.txt" 2>nul
if errorlevel 1 goto :fail
findstr /C:"ZaatarLang-Setup.exe" "%TEMP%\zaatar-assets.txt" >nul
if errorlevel 1 goto :fail
findstr /C:"ZaatarLang-%VERSION%-Windows.zip" "%TEMP%\zaatar-assets.txt" >nul
if errorlevel 1 goto :fail
echo Verified: Setup and ZIP are both in the Release assets.
echo.
echo ============================================
echo   DONE! ZaatarLang %VERSION% is published.
echo   Download page:
echo   https://github.com/%REPO%/releases/latest
echo   Website:
echo   https://crowworx.github.io/zaatar-lang/
echo ============================================
start "" "https://github.com/%REPO%/releases/latest"
pause
exit /b 0
:fail
echo.
echo PUBLISH FAILED. Take a screenshot of the last lines and send it.
pause
exit /b 1
