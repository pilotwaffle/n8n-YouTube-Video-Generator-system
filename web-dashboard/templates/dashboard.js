// YouTube Video Generator Dashboard JavaScript

// Global state
let socket = null;
let charts = {};
let refreshInterval = null;
let currentData = {
    topics: [],
    workers: [],
    videos: [],
    analytics: {},
    costs: {}
};

// Initialize dashboard
document.addEventListener('DOMContentLoaded', function() {
    initializeDashboard();
});

function initializeDashboard() {
    // Initialize Socket.IO
    initializeSocket();

    // Load initial data
    loadInitialData();

    // Setup event listeners
    setupEventListeners();

    // Start auto-refresh
    startAutoRefresh();

    // Initialize charts
    initializeCharts();

    console.log('Dashboard initialized');
}

// Socket.IO connection
function initializeSocket() {
    socket = io();

    socket.on('connect', function() {
        console.log('Connected to server');
        updateConnectionStatus(true);
        socket.emit('subscribe_updates');
    });

    socket.on('disconnect', function() {
        console.log('Disconnected from server');
        updateConnectionStatus(false);
    });

    socket.on('status', function(data) {
        console.log('Status update:', data);
        showToast('info', 'System Status', data.message);
    });

    socket.on('status_update', function(data) {
        console.log('Real-time status update:', data);
        updateRealTimeData(data);
    });
}

// Update connection status indicator
function updateConnectionStatus(connected) {
    const statusElement = document.getElementById('connectionStatus');
    const icon = statusElement.querySelector('i');
    const text = statusElement.querySelector('span');

    if (connected) {
        icon.className = 'fas fa-circle';
        icon.style.color = '#34A853';
        text.textContent = 'Connected';
    } else {
        icon.className = 'fas fa-circle';
        icon.style.color = '#EA4335';
        text.textContent = 'Disconnected';
    }
}

// Load initial data
async function loadInitialData() {
    try {
        showLoading(true);

        // Load system status
        await loadSystemStatus();

        // Load topics
        await loadTopics();

        // Load worker status
        await loadWorkerStatus();

        // Load recent videos
        await loadRecentVideos();

        // Load analytics
        await loadAnalytics();

        // Load cost data
        await loadCostData();

    } catch (error) {
        console.error('Error loading initial data:', error);
        showToast('error', 'Error', 'Failed to load dashboard data');
    } finally {
        showLoading(false);
    }
}

// Load system status
async function loadSystemStatus() {
    try {
        const response = await fetch('/api/status');
        const data = await response.json();

        updateSystemStatus(data);
        currentData.systemStatus = data;

    } catch (error) {
        console.error('Error loading system status:', error);
    }
}

// Update system status in UI
function updateSystemStatus(data) {
    // Update system status indicator
    const systemStatus = document.getElementById('systemStatus');
    const icon = systemStatus.querySelector('i');
    const text = systemStatus.querySelector('span');

    if (data.system === 'running') {
        icon.className = 'fas fa-circle status-running';
        text.textContent = 'Running';
    } else {
        icon.className = 'fas fa-circle status-stopped';
        text.textContent = 'Stopped';
    }

    // Update queue status
    const queueStats = data.components?.queue_manager || {};
    const queueStatus = document.getElementById('queueStatus');
    queueStatus.textContent = `${queueStats.total_topics || 0} topics`;

    // Update workers status
    const workerStats = data.components?.parallel_processor || {};
    const workersStatus = document.getElementById('workersStatus');
    workersStatus.textContent = `${workerStats.busy_workers || 0}/${5} active`;

    // Update uptime
    const uptime = workerStats.uptime_seconds || 0;
    const hours = Math.floor(uptime / 3600);
    const minutes = Math.floor((uptime % 3600) / 60);
    document.getElementById('uptimeStatus').textContent = `${hours}h ${minutes}m`;

    // Update today's progress
    updateTodayProgress(workerStats);
}

