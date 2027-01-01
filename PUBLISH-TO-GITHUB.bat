@echo off
cd /d "%~dp0"
title Publish ZaatarLang to GitHub
where git >nul 2>nul
if not errorlevel 1 goto :git_ok
echo Git is required. Installing it with winget...
winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements
echo Close this window and run PUBLISH-TO-GITHUB.bat again.
pause
exit /b 1
:git_ok
set "REPO=%TEMP%\zaatar-lang-repo"
if exist "%REPO%" rmdir /s /q "%REPO%"
echo Cloning Crowworx/zaatar-lang...
git clone https://github.com/Crowworx/zaatar-lang.git "%REPO%"
if errorlevel 1 goto :fail
echo Copying the correct folder structure...
robocopy "%CD%" "%REPO%" /E /XD build dist dist-installer __pycache__ .git /XF zaatar.spec *.exe >nul
if errorlevel 8 goto :fail
echo Removing flattened duplicate files from the root...
for %%F in (app.zt app_en.zt database.zt game.zt game_en.zt hello.zt import-test.zt main.zt power.zt race.zt tools.zt website.zt website_en.zt announcement.txt download-instructions.txt github-release-notes.md index.html itch-page.txt language-configuration.json package.json run_tests.py setup.ps1 uninstall.ps1 UNINSTALL-ZaatarLang.bat zaatar.cmd zaatar.iss) do (
  if exist "%REPO%\%%F" del "%REPO%\%%F"
)
cd /d "%REPO%"
git config user.name "Crowworx"
git config user.email "crowworx@users.noreply.github.com"
git add -A
git commit -m "Fix folder structure for ZaatarLang 3.0.0"
if errorlevel 1 goto :fail
echo Pushing to GitHub. A browser sign-in window may open...
git push origin main
if errorlevel 1 goto :fail
echo.
echo Done! Check https://github.com/Crowworx/zaatar-lang
pause
exit /b 0
:fail
echo.
echo PUBLISH FAILED. Take a screenshot of the last lines and send it.
pause
exit /b 1
