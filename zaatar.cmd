@echo off
where py >nul 2>nul
if not errorlevel 1 (
  py "%~dp0zaatar.py" %*
) else (
  python "%~dp0zaatar.py" %*
)