// Update today's progress
function updateTodayProgress(workerStats) {
    document.getElementById('completedToday').textContent = workerStats.successful || 0;
    document.getElementById('processingToday').textContent = workerStats.busy_workers || 0;
    document.getElementById('failedToday').textContent = workerStats.failed || 0;
}

// Load topics
async function loadTopics() {
    try {
        const statusFilter = document.getElementById('queueFilter').value;
        let url = '/api/topics';
        if (statusFilter) {
            url += `?status=${statusFilter}`;
        }

        const response = await fetch(url);
        const data = await response.json();

        updateTopicsList(data.topics);
        currentData.topics = data.topics;

    } catch (error) {
        console.error('Error loading topics:', error);
    }
}

// Update topics list in UI
function updateTopicsList(topics) {
    const queueList = document.getElementById('queueList');

    if (!topics || topics.length === 0) {
        queueList.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-inbox"></i>
                <p>No topics found</p>
            </div>
        `;
        return;
    }

    queueList.innerHTML = topics.map(topic => `
        <div class="queue-item" data-topic-id="${topic.id}">
            <div class="queue-status ${topic.status}"></div>
            <div class="queue-content">
                <div class="queue-title">${escapeHtml(topic.title)}</div>
                <div class="queue-meta">
                    Created: ${formatDate(topic.created_at)} •
                    ${topic.estimated_duration ? Math.floor(topic.estimated_duration / 60) + 'min' : ''}
                </div>
            </div>
            <div class="queue-actions">
                <span class="queue-priority priority-${getPriorityClass(topic.priority)}">
                    ${getPriorityText(topic.priority)}
                </span>
                <button class="btn btn-sm btn-secondary" onclick="viewTopicDetails('${topic.id}')">
                    <i class="fas fa-eye"></i>
                </button>
            </div>
        </div>
    `).join('');
}

// Get priority class
function getPriorityClass(priority) {
    if (priority >= 8) return 'urgent';
    if (priority >= 5) return 'high';
    if (priority >= 3) return 'normal';
    return 'low';
}

// Get priority text
function getPriorityText(priority) {
    if (priority >= 8) return 'Urgent';
    if (priority >= 5) return 'High';
    if (priority >= 3) return 'Normal';
    return 'Low';
}

// Load worker status
async function loadWorkerStatus() {
    try {
        const response = await fetch('/api/workers/status');
        const data = await response.json();

        updateWorkersGrid(data.workers);
        currentData.workers = data.workers;

        // Update active workers count
        document.getElementById('activeWorkers').textContent =
            data.workers.filter(w => w.status === 'busy').length;

    } catch (error) {
        console.error('Error loading worker status:', error);
    }
}

// Update workers grid in UI
function updateWorkersGrid(workers) {
    const workersGrid = document.getElementById('workersGrid');

    if (!workers || workers.length === 0) {
        workersGrid.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-server"></i>
                <p>No workers available</p>
            </div>
        `;
        return;
    }

    workersGrid.innerHTML = workers.map(worker => `
        <div class="worker-card">
            <div class="worker-header">
                <span class="worker-id">${worker.id}</span>
                <span class="worker-status ${worker.status}">${worker.status}</span>
            </div>
            <div class="worker-metrics">
                <div class="worker-metric">
                    <span>CPU:</span>
                    <span>${worker.cpu_usage.toFixed(1)}%</span>
                </div>
                <div class="worker-metric">
                    <span>Memory:</span>
                    <span>${worker.memory_usage.toFixed(1)}%</span>
                </div>
                <div class="worker-metric">
                    <span>Tasks:</span>
                    <span>${worker.tasks_completed}</span>
                </div>
                <div class="worker-metric">
                    <span>Errors:</span>
                    <span>${worker.error_count}</span>
                </div>
            </div>
        </div>
    `).join('');
}

