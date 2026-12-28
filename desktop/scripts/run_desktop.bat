@echo off
REM Projecthoney Desktop - Zero-Console Launcher Script
REM MIT License - Copyright (c) 2026 ARX
setlocal

set "SCRIPT_DIR=%~dp0"
set "DESKTOP_DIR=%SCRIPT_DIR%.."
set "EXE_PATH=%DESKTOP_DIR%\dist\Projecthoney-Desktop.exe"
set "CONFIG_PATH=%DESKTOP_DIR%\config.json"

if not exist "%EXE_PATH%" (
    echo [Projecthoney Desktop] Executable not found at "%EXE_PATH%".
    echo Run desktop\scripts\build_windows.bat first.
    pause
    exit /b 1
)

start "" "%EXE_PATH%" --config "%CONFIG_PATH%" %*
endlocal
