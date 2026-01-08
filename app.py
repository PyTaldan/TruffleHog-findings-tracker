"""
Secret Remediation Tracker - Main Application
A secure web application for tracking and managing leaked secrets from TruffleHog scans.
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import json
import os
import hashlib
import re
from functools import wraps
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Security Configuration
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# Warn if using default SECRET_KEY
if app.config['SECRET_KEY'] == 'dev-secret-key-change-in-production':
    logger.warning("⚠️  Using default SECRET_KEY! Generate a secure key with: python -c \"import secrets; print(secrets.token_hex(32))\"")

# Session Security Settings
app.config['SESSION_COOKIE_SECURE'] = os.environ.get('FLASK_ENV') == 'production'  # HTTPS only in production
app.config['SESSION_COOKIE_HTTPONLY'] = True  # Prevent JavaScript access to session cookie
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'  # CSRF protection
app.config['PERMANENT_SESSION_LIFETIME'] = int(os.environ.get('SESSION_TIMEOUT', 3600))  # 1 hour default

# Database Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///secrets.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Upload Configuration
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Rate Limiting Configuration
app.config['RATELIMIT_STORAGE_URL'] = 'memory://'
app.config['RATELIMIT_HEADERS_ENABLED'] = True

db = SQLAlchemy(app)

# Initialize rate limiter
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["1000 per day", "100 per hour"],
    storage_uri="memory://"
)

# Security Headers Middleware
@app.after_request
def add_security_headers(response):
    """Add security headers to all responses"""
    # Content Security Policy - strict policy for XSS prevention
    csp = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "  # unsafe-inline needed for inline scripts
        "style-src 'self' 'unsafe-inline'; "   # unsafe-inline needed for inline styles
        "img-src 'self' data:; "
        "font-src 'self'; "
        "connect-src 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    )
    response.headers['Content-Security-Policy'] = csp
    
    # Additional security headers
    response.headers['X-Content-Type-Options'] = 'nosniff'  # Prevent MIME sniffing
    response.headers['X-Frame-Options'] = 'DENY'  # Prevent clickjacking
    response.headers['X-XSS-Protection'] = '1; mode=block'  # XSS protection for older browsers
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'  # Control referrer info
    
    # HSTS - only in production with HTTPS
    if os.environ.get('FLASK_ENV') == 'production':
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    
    return response

# Database Models
class User(db.Model):
    """User model for authentication"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Secret(db.Model):
    """Model for storing unique secrets"""
    __tablename__ = 'secrets'
    __table_args__ = (
        db.UniqueConstraint('user_id', 'secret_hash', name='unique_user_secret'),
    )
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    secret_hash = db.Column(db.String(64), nullable=False, index=True)
    secret_value = db.Column(db.Text, nullable=False)  # Encrypted in production
    detector_name = db.Column(db.String(100), nullable=False)
    detector_type = db.Column(db.Integer)
    status = db.Column(db.String(20), default='New', nullable=False)
    first_seen = db.Column(db.DateTime, nullable=False)
    last_seen = db.Column(db.DateTime, nullable=False)
    verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    owner = db.relationship('User', backref='secrets')
    findings = db.relationship('Finding', backref='secret', lazy=True, cascade='all, delete-orphan')
    
    def get_redacted_display(self):
        """Get a standardized redacted version of the secret with 5 asterisks"""
        # Get redacted value from first finding (they should all be the same)
        if self.findings and self.findings[0].redacted:
            redacted = self.findings[0].redacted
            # Standardize to show prefix + 5 asterisks + suffix
            # Split on asterisks to get prefix and suffix
            parts = redacted.split('*')
            if len(parts) >= 2:
                prefix = parts[0][:5]  # First 5 chars of prefix
                suffix = parts[-1][-3:] if parts[-1] else ''  # Last 3 chars of suffix
                return f"{prefix}*****{suffix}"
        # Fallback: create from secret value
        if len(self.secret_value) > 8:
            return f"{self.secret_value[:5]}*****{self.secret_value[-3:]}"
        return "***HIDDEN***"
    
    def to_dict(self, show_secret=False):
        """Convert to dictionary for API responses"""
        result = {
            'id': self.id,
            'secret_hash': self.secret_hash,
            'redacted': self.get_redacted_display(),
            'detector_name': self.detector_name,
            'detector_type': self.detector_type,
            'status': self.status,
            'first_seen': self.first_seen.isoformat(),
            'last_seen': self.last_seen.isoformat(),
            'verified': self.verified,
            'finding_count': len(self.findings),
            'repositories': list(set([f.repository for f in self.findings]))
        }
        # Only include secret_value if explicitly requested
        if show_secret:
            result['secret_value'] = self.secret_value
        return result


