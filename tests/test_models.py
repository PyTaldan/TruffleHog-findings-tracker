"""
Database model tests for Secret Remediation Tracker
"""
import pytest
from datetime import datetime
from app import db, User, Secret, Finding, Scan


class TestUserModel:
    """Test User model"""
    
    def test_create_user(self, app):
        """Test creating a user"""
        with app.app_context():
            user = User(username='testuser')
            user.set_password('password123')
            db.session.add(user)
            db.session.commit()
            
            assert user.id is not None
            assert user.username == 'testuser'
            assert user.password_hash is not None
            assert user.password_hash != 'password123'  # Password should be hashed
    
    def test_password_hashing(self, app):
        """Test password hashing and checking"""
        with app.app_context():
            user = User(username='testuser')
            user.set_password('mypassword')
            
            assert user.check_password('mypassword') is True
            assert user.check_password('wrongpassword') is False
    
    def test_unique_username(self, app):
        """Test that usernames are unique"""
        with app.app_context():
            user1 = User(username='testuser')
            user1.set_password('password123')
            db.session.add(user1)
            db.session.commit()
            
            user2 = User(username='testuser')
            user2.set_password('password456')
            db.session.add(user2)
            
            with pytest.raises(Exception):  # Should raise IntegrityError
                db.session.commit()


class TestSecretModel:
    """Test Secret model"""
    
    def test_create_secret(self, app, test_user):
        """Test creating a secret"""
        with app.app_context():
            now = datetime.utcnow()
            secret = Secret(
                user_id=test_user,  # test_user is now just the ID
                secret_value='AKIAIOSFODNN7EXAMPLE',
                secret_hash='abc123hash',
                detector_name='AWS',
                detector_type='aws-key',
                verified=True,
                status='New',
                first_seen=now,
                last_seen=now
            )
            db.session.add(secret)
            db.session.commit()
            
            assert secret.id is not None
            assert secret.secret_value == 'AKIAIOSFODNN7EXAMPLE'
            assert secret.detector_name == 'AWS'
            assert secret.status == 'New'
            assert secret.first_seen is not None
            assert secret.last_seen is not None
    
    def test_secret_to_dict(self, app, test_user):
        """Test secret to_dict method"""
        with app.app_context():
            now = datetime.utcnow()
            secret = Secret(
                user_id=test_user,  # test_user is now just the ID
                secret_value='test_secret',
                secret_hash='hash123',
                detector_name='GitHub',
                detector_type='github-token',
                verified=False,
                status='In Progress',
                first_seen=now,
                last_seen=now
            )
            db.session.add(secret)
            db.session.commit()
            
            secret_dict = secret.to_dict()
            assert secret_dict['id'] == secret.id
            assert secret_dict['detector_name'] == 'GitHub'
            assert secret_dict['status'] == 'In Progress'
            assert 'secret_value' not in secret_dict  # Should not include by default
            
            secret_dict_with_value = secret.to_dict(show_secret=True)
            assert secret_dict_with_value['secret_value'] == 'test_secret'
    
    def test_get_redacted_display(self, app, test_user):
        """Test secret redaction display"""
        with app.app_context():
            now = datetime.utcnow()
            secret = Secret(
                user_id=test_user,  # test_user is now just the ID
                secret_value='AKIAIOSFODNN7EXAMPLE',
                secret_hash='hash123',
                detector_name='AWS',
                detector_type='aws-key',
                verified=True,
                first_seen=now,
                last_seen=now
            )
            db.session.add(secret)
            db.session.commit()
            
            redacted = secret.get_redacted_display()
            assert '*' in redacted
            assert len(redacted) > 0


class TestFindingModel:
    """Test Finding model"""
    
    def test_create_finding(self, app, test_user):
        """Test creating a finding"""
        with app.app_context():
            now = datetime.utcnow()
            secret = Secret(
                user_id=test_user,  # test_user is now just the ID
                secret_value='test_secret',
                secret_hash='hash123',
                detector_name='AWS',
                detector_type='aws-key',
                verified=True,
                first_seen=now,
                last_seen=now
            )
            db.session.add(secret)
            db.session.flush()
            
            finding = Finding(
                user_id=test_user,  # test_user is now just the ID
                secret_id=secret.id,
                repository='test-repo',
                file_path='config.py',
                line_number=42,
                scan_timestamp=datetime.utcnow(),
                redacted='AKIA***EXAMPLE'
            )
            db.session.add(finding)
            db.session.commit()
            
            assert finding.id is not None
            assert finding.secret_id == secret.id
            assert finding.repository == 'test-repo'
            assert finding.file_path == 'config.py'
            assert finding.line_number == 42


class TestScanModel:
    """Test Scan model"""
    
    def test_create_scan(self, app, test_user):
        """Test creating a scan record"""
        with app.app_context():
            now = datetime.utcnow()
            scan = Scan(
                user_id=test_user,  # test_user is now just the ID
                repository='test-repo',
                filename='scan.jsonl',
                findings_count=10,
                uploaded_by='testuser',
                scan_timestamp=now
            )
            db.session.add(scan)
            db.session.commit()
            
            assert scan.id is not None
            assert scan.repository == 'test-repo'
            assert scan.findings_count == 10
            assert scan.uploaded_at is not None
    
    def test_scan_to_dict(self, app, test_user):
        """Test scan to_dict method"""
        with app.app_context():
            scan_time = datetime(2024, 1, 5, 10, 0, 0)
            scan = Scan(
                user_id=test_user,  # test_user is now just the ID
                repository='test-repo',
                scan_timestamp=scan_time,
                filename='scan.jsonl',
                findings_count=5,
                uploaded_by='testuser'
            )
            db.session.add(scan)
            db.session.commit()
            
            scan_dict = scan.to_dict()
            assert scan_dict['repository'] == 'test-repo'
            assert scan_dict['findings_count'] == 5
            assert scan_dict['uploaded_by'] == 'testuser'


class TestRelationships:
    """Test model relationships"""
    
    def test_secret_findings_relationship(self, app, test_user):
        """Test relationship between Secret and Findings"""
        with app.app_context():
            now = datetime.utcnow()
            secret = Secret(
                user_id=test_user,  # test_user is now just the ID
                secret_value='test_secret',
                secret_hash='hash123',
                detector_name='AWS',
                detector_type='aws-key',
                verified=True,
                first_seen=now,
                last_seen=now
            )
            db.session.add(secret)
            db.session.flush()
            
            # Add multiple findings for the same secret
            for i in range(3):
                finding = Finding(
                    user_id=test_user,  # test_user is now just the ID
                    secret_id=secret.id,
                    repository='test-repo',
                    file_path=f'file{i}.py',
                    line_number=i * 10,
                    scan_timestamp=datetime.utcnow()
                )
                db.session.add(finding)
            db.session.commit()
            
            # Verify relationship
            assert len(secret.findings) == 3
            assert all(f.secret_id == secret.id for f in secret.findings)
