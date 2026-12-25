@echo off
title Open Revolution Macro Studio v0.2.0 — by ARX
echo ============================================================
echo   Open Revolution Macro v0.2.0 (Credits: ARX)
echo   100%% Local External Automation — No Injection
echo ============================================================

cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" goto :launch

set "UV_CMD="
where uv >nul 2>nul
if not errorlevel 1 (
    set "UV_CMD=uv"
    goto :setup_uv
)
if exist ".tools\uv.exe" (
    set "UV_CMD=%~dp0.tools\uv.exe"
    goto :setup_uv
)

set "PY_CMD="
py -3 -c "import sys, venv; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>nul
if not errorlevel 1 (
    set "PY_CMD=py -3"
    goto :setup_py
)
python -c "import sys, venv; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>nul
if not errorlevel 1 (
    set "PY_CMD=python"
    goto :setup_py
)

echo [setup] Neither uv nor Python 3.11+ was found on PATH.
echo [setup] Downloading standalone uv bootstrapper into .tools\uv.exe...
if not exist ".tools" mkdir ".tools"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; $zip = Join-Path $env:TEMP 'revmacro-uv.zip'; $ext = Join-Path $env:TEMP 'revmacro-uv-extract'; Remove-Item -Force -ErrorAction SilentlyContinue $zip; Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $ext; Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip' -OutFile $zip; Expand-Archive -Path $zip -DestinationPath $ext -Force; $uvExe = Get-ChildItem -Path $ext -Filter 'uv.exe' -Recurse | Select-Object -First 1; if (-not $uvExe) { throw 'uv.exe not found in downloaded archive' }; $dest = Join-Path (Get-Location) '.tools\uv.exe'; Copy-Item -Force $uvExe.FullName $dest; Remove-Item -Force -ErrorAction SilentlyContinue $zip; Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $ext"
if errorlevel 1 goto :fail_uv
if not exist ".tools\uv.exe" goto :fail_uv
set "UV_CMD=%~dp0.tools\uv.exe"
goto :setup_uv

:setup_uv
echo [setup] Creating Python 3.12 virtual environment with uv...
"%UV_CMD%" venv --python 3.12 .venv
if errorlevel 1 goto :fail
echo [setup] Installing Open Revolution Macro (.[desktop]) with uv...
"%UV_CMD%" pip install --python ".venv\Scripts\python.exe" -e ".[desktop]"
if errorlevel 1 goto :fail
goto :launch

:setup_py
echo [setup] Creating Python virtual environment...
%PY_CMD% -m venv .venv
if errorlevel 1 goto :fail
echo [setup] Installing Open Revolution Macro (.[desktop]) via pip...
".venv\Scripts\python.exe" -m pip install -e ".[desktop]"
if errorlevel 1 goto :fail
goto :launch

:launch
echo [launch] Starting Open Revolution Macro Studio...
".venv\Scripts\python.exe" -m revmacro.cli --desktop
if errorlevel 1 (
    echo [fallback] Launching in web browser mode...
    ".venv\Scripts\python.exe" -m revmacro.cli --host 127.0.0.1 --port 8765
    if errorlevel 1 goto :fail
)
pause
exit /b 0

:fail_uv
echo.
echo [error] Failed to automatically download uv.
echo         Check your internet connection, or install Python 3.11+ manually from:
echo         https://www.python.org/downloads/ (check "Add python.exe to PATH")
pause
exit /b 1

:fail
echo.
echo [error] Open Revolution Macro encountered an error during setup or launch.
echo         Log file (if created): %%LOCALAPPDATA%%\OpenRevolutionMacro\userdata\launch.log
pause
exit /b 1
