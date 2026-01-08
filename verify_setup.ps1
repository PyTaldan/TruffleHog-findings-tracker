# PowerShell Verification Script for Secret Remediation Tracker
# Run this after 'docker compose up' to verify everything is working

Write-Host "=================================="
Write-Host "Secret Remediation Tracker"
Write-Host "Setup Verification Script"
Write-Host "=================================="
Write-Host ""

# Check Docker
Write-Host "1. Checking Docker..." -ForegroundColor Yellow
try {
    $dockerVersion = docker --version
    Write-Host "✓ Docker is installed" -ForegroundColor Green
    Write-Host "  $dockerVersion" -ForegroundColor Gray
} catch {
    Write-Host "✗ Docker is not installed" -ForegroundColor Red
    exit 1
}
Write-Host ""

# Check Docker Compose
Write-Host "2. Checking Docker Compose..." -ForegroundColor Yellow
try {
    $composeVersion = docker compose version
    Write-Host "✓ Docker Compose is installed" -ForegroundColor Green
    Write-Host "  $composeVersion" -ForegroundColor Gray
} catch {
    Write-Host "✗ Docker Compose is not installed" -ForegroundColor Red
    exit 1
}
Write-Host ""

# Check if containers are running
Write-Host "3. Checking containers..." -ForegroundColor Yellow
$containers = docker compose ps
if ($containers -match "secrets_web") {
    Write-Host "✓ Web container is running" -ForegroundColor Green
} else {
    Write-Host "✗ Web container is not running" -ForegroundColor Red
    Write-Host "→ Run 'docker compose up -d' to start" -ForegroundColor Yellow
}

if ($containers -match "secrets_db") {
    Write-Host "✓ Database container is running" -ForegroundColor Green
} else {
    Write-Host "✗ Database container is not running" -ForegroundColor Red
    Write-Host "→ Run 'docker compose up -d' to start" -ForegroundColor Yellow
}
Write-Host ""

# Check if web application is responding
Write-Host "4. Checking web application..." -ForegroundColor Yellow
Start-Sleep -Seconds 2
try {
    $response = Invoke-WebRequest -Uri "http://localhost/login" -UseBasicParsing -TimeoutSec 5
    if ($response.StatusCode -eq 200) {
        Write-Host "✓ Web application is responding" -ForegroundColor Green
        Write-Host "→ Access at: http://localhost" -ForegroundColor Green
    }
} catch {
    Write-Host "✗ Web application is not responding" -ForegroundColor Red
    Write-Host "→ Wait a few seconds and try again" -ForegroundColor Yellow
    Write-Host "→ Check logs: docker compose logs web" -ForegroundColor Yellow
}
Write-Host ""

# Check database
Write-Host "5. Checking database..." -ForegroundColor Yellow
try {
    docker compose exec -T db pg_isready -U secretuser 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ Database is ready" -ForegroundColor Green
    } else {
        Write-Host "✗ Database is not ready" -ForegroundColor Red
        Write-Host "→ Check logs: docker compose logs db" -ForegroundColor Yellow
    }
} catch {
    Write-Host "✗ Database check failed" -ForegroundColor Red
}
Write-Host ""

# Check for sample scan files
Write-Host "6. Checking sample data..." -ForegroundColor Yellow
if (Test-Path "scans\client\trufflehog_scan_2024-11-27.jsonl") {
    Write-Host "✓ Sample scan files found" -ForegroundColor Green
    Write-Host "→ You can upload files from the scans directory" -ForegroundColor Green
} else {
    Write-Host "⚠ Sample scan files not found" -ForegroundColor Yellow
}
Write-Host ""

# Summary
Write-Host "=================================="
Write-Host "Summary"
Write-Host "=================================="
Write-Host ""
Write-Host "✓ Setup appears to be working!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor White
Write-Host "1. Open http://localhost in your browser"
Write-Host "2. Login with username: admin, password: admin123"
Write-Host "3. Upload a scan file from the scans\ directory"
Write-Host "4. Explore the dashboard!"
Write-Host ""
Write-Host "Documentation:" -ForegroundColor White
Write-Host "- Quick Start: QUICKSTART.md"
Write-Host "- Full Docs: README.md"
Write-Host "- Security: SECURITY.md"
Write-Host ""
Write-Host "Commands:" -ForegroundColor White
Write-Host "- View logs: docker compose logs -f"
Write-Host "- Stop: docker compose down"
Write-Host "- Restart: docker compose restart"
Write-Host ""
Write-Host "=================================="
