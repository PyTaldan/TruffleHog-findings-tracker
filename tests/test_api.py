"""
API endpoint tests for Secret Remediation Tracker
"""
import pytest
import json
import io
from datetime import datetime
from app import db, Secret, Finding, Scan


class TestSecretsAPI:
    """Test secrets API endpoints"""
    
    def test_get_secrets_empty(self, authenticated_client):
        """Test getting secrets when database is empty"""
        response = authenticated_client.get('/api/secrets')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data == []  # API returns list directly
    
    def test_get_secret_by_id_not_found(self, authenticated_client):
        """Test getting non-existent secret returns 404"""
        response = authenticated_client.get('/api/secrets/999')
        assert response.status_code == 404
    
    def test_update_secret_status(self, authenticated_client, app, test_user):
        """Test updating secret status"""
        # Create a test secret (test_user is now user_id)
        with app.app_context():
            now = datetime.utcnow()
            secret = Secret(
                user_id=test_user,  # test_user is now just the ID
                secret_value='test_secret_123',
                secret_hash='hash123',
                detector_name='AWS',
                detector_type='aws-key',
                verified=True,
                status='New',
                first_seen=now,
                last_seen=now
            )
            db.session.add(secret)
            db.session.commit()
            secret_id = secret.id
        
        # Update status
        response = authenticated_client.put(
            f'/api/secrets/{secret_id}/status',
            data=json.dumps({'status': 'In Progress'}),
            content_type='application/json'
        )
        assert response.status_code == 200
        
        # Verify status was updated
        with app.app_context():
            updated_secret = Secret.query.get(secret_id)
            assert updated_secret.status == 'In Progress'
    
    def test_update_secret_invalid_status(self, authenticated_client, app, test_user):
        """Test updating secret with invalid status fails"""
        # Create a test secret (test_user is now user_id)
        with app.app_context():
            now = datetime.utcnow()
            secret = Secret(
                user_id=test_user,  # test_user is now just the ID
                secret_value='test_secret_123',
                secret_hash='hash123',
                detector_name='AWS',
                detector_type='aws-key',
                verified=True,
                status='New',
                first_seen=now,
                last_seen=now
            )
            db.session.add(secret)
            db.session.commit()
            secret_id = secret.id
        
        # Try to update with invalid status
        response = authenticated_client.put(
            f'/api/secrets/{secret_id}/status',
            data=json.dumps({'status': 'InvalidStatus'}),
            content_type='application/json'
        )
        assert response.status_code == 400


class TestUploadAPI:
    """Test file upload API"""
    
    def test_upload_no_file(self, authenticated_client):
        """Test upload fails with no file"""
        response = authenticated_client.post('/api/upload')
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'No file provided' in data['error']
    
    def test_upload_empty_filename(self, authenticated_client):
        """Test upload fails with empty filename"""
        data = {'file': (io.BytesIO(b''), '')}
        response = authenticated_client.post(
            '/api/upload',
            data=data,
            content_type='multipart/form-data'
        )
        assert response.status_code == 400
    
    def test_upload_wrong_file_type(self, authenticated_client):
        """Test upload fails with non-JSONL file"""
        data = {'file': (io.BytesIO(b'test content'), 'test.txt')}
        response = authenticated_client.post(
            '/api/upload',
            data=data,
            content_type='multipart/form-data'
        )
        assert response.status_code == 400
        response_data = json.loads(response.data)
        assert 'JSONL' in response_data['error']
    
    def test_upload_invalid_json(self, authenticated_client):
        """Test upload fails with invalid JSON"""
        invalid_jsonl = b'{"invalid": json content}\n{not json at all}'
        data = {'file': (io.BytesIO(invalid_jsonl), 'test.jsonl')}
        response = authenticated_client.post(
            '/api/upload',
            data=data,
            content_type='multipart/form-data'
        )
        assert response.status_code == 400
        response_data = json.loads(response.data)
        assert 'Invalid' in response_data['error']
    
    def test_upload_valid_jsonl(self, authenticated_client, sample_jsonl):
        """Test successful upload of valid JSONL"""
        data = {'file': (io.BytesIO(sample_jsonl.encode()), 'test_scan.jsonl')}
        response = authenticated_client.post(
            '/api/upload',
            data=data,
            content_type='multipart/form-data'
        )
        assert response.status_code == 200
        response_data = json.loads(response.data)
        assert response_data['success'] is True
        assert 'findings_processed' in response_data
        assert response_data['findings_processed'] > 0


class TestStatsAPI:
    """Test statistics API"""
    
    def test_get_stats_empty(self, authenticated_client):
        """Test getting stats with empty database"""
        response = authenticated_client.get('/api/stats')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['total_secrets'] == 0
        assert data['new'] == 0  # API returns 'new' not 'by_status'
    
    def test_get_stats_with_data(self, authenticated_client, app, test_user):
        """Test getting stats with data"""
        # Create test secrets (test_user is now user_id)
        with app.app_context():
            now = datetime.utcnow()
            for i in range(3):
                secret = Secret(
                    user_id=test_user,  # test_user is now just the ID
                    secret_value=f'test_secret_{i}',
                    secret_hash=f'hash{i}',
                    detector_name='AWS',
                    detector_type='aws-key',
                    verified=True,
                    status='New' if i < 2 else 'In Progress',
                    first_seen=now,
                    last_seen=now
                )
                db.session.add(secret)
            db.session.commit()
        
        response = authenticated_client.get('/api/stats')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['total_secrets'] == 3
        assert data['new'] == 2  # API returns 'new' not 'by_status'
        assert data['in_progress'] == 1  # API returns 'in_progress'


class TestScansAPI:
    """Test scans API"""
    
    def test_get_scans_empty(self, authenticated_client):
        """Test getting scans with empty database"""
        response = authenticated_client.get('/api/scans')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data == []  # API returns list directly
    
    def test_get_scans_with_data(self, authenticated_client, app, test_user):
        """Test getting scans with data"""
        # Create test scan (test_user is now user_id)
        with app.app_context():
            now = datetime.utcnow()
            scan = Scan(
                user_id=test_user,  # test_user is now just the ID
                repository='test-repo',
                filename='test.jsonl',
                findings_count=5,
                uploaded_by='testuser',
                scan_timestamp=now
            )
            db.session.add(scan)
            db.session.commit()
        
        response = authenticated_client.get('/api/scans')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert len(data) == 1  # API returns list directly
        assert data[0]['repository'] == 'test-repo'
        assert data[0]['findings_count'] == 5