class Finding(db.Model):
    """Model for individual secret findings from scans"""
    __tablename__ = 'findings'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    secret_id = db.Column(db.Integer, db.ForeignKey('secrets.id'), nullable=False, index=True)
    repository = db.Column(db.String(255), nullable=False, index=True)
    file_path = db.Column(db.String(500), nullable=False)
    line_number = db.Column(db.Integer)
    scan_timestamp = db.Column(db.DateTime, nullable=False, index=True)
    verified = db.Column(db.Boolean, default=False)
    redacted = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    owner = db.relationship('User', backref='findings')
    
    def to_dict(self):
        """Convert to dictionary for API responses"""
        return {
            'id': self.id,
            'repository': self.repository,
            'file_path': self.file_path,
            'line_number': self.line_number,
            'scan_timestamp': self.scan_timestamp.isoformat(),
            'verified': self.verified,
            'redacted': self.redacted
        }


class Scan(db.Model):
    """Model for tracking scan uploads"""
    __tablename__ = 'scans'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    repository = db.Column(db.String(255), nullable=False, index=True)
    scan_timestamp = db.Column(db.DateTime, nullable=False, index=True)
    filename = db.Column(db.String(255), nullable=False)
    findings_count = db.Column(db.Integer, default=0)
    uploaded_by = db.Column(db.String(80), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    owner = db.relationship('User', backref='scans')
    
    def to_dict(self):
        return {
            'id': self.id,
            'repository': self.repository,
            'scan_timestamp': self.scan_timestamp.isoformat(),
            'filename': self.filename,
            'findings_count': self.findings_count,
            'uploaded_by': self.uploaded_by,
            'uploaded_at': self.uploaded_at.isoformat()
        }


class RepositoryShare(db.Model):
    """Model for sharing repository access between users (for future use)"""
    __tablename__ = 'repository_shares'
    __table_args__ = (
        db.UniqueConstraint('owner_id', 'shared_with_id', 'repository', name='unique_repo_share'),
    )
    
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    shared_with_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    repository = db.Column(db.String(255), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    owner = db.relationship('User', foreign_keys=[owner_id], backref='shares_given')
    shared_with = db.relationship('User', foreign_keys=[shared_with_id], backref='shares_received')


# Helper functions for data access
def get_accessible_repositories(user_id):
    """Get list of repositories the user owns or has access to via sharing"""
    # Own repositories
    own_repos = db.session.query(Finding.repository).filter_by(user_id=user_id).distinct().all()
    
    # Shared repositories (for future use)
    shared_repos = db.session.query(RepositoryShare.repository)\
        .filter_by(shared_with_id=user_id).distinct().all()
    
    return list(set([r[0] for r in own_repos] + [r[0] for r in shared_repos]))


def get_accessible_secrets_query(user_id):
    """Get query for secrets accessible to the user"""
    # For now, only return user's own secrets
    # Future: Include secrets from shared repositories
    return Secret.query.filter_by(user_id=user_id)


# Input Validation and Sanitization Functions
def sanitize_username(username):
    """Sanitize username input - only allow alphanumeric, underscore, hyphen"""
    if not username:
        return None
    # Remove any characters that aren't alphanumeric, underscore, or hyphen
    sanitized = re.sub(r'[^\w\-]', '', username)
    # Limit length
    return sanitized[:80] if sanitized else None

def validate_jsonl_structure(file_content):
    """Validate JSONL file structure before processing"""
    try:
        lines = file_content.strip().split('\n')
        if not lines or len(lines) == 0:
            return False, "File is empty"
        
        # Validate first few lines to ensure proper JSONL format
        sample_size = min(5, len(lines))
        for i, line in enumerate(lines[:sample_size]):
            if not line.strip():
                continue
            try:
                json.loads(line)
            except json.JSONDecodeError as e:
                return False, f"Invalid JSON on line {i+1}: {str(e)}"
        
        return True, "Valid JSONL format"
    except Exception as e:
        return False, f"Validation error: {str(e)}"

def sanitize_input(text, max_length=255):
    """Sanitize general text input"""
    if not text:
        return None
    # Remove control characters and limit length
    sanitized = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', str(text))
    return sanitized[:max_length].strip()


# Authentication decorator
def login_required(f):
    """Decorator to require login for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# Helper functions
def hash_secret(secret_value):
    """Create a SHA-256 hash of the secret for deduplication"""
    return hashlib.sha256(secret_value.encode('utf-8')).hexdigest()


def parse_jsonl_content(content):
    """Parse JSONL content and extract findings"""
    findings = []
    for line_num, line in enumerate(content.strip().split('\n'), 1):
        try:
            if line.strip():  # Skip empty lines
                finding = json.loads(line.strip())
                findings.append(finding)
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing line {line_num}: {e}")
    return findings


def process_scan_file(content, filename, user_id, uploaded_by):
    """Process a TruffleHog scan file and update database"""
    findings = parse_jsonl_content(content)
    
    if not findings:
        logger.warning("No findings in scan file")
        return 0, None, None
    
    # Extract repository and timestamp from first finding
    first_finding = findings[0]
    source_data = first_finding['SourceMetadata']['Data']
    
    # Support both Git and Filesystem source types
    if 'Filesystem' in source_data:
        source = source_data['Filesystem']
    elif 'Git' in source_data:
        source = source_data['Git']
    else:
        logger.error(f"Unknown source type in scan file. Available keys: {source_data.keys()}")
        raise ValueError("Unknown source type in scan file")
    
    repository = source['repository']
    timestamp_str = source['timestamp']
    
    # Parse timestamp - handle timezone abbreviations by removing them
    # Format: "2026-11-27 12:00:00 EST" -> parse date/time only
    timestamp_parts = timestamp_str.rsplit(' ', 1)[0]  # Remove timezone abbreviation
    scan_timestamp = datetime.strptime(timestamp_parts, '%Y-%m-%d %H:%M:%S')
    
    logger.info(f"Processing scan for repository '{repository}' from {scan_timestamp}")
    
    # Create scan record
    scan = Scan(
        user_id=user_id,
        repository=repository,
        scan_timestamp=scan_timestamp,
        filename=filename,
        findings_count=len(findings),
        uploaded_by=uploaded_by
    )
    db.session.add(scan)
    
    processed_count = 0
    
    for finding_data in findings:
        try:
            raw_secret = finding_data.get('Raw', '')
            if not raw_secret:
                continue
            
            secret_hash = hash_secret(raw_secret)
            
            # Check if secret already exists for this user
            secret = Secret.query.filter_by(user_id=user_id, secret_hash=secret_hash).first()
            
            if secret:
                # Update existing secret
                if scan_timestamp > secret.last_seen:
                    secret.last_seen = scan_timestamp
                if scan_timestamp < secret.first_seen:
                    secret.first_seen = scan_timestamp
            else:
                # Create new secret
                secret = Secret(
                    user_id=user_id,
                    secret_hash=secret_hash,
                    secret_value=raw_secret,
                    detector_name=finding_data.get('DetectorName', 'Unknown'),
                    detector_type=finding_data.get('DetectorType'),
                    verified=finding_data.get('Verified', False),
                    first_seen=scan_timestamp,
                    last_seen=scan_timestamp,
                    status='New'
                )
                db.session.add(secret)
                db.session.flush()  # Get the secret ID
            
            # Create finding record - support both Git and Filesystem sources
            source_data = finding_data['SourceMetadata']['Data']
            if 'Filesystem' in source_data:
                source = source_data['Filesystem']
            elif 'Git' in source_data:
                source = source_data['Git']
            else:
                source = {}
            
            finding = Finding(
                user_id=user_id,
                secret_id=secret.id,
                repository=repository,
                file_path=source.get('file', 'unknown'),
                line_number=source.get('line'),
                scan_timestamp=scan_timestamp,
                verified=finding_data.get('Verified', False),
                redacted=finding_data.get('Redacted', '')
            )
            db.session.add(finding)
            processed_count += 1
            
        except Exception as e:
            logger.error(f"Error processing finding: {e}")
            continue
    
    db.session.commit()
    logger.info(f"Processed {processed_count} findings from scan")
    
    return processed_count, repository, scan_timestamp


def check_and_mark_resolved(user_id):
    """
    Check for secrets that are no longer in recent scans and mark as resolved.
    A secret is considered resolved if it doesn't appear in the most recent scan
    of any repository where it was previously found.
    Only checks secrets belonging to the specified user.
    """
    secrets = Secret.query.filter(
        Secret.user_id == user_id,
        Secret.status != 'Resolved'
    ).all()
    marked_count = 0
    
    for secret in secrets:
        repositories = set([f.repository for f in secret.findings])
        still_present = False
        
        for repo in repositories:
            # Get most recent scan for this repository by this user
            latest_scan = Scan.query.filter_by(
                user_id=user_id,
                repository=repo
            ).order_by(Scan.scan_timestamp.desc()).first()
            
            if latest_scan:
                # Check if secret appears in findings from this scan
                recent_finding = Finding.query.filter(
                    Finding.user_id == user_id,
                    Finding.secret_id == secret.id,
                    Finding.repository == repo,
                    Finding.scan_timestamp == latest_scan.scan_timestamp
                ).first()
                
                if recent_finding:
                    still_present = True
                    break
        
        # If secret is not in any recent scans, mark as resolved
        if not still_present and secret.findings:
            secret.status = 'Resolved'
            marked_count += 1
            logger.info(f"Auto-resolved secret {secret.id} ({secret.detector_name}) for user {user_id}")
    
    if marked_count > 0:
        db.session.commit()
    
    return marked_count


# Routes
@app.route('/')
def index():
    """Redirect to dashboard or login"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("10 per minute")  # Rate limit login attempts
def login():
    """Login page"""
    if request.method == 'POST':
        username = sanitize_username(request.form.get('username', ''))
        password = request.form.get('password', '')
        
        # Validate inputs
        if not username or not password:
            flash('Username and password are required', 'danger')
            return render_template('login.html')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            session.permanent = True  # Enable session timeout
            session['user_id'] = user.id
            session['username'] = user.username
            logger.info(f"User {username} logged in successfully")
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard'))
        else:
            logger.warning(f"Failed login attempt for username: {username}")
            flash('Invalid username or password', 'danger')
    
    return render_template('login.html')


@app.route('/signup', methods=['GET', 'POST'])
@limiter.limit("10 per hour")  # Rate limit signup attempts
def signup():
    """Signup page for new user registration"""
    if request.method == 'POST':
        username = sanitize_username(request.form.get('username', ''))
        password = request.form.get('password', '')
        password_confirm = request.form.get('password_confirm', '')
        
        # Validation
        if not username or not password or not password_confirm:
            flash('All fields are required', 'danger')
            return render_template('signup.html')
        
        if len(username) < 3:
            flash('Username must be at least 3 characters long', 'danger')
            return render_template('signup.html')
        
        if len(password) < 10:
            flash('Password must be at least 10 characters long', 'danger')
            return render_template('signup.html')
        
        if password != password_confirm:
            flash('Passwords do not match', 'danger')
            return render_template('signup.html')
        
        # Check if user already exists
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash('Username already exists. Please choose a different username.', 'danger')
            logger.warning(f"Attempted to create duplicate user: {username}")
            return render_template('signup.html')
        
        # Create new user
        try:
            new_user = User(username=username)
            new_user.set_password(password)
            db.session.add(new_user)
            db.session.commit()
            
            logger.info(f"New user created: {username}")
            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error creating user: {e}")
            flash('An error occurred. Please try again.', 'danger')
            return render_template('signup.html')
    
    return render_template('signup.html')


@app.route('/logout')
def logout():
    """Logout user"""
    username = session.get('username', 'Unknown')
    session.clear()
    logger.info(f"User {username} logged out")
    flash('Logged out successfully', 'success')
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard view"""
    return render_template('dashboard.html')


@app.route('/api/secrets')
@login_required
def api_get_secrets():
    """API endpoint to get all secrets for the current user"""
    user_id = session['user_id']
    status_filter = request.args.get('status')
    repository_filter = request.args.get('repository')
    
    query = Secret.query.filter_by(user_id=user_id)
    
    if status_filter and status_filter != 'All':
        query = query.filter_by(status=status_filter)
    
    if repository_filter:
        query = query.join(Finding).filter(
            Finding.repository == repository_filter,
            Finding.user_id == user_id
        )
    
    secrets = query.order_by(Secret.last_seen.desc()).all()
    
    return jsonify([s.to_dict() for s in secrets])


@app.route('/api/secrets/<int:secret_id>')
@login_required
def api_get_secret(secret_id):
    """API endpoint to get a specific secret with details"""
    user_id = session['user_id']
    secret = Secret.query.filter_by(id=secret_id, user_id=user_id).first_or_404()
    
    show_secret = request.args.get('reveal', 'false').lower() == 'true'
    
    result = secret.to_dict(show_secret=show_secret)
    result['findings'] = [f.to_dict() for f in secret.findings]
    
    return jsonify(result)


@app.route('/api/secrets/<int:secret_id>/status', methods=['PUT'])
@login_required
def api_update_secret_status(secret_id):
    """API endpoint to update secret status"""
    user_id = session['user_id']
    secret = Secret.query.filter_by(id=secret_id, user_id=user_id).first_or_404()
    
    data = request.get_json()
    new_status = data.get('status')
    
    valid_statuses = ['New', 'In Progress', 'Resolved', 'False Positive']
    
    if new_status not in valid_statuses:
        return jsonify({'error': 'Invalid status'}), 400
    
    old_status = secret.status
    secret.status = new_status
    secret.updated_at = datetime.utcnow()
    
    db.session.commit()
    
    logger.info(f"User {session['username']} updated secret {secret_id} status from '{old_status}' to '{new_status}'")
    
    return jsonify(secret.to_dict())


@app.route('/api/upload', methods=['POST'])
@login_required
@limiter.limit("100 per hour")  # Rate limit file uploads
def api_upload_scan():
    """API endpoint to upload and process scan files"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not file.filename.endswith('.jsonl'):
        return jsonify({'error': 'Only JSONL files are supported'}), 400
    
    try:
        # Read file content directly from memory
        filename = secure_filename(file.filename)
        content = file.read().decode('utf-8')
        
        logger.info(f"User {session['username']} uploaded file: {filename}")
        
        # Validate JSONL structure before processing
        is_valid, validation_message = validate_jsonl_structure(content)
        if not is_valid:
            logger.warning(f"Invalid JSONL file uploaded by {session['username']}: {validation_message}")
            return jsonify({'error': f'Invalid JSONL file: {validation_message}'}), 400
        
        # Process the scan file
        count, repository, timestamp = process_scan_file(content, filename, session['user_id'], session['username'])
        
        # Check for resolved secrets
        resolved_count = check_and_mark_resolved(session['user_id'])
        
        return jsonify({
            'success': True,
            'findings_processed': count,
            'repository': repository,
            'scan_timestamp': timestamp.isoformat() if timestamp else None,
            'auto_resolved': resolved_count
        })
        
    except Exception as e:
        logger.error(f"Error processing upload: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/scans')
@login_required
def api_get_scans():
    """API endpoint to get scan history for the current user"""
    user_id = session['user_id']
    scans = Scan.query.filter_by(user_id=user_id).order_by(Scan.uploaded_at.desc()).limit(50).all()
    return jsonify([s.to_dict() for s in scans])


@app.route('/api/stats')
@login_required
def api_get_stats():
    """API endpoint to get dashboard statistics for the current user"""
    user_id = session['user_id']
    
    total_secrets = Secret.query.filter_by(user_id=user_id).count()
    new_secrets = Secret.query.filter_by(user_id=user_id, status='New').count()
    in_progress = Secret.query.filter_by(user_id=user_id, status='In Progress').count()
    resolved = Secret.query.filter_by(user_id=user_id, status='Resolved').count()
    false_positives = Secret.query.filter_by(user_id=user_id, status='False Positive').count()
    verified = Secret.query.filter_by(user_id=user_id, verified=True).count()
    
    repositories = db.session.query(Finding.repository)\
        .filter_by(user_id=user_id)\
        .distinct().all()
    
    return jsonify({
        'total_secrets': total_secrets,
        'new': new_secrets,
        'in_progress': in_progress,
        'resolved': resolved,
        'false_positives': false_positives,
        'verified': verified,
        'repositories': [r[0] for r in repositories]
    })


@app.cli.command()
def init_db():
    """Initialize the database and create default user"""
    db.create_all()
    
    print("Database initialized successfully!")


if __name__ == '__main__':
    # Only initialize database if not in Docker (Docker does it via docker-compose command)
    if os.environ.get('FLASK_ENV') != 'production':
        with app.app_context():
            db.create_all()
    
    # Use debug mode only in development
    debug_mode = os.environ.get('FLASK_ENV') != 'production'
    app.run(host='0.0.0.0', port=5000, debug=debug_mode)
