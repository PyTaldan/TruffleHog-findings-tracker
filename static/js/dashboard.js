// Dashboard JavaScript

let currentSecrets = [];

// Load dashboard on page load
document.addEventListener('DOMContentLoaded', function() {
    loadStats();
    loadSecrets();
});

// Load statistics
async function loadStats() {
    try {
        const response = await fetch('/api/stats');
        const stats = await response.json();
        
        document.getElementById('stat-total').textContent = stats.total_secrets;
        document.getElementById('stat-new').textContent = stats.new;
        document.getElementById('stat-progress').textContent = stats.in_progress;
        document.getElementById('stat-resolved').textContent = stats.resolved;
        document.getElementById('stat-verified').textContent = stats.verified;
        document.getElementById('stat-false').textContent = stats.false_positives;
        
        // Populate repository filter
        const repoFilter = document.getElementById('repo-filter');
        repoFilter.innerHTML = '<option value="">All Repositories</option>';
        stats.repositories.forEach(repo => {
            const option = document.createElement('option');
            option.value = repo;
            option.textContent = repo;
            repoFilter.appendChild(option);
        });
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

// Load secrets
async function loadSecrets() {
    const tbody = document.getElementById('secrets-tbody');
    showLoading(tbody);
    
    const statusFilter = document.getElementById('status-filter').value;
    const repoFilter = document.getElementById('repo-filter').value;
    
    try {
        let url = '/api/secrets?';
        if (statusFilter !== 'All') url += `status=${statusFilter}&`;
        if (repoFilter) url += `repository=${repoFilter}`;
        
        const response = await fetch(url);
        currentSecrets = await response.json();
        
        if (currentSecrets.length === 0) {
            tbody.innerHTML = '<tr><td colspan="8" class="text-center">No secrets found</td></tr>';
            return;
        }
        
        tbody.innerHTML = currentSecrets.map(secret => `
            <tr>
                <td><strong>${secret.detector_name}</strong></td>
                <td>
                    <code>${secret.redacted}</code>
                </td>
                <td>
                    <div class="repo-tags">
                        ${secret.repositories.map(repo => `<span class="repo-tag">${repo}</span>`).join('')}
                    </div>
                </td>
                <td>${formatDate(secret.first_seen)}</td>
                <td>${formatDate(secret.last_seen)}</td>
                <td>
                    <span class="status-badge status-${secret.status.toLowerCase().replace(' ', '-')}">
                        ${secret.status}
                    </span>
                </td>
                <td>
                    <span class="verified-badge verified-${secret.verified ? 'yes' : 'no'}">
                        ${secret.verified ? '✓ Yes' : '✗ No'}
                    </span>
                </td>
                <td>
                    <button class="btn btn-sm btn-primary" onclick="viewSecret(${secret.id})">
                        View
                    </button>
                </td>
            </tr>
        `).join('');
        
    } catch (error) {
        console.error('Error loading secrets:', error);
        showError('Failed to load secrets');
    }
}

// View secret details
async function viewSecret(secretId) {
    const modal = document.getElementById('detail-modal');
    const content = document.getElementById('detail-content');
    
    modal.classList.add('active');
    content.innerHTML = '<p class="loading">Loading details...</p>';
    
    try {
        const response = await fetch(`/api/secrets/${secretId}`);
        const secret = await response.json();
        
        content.innerHTML = `
            <div class="detail-section">
                <h3>Secret Information</h3>
                <div class="detail-grid">
                    <div class="detail-item">
                        <div class="detail-label">Type</div>
                        <div class="detail-value">${secret.detector_name}</div>
                    </div>
                    <div class="detail-item">
                        <div class="detail-label">Status</div>
                        <div class="detail-value">
                            <span class="status-badge status-${secret.status.toLowerCase().replace(' ', '-')}">
                                ${secret.status}
                            </span>
                        </div>
                    </div>
                    <div class="detail-item">
                        <div class="detail-label">First Seen</div>
                        <div class="detail-value">${formatDate(secret.first_seen)}</div>
                    </div>
                    <div class="detail-item">
                        <div class="detail-label">Last Seen</div>
                        <div class="detail-value">${formatDate(secret.last_seen)}</div>
                    </div>
                    <div class="detail-item">
                        <div class="detail-label">Verified</div>
                        <div class="detail-value">
                            <span class="verified-badge verified-${secret.verified ? 'yes' : 'no'}">
                                ${secret.verified ? '✓ Yes' : '✗ No'}
                            </span>
                        </div>
                    </div>
                    <div class="detail-item">
                        <div class="detail-label">Total Findings</div>
                        <div class="detail-value">${secret.finding_count}</div>
                    </div>
                </div>
            </div>
            
            <div class="detail-section">
                <h3>Secret Value</h3>
                <div class="secret-value" id="secret-value-display" data-redacted="${secret.redacted}">
                    <code>${secret.redacted}</code>
                    <br><br>
                    <button class="btn btn-sm btn-warning" onclick="revealSecret(${secretId})">
                        👁️ Reveal Secret
                    </button>
                </div>
            </div>
            
            <div class="detail-section">
                <h3>Update Status</h3>
                <div class="status-update-form">
                    <select id="status-select" class="form-control">
                        <option value="New" ${secret.status === 'New' ? 'selected' : ''}>New</option>
                        <option value="In Progress" ${secret.status === 'In Progress' ? 'selected' : ''}>In Progress</option>
                        <option value="Resolved" ${secret.status === 'Resolved' ? 'selected' : ''}>Resolved</option>
                        <option value="False Positive" ${secret.status === 'False Positive' ? 'selected' : ''}>False Positive</option>
                    </select>
                    <button class="btn btn-success" onclick="updateStatus(${secretId})">
                        Update Status
                    </button>
                </div>
            </div>
            
            <div class="detail-section">
                <h3>Findings (${secret.findings.length})</h3>
                <div class="findings-list">
                    ${secret.findings.map(finding => `
                        <div class="finding-item">
                            <div class="finding-file">${finding.file_path}</div>
                            <div class="finding-meta">
                                <span>📦 ${finding.repository}</span>
                                <span>📄 Line ${finding.line_number}</span>
                                <span>🕐 ${formatDate(finding.scan_timestamp)}</span>
                                <span>${finding.verified ? '✓ Verified' : '✗ Not Verified'}</span>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
        
    } catch (error) {
        console.error('Error loading secret details:', error);
        showError('Failed to load secret details');
    }
}

// Reveal secret value
async function revealSecret(secretId) {
    try {
        const response = await fetch(`/api/secrets/${secretId}?reveal=true`);
        const secret = await response.json();
        
        document.getElementById('secret-value-display').innerHTML = `
            <code>${secret.secret_value}</code>
            <br><br>
            <button class="btn btn-sm btn-secondary" onclick="hideSecret(${secretId})">
                🔒 Hide Secret
            </button>
        `;
    } catch (error) {
        console.error('Error revealing secret:', error);
        showError('Failed to reveal secret');
    }
}

// Hide secret value
function hideSecret(secretId) {
    const display = document.getElementById('secret-value-display');
    const redacted = display.getAttribute('data-redacted');
    display.innerHTML = `
        <code>${redacted}</code>
        <br><br>
        <button class="btn btn-sm btn-warning" onclick="revealSecret(${secretId})">
            👁️ Reveal Secret
        </button>
    `;
}

// Update secret status
async function updateStatus(secretId) {
    const newStatus = document.getElementById('status-select').value;
    
    try {
        const response = await fetch(`/api/secrets/${secretId}/status`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ status: newStatus })
        });
        
        if (response.ok) {
            showSuccess('Status updated successfully');
            closeDetailModal();
            loadStats();
            loadSecrets();
        } else {
            showError('Failed to update status');
        }
    } catch (error) {
        console.error('Error updating status:', error);
        showError('Failed to update status');
    }
}

