// Network Monitor Dashboard JavaScript

const API_BASE = '/api';
let refreshInterval = null;

// Initialize dashboard
document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
    startAutoRefresh();
    setupEventListeners();
});

// Setup event listeners
function setupEventListeners() {
    document.getElementById('refreshBtn').addEventListener('click', () => {
        loadDashboard();
    });
    
    document.getElementById('addDeviceBtn').addEventListener('click', () => {
        openAddDeviceModal();
    });
    
    document.getElementById('addDeviceForm').addEventListener('submit', (e) => {
        e.preventDefault();
        addDevice();
    });
}

// Load all dashboard data
async function loadDashboard() {
    try {
        await Promise.all([
            loadStatistics(),
            loadDevices(),
            loadEvents()
        ]);
        updateLastUpdated();
    } catch (error) {
        console.error('Error loading dashboard:', error);
        showToast('Failed to load dashboard data', 'error');
    }
}

// Load statistics
async function loadStatistics() {
    try {
        const response = await fetch(`${API_BASE}/statistics`);
        const data = await response.json();
        
        if (data.success) {
            const stats = data.statistics;
            document.getElementById('onlineCount').textContent = stats.online;
            document.getElementById('offlineCount').textContent = stats.offline;
            document.getElementById('totalCount').textContent = stats.total_devices;
            
            if (stats.average_response_time !== null) {
                document.getElementById('avgLatency').textContent = 
                    stats.average_response_time.toFixed(1) + 'ms';
            } else {
                document.getElementById('avgLatency').textContent = '-';
            }
        }
    } catch (error) {
        console.error('Error loading statistics:', error);
    }
}

// Load devices
async function loadDevices() {
    try {
        const response = await fetch(`${API_BASE}/devices`);
        const data = await response.json();
        
        if (data.success) {
            const devicesGrid = document.getElementById('devicesGrid');
            const noDevices = document.getElementById('noDevices');
            
            if (data.devices.length === 0) {
                devicesGrid.style.display = 'none';
                noDevices.style.display = 'block';
            } else {
                devicesGrid.style.display = 'grid';
                noDevices.style.display = 'none';
                devicesGrid.innerHTML = data.devices.map(device => createDeviceCard(device)).join('');
            }
        }
    } catch (error) {
        console.error('Error loading devices:', error);
    }
}

// Create device card HTML
function createDeviceCard(device) {
    const lastSeen = device.last_seen ? 
        formatRelativeTime(new Date(device.last_seen)) : 'Never';
    const responseTime = device.response_time ? 
        device.response_time.toFixed(1) + 'ms' : 'N/A';
    
    return `
        <div class="device-card" onclick="showDeviceDetails('${device.ip_address}')">
            <div class="device-header">
                <div class="device-info">
                    <h3>${escapeHtml(device.name)}</h3>
                    <div class="device-ip">${device.ip_address}</div>
                </div>
                <span class="status-badge ${device.status}">${device.status}</span>
            </div>
            <div class="device-details">
                <div class="detail-item">
                    <span class="detail-label">Type</span>
                    <span class="detail-value">${capitalize(device.device_type)}</span>
                </div>
                <div class="detail-item">
                    <span class="detail-label">Latency</span>
                    <span class="detail-value">${responseTime}</span>
                </div>
                <div class="detail-item">
                    <span class="detail-label">Last Seen</span>
                    <span class="detail-value">${lastSeen}</span>
                </div>
            </div>
        </div>
    `;
}

// Load recent events
async function loadEvents() {
    try {
        const response = await fetch(`${API_BASE}/events?limit=10`);
        const data = await response.json();
        
        if (data.success) {
            const eventsList = document.getElementById('eventsList');
            
            if (data.events.length === 0) {
                eventsList.innerHTML = `
                    <div class="event-item">
                        <div class="event-content" style="text-align: center; color: var(--text-secondary);">
                            No events yet
                        </div>
                    </div>
                `;
            } else {
                eventsList.innerHTML = data.events.map(event => createEventItem(event)).join('');
            }
        }
    } catch (error) {
        console.error('Error loading events:', error);
    }
}

