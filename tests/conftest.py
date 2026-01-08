"""
Pytest configuration and fixtures for Secret Remediation Tracker tests
"""
import os
import tempfile
import pytest
from app import app as flask_app, db, User


@pytest.fixture
def app():
    """Create application for testing"""
    # Create a temporary database
    db_fd, db_path = tempfile.mkstemp()
    
    # Disable rate limiting before configuring
    from app import limiter
    limiter.enabled = False
    
    # Configure app for testing
    flask_app.config.update({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': f'sqlite:///{db_path}',
        'SECRET_KEY': 'test-secret-key',
        'WTF_CSRF_ENABLED': False,
        'RATELIMIT_ENABLED': False,  # Disable rate limiting in tests
    })
    
    # Create database tables
    with flask_app.app_context():
        db.create_all()
        yield flask_app
        db.session.remove()
        db.drop_all()
    
    # Clean up
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    """Create test client"""
    return app.test_client()


@pytest.fixture
def runner(app):
    """Create test CLI runner"""
    return app.test_cli_runner()


@pytest.fixture
def test_user(app):
    """Create a test user and return their ID"""
    with app.app_context():
        user = User(username='testuser')
        user.set_password('testpassword123')
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    # Return user_id instead of user object to avoid detached instance errors
    return user_id


@pytest.fixture
def authenticated_client(client, test_user):
    """Create an authenticated test client"""
    client.post('/login', data={
        'username': 'testuser',
        'password': 'testpassword123'
    })
    return client


@pytest.fixture
def sample_jsonl():
    """Sample TruffleHog JSONL data for testing"""
    return '''{"SourceMetadata":{"Data":{"Git":{"commit":"abc123","file":"config.py","email":"user@example.com","repository":"test-repo","timestamp":"2024-01-05 10:00:00 EST","line":10}}},"SourceID":1,"SourceType":1,"SourceName":"trufflehog","DetectorType":2,"DetectorName":"AWS","DecoderName":"PLAIN","Verified":true,"Raw":"AKIAIOSFODNN7EXAMPLE","Redacted":"AKIA***EXAMPLE","ExtraData":null,"StructuredData":null}
{"SourceMetadata":{"Data":{"Git":{"commit":"def456","file":"settings.py","email":"user@example.com","repository":"test-repo","timestamp":"2024-01-05 10:00:00 EST","line":25}}},"SourceID":1,"SourceType":1,"SourceName":"trufflehog","DetectorType":3,"DetectorName":"GitHub","DecoderName":"PLAIN","Verified":false,"Raw":"ghp_exampletoken123456789","Redacted":"ghp_***789","ExtraData":null,"StructuredData":null}'''