// Upload modal functions
function openUploadModal() {
    document.getElementById('upload-modal').classList.add('active');
}

function closeUploadModal() {
    document.getElementById('upload-modal').classList.remove('active');
    document.getElementById('upload-form').reset();
    document.getElementById('upload-progress').style.display = 'none';
}

function closeDetailModal() {
    document.getElementById('detail-modal').classList.remove('active');
}

// Handle upload form submission
document.getElementById('upload-form').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const fileInput = document.getElementById('scan-file');
    const file = fileInput.files[0];
    
    if (!file) {
        showError('Please select a file');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', file);
    
    const progressDiv = document.getElementById('upload-progress');
    const progressFill = document.getElementById('progress-fill');
    const statusText = document.getElementById('upload-status');
    
    progressDiv.style.display = 'block';
    progressFill.style.width = '50%';
    statusText.textContent = 'Uploading and processing...';
    
    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (response.ok) {
            progressFill.style.width = '100%';
            statusText.textContent = 'Complete!';
            
            showSuccess(`Successfully processed ${result.findings_processed} findings from ${result.repository}. ${result.auto_resolved} secrets auto-resolved.`);
            
            setTimeout(() => {
                closeUploadModal();
                loadStats();
                loadSecrets();
            }, 1500);
        } else {
            showError(result.error || 'Upload failed');
            progressDiv.style.display = 'none';
        }
    } catch (error) {
        console.error('Error uploading file:', error);
        showError('Upload failed');
        progressDiv.style.display = 'none';
    }
});

// Close modals when clicking outside
window.addEventListener('click', function(event) {
    const uploadModal = document.getElementById('upload-modal');
    const detailModal = document.getElementById('detail-modal');
    
    if (event.target === uploadModal) {
        closeUploadModal();
    }
    if (event.target === detailModal) {
        closeDetailModal();
    }
});
