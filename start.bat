@echo off
REM ========================================================
REM Network Automation Platform - Windows Batch Launcher
REM ========================================================

echo ==========================================================
echo    Starting Network Automation Platform (Windows 11)
echo ==========================================================

REM Check Docker
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Docker is not running or not installed. Please launch Docker Desktop.
    pause
    exit /b 1
)

REM Copy .env if missing
if not exist .env (
    echo [INFO] Copying .env.example to .env
    copy .env.example .env >nul
)

echo [STEP 1/3] Building and starting Docker containers...
docker compose up --build -d
if %errorlevel% neq 0 (
    echo [ERROR] Docker compose failed.
    pause
    exit /b 1
)

echo [STEP 2/3] Waiting for containers to initialize...
timeout /t 8 /nobreak >nul

docker compose ps

echo [STEP 3/3] Opening Network Automation Dashboard...
echo Open http://localhost:5000 in your browser.
start http://localhost:5000

pause

