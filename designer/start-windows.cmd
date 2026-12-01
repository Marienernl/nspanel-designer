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
".venv\Scripts\python.exe" designer\server.py --studio
if errorlevel 1 pause