// Load recent videos
async function loadRecentVideos() {
    try {
        // This would need to be implemented - getting recent videos from analytics
        const response = await fetch('/api/analytics/top-videos?limit=6');
        const data = await response.json();

        updateVideosGrid(data.videos || []);
        currentData.videos = data.videos || [];

    } catch (error) {
        console.error('Error loading recent videos:', error);
        // Show placeholder videos for demo
        updateVideosGrid([]);
    }
}

// Update videos grid in UI
function updateVideosGrid(videos) {
    const videosGrid = document.getElementById('videosGrid');

    if (!videos || videos.length === 0) {
        videosGrid.innerHTML = `
            <div class="empty-state">
                <i class="fab fa-youtube"></i>
                <p>No videos found</p>
            </div>
        `;
        return;
    }

    videosGrid.innerHTML = videos.map(video => `
        <div class="video-card">
            <div class="video-thumbnail">
                <i class="fab fa-youtube"></i>
                <div class="video-duration">12:34</div>
            </div>
            <div class="video-info">
                <div class="video-title">${escapeHtml(video.title || 'Untitled Video')}</div>
                <div class="video-stats">
                    <div class="video-stat">
                        <i class="fas fa-eye"></i>
                        <span>${formatNumber(video.total_value || 0)}</span>
                    </div>
                    <div class="video-stat">
                        <i class="fas fa-heart"></i>
                        <span>${formatNumber(0)}</span>
                    </div>
                </div>
            </div>
        </div>
    `).join('');
}

// Load analytics
async function loadAnalytics() {
    try {
        const period = document.getElementById('analyticsPeriod').value;
        const response = await fetch(`/api/analytics/channel?days=${period}`);
        const data = await response.json();

        updateAnalyticsDisplay(data);
        currentData.analytics = data;

        // Load top videos
        const topVideosResponse = await fetch(`/api/analytics/top-videos?days=${period}&limit=5`);
        const topVideosData = await topVideosResponse.json();
        updateTopVideosChart(topVideosData.videos || []);

    } catch (error) {
        console.error('Error loading analytics:', error);
    }
}

// Update analytics display
function updateAnalyticsDisplay(data) {
    document.getElementById('totalViews').textContent = formatNumber(data.total_views || 0);

    const watchTimeHours = Math.floor((data.total_watch_time_minutes || 0) / 60);
    document.getElementById('watchTime').textContent = `${watchTimeHours}h`;

    document.getElementById('subscriberGrowth').textContent = `+${data.subscribers_gained || 0}`;

    // Update views chart with trend data
    if (data.views_trend) {
        updateViewsChart(data.views_trend);
    }
}

// Load cost data
async function loadCostData() {
    try {
        const response = await fetch('/api/cost/current');
        const data = await response.json();

        updateCostDisplay(data);
        currentData.costs = data;

    } catch (error) {
        console.error('Error loading cost data:', error);
    }
}

// Update cost display
function updateCostDisplay(data) {
    document.getElementById('todayCost').textContent = `$${(data.today_cost || 0).toFixed(2)}`;
    document.getElementById('weeklyCost').textContent = `$${(data.weekly_cost || 0).toFixed(2)}`;
    document.getElementById('monthlyCost').textContent = `$${(data.monthly_cost || 0).toFixed(2)}`;

    // Show budget warning if applicable
    const budgetWarning = document.getElementById('budgetWarning');
    if (data.budget_percentage > 80) {
        budgetWarning.style.display = 'flex';
        budgetWarning.querySelector('span').textContent =
            `Budget warning: ${data.budget_percentage.toFixed(0)}% used`;
    } else {
        budgetWarning.style.display = 'none';
    }
}

