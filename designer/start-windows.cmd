@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo De Python-omgeving ontbreekt. Start eerst designer\setup-windows.cmd.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -c "import nxwright, PIL, tomli_w" >nul 2>&1
if errorlevel 1 (
  echo Designer-afhankelijkheden ontbreken. Start designer\setup-windows.cmd.
  pause
  exit /b 1
)
where bun >nul 2>&1
if errorlevel 1 (
  echo Bun ontbreekt. De lageneditor en TFT-bundels kunnen aanvullende installatie vereisen.
)
set "PANEL_VIEW=--personal"
if /I "%~1"=="--studio" set "PANEL_VIEW=--studio"
".venv\Scripts\python.exe" designer\server.py %PANEL_VIEW%
if errorlevel 1 pause
