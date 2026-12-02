@echo off
setlocal
cd /d "%~dp0.."
echo NSPanel Designer - lokale installatie
echo.
echo Deze starter gebruikt Python 3.13 (64-bit) en installeert optioneel ESPHome.
echo Geen Homey-app, firmware, TFT of paneelinstellingen worden gewijzigd.
echo Downloads vereisen internet. Git, Python 3.13 en Bun moeten aanwezig zijn.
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
where py >nul 2>&1
if errorlevel 1 goto missingpython
py -3.13 -c "import sys,struct; sys.exit(not (sys.version_info[:2] == (3,13) and struct.calcsize('P') == 8))"
if errorlevel 1 goto missingpython
choice /C JN /N /M "Lokale afhankelijkheden installeren of bijwerken? [J/N] "
if errorlevel 2 exit /b 0
if not exist ".venv\Scripts\python.exe" goto createvenv
".venv\Scripts\python.exe" -c "import sys,struct; sys.exit(not (sys.version_info[:2] == (3,13) and struct.calcsize('P') == 8))"
if not errorlevel 1 goto install
echo De bestaande Python-omgeving is incompatibel.
echo Alleen de lokale virtuele omgeving wordt hernoemd; projecten en firmware blijven intact.
if exist ".venv-backup" (
  echo Hernoem eerst de bestaande map .venv-backup zodat deze niet wordt overschreven.
  goto failed
)
choice /C JN /N /M "Bestaande .venv bewaren als .venv-backup en opnieuw aanmaken? [J/N] "
if errorlevel 2 exit /b 1
ren ".venv" ".venv-backup"
if errorlevel 1 goto failed
:createvenv
py -3.13 -m venv .venv
if errorlevel 1 goto failed
:install
".venv\Scripts\python.exe" -m pip install -r designer\requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m playwright install chromium
if errorlevel 1 goto failed
choice /C JN /N /M "Ook ESPHome installeren voor firmware-installatie? [J/N] "
if errorlevel 2 goto check
".venv\Scripts\python.exe" -m pip install "esphome>=2026.6" pyserial
if errorlevel 1 goto firmwarefailed
".venv\Scripts\python.exe" -m esphome version
if errorlevel 1 goto firmwarefailed
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto firmwarefailed
goto check
:firmwarefailed
echo.
echo ESPHome-installatie niet voltooid. Firmware-installatie is nog niet beschikbaar.
echo Studio wordt afzonderlijk gecontroleerd. Je kunt later opnieuw deze starter uitvoeren.
:check
".venv\Scripts\python.exe" designer\setup_check.py
if errorlevel 1 goto failed
echo.
echo Lokale Studio-afhankelijkheden gevonden. Open de Studio met start-windows.cmd.
pause
exit /b 0
:missingpython
echo Python 3.13 (64-bit) ontbreekt of is niet beschikbaar via de Python Launcher.
echo Installeer deze versie via https://www.python.org/downloads/ en probeer opnieuw.
echo Andere Python-versies hoeven niet te worden verwijderd.
:failed
echo.
echo Installatie niet afgerond. Controleer de melding en designer\README.md.
pause
exit /b 1
