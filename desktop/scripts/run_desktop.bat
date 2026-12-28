@echo off
REM Projecthoney Desktop - Native Windows App Launcher (Zero Console, Zero Browser)
REM MIT License - Copyright (c) 2026 ARX
setlocal

set "SCRIPT_DIR=%~dp0"
set "DESKTOP_DIR=%SCRIPT_DIR%.."
set "EXE_PATH=%DESKTOP_DIR%\dist\Projecthoney-Desktop.exe"
set "CONFIG_PATH=%DESKTOP_DIR%\config.json"

if not exist "%EXE_PATH%" (
    echo [Projecthoney Desktop] Executable not found at "%EXE_PATH%".
    echo Run desktop\scripts\build_windows.bat first or download Projecthoney-Desktop-Windows-x64.
    pause
    exit /b 1
)

REM Launches the native WebView2 window directly with anonymous pipe IPC to projecthoney-vision.exe (or .venv fallback).
start "" "%EXE_PATH%" --config "%CONFIG_PATH%" %*
endlocal
