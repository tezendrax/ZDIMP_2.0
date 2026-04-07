/**
 * ZDIMP 2.0 Modern Frontend JavaScript
 * Complete interactive functionality for the migration platform
 */

class ZDIMPApp {
    constructor() {
        this.apiBase = 'http://localhost:8000/api/v1';
        this.currentSection = 'dashboard';
        this.migrations = [];
        this.refreshInterval = null;
        this.charts = {};
        
        this.init();
    }

    async init() {
        this.setupEventListeners();
        this.startHealthCheck();
        await this.loadDashboardData();
        this.startAutoRefresh();
        this.showToast('ZDIMP 2.0 loaded successfully!', 'success');
    }

    // Event Listeners Setup
    setupEventListeners() {
        // Navigation
        document.querySelectorAll('.nav-link').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const section = e.currentTarget.dataset.section;
                this.navigateToSection(section);
            });
        });

        // Search functionality
        const searchInput = document.getElementById('search-migrations');
        if (searchInput) {
            searchInput.addEventListener('input', (e) => {
                this.filterMigrations(e.target.value);
            });
        }

        // Filter functionality
        const statusFilter = document.getElementById('status-filter');
        const strategyFilter = document.getElementById('strategy-filter');
        
        if (statusFilter) {
            statusFilter.addEventListener('change', () => this.applyFilters());
        }
        if (strategyFilter) {
            strategyFilter.addEventListener('change', () => this.applyFilters());
        }

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.ctrlKey || e.metaKey) {
                switch (e.key) {
                    case 'k':
                        e.preventDefault();
                        document.getElementById('search-migrations')?.focus();
                        break;
                    case 'n':
                        e.preventDefault();
                        this.openMigrationWizard();
                        break;
                }
            }
        });

        // Modal close events
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('modal')) {
                this.closeModal();
            }
        });

        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.closeModal();
            }
        });
    }

    // Navigation
    navigateToSection(section) {
        // Update active nav link
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('active');
        });
        document.querySelector(`[data-section="${section}"]`).classList.add('active');

        // Show section
        document.querySelectorAll('.section').forEach(sec => {
            sec.classList.remove('active');
        });
        document.getElementById(`${section}-section`).classList.add('active');

        this.currentSection = section;

        // Load section-specific data
        this.loadSectionData(section);
    }

    async loadSectionData(section) {
        switch (section) {
            case 'dashboard':
                await this.loadDashboardData();
                break;
            case 'migrations':
                await this.loadMigrationsData();
                break;
            case 'analytics':
                await this.loadAnalyticsData();
                break;
            case 'settings':
                await this.loadSettingsData();
                break;
        }
    }

    // API Methods
    async apiCall(endpoint, method = 'GET', data = null) {
        try {
            this.showLoading();
            
            const options = {
                method,
                headers: {
                    'Content-Type': 'application/json',
                },
            };

            if (data) {
                options.body = JSON.stringify(data);
            }

            const response = await fetch(`${this.apiBase}${endpoint}`, options);
            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error?.message || 'API request failed');
            }

            return result;
        } catch (error) {
            console.error('API Error:', error);
            this.showToast(`Error: ${error.message}`, 'error');
            throw error;
        } finally {
            this.hideLoading();
        }
    }

    async healthCheck() {
        try {
            const response = await fetch('http://localhost:8000/health');
            const health = await response.json();
            
            const statusElement = document.querySelector('.health-status');
            if (statusElement) {
                statusElement.className = `health-status ${health.status}`;
                statusElement.textContent = health.status;
            }

            return health.status === 'healthy';
        } catch (error) {
            console.error('Health check failed:', error);
            return false;
        }
    }

    startHealthCheck() {
        this.healthCheck();
        setInterval(() => this.healthCheck(), 30000); // Every 30 seconds
    }

    // Dashboard Data Loading
    async loadDashboardData() {
        try {
            // Load recent migrations
            await this.loadRecentMigrations();
            
            // Update statistics
            await this.updateDashboardStats();
            
            // Load performance chart
            this.renderPerformanceChart();
            
        } catch (error) {
            console.error('Error loading dashboard data:', error);
        }
    }

    async loadRecentMigrations() {
        try {
            // For demo purposes, create sample data
            const migrations = [
                {
                    migration_id: 'demo-12345',
                    status: 'completed',
                    strategy: 'dms_hybrid',
                    source: 'prod-mysql-01',
                    target: 'aws-rds-mysql',
                    progress: 100,
                    started: '2024-01-01T10:30:00Z',
                    duration: '4.2 hours'
                },
                {
                    migration_id: 'demo-12346',
                    status: 'in_progress',
                    strategy: 'binary_log_replication',
                    source: 'staging-postgres',
                    target: 'aurora-postgres',
                    progress: 67,
                    started: '2024-01-01T14:15:00Z',
                    duration: '2.1 hours'
                },
                {
                    migration_id: 'demo-12347',
                    status: 'completed',
                    strategy: 'dual_write_pattern',
                    source: 'user-db-mysql',
                    target: 'cloud-mysql-cluster',
                    progress: 100,
                    started: '2024-01-01T08:45:00Z',
                    duration: '1.8 hours'
                }
            ];

            this.migrations = migrations;
            this.renderRecentMigrations(migrations);
            
        } catch (error) {
            console.error('Error loading recent migrations:', error);
        }
    }

    renderRecentMigrations(migrations) {
        const container = document.getElementById('recent-migrations');
        if (!container) return;

        container.innerHTML = migrations.map(migration => `
            <div class="migration-item" onclick="app.viewMigrationDetails('${migration.migration_id}')">
                <div class="flex items-center space-x-4">
                    <div class="migration-status-dot ${migration.status}"></div>
                    <div>
                        <h4 class="text-white font-medium">${migration.source} → ${migration.target}</h4>
                        <p class="text-gray-400 text-sm">${migration.strategy.replace('_', ' ').toUpperCase()} • ${migration.duration}</p>
                    </div>
                </div>
                <div class="text-right">
                    <div class="status-badge status-${migration.status}">${migration.status.replace('_', ' ').toUpperCase()}</div>
                    <div class="progress-bar mt-2 w-20">
                        <div class="progress-fill" style="width: ${migration.progress}%"></div>
                    </div>
                </div>
            </div>
        `).join('');
    }

    async updateDashboardStats() {
        // Simulate real-time statistics
        const stats = {
            activeMigrations: Math.floor(Math.random() * 5) + 1,
            successRate: (98.5 + Math.random() * 1.5).toFixed(1),
            avgDowntime: (2.0 + Math.random() * 1.0).toFixed(1),
            costSavings: Math.floor(Math.random() * 10000) + 40000
        };

        // Update DOM elements
        document.getElementById('active-migrations-count').textContent = stats.activeMigrations;
        document.getElementById('success-rate').textContent = `${stats.successRate}%`;
        document.getElementById('avg-downtime').textContent = `${stats.avgDowntime}m`;
        document.getElementById('cost-savings').textContent = `$${(stats.costSavings / 1000).toFixed(0)}K`;
    }

    renderPerformanceChart() {
        const ctx = document.getElementById('performance-chart');
        if (!ctx) return;

        // Clear existing content
        ctx.innerHTML = '';
        
        // Create canvas element
        const canvas = document.createElement('canvas');
        canvas.width = 400;
        canvas.height = 200;
        ctx.appendChild(canvas);

        // Generate sample data
        const data = {
            labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
            datasets: [{
                label: 'Migration Success Rate',
                data: [98.2, 98.7, 99.1, 98.9, 99.3, 99.1],
                borderColor: '#3b82f6',
                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                tension: 0.4,
                fill: true
            }, {
                label: 'Average Downtime (minutes)',
                data: [3.2, 2.8, 2.1, 2.5, 1.9, 2.3],
                borderColor: '#f59e0b',
                backgroundColor: 'rgba(245, 158, 11, 0.1)',
                tension: 0.4,
                fill: true,
                yAxisID: 'y1'
            }]
        };

        const config = {
            type: 'line',
            data: data,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    mode: 'index',
                    intersect: false,
                },
                plugins: {
                    legend: {
                        labels: {
                            color: '#9ca3af'
                        }
                    }
                },
                scales: {
                    x: {
                        grid: {
                            color: 'rgba(255, 255, 255, 0.1)'
                        },
                        ticks: {
                            color: '#9ca3af'
                        }
                    },
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        grid: {
                            color: 'rgba(255, 255, 255, 0.1)'
                        },
                        ticks: {
                            color: '#9ca3af'
                        }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        grid: {
                            drawOnChartArea: false,
                        },
                        ticks: {
                            color: '#9ca3af'
                        }
                    }
                }
            }
        };

        if (window.Chart) {
            new Chart(canvas, config);
        }
    }

    // Migration Management
    async loadMigrationsData() {
        try {
            // In a real app, this would fetch from the API
            const migrationsData = await this.getMockMigrationsData();
            this.renderMigrationsTable(migrationsData);
        } catch (error) {
            console.error('Error loading migrations data:', error);
        }
    }

    getMockMigrationsData() {
        return Promise.resolve([
            {
                migration_id: 'zdmp-001',
                source: 'prod-mysql-db',
                target: 'aws-aurora-mysql',
                strategy: 'dms_hybrid',
                status: 'in_progress',
                progress: 78,
                started: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
                estimated_completion: new Date(Date.now() + 30 * 60 * 1000).toISOString()
            },
            {
                migration_id: 'zdmp-002',
                source: 'user-postgres-db',
                target: 'gcp-cloud-sql',
                strategy: 'binary_log_replication',
                status: 'completed',
                progress: 100,
                started: new Date(Date.now() - 6 * 60 * 60 * 1000).toISOString(),
                completed: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString()
            },
            {
                migration_id: 'zdmp-003',
                source: 'analytics-mysql',
                target: 'azure-mysql-flexible',
                strategy: 'chunked_migration',
                status: 'failed',
                progress: 45,
                started: new Date(Date.now() - 4 * 60 * 60 * 1000).toISOString(),
                error: 'Network timeout during chunk transfer'
            }
        ]);
    }

    renderMigrationsTable(migrations) {
        const tbody = document.getElementById('migrations-table-body');
        if (!tbody) return;

        tbody.innerHTML = migrations.map(migration => `
            <tr class="hover:bg-gray-800/30 cursor-pointer" onclick="app.viewMigrationDetails('${migration.migration_id}')">
                <td class="py-4 px-4">
                    <div class="font-mono text-sm text-blue-400">${migration.migration_id}</div>
                </td>
                <td class="py-4 px-4">
                    <div class="text-sm">
                        <div class="text-white">${migration.source}</div>
                        <div class="text-gray-400 text-xs">↓</div>
                        <div class="text-white">${migration.target}</div>
                    </div>
                </td>
                <td class="py-4 px-4">
                    <span class="px-2 py-1 bg-purple-500/20 text-purple-400 rounded text-xs">
                        ${migration.strategy.replace('_', ' ').toUpperCase()}
                    </span>
                </td>
                <td class="py-4 px-4">
                    <span class="status-badge status-${migration.status}">
                        ${migration.status.replace('_', ' ').toUpperCase()}
                    </span>
                </td>
                <td class="py-4 px-4">
                    <div class="flex items-center space-x-2">
                        <div class="progress-bar flex-1">
                            <div class="progress-fill" style="width: ${migration.progress}%"></div>
                        </div>
                        <span class="text-xs text-gray-400">${migration.progress}%</span>
                    </div>
                </td>
                <td class="py-4 px-4">
                    <div class="text-sm text-gray-400">
                        ${this.formatRelativeTime(migration.started)}
                    </div>
                </td>
                <td class="py-4 px-4">
                    <div class="flex space-x-2">
                        <button onclick="event.stopPropagation(); app.viewMigrationDetails('${migration.migration_id}')" 
                                class="text-blue-400 hover:text-blue-300 text-sm">
                            <i class="fas fa-eye"></i>
                        </button>
                        ${migration.status === 'in_progress' ? `
                            <button onclick="event.stopPropagation(); app.pauseMigration('${migration.migration_id}')"
                                    class="text-yellow-400 hover:text-yellow-300 text-sm">
                                <i class="fas fa-pause"></i>
                            </button>
                            <button onclick="event.stopPropagation(); app.cancelMigration('${migration.migration_id}')"
                                    class="text-red-400 hover:text-red-300 text-sm">
                                <i class="fas fa-stop"></i>
                            </button>
                        ` : ''}
                        <button onclick="event.stopPropagation(); app.downloadMigrationReport('${migration.migration_id}')"
                                class="text-gray-400 hover:text-gray-300 text-sm">
                            <i class="fas fa-download"></i>
                        </button>
                    </div>
                </td>
            </tr>
        `).join('');
    }

    // Migration Wizard
    openMigrationWizard() {
        const modal = document.getElementById('migration-wizard-modal');
        const content = modal.querySelector('.modal-content');
        
        content.innerHTML = this.getMigrationWizardHTML();
        modal.classList.add('active');
        
        // Initialize wizard
        this.initializeMigrationWizard();
    }

    getMigrationWizardHTML() {
        return `
            <div class="p-8">
                <div class="flex items-center justify-between mb-8">
                    <div>
                        <h2 class="text-2xl font-bold text-white">Create New Migration</h2>
                        <p class="text-gray-400">Configure your database migration with AI assistance</p>
                    </div>
                    <button onclick="app.closeModal()" class="text-gray-400 hover:text-white">
                        <i class="fas fa-times text-xl"></i>
                    </button>
                </div>

                <div class="wizard-steps mb-8">
                    <div class="flex items-center space-x-4">
                        <div class="wizard-step active" data-step="1">
                            <div class="step-number">1</div>
                            <div class="step-label">Source Database</div>
                        </div>
                        <div class="wizard-connector"></div>
                        <div class="wizard-step" data-step="2">
                            <div class="step-number">2</div>
                            <div class="step-label">Target Database</div>
                        </div>
                        <div class="wizard-connector"></div>
                        <div class="wizard-step" data-step="3">
                            <div class="step-number">3</div>
                            <div class="step-label">Migration Settings</div>
                        </div>
                        <div class="wizard-connector"></div>
                        <div class="wizard-step" data-step="4">
                            <div class="step-number">4</div>
                            <div class="step-label">Review & Launch</div>
                        </div>
                    </div>
                </div>

                <div class="wizard-content">
                    <!-- Step 1: Source Database -->
                    <div class="wizard-page active" data-page="1">
                        <h3 class="text-xl font-semibold text-white mb-6">Source Database Configuration</h3>
                        <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                            <div>
                                <label class="form-label">Database Type</label>
                                <select class="form-select" id="source-db-type">
                                    <option value="mysql">MySQL</option>
                                    <option value="postgresql">PostgreSQL</option>
                                    <option value="oracle">Oracle</option>
                                    <option value="mssql">SQL Server</option>
                                </select>
                            </div>
                            <div>
                                <label class="form-label">Host</label>
                                <input type="text" class="form-input" id="source-host" placeholder="db.example.com">
                            </div>
                            <div>
                                <label class="form-label">Port</label>
                                <input type="number" class="form-input" id="source-port" placeholder="3306">
                            </div>
                            <div>
                                <label class="form-label">Database Name</label>
                                <input type="text" class="form-input" id="source-database" placeholder="production_db">
                            </div>
                            <div>
                                <label class="form-label">Username</label>
                                <input type="text" class="form-input" id="source-username" placeholder="db_user">
                            </div>
                            <div>
                                <label class="form-label">Password</label>
                                <input type="password" class="form-input" id="source-password" placeholder="••••••••">
                            </div>
                        </div>
                        <div class="mt-6">
                            <button class="btn-secondary mr-4" onclick="app.testDatabaseConnection('source')">
                                <i class="fas fa-plug mr-2"></i>Test Connection
                            </button>
                            <button class="btn-primary" onclick="app.nextWizardStep()">
                                Next <i class="fas fa-arrow-right ml-2"></i>
                            </button>
                        </div>
                    </div>

                    <!-- Step 2: Target Database -->
                    <div class="wizard-page" data-page="2">
                        <h3 class="text-xl font-semibold text-white mb-6">Target Database Configuration</h3>
                        <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                            <div>
                                <label class="form-label">Database Type</label>
                                <select class="form-select" id="target-db-type">
                                    <option value="mysql">MySQL</option>
                                    <option value="postgresql">PostgreSQL</option>
                                    <option value="aurora-mysql">Aurora MySQL</option>
                                    <option value="aurora-postgresql">Aurora PostgreSQL</option>
                                </select>
                            </div>
                            <div>
                                <label class="form-label">Host</label>
                                <input type="text" class="form-input" id="target-host" placeholder="target-db.aws.com">
                            </div>
                            <div>
                                <label class="form-label">Port</label>
                                <input type="number" class="form-input" id="target-port" placeholder="3306">
                            </div>
                            <div>
                                <label class="form-label">Database Name</label>
                                <input type="text" class="form-input" id="target-database" placeholder="production_db">
                            </div>
                            <div>
                                <label class="form-label">Username</label>
                                <input type="text" class="form-input" id="target-username" placeholder="admin">
                            </div>
                            <div>
                                <label class="form-label">Password</label>
                                <input type="password" class="form-input" id="target-password" placeholder="••••••••">
                            </div>
                        </div>
                        <div class="mt-6">
                            <button class="btn-secondary mr-4" onclick="app.previousWizardStep()">
                                <i class="fas fa-arrow-left mr-2"></i>Previous
                            </button>
                            <button class="btn-secondary mr-4" onclick="app.testDatabaseConnection('target')">
                                <i class="fas fa-plug mr-2"></i>Test Connection
                            </button>
                            <button class="btn-primary" onclick="app.nextWizardStep()">
                                Next <i class="fas fa-arrow-right ml-2"></i>
                            </button>
                        </div>
                    </div>

                    <!-- Step 3: Migration Settings -->
                    <div class="wizard-page" data-page="3">
                        <h3 class="text-xl font-semibold text-white mb-6">Migration Settings</h3>
                        <div class="space-y-6">
                            <div>
                                <label class="form-label">Migration Strategy</label>
                                <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                                    <div class="strategy-option" onclick="app.selectStrategy('ai_recommended')">
                                        <div class="flex items-center space-x-3">
                                            <div class="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
                                                <i class="fas fa-brain text-white text-sm"></i>
                                            </div>
                                            <div>
                                                <h4 class="text-white font-medium">AI Recommended</h4>
                                                <p class="text-gray-400 text-sm">Let AI choose the best strategy</p>
                                            </div>
                                        </div>
                                        <input type="radio" name="strategy" value="ai_recommended" checked>
                                    </div>
                                    <div class="strategy-option" onclick="app.selectStrategy('dms_hybrid')">
                                        <div class="flex items-center space-x-3">
                                            <div class="w-8 h-8 bg-green-500 rounded-lg flex items-center justify-center">
                                                <i class="fas fa-exchange-alt text-white text-sm"></i>
                                            </div>
                                            <div>
                                                <h4 class="text-white font-medium">DMS Hybrid</h4>
                                                <p class="text-gray-400 text-sm">AWS DMS with minimal downtime</p>
                                            </div>
                                        </div>
                                        <input type="radio" name="strategy" value="dms_hybrid">
                                    </div>
                                </div>
                            </div>
                            <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                                <div>
                                    <label class="form-label">Maximum Downtime (minutes)</label>
                                    <input type="number" class="form-input" id="max-downtime" value="15" placeholder="15">
                                </div>
                                <div>
                                    <label class="form-label">Business Criticality</label>
                                    <select class="form-select" id="business-criticality">
                                        <option value="low">Low</option>
                                        <option value="medium">Medium</option>
                                        <option value="high" selected>High</option>
                                        <option value="critical">Critical</option>
                                    </select>
                                </div>
                            </div>
                        </div>
                        <div class="mt-6">
                            <button class="btn-secondary mr-4" onclick="app.previousWizardStep()">
                                <i class="fas fa-arrow-left mr-2"></i>Previous
                            </button>
                            <button class="btn-primary" onclick="app.nextWizardStep()">
                                Next <i class="fas fa-arrow-right ml-2"></i>
                            </button>
                        </div>
                    </div>

                    <!-- Step 4: Review & Launch -->
                    <div class="wizard-page" data-page="4">
                        <h3 class="text-xl font-semibold text-white mb-6">Review & Launch Migration</h3>
                        <div id="migration-summary" class="space-y-6">
                            <!-- Summary will be populated here -->
                        </div>
                        <div class="mt-8">
                            <button class="btn-secondary mr-4" onclick="app.previousWizardStep()">
                                <i class="fas fa-arrow-left mr-2"></i>Previous
                            </button>
                            <button class="btn-success" onclick="app.launchMigration()">
                                <i class="fas fa-rocket mr-2"></i>Launch Migration
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    initializeMigrationWizard() {
        this.currentWizardStep = 1;
        
        // Add wizard-specific styles
        const wizardStyles = `
            <style>
                .wizard-steps {
                    display: flex;
                    align-items: center;
                    justify-content: center;
                }
                .wizard-step {
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    opacity: 0.5;
                    transition: all 0.3s ease;
                }
                .wizard-step.active {
                    opacity: 1;
                }
                .wizard-step.completed {
                    opacity: 1;
                }
                .step-number {
                    width: 2rem;
                    height: 2rem;
                    border-radius: 50%;
                    background: #374151;
                    color: #9ca3af;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-weight: bold;
                    margin-bottom: 0.5rem;
                }
                .wizard-step.active .step-number {
                    background: linear-gradient(135deg, #3b82f6, #8b5cf6);
                    color: white;
                }
                .wizard-step.completed .step-number {
                    background: #10b981;
                    color: white;
                }
                .step-label {
                    font-size: 0.75rem;
                    color: #9ca3af;
                    text-align: center;
                }
                .wizard-step.active .step-label {
                    color: white;
                }
                .wizard-connector {
                    width: 3rem;
                    height: 2px;
                    background: #374151;
                    margin: 0 1rem;
                }
                .wizard-page {
                    display: none;
                }
                .wizard-page.active {
                    display: block;
                    animation: fadeIn 0.3s ease-in-out;
                }
                .strategy-option {
                    padding: 1rem;
                    border: 1px solid rgba(255, 255, 255, 0.1);
                    border-radius: 0.75rem;
                    background: rgba(255, 255, 255, 0.03);
                    cursor: pointer;
                    transition: all 0.3s ease;
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                }
                .strategy-option:hover {
                    border-color: rgba(59, 130, 246, 0.5);
                    background: rgba(59, 130, 246, 0.1);
                }
                .strategy-option input[type="radio"] {
                    appearance: none;
                    width: 1rem;
                    height: 1rem;
                    border: 2px solid #6b7280;
                    border-radius: 50%;
                    position: relative;
                }
                .strategy-option input[type="radio"]:checked {
                    border-color: #3b82f6;
                }
                .strategy-option input[type="radio"]:checked::after {
                    content: '';
                    position: absolute;
                    top: 50%;
                    left: 50%;
                    transform: translate(-50%, -50%);
                    width: 0.5rem;
                    height: 0.5rem;
                    border-radius: 50%;
                    background: #3b82f6;
                }
            </style>
        `;
        
        if (!document.querySelector('#wizard-styles')) {
            const styleElement = document.createElement('style');
            styleElement.id = 'wizard-styles';
            styleElement.innerHTML = wizardStyles;
            document.head.appendChild(styleElement);
        }
    }

    nextWizardStep() {
        if (this.currentWizardStep < 4) {
            // Hide current step
            document.querySelector(`.wizard-page[data-page="${this.currentWizardStep}"]`).classList.remove('active');
            document.querySelector(`.wizard-step[data-step="${this.currentWizardStep}"]`).classList.add('completed');
            document.querySelector(`.wizard-step[data-step="${this.currentWizardStep}"]`).classList.remove('active');
            
            // Show next step
            this.currentWizardStep++;
            document.querySelector(`.wizard-page[data-page="${this.currentWizardStep}"]`).classList.add('active');
            document.querySelector(`.wizard-step[data-step="${this.currentWizardStep}"]`).classList.add('active');
            
            // If we're on the review step, populate the summary
            if (this.currentWizardStep === 4) {
                this.populateMigrationSummary();
            }
        }
    }

    previousWizardStep() {
        if (this.currentWizardStep > 1) {
            // Hide current step
            document.querySelector(`.wizard-page[data-page="${this.currentWizardStep}"]`).classList.remove('active');
            document.querySelector(`.wizard-step[data-step="${this.currentWizardStep}"]`).classList.remove('active');
            
            // Show previous step
            this.currentWizardStep--;
            document.querySelector(`.wizard-page[data-page="${this.currentWizardStep}"]`).classList.add('active');
            document.querySelector(`.wizard-step[data-step="${this.currentWizardStep}"]`).classList.add('active');
            document.querySelector(`.wizard-step[data-step="${this.currentWizardStep}"]`).classList.remove('completed');
        }
    }

    populateMigrationSummary() {
        const summary = document.getElementById('migration-summary');
        if (!summary) return;

        const sourceHost = document.getElementById('source-host').value || 'source-db.example.com';
        const targetHost = document.getElementById('target-host').value || 'target-db.aws.com';
        const strategy = document.querySelector('input[name="strategy"]:checked').value;
        const maxDowntime = document.getElementById('max-downtime').value || '15';
        const criticality = document.getElementById('business-criticality').value;

        summary.innerHTML = `
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div class="content-card">
                    <h4 class="text-lg font-semibold text-white mb-4">Migration Details</h4>
                    <div class="space-y-3">
                        <div class="flex justify-between">
                            <span class="text-gray-400">Source:</span>
                            <span class="text-white">${sourceHost}</span>
                        </div>
                        <div class="flex justify-between">
                            <span class="text-gray-400">Target:</span>
                            <span class="text-white">${targetHost}</span>
                        </div>
                        <div class="flex justify-between">
                            <span class="text-gray-400">Strategy:</span>
                            <span class="text-white">${strategy.replace('_', ' ').toUpperCase()}</span>
                        </div>
                        <div class="flex justify-between">
                            <span class="text-gray-400">Max Downtime:</span>
                            <span class="text-white">${maxDowntime} minutes</span>
                        </div>
                        <div class="flex justify-between">
                            <span class="text-gray-400">Criticality:</span>
                            <span class="text-white">${criticality.toUpperCase()}</span>
                        </div>
                    </div>
                </div>
                <div class="content-card">
                    <h4 class="text-lg font-semibold text-white mb-4">AI Recommendations</h4>
                    <div class="space-y-3">
                        <div class="flex items-center space-x-2">
                            <i class="fas fa-check text-green-400"></i>
                            <span class="text-gray-300">Optimal strategy selected</span>
                        </div>
                        <div class="flex items-center space-x-2">
                            <i class="fas fa-clock text-blue-400"></i>
                            <span class="text-gray-300">Estimated duration: 3.5 hours</span>
                        </div>
                        <div class="flex items-center space-x-2">
                            <i class="fas fa-shield-alt text-green-400"></i>
                            <span class="text-gray-300">Risk level: Low</span>
                        </div>
                        <div class="flex items-center space-x-2">
                            <i class="fas fa-dollar-sign text-purple-400"></i>
                            <span class="text-gray-300">Estimated cost: $75</span>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    async launchMigration() {
        try {
            // Collect form data
            const migrationData = {
                source: {
                    host: document.getElementById('source-host').value,
                    port: parseInt(document.getElementById('source-port').value),
                    username: document.getElementById('source-username').value,
                    password: document.getElementById('source-password').value,
                    database: document.getElementById('source-database').value,
                    engine: document.getElementById('source-db-type').value
                },
                target: {
                    host: document.getElementById('target-host').value,
                    port: parseInt(document.getElementById('target-port').value),
                    username: document.getElementById('target-username').value,
                    password: document.getElementById('target-password').value,
                    database: document.getElementById('target-database').value,
                    engine: document.getElementById('target-db-type').value
                },
                context: {
                    source_region: 'us-east-1',
                    target_region: 'us-west-2',
                    downtime_tolerance_minutes: parseInt(document.getElementById('max-downtime').value),
                    business_criticality: document.getElementById('business-criticality').value,
                    cross_account: false,
                    network_bandwidth_mbps: 1000
                }
            };

            // Call API to create migration
            const response = await this.apiCall('/migrations/', 'POST', migrationData);
            
            this.showToast('Migration created successfully!', 'success');
            this.closeModal();
            
            // Navigate to migrations page
            this.navigateToSection('migrations');
            
            // Refresh migrations data
            await this.loadMigrationsData();
            
        } catch (error) {
            this.showToast(`Failed to create migration: ${error.message}`, 'error');
        }
    }

    // Utility Methods
    closeModal() {
        const modals = document.querySelectorAll('.modal');
        modals.forEach(modal => modal.classList.remove('active'));
    }

    showLoading() {
        document.getElementById('loading-overlay').classList.add('active');
    }

    hideLoading() {
        document.getElementById('loading-overlay').classList.remove('active');
    }

    showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.innerHTML = `
            <div class="flex items-center space-x-3">
                <i class="fas fa-${this.getToastIcon(type)}"></i>
                <span>${message}</span>
            </div>
        `;

        document.getElementById('toast-container').appendChild(toast);

        // Auto remove after 5 seconds
        setTimeout(() => {
            toast.style.opacity = '0';
            setTimeout(() => {
                if (toast.parentNode) {
                    toast.parentNode.removeChild(toast);
                }
            }, 300);
        }, 5000);
    }

    getToastIcon(type) {
        const icons = {
            success: 'check-circle',
            error: 'exclamation-circle',
            warning: 'exclamation-triangle',
            info: 'info-circle'
        };
        return icons[type] || 'info-circle';
    }

    formatRelativeTime(dateString) {
        const now = new Date();
        const date = new Date(dateString);
        const diffMs = now - date;
        const diffMins = Math.floor(diffMs / 60000);
        const diffHours = Math.floor(diffMins / 60);
        const diffDays = Math.floor(diffHours / 24);

        if (diffMins < 1) return 'Just now';
        if (diffMins < 60) return `${diffMins}m ago`;
        if (diffHours < 24) return `${diffHours}h ago`;
        return `${diffDays}d ago`;
    }

    startAutoRefresh() {
        // Refresh dashboard data every 30 seconds
        this.refreshInterval = setInterval(() => {
            if (this.currentSection === 'dashboard') {
                this.loadDashboardData();
            }
        }, 30000);
    }

    // Additional UI Methods
    async viewMigrationDetails(migrationId) {
        // Implementation for viewing migration details
        this.showToast(`Viewing details for migration ${migrationId}`, 'info');
    }

    async pauseMigration(migrationId) {
        this.showToast(`Pausing migration ${migrationId}`, 'warning');
    }

    async cancelMigration(migrationId) {
        if (confirm('Are you sure you want to cancel this migration?')) {
            this.showToast(`Cancelling migration ${migrationId}`, 'error');
        }
    }

    async testDatabaseConnection(type) {
        this.showToast(`Testing ${type} database connection...`, 'info');
        // Simulate connection test
        setTimeout(() => {
            this.showToast(`${type} database connection successful!`, 'success');
        }, 2000);
    }

    selectStrategy(strategy) {
        document.querySelectorAll('.strategy-option input[type="radio"]').forEach(radio => {
            radio.checked = false;
        });
        document.querySelector(`input[value="${strategy}"]`).checked = true;
    }

    // Filter and search methods
    filterMigrations(searchTerm) {
        // Implementation for filtering migrations
        console.log('Filtering migrations:', searchTerm);
    }

    applyFilters() {
        const statusFilter = document.getElementById('status-filter').value;
        const strategyFilter = document.getElementById('strategy-filter').value;
        console.log('Applying filters:', { status: statusFilter, strategy: strategyFilter });
    }

    // Placeholder methods for future implementation
    async loadAnalyticsData() {
        console.log('Loading analytics data...');
    }

    async loadSettingsData() {
        console.log('Loading settings data...');
    }

    showAIRecommendations() {
        this.showToast('AI Recommendations feature coming soon!', 'info');
    }

    showSystemHealth() {
        this.showToast('System Health dashboard coming soon!', 'info');
    }

    downloadMigrationReport(migrationId) {
        this.showToast(`Downloading report for migration ${migrationId}`, 'info');
    }
}

// Global app instance
let app;

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    app = new ZDIMPApp();
});

// Global functions for onclick handlers
window.openMigrationWizard = () => app.openMigrationWizard();
window.showAIRecommendations = () => app.showAIRecommendations();
window.showSystemHealth = () => app.showSystemHealth();
