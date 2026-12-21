@echo off
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if errorlevel 1 (
    echo Python 3.11 이상이 필요합니다. https://www.python.org/downloads/
    pause
    exit /b 1
)
py -3 outbound.py find
if errorlevel 1 (
    pause
    exit /b 1
)
