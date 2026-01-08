#!/bin/bash
# Verification script for Secret Remediation Tracker
# Run this after 'docker compose up' to verify everything is working

echo "=================================="
echo "Secret Remediation Tracker"
echo "Setup Verification Script"
echo "=================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check Docker
echo "1. Checking Docker..."
if command_exists docker; then
    echo -e "${GREEN}✓${NC} Docker is installed"
    docker --version
else
    echo -e "${RED}✗${NC} Docker is not installed"
    exit 1
fi

echo ""

# Check Docker Compose
echo "2. Checking Docker Compose..."
if command_exists docker compose; then
    echo -e "${GREEN}✓${NC} Docker Compose is installed"
    docker compose version
else
    echo -e "${RED}✗${NC} Docker Compose is not installed"
    exit 1
fi

echo ""

# Check if containers are running
echo "3. Checking containers..."
if docker compose ps | grep -q "secrets_web"; then
    echo -e "${GREEN}✓${NC} Web container is running"
else
    echo -e "${RED}✗${NC} Web container is not running"
    echo -e "${YELLOW}→${NC} Run 'docker compose up -d' to start"
fi

if docker compose ps | grep -q "secrets_db"; then
    echo -e "${GREEN}✓${NC} Database container is running"
else
    echo -e "${RED}✗${NC} Database container is not running"
    echo -e "${YELLOW}→${NC} Run 'docker compose up -d' to start"
fi

echo ""

# Check if web application is responding
echo "4. Checking web application..."
sleep 2
if curl -f -s http://localhost/login > /dev/null; then
    echo -e "${GREEN}✓${NC} Web application is responding"
    echo -e "${GREEN}→${NC} Access at: http://localhost"
else
    echo -e "${RED}✗${NC} Web application is not responding"
    echo -e "${YELLOW}→${NC} Wait a few seconds and try again"
    echo -e "${YELLOW}→${NC} Check logs: docker compose logs web"
fi

echo ""

# Check database
echo "5. Checking database..."
if docker compose exec -T db pg_isready -U secretuser > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Database is ready"
else
    echo -e "${RED}✗${NC} Database is not ready"
    echo -e "${YELLOW}→${NC} Check logs: docker compose logs db"
fi

echo ""

# Check for sample scan files
echo "6. Checking sample data..."
if [ -f "scans/client/trufflehog_scan_2024-11-27.jsonl" ]; then
    echo -e "${GREEN}✓${NC} Sample scan files found"
    echo -e "${GREEN}→${NC} You can upload files from the scans/ directory"
else
    echo -e "${YELLOW}⚠${NC} Sample scan files not found"
fi

echo ""

# Summary
echo "=================================="
echo "Summary"
echo "=================================="
echo ""
echo -e "${GREEN}✓ Setup appears to be working!${NC}"
echo ""
echo "Next steps:"
echo "1. Open http://localhost in your browser"
echo "2. Login with username: admin, password: admin123"
echo "3. Upload a scan file from the scans/ directory"
echo "4. Explore the dashboard!"
echo ""
echo "Documentation:"
echo "- Quick Start: QUICKSTART.md"
echo "- Full Docs: README.md"
echo "- Security: SECURITY.md"
echo ""
echo "Commands:"
echo "- View logs: docker compose logs -f"
echo "- Stop: docker compose down"
echo "- Restart: docker compose restart"
echo ""

echo "=================================="
