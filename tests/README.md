# Test Suite for Secret Remediation Tracker

Comprehensive test suite to validate core functionality and prevent regressions.

## Test Coverage

### Authentication Tests (`test_auth.py`)
- ✅ Login functionality (valid/invalid credentials, missing fields)
- ✅ Signup functionality (validation, duplicate usernames, password requirements)
- ✅ Logout functionality
- ✅ Authentication requirements for protected routes
- ✅ Username sanitization

### API Tests (`test_api.py`)
- ✅ Secrets API endpoints (GET, UPDATE)
- ✅ Upload API (file validation, JSONL processing)
- ✅ Statistics API
- ✅ Scans API
- ✅ Error handling

### Model Tests (`test_models.py`)
- ✅ User model (creation, password hashing, uniqueness)
- ✅ Secret model (creation, to_dict, redaction)
- ✅ Finding model (creation, relationships)
- ✅ Scan model (creation, to_dict)
- ✅ Model relationships

### Security Tests (`test_security.py`)
- ✅ Input sanitization (username, control characters)
- ✅ JSONL validation
- ✅ Security headers (CSP, X-Frame-Options, etc.)
- ✅ Password hashing
- ✅ User data isolation
- ✅ Session security (HttpOnly, SameSite cookies)

## Running Tests

### Quick Start

**Linux/Mac:**
```bash
chmod +x run_tests.sh
./run_tests.sh
```

**Windows:**
```powershell
.\run_tests.ps1
```

### Manual Execution

```bash
# Install dependencies
pip install -r requirements.txt

# Run all tests (from project root)
pytest -c tests/pytest.ini tests/

# Run with coverage
pytest -c tests/pytest.ini tests/ --cov=app --cov-report=html:tests/htmlcov

# Run specific test file
pytest -c tests/pytest.ini tests/test_auth.py

# Run specific test class
pytest -c tests/pytest.ini tests/test_auth.py::TestLogin

# Run specific test
pytest -c tests/pytest.ini tests/test_auth.py::TestLogin::test_successful_login

# Run tests matching pattern
pytest -c tests/pytest.ini tests/ -k "test_login"
```

### Test Options

```bash
# Verbose output
pytest -v

# Show print statements
pytest -s

# Stop on first failure
pytest -x

# Run only failed tests from last run
pytest --lf

# Show coverage report
pytest --cov=app --cov-report=term-missing

# Generate HTML coverage report
pytest -c tests/pytest.ini tests/ --cov=app --cov-report=html:tests/htmlcov
# Then open: tests/htmlcov/index.html
```

### Test Markers

Tests are organized with markers for selective execution:

```bash
# Run only security tests
pytest -m security

# Run only unit tests
pytest -m unit

# Run everything except slow tests
pytest -m "not slow"
```

## Test Configuration

### tests/pytest.ini
Configuration file located in the tests directory with:
- Test discovery patterns
- Coverage settings
- Output options
- Test markers

### tests/conftest.py
Shared fixtures:
- `app`: Flask application with test database
- `client`: Test client for HTTP requests
- `authenticated_client`: Logged-in test client
- `test_user`: Pre-created test user
- `sample_jsonl`: Sample TruffleHog data

## Coverage Reports

After running tests with coverage:

- **Terminal**: Shows % coverage per file
- **HTML Report**: `tests/htmlcov/index.html` - Interactive coverage visualization
- **XML Report**: `tests/coverage.xml` - For CI/CD integration

Target coverage: **> 80%**

## Writing New Tests

### Test Structure

```python
import pytest
from app import db, YourModel

class TestYourFeature:
    """Test your feature description"""
    
    def test_specific_behavior(self, client):
        """Test description"""
        # Arrange
        # ... setup test data
        
        # Act
        response = client.get('/your-endpoint')
        
        # Assert
        assert response.status_code == 200
        assert b'expected' in response.data
```

### Best Practices

1. **Descriptive Names**: Test names should describe what they test
2. **Arrange-Act-Assert**: Follow AAA pattern
3. **One Assert Per Test**: Focus on single behavior
4. **Use Fixtures**: Leverage conftest.py fixtures
5. **Clean Up**: Fixtures handle cleanup automatically
6. **Mock External Services**: Don't hit real APIs
7. **Test Edge Cases**: Empty inputs, invalid data, etc.

### Example: Adding Authentication Test

```python
def test_login_with_special_characters(self, client, test_user):
    """Test login handles special characters"""
    response = client.post('/login', data={
        'username': 'test<script>',
        'password': 'testpassword123'
    })
    # Username should be sanitized
    assert response.status_code == 200
```

## Continuous Integration

### GitHub Actions Example

```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Run tests
        run: pytest -c tests/pytest.ini tests/
      - name: Upload coverage
        uses: codecov/codecov-action@v2
        with:
          files: tests/coverage.xml
```

## Test Database

Tests use an in-memory SQLite database:
- Created fresh for each test run
- Automatically cleaned up after tests
- No impact on development database

## Troubleshooting

### Import Errors

```bash
# Make sure app.py imports work
export PYTHONPATH="${PYTHONPATH}:."
pytest -c tests/pytest.ini tests/
```

### Database Errors

```bash
# Clean up test artifacts
rm -rf tests/.pytest_cache tests/htmlcov tests/.coverage
pytest -c tests/pytest.ini tests/
```

### Rate Limiting Issues

Rate limiting is disabled in tests via `RATELIMIT_ENABLED: False` in conftest.py.

## Test Maintenance

- **Run tests before committing**: Ensure no regressions
- **Update tests with code changes**: Keep tests in sync
- **Add tests for bug fixes**: Prevent regression
- **Review coverage regularly**: Aim for >80%
- **Remove obsolete tests**: Keep suite maintainable

## Current Status

✅ **61 tests** covering:
- Authentication (12 tests)
- API endpoints (13 tests)
- Database models (10 tests)
- Security features (12 tests)

**Coverage**: See latest run or `tests/htmlcov/index.html`

---

**Happy Testing! 🧪**

Remember: Good tests are your safety net for confident refactoring.
