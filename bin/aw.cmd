@echo off
rem aw = agent-workspace. Pembungkus pendek untuk scripts\sync.py (Windows: cmd dan PowerShell).
rem Contoh: aw list ^| aw init codex ^| aw enable eval-harness --target codex
setlocal
set "AW_ROOT=%~dp0.."
where python >nul 2>nul
if %errorlevel%==0 (
  python "%AW_ROOT%\scripts\sync.py" %*
) else (
  uv run --no-project python "%AW_ROOT%\scripts\sync.py" %*
)
exit /b %errorlevel%
