# Test runner script for Secret Remediation Tracker (PowerShell)

Write-Host "🧪 Running Secret Remediation Tracker Test Suite..." -ForegroundColor Cyan
Write-Host ""

# Check if pytest is installed
$pytestInstalled = Get-Command pytest -ErrorAction SilentlyContinue
if (-not $pytestInstalled) {
    Write-Host "❌ pytest not found. Installing test dependencies..." -ForegroundColor Red
    pip install -r requirements.txt
}

# Run all tests with coverage
Write-Host "Running all tests with coverage..." -ForegroundColor Yellow
pytest -c tests/pytest.ini tests/

# Check exit code
if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✅ All tests passed!" -ForegroundColor Green
    Write-Host ""
    Write-Host "📊 Coverage report generated:"
    Write-Host "   - Terminal: see above"
    Write-Host "   - HTML: open tests/htmlcov/index.html"
    Write-Host "   - XML: tests/coverage.xml"
    exit 0
} else {
    Write-Host ""
    Write-Host "❌ Some tests failed!" -ForegroundColor Red
    Write-Host "Please fix the failing tests before committing."
    exit 1
}
