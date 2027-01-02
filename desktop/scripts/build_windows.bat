@echo off
REM Projecthoney Desktop - Native Windows WebView2 GUI Build Script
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
echo [Projecthoney Desktop] Building native Windows amd64 WebView2 GUI binary (-H=windowsgui)...
go build -trimpath -buildvcs=false -ldflags="-H=windowsgui -s -w" -o "%DIST_DIR%\Projecthoney-Desktop.exe" ./cmd/projecthoney-desktop
if errorlevel 1 (
    echo [ERROR] Build failed. Ensure Go 1.24+ is installed and on PATH.
    popd
    pause
    exit /b 1
)
popd

echo [Projecthoney Desktop] Success: "%DIST_DIR%\Projecthoney-Desktop.exe"
echo [Projecthoney Desktop] Optional standalone vision worker: python "%SCRIPT_DIR%build_pyinstaller_vision.py"
echo [Projecthoney Desktop] Place projecthoney-vision.exe beside Projecthoney-Desktop.exe for a zero-Python bundle.
endlocal
