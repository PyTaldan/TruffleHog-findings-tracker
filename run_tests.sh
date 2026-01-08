#!/bin/bash
# Test runner script for Secret Remediation Tracker

echo "🧪 Running Secret Remediation Tracker Test Suite..."
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if pytest is installed
if ! command -v pytest &> /dev/null; then
    echo -e "${RED}❌ pytest not found. Installing test dependencies...${NC}"
    pip install -r requirements.txt
fi

# Run all tests with coverage
echo -e "${YELLOW}Running all tests with coverage...${NC}"
pytest -c tests/pytest.ini tests/

# Check exit code
if [ $? -eq 0 ]; then
    echo ""
    echo -e "${GREEN}✅ All tests passed!${NC}"
    echo ""
    echo "📊 Coverage report generated:"
    echo "   - Terminal: see above"
    echo "   - HTML: open tests/htmlcov/index.html"
    echo "   - XML: tests/coverage.xml"
    exit 0
else
    echo ""
    echo -e "${RED}❌ Some tests failed!${NC}"
    echo "Please fix the failing tests before committing."
    exit 1
fi
