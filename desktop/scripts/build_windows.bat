@echo off
REM Projecthoney Desktop - Windows GUI Build Script
REM MIT License - Copyright (c) 2026 ARX
setlocal

set "SCRIPT_DIR=%~dp0"
set "DESKTOP_DIR=%SCRIPT_DIR%.."
set "GO_DIR=%DESKTOP_DIR%\go"
set "DIST_DIR=%DESKTOP_DIR%\dist"

if not exist "%DIST_DIR%" mkdir "%DIST_DIR%"

pushd "%GO_DIR%"
set "GOOS=windows"
set "GOARCH=amd64"
set "CGO_ENABLED=0"
echo [Projecthoney Desktop] Building Windows amd64 GUI binary...
go build -trimpath -ldflags="-H=windowsgui -s -w" -o "%DIST_DIR%\Projecthoney-Desktop.exe" ./cmd/projecthoney-desktop
if errorlevel 1 (
    echo [ERROR] Build failed. Ensure Go 1.24+ is installed and on PATH.
    popd
    pause
    exit /b 1
)
popd

echo [Projecthoney Desktop] Success: "%DIST_DIR%\Projecthoney-Desktop.exe"
endlocal
