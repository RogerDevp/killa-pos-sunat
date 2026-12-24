@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    where py >nul 2>nul
    if errorlevel 1 (python -m venv .venv) else (py -3 -m venv .venv)
)
if not exist .venv\Scripts\python.exe goto fallo
if not exist .venv\listo (
    .venv\Scripts\python.exe -m pip install -r requirements.txt || goto fallo
    echo listo>.venv\listo
)
.venv\Scripts\python.exe app.py --abrir %*
if errorlevel 1 goto fallo
exit /b 0
:fallo
echo Verifique Python 3.12, pip y la conexion inicial a Internet.
pause
exit /b 1