// Initialize charts
function initializeCharts() {
    // Views trend chart
    const viewsCtx = document.getElementById('viewsChart').getContext('2d');
    charts.views = new Chart(viewsCtx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Views',
                data: [],
                borderColor: '#4285F4',
                backgroundColor: 'rgba(66, 133, 244, 0.1)',
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: {
                        color: '#333333'
                    },
                    ticks: {
                        color: '#AAAAAA'
                    }
                },
                x: {
                    grid: {
                        color: '#333333'
                    },
                    ticks: {
                        color: '#AAAAAA'
                    }
                }
            }
        }
    });

    // Top videos chart
    const topVideosCtx = document.getElementById('topVideosChart').getContext('2d');
    charts.topVideos = new Chart(topVideosCtx, {
        type: 'doughnut',
        data: {
            labels: [],
            datasets: [{
                data: [],
                backgroundColor: [
                    '#FF0000',
                    '#4285F4',
                    '#34A853',
                    '#FBBC04',
                    '#EA4335'
                ]
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: '#AAAAAA',
                        padding: 10,
                        font: {
                            size: 11
                        }
                    }
                }
            }
        }
    });
}

// Update views chart
function updateViewsChart(trendData) {
    if (!charts.views || !trendData) return;

    charts.views.data.labels = trendData.map(item => item.date);
    charts.views.data.datasets[0].data = trendData.map(item => item.views);
    charts.views.update();
}

// Update top videos chart
function updateTopVideosChart(topVideos) {
    if (!charts.topVideos || !topVideos) return;

    charts.topVideos.data.labels = topVideos.map(video =>
        video.title.substring(0, 20) + (video.title.length > 20 ? '...' : '')
    );
    charts.topVideos.data.datasets[0].data = topVideos.map(video => video.total_value);
    charts.topVideos.update();
}

// Setup event listeners
function setupEventListeners() {
    // Refresh button
    document.getElementById('refreshBtn').addEventListener('click', function() {
        loadInitialData();
    });

    // Queue filter
    document.getElementById('queueFilter').addEventListener('change', function() {
        loadTopics();
    });

    // Analytics period
    document.getElementById('analyticsPeriod').addEventListener('change', function() {
        loadAnalytics();
    });

    // Batch controls
    document.getElementById('startBatchBtn').addEventListener('click', function() {
        startBatchProcessing();
    });

    document.getElementById('pauseBatchBtn').addEventListener('click', function() {
        pauseBatchProcessing();
    });

    // Add topic button
    document.getElementById('addTopicBtn').addEventListener('click', function() {
        showAddTopicModal();
    });

    // Import topics button
    document.getElementById('importTopicsBtn').addEventListener('click', function() {
        showImportTopicsModal();
    });

    // Add topic form
    document.getElementById('saveTopic').addEventListener('click', function() {
        saveTopic();
    });

    // Modal controls
    setupModalControls();

    // Import controls
    setupImportControls();
}

// Setup modal controls
function setupModalControls() {
    // Close modal buttons
    document.querySelectorAll('.modal-close').forEach(button => {
        button.addEventListener('click', function() {
            closeModal(this.closest('.modal'));
        });
    });

    // Cancel buttons
    document.querySelectorAll('[id^="cancel"]').forEach(button => {
        button.addEventListener('click', function() {
            closeModal(this.closest('.modal'));
        });
    });

    // Overlay click
    document.getElementById('modalOverlay').addEventListener('click', function() {
        closeModal(document.querySelector('.modal.active'));
    });
}

// Setup import controls
function setupImportControls() {
    // Import type buttons
    document.getElementById('importFromCSV').addEventListener('click', function() {
        showFileUpload('csv');
    });

    document.getElementById('importFromJSON').addEventListener('click', function() {
        showFileUpload('json');
    });

    document.getElementById('importFromGoogleSheets').addEventListener('click', function() {
        importFromGoogleSheets();
    });

    // File input
    document.getElementById('importFile').addEventListener('change', function() {
        handleFileSelect(this.files[0]);
    });
}

// Show add topic modal
function showAddTopicModal() {
    const modal = document.getElementById('addTopicModal');
    showModal(modal);

    // Reset form
    document.getElementById('addTopicForm').reset();
}

// Show import topics modal
function showImportTopicsModal() {
    const modal = document.getElementById('importTopicsModal');
    showModal(modal);
}

