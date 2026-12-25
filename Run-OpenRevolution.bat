@echo off
title Open Revolution Macro Studio — by ARX
echo ============================================================
echo   Open Revolution Macro v0.1.0 (Credits: ARX)
echo   100%% Local External Automation — No Injection
echo ============================================================

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [setup] Creating Python virtual environment...
    where uv >nul 2>nul
    if %errorlevel%==0 (
        uv venv .venv
        uv pip install --python .venv\Scripts\python.exe -e ".[desktop]"
    ) else (
        py -3 -m venv .venv 2>nul || python -m venv .venv
        if errorlevel 1 (
            echo [error] Python 3.11+ not found. Download from https://www.python.org/downloads/
            pause
            exit /b 1
        )
        .venv\Scripts\pip.exe install -e ".[desktop]"
    )
)

echo [launch] Starting Open Revolution Macro Studio...
.venv\Scripts\python.exe -m revmacro.cli --desktop
if errorlevel 1 (
    echo [fallback] Launching in web browser mode...
    .venv\Scripts\python.exe -m revmacro.cli --host 127.0.0.1 --port 8765
)
pause
