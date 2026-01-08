"""
Authentication tests for Secret Remediation Tracker
"""
import pytest
from app import db, User


class TestLogin:
    """Test login functionality"""
    
    def test_login_page_loads(self, client):
        """Test that login page loads successfully"""
        response = client.get('/login')
        assert response.status_code == 200
        assert b'Login' in response.data
    
    def test_successful_login(self, client, test_user):
        """Test successful login with valid credentials"""
        response = client.post('/login', data={
            'username': 'testuser',
            'password': 'testpassword123'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert b'Logged in successfully' in response.data or b'Dashboard' in response.data
    
    def test_failed_login_wrong_password(self, client, test_user):
        """Test login fails with wrong password"""
        response = client.post('/login', data={
            'username': 'testuser',
            'password': 'wrongpassword'
        })
        assert b'Invalid username or password' in response.data
    
    def test_failed_login_nonexistent_user(self, client):
        """Test login fails with non-existent user"""
        response = client.post('/login', data={
            'username': 'nonexistent',
            'password': 'password123'
        })
        assert b'Invalid username or password' in response.data
    
    def test_login_missing_username(self, client):
        """Test login fails with missing username"""
        response = client.post('/login', data={
            'username': '',
            'password': 'password123'
        })
        assert b'Username and password are required' in response.data
    
    def test_login_missing_password(self, client, test_user):
        """Test login fails with missing password"""
        response = client.post('/login', data={
            'username': 'testuser',
            'password': ''
        })
        assert b'Username and password are required' in response.data


class TestSignup:
    """Test signup functionality"""
    
    def test_signup_page_loads(self, client):
        """Test that signup page loads successfully"""
        response = client.get('/signup')
        assert response.status_code == 200
        assert b'Sign Up' in response.data or b'Create Account' in response.data
    
    def test_successful_signup(self, client, app):
        """Test successful user registration"""
        response = client.post('/signup', data={
            'username': 'newuser',
            'password': 'newpassword123',
            'password_confirm': 'newpassword123'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert b'Account created successfully' in response.data or b'Login' in response.data
        
        # Verify user was created
        with app.app_context():
            user = User.query.filter_by(username='newuser').first()
            assert user is not None
            assert user.check_password('newpassword123')
    
    def test_signup_password_too_short(self, client):
        """Test signup fails with password too short"""
        response = client.post('/signup', data={
            'username': 'newuser',
            'password': 'short',
            'password_confirm': 'short'
        })
        assert b'at least 10 characters' in response.data
    
    def test_signup_passwords_dont_match(self, client):
        """Test signup fails when passwords don't match"""
        response = client.post('/signup', data={
            'username': 'newuser',
            'password': 'password123456',
            'password_confirm': 'different12345'
        })
        assert b'Passwords do not match' in response.data
    
    def test_signup_username_too_short(self, client):
        """Test signup fails with username too short"""
        response = client.post('/signup', data={
            'username': 'ab',
            'password': 'password123456',
            'password_confirm': 'password123456'
        })
        assert b'at least 3 characters' in response.data
    
    def test_signup_duplicate_username(self, client, test_user):
        """Test signup fails with duplicate username"""
        response = client.post('/signup', data={
            'username': 'testuser',
            'password': 'password123456',
            'password_confirm': 'password123456'
        })
        assert b'Username already exists' in response.data
    
    def test_signup_username_sanitization(self, client, app):
        """Test username is sanitized during signup"""
        response = client.post('/signup', data={
            'username': 'test<script>alert("xss")</script>user',
            'password': 'password123456',
            'password_confirm': 'password123456'
        }, follow_redirects=True)
        
        # Username should be sanitized to remove script tags
        with app.app_context():
            user = User.query.filter_by(username='testscriptalertxssscriptuser').first()
            assert user is not None


class TestLogout:
    """Test logout functionality"""
    
    def test_logout(self, authenticated_client):
        """Test user can logout successfully"""
        response = authenticated_client.get('/logout', follow_redirects=True)
        assert response.status_code == 200
        assert b'Login' in response.data


class TestAuthRequired:
    """Test that protected routes require authentication"""
    
    def test_dashboard_requires_auth(self, client):
        """Test dashboard redirects to login when not authenticated"""
        response = client.get('/dashboard', follow_redirects=True)
        assert b'Login' in response.data or b'Please log in' in response.data
    
    def test_api_secrets_requires_auth(self, client):
        """Test API secrets endpoint requires authentication"""
        response = client.get('/api/secrets')
        assert response.status_code == 302  # Redirect to login
    
    def test_api_upload_requires_auth(self, client):
        """Test API upload endpoint requires authentication"""
        response = client.post('/api/upload')
        assert response.status_code == 302  # Redirect to login