// Create event item HTML
function createEventItem(event) {
    const icon = event.new_status === 'online' ? 
        '<polyline points="20 6 9 17 4 12"/>' : 
        '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>';
    
    const iconClass = event.new_status === 'online' ? 'online' : 'offline';
    const message = `${escapeHtml(event.device_name)} went ${event.new_status}`;
    const time = formatRelativeTime(new Date(event.timestamp));
    
    return `
        <div class="event-item">
            <div class="event-icon ${iconClass}">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    ${icon}
                </svg>
            </div>
            <div class="event-content">
                <div class="event-title">${message}</div>
                <div class="event-time">${time}</div>
            </div>
        </div>
    `;
}

// Show device details modal
async function showDeviceDetails(ipAddress) {
    try {
        const modal = document.getElementById('deviceModal');
        const modalContent = document.getElementById('modalContent');
        const modalTitle = document.getElementById('modalDeviceName');
        
        // Show loading state
        modalContent.innerHTML = '<div style="text-align: center; padding: 40px;">Loading...</div>';
        modal.classList.add('active');
        
        // Fetch device details, history, and stats
        const [deviceRes, historyRes, statsRes] = await Promise.all([
            fetch(`${API_BASE}/devices/${ipAddress}`),
            fetch(`${API_BASE}/devices/${ipAddress}/history?hours=24`),
            fetch(`${API_BASE}/devices/${ipAddress}/stats?hours=24`)
        ]);
        
        const deviceData = await deviceRes.json();
        const historyData = await historyRes.json();
        const statsData = await statsRes.json();
        
        if (deviceData.success) {
            const device = deviceData.device;
            modalTitle.textContent = device.name;
            
            const stats = statsData.success ? statsData.stats : null;
            const history = historyData.success ? historyData.history : [];
            
            modalContent.innerHTML = createDeviceDetailsHTML(device, stats, history);
        }
    } catch (error) {
        console.error('Error showing device details:', error);
        showToast('Failed to load device details', 'error');
    }
}