// Show modal
function showModal(modal) {
    const overlay = document.getElementById('modalOverlay');
    overlay.classList.add('active');
    modal.classList.add('active');
}

// Close modal
function closeModal(modal) {
    const overlay = document.getElementById('modalOverlay');
    overlay.classList.remove('active');
    modal.classList.remove('active');
}

// Save topic
async function saveTopic() {
    const form = document.getElementById('addTopicForm');
    const formData = new FormData(form);

    const topicData = {
        title: formData.get('title'),
        description: formData.get('description'),
        keywords: formData.get('keywords'),
        priority: parseInt(formData.get('priority')),
        estimated_duration: parseInt(formData.get('estimated_duration')),
        cost_estimate: parseInt(formData.get('cost_estimate'))
    };

    try {
        const response = await fetch('/api/topics', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(topicData)
        });

        const result = await response.json();

        if (response.ok) {
            showToast('success', 'Success', 'Topic added successfully');
            closeModal(document.getElementById('addTopicModal'));
            loadTopics(); // Refresh topics list
        } else {
            showToast('error', 'Error', result.error || 'Failed to add topic');
        }

    } catch (error) {
        console.error('Error saving topic:', error);
        showToast('error', 'Error', 'Failed to save topic');
    }
}

// View topic details
function viewTopicDetails(topicId) {
    const topic = currentData.topics.find(t => t.id === topicId);
    if (!topic) return;

    const modal = document.getElementById('topicDetailsModal');
    const content = document.getElementById('topicDetailsContent');

    content.innerHTML = `
        <div class="topic-details">
            <div class="detail-section">
                <h4>Basic Information</h4>
                <div class="detail-row">
                    <label>Title:</label>
                    <span>${escapeHtml(topic.title)}</span>
                </div>
                <div class="detail-row">
                    <label>Description:</label>
                    <span>${escapeHtml(topic.description || 'No description')}</span>
                </div>
                <div class="detail-row">
                    <label>Keywords:</label>
                    <span>${escapeHtml(topic.keywords || 'No keywords')}</span>
                </div>
                <div class="detail-row">
                    <label>Priority:</label>
                    <span class="queue-priority priority-${getPriorityClass(topic.priority)}">
                        ${getPriorityText(topic.priority)}
                    </span>
                </div>
                <div class="detail-row">
                    <label>Status:</label>
                    <span class="queue-status ${topic.status}"></span>
                    <span>${topic.status}</span>
                </div>
            </div>

            <div class="detail-section">
                <h4>Technical Details</h4>
                <div class="detail-row">
                    <label>Estimated Duration:</label>
                    <span>${Math.floor(topic.estimated_duration / 60)} minutes</span>
                </div>
                <div class="detail-row">
                    <label>Cost Estimate:</label>
                    <span>$${(topic.cost_estimate / 100).toFixed(2)}</span>
                </div>
                <div class="detail-row">
                    <label>Created:</label>
                    <span>${formatDate(topic.created_at)}</span>
                </div>
                <div class="detail-row">
                    <label>Last Updated:</label>
                    <span>${formatDate(topic.updated_at)}</span>
                </div>
            </div>

            ${topic.error_message ? `
            <div class="detail-section">
                <h4>Error Information</h4>
                <div class="error-message">
                    ${escapeHtml(topic.error_message)}
                </div>
            </div>
            ` : ''}
        </div>
    `;

    showModal(modal);
}

// Start batch processing
async function startBatchProcessing() {
    try {
        const response = await fetch('/api/batch/start', {
            method: 'POST'
        });

        const result = await response.json();

        if (response.ok) {
            showToast('success', 'Success', 'Batch processing started');
            loadSystemStatus(); // Refresh status
        } else {
            showToast('error', 'Error', result.error || 'Failed to start batch processing');
        }

    } catch (error) {
        console.error('Error starting batch processing:', error);
        showToast('error', 'Error', 'Failed to start batch processing');
    }
}

