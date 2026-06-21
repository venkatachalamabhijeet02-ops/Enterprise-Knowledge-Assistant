# Starts PostgreSQL for Enterprise Knowledge Assistant (Docker Compose).
# Run from project root: .\scripts\start-database.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "Checking Docker..."
docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "Docker is not running. Do this first:" -ForegroundColor Yellow
    Write-Host "  1. Open Docker Desktop from the Start menu"
    Write-Host "  2. Wait until it says 'Docker Desktop is running' (whale icon steady)"
    Write-Host "  3. Run this script again"
    Write-Host ""
    $dockerExe = "${env:ProgramFiles}\Docker\Docker\Docker Desktop.exe"
    if (Test-Path $dockerExe) {
        $start = Read-Host "Start Docker Desktop now? (y/n)"
        if ($start -eq "y") {
            Start-Process $dockerExe
            Write-Host "Waiting 60 seconds for Docker to start..."
            Start-Sleep -Seconds 60
        }
    }
    exit 1
}

Write-Host "Starting PostgreSQL container..."
docker compose up -d

Write-Host "Waiting for database to accept connections..."
Start-Sleep -Seconds 5

Write-Host "Running migrations..."
Set-Location "$root\backend"
& ".\venv\Scripts\alembic.exe" upgrade head

Write-Host ""
Write-Host "Done. PostgreSQL should be ready on localhost:5432" -ForegroundColor Green
Write-Host "Refresh http://localhost:5173 — Database status should show OK."