// Create device details HTML
function createDeviceDetailsHTML(device, stats, history) {
    const lastSeen = device.last_seen ? 
        new Date(device.last_seen).toLocaleString() : 'Never';
    const responseTime = device.response_time ? 
        device.response_time.toFixed(2) + 'ms' : 'N/A';
    
    let statsHTML = '';
    if (stats) {
        statsHTML = `
            <div class="stats-row">
                <div class="stat-box">
                    <div class="stat-box-label">Uptime (24h)</div>
                    <div class="stat-box-value">${stats.uptime_percentage}%</div>
                </div>
                <div class="stat-box">
                    <div class="stat-box-label">Avg Latency</div>
                    <div class="stat-box-value">${stats.avg_response_time || 'N/A'}</div>
                </div>
                <div class="stat-box">
                    <div class="stat-box-label">Total Checks</div>
                    <div class="stat-box-value">${stats.total_checks}</div>
                </div>
                <div class="stat-box">
                    <div class="stat-box-label">Online Count</div>
                    <div class="stat-box-value">${stats.online_count}</div>
                </div>
            </div>
        `;
    }
    
    let historyHTML = '';
    if (history.length > 0) {
        historyHTML = `
            <h4 style="margin: 24px 0 12px;">Recent History</h4>
            <div style="max-height: 300px; overflow-y: auto;">
                <table style="width: 100%; border-collapse: collapse;">
                    <thead>
                        <tr style="background: var(--bg-primary); text-align: left;">
                            <th style="padding: 8px;">Time</th>
                            <th style="padding: 8px;">Status</th>
                            <th style="padding: 8px;">Latency</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${history.slice(0, 20).map(entry => `
                            <tr style="border-bottom: 1px solid var(--border-color);">
                                <td style="padding: 8px; font-size: 13px;">
                                    ${formatRelativeTime(new Date(entry.timestamp))}
                                </td>
                                <td style="padding: 8px;">
                                    <span class="status-badge ${entry.status}">${entry.status}</span>
                                </td>
                                <td style="padding: 8px; font-size: 13px;">
                                    ${entry.response_time ? entry.response_time.toFixed(1) + 'ms' : 'N/A'}
                                </td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            </div>
        `;
    }
    
    return `
        <div>
            <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; margin-bottom: 24px;">
                <div>
                    <strong>IP Address:</strong><br>
                    <code style="background: var(--bg-primary); padding: 4px 8px; border-radius: 4px; font-family: monospace;">
                        ${device.ip_address}
                    </code>
                </div>
                <div>
                    <strong>Type:</strong><br>
                    ${capitalize(device.device_type)}
                </div>
                <div>
                    <strong>Status:</strong><br>
                    <span class="status-badge ${device.status}">${device.status}</span>
                </div>
                <div>
                    <strong>Current Latency:</strong><br>
                    ${responseTime}
                </div>
                <div>
                    <strong>Last Seen:</strong><br>
                    ${lastSeen}
                </div>
            </div>
            
            ${statsHTML}
            ${historyHTML}
            
            <div class="form-actions" style="margin-top: 24px;">
                <button class="btn btn-danger" onclick="removeDevice('${device.ip_address}')">
                    Remove Device
                </button>
                <button class="btn btn-secondary" onclick="closeDeviceModal()">
                    Close
                </button>
            </div>
        </div>
    `;
}

// Add device
async function addDevice() {
    try {
        const form = document.getElementById('addDeviceForm');
        const formData = new FormData(form);
        const data = Object.fromEntries(formData);
        
        const response = await fetch(`${API_BASE}/devices`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast('Device added successfully', 'success');
            closeAddDeviceModal();
            form.reset();
            loadDashboard();
        } else {
            showToast(result.error || 'Failed to add device', 'error');
        }
    } catch (error) {
        console.error('Error adding device:', error);
        showToast('Failed to add device', 'error');
    }
}

// Remove device
async function removeDevice(ipAddress) {
    if (!confirm('Are you sure you want to remove this device?')) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/devices/${ipAddress}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast('Device removed successfully', 'success');
            closeDeviceModal();
            loadDashboard();
        } else {
            showToast(result.error || 'Failed to remove device', 'error');
        }
    } catch (error) {
        console.error('Error removing device:', error);
        showToast('Failed to remove device', 'error');
    }
}

// Modal functions
function openAddDeviceModal() {
    document.getElementById('addDeviceModal').classList.add('active');
}

function closeAddDeviceModal() {
    document.getElementById('addDeviceModal').classList.remove('active');
    document.getElementById('addDeviceForm').reset();
}

function closeDeviceModal() {
    document.getElementById('deviceModal').classList.remove('active');
}

// Close modals when clicking outside
window.onclick = function(event) {
    if (event.target.classList.contains('modal')) {
        event.target.classList.remove('active');
    }
}

// Toast notification
function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast ${type} show`;
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

// Auto refresh
function startAutoRefresh() {
    // Refresh every 30 seconds
    refreshInterval = setInterval(() => {
        loadDashboard();
    }, 30000);
}

function updateLastUpdated() {
    const now = new Date();
    document.getElementById('lastUpdated').textContent = now.toLocaleTimeString();
}

// Utility functions
function formatRelativeTime(date) {
    const now = new Date();
    const diff = now - date;
    const seconds = Math.floor(diff / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);
    
    if (seconds < 60) return 'Just now';
    if (minutes < 60) return `${minutes}m ago`;
    if (hours < 24) return `${hours}h ago`;
    return `${days}d ago`;
}

function capitalize(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}