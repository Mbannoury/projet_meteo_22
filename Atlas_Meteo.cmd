@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto ouvrir
echo Premiere utilisation. Les dependances seront installees dans le dossier .venv.
choice /C ON /M "Autoriser le telechargement depuis PyPI et lancer Atlas Meteo"
if errorlevel 2 exit /b 0
where py >nul 2>nul
if errorlevel 1 (
    python lancer.py --installer --ouvrir
) else (
    py -3 lancer.py --installer --ouvrir
)
goto fin
:ouvrir
".venv\Scripts\python.exe" lancer.py --ouvrir
:fin
if errorlevel 1 pause
endlocal