// Pause batch processing
async function pauseBatchProcessing() {
    try {
        const response = await fetch('/api/batch/stop', {
            method: 'POST'
        });

        const result = await response.json();

        if (response.ok) {
            showToast('success', 'Success', 'Batch processing stopped');
            loadSystemStatus(); // Refresh status
        } else {
            showToast('error', 'Error', result.error || 'Failed to stop batch processing');
        }

    } catch (error) {
        console.error('Error stopping batch processing:', error);
        showToast('error', 'Error', 'Failed to stop batch processing');
    }
}

// Show file upload section
function showFileUpload(type) {
    const fileInput = document.getElementById('importFile');
    const uploadSection = document.getElementById('fileUploadSection');
    const confirmBtn = document.getElementById('confirmImport');

    fileInput.accept = type === 'csv' ? '.csv' : '.json';
    uploadSection.style.display = 'block';
    confirmBtn.disabled = true;
}

// Handle file selection
function handleFileSelect(file) {
    if (!file) return;

    const preview = document.getElementById('uploadPreview');
    const confirmBtn = document.getElementById('confirmImport');

    preview.innerHTML = `
        <p><strong>Selected file:</strong> ${escapeHtml(file.name)}</p>
        <p><strong>Size:</strong> ${formatFileSize(file.size)}</p>
        <p><strong>Type:</strong> ${file.type}</p>
    `;

    confirmBtn.disabled = false;
}

// Import from Google Sheets
async function importFromGoogleSheets() {
    try {
        // This would need to be implemented
        showToast('info', 'Coming Soon', 'Google Sheets import will be available soon');

    } catch (error) {
        console.error('Error importing from Google Sheets:', error);
        showToast('error', 'Error', 'Failed to import from Google Sheets');
    }
}

// Update real-time data
function updateRealTimeData(data) {
    if (data.parallel_processor) {
        updateSystemStatus({ components: { parallel_processor: data.parallel_processor } });
    }

    if (data.queue_manager) {
        const queueStatus = document.getElementById('queueStatus');
        queueStatus.textContent = `${data.queue_manager.total_topics} topics`;
    }
}

// Start auto-refresh
function startAutoRefresh() {
    refreshInterval = setInterval(() => {
        loadSystemStatus();
        loadWorkerStatus();
        loadCostData();
    }, 30000); // Refresh every 30 seconds
}

// Show loading overlay
function showLoading(show) {
    const overlay = document.getElementById('loadingOverlay');
    if (show) {
        overlay.classList.add('active');
    } else {
        overlay.classList.remove('active');
    }
}

// Show toast notification
function showToast(type, title, message) {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    const iconMap = {
        'success': 'fas fa-check-circle',
        'error': 'fas fa-exclamation-circle',
        'warning': 'fas fa-exclamation-triangle',
        'info': 'fas fa-info-circle'
    };

    toast.innerHTML = `
        <div class="toast-icon">
            <i class="${iconMap[type] || iconMap.info}"></i>
        </div>
        <div class="toast-content">
            <div class="toast-title">${escapeHtml(title)}</div>
            <div class="toast-message">${escapeHtml(message)}</div>
        </div>
    `;

    container.appendChild(toast);

    // Auto remove after 5 seconds
    setTimeout(() => {
        if (toast.parentNode) {
            toast.parentNode.removeChild(toast);
        }
    }, 5000);
}

// Utility functions
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatDate(dateString) {
    if (!dateString) return 'N/A';
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
}

function formatNumber(num) {
    if (num >= 1000000) {
        return (num / 1000000).toFixed(1) + 'M';
    } else if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'K';
    }
    return num.toString();
}

function formatFileSize(bytes) {
    if (bytes >= 1048576) {
        return (bytes / 1048576).toFixed(1) + ' MB';
    } else if (bytes >= 1024) {
        return (bytes / 1024).toFixed(1) + ' KB';
    }
    return bytes + ' bytes';
}

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
    }

    if (socket) {
        socket.disconnect();
    }
});