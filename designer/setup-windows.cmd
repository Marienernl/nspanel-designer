@echo off
setlocal
cd /d "%~dp0.."
echo NSPanel Designer - lokale installatie
echo.
echo Deze starter installeert lokale designer-afhankelijkheden en optioneel ESPHome.
echo Geen Homey-app, firmware, TFT of paneelinstellingen worden gewijzigd.
echo Downloads vereisen internet. Git, Python 3.11+ en Bun moeten al aanwezig zijn.
echo.
where git >nul 2>&1
if errorlevel 1 (
  echo Git ontbreekt. Installeer Git en open dit bestand opnieuw.
  goto failed
)
where bun >nul 2>&1
if errorlevel 1 (
  echo Bun ontbreekt. Installeer Bun via https://bun.sh en open dit bestand opnieuw.
  goto failed
)
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>&1
  if errorlevel 1 (
    echo Python Launcher ontbreekt. Installeer Python 3.11+ met de Windows Launcher.
    goto failed
  )
  py -3 -c "import sys; sys.exit(sys.version_info < (3,11))"
  if errorlevel 1 (
    echo Python 3.11 of hoger is vereist.
    goto failed
  )
)
choice /C JN /N /M "Lokale afhankelijkheden installeren of bijwerken? [J/N] "
if errorlevel 2 exit /b 0
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import sys; sys.exit(sys.version_info < (3,11))"
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r designer\requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m playwright install chromium
if errorlevel 1 goto failed
choice /C JN /N /M "Ook ESPHome installeren voor firmware-installatie? [J/N] "
if errorlevel 2 goto check
".venv\Scripts\python.exe" -m pip install esphome pyserial
if errorlevel 1 goto failed
:check
".venv\Scripts\python.exe" designer\setup_check.py
if errorlevel 1 goto failed
echo.
echo Lokale afhankelijkheden gevonden. Open de Studio met start-windows.cmd.
pause
exit /b 0
:failed
echo.
echo Installatie niet afgerond. Controleer de melding en designer\README.md.
pause
exit /b 1
