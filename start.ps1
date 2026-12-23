# ========================================================
# Network Automation Platform - Startup Script (Windows 11 PowerShell)
# ========================================================

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "   Starting Network Automation Platform (Windows 11)     " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Verify Docker Desktop is running
try {
    $dockerVersion = docker --version
    Write-Host "[OK] Docker detected: $dockerVersion" -ForegroundColor Green
} catch {
    Write-Host "[ERROR] Docker Desktop is not running or not in PATH." -ForegroundColor Red
    Write-Host "Please start Docker Desktop and try again." -ForegroundColor Yellow
    Exit 1
}

# 2. Check if .env exists, otherwise copy from .env.example
if (-not (Test-Path ".env")) {
    Write-Host "[INFO] Creating .env from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
}

# 3. Build and launch Docker Compose services
Write-Host "`n[STEP 1/3] Building and starting Docker services..." -ForegroundColor Cyan
docker compose up --build -d

if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Docker Compose failed to build or start containers." -ForegroundColor Red
    Exit 1
}

Write-Host "`n[STEP 2/3] Waiting for network containers to become healthy..." -ForegroundColor Cyan
Start-Sleep -Seconds 8

# Check container status
docker compose ps

Write-Host "`n[STEP 3/3] Platform is UP and READY!" -ForegroundColor Green
Write-Host "----------------------------------------------------------" -ForegroundColor Gray
Write-Host " Dashboard URL:         http://localhost:5000" -ForegroundColor White
Write-Host " FastAPI Controller:    http://localhost:8000 (Docs: http://localhost:8000/docs)" -ForegroundColor White
Write-Host " FRRouting Router SSH:  localhost:22 (or 2222)" -ForegroundColor White
Write-Host " Arista cEOS Switch:    https://localhost:443 (or 8443)" -ForegroundColor White
Write-Host "----------------------------------------------------------" -ForegroundColor Gray
Write-Host "`nOpening Dashboard in your default browser..." -ForegroundColor Yellow
Start-Process "http://localhost:5000"

