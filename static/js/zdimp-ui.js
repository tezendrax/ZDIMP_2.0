/**
 * ZDIMP Professional UI JavaScript
 * Enhanced responsive interactions and animations
 */

class ZDIMPUI {
    constructor() {
        this.init();
        this.setupResponsiveHandlers();
        this.setupAnimations();
        this.setupAccessibility();
    }

    init() {
        this.setupMobileMenu();
        this.setupModals();
        this.setupTooltips();
        this.setupProgressBars();
        this.setupInfiniteScroll();
        this.setupLazyLoading();
    }

    // Mobile Menu Handler
    setupMobileMenu() {
        const mobileMenuToggle = document.querySelector('[data-mobile-menu-toggle]');
        const mobileMenu = document.querySelector('[data-mobile-menu]');
        
        if (mobileMenuToggle && mobileMenu) {
            mobileMenuToggle.addEventListener('click', () => {
                const isOpen = mobileMenu.classList.contains('open');
                
                if (isOpen) {
                    this.closeMobileMenu();
                } else {
                    this.openMobileMenu();
                }
            });

            // Close on outside click
            document.addEventListener('click', (e) => {
                if (!mobileMenuToggle.contains(e.target) && !mobileMenu.contains(e.target)) {
                    this.closeMobileMenu();
                }
            });

            // Close on escape key
            document.addEventListener('keydown', (e) => {
                if (e.key === 'Escape') {
                    this.closeMobileMenu();
                }
            });
        }
    }

    openMobileMenu() {
        const mobileMenu = document.querySelector('[data-mobile-menu]');
        const overlay = document.querySelector('[data-mobile-menu-overlay]');
        
        if (mobileMenu) {
            mobileMenu.classList.add('open');
            document.body.style.overflow = 'hidden';
            
            if (overlay) {
                overlay.classList.add('active');
            }
        }
    }

    closeMobileMenu() {
        const mobileMenu = document.querySelector('[data-mobile-menu]');
        const overlay = document.querySelector('[data-mobile-menu-overlay]');
        
        if (mobileMenu) {
            mobileMenu.classList.remove('open');
            document.body.style.overflow = '';
            
            if (overlay) {
                overlay.classList.remove('active');
            }
        }
    }

    // Modal System
    setupModals() {
        // Modal triggers
        document.querySelectorAll('[data-modal-trigger]').forEach(trigger => {
            trigger.addEventListener('click', (e) => {
                e.preventDefault();
                const modalId = trigger.getAttribute('data-modal-trigger');
                this.openModal(modalId);
            });
        });

        // Modal close buttons
        document.querySelectorAll('[data-modal-close]').forEach(closeBtn => {
            closeBtn.addEventListener('click', () => {
                this.closeModal(closeBtn.closest('[data-modal]'));
            });
        });

        // Close on overlay click
        document.querySelectorAll('[data-modal-overlay]').forEach(overlay => {
            overlay.addEventListener('click', (e) => {
                if (e.target === overlay) {
                    this.closeModal(overlay.querySelector('[data-modal]'));
                }
            });
        });

        // Close on escape key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                const openModal = document.querySelector('[data-modal].active');
                if (openModal) {
                    this.closeModal(openModal);
                }
            }
        });
    }

    openModal(modalId) {
        const modal = document.querySelector(`[data-modal="${modalId}"]`);
        const overlay = document.querySelector(`[data-modal-overlay="${modalId}"]`);
        
        if (modal) {
            modal.classList.add('active');
            document.body.style.overflow = 'hidden';
            
            if (overlay) {
                overlay.classList.add('active');
            }

            // Focus management
            const firstFocusable = modal.querySelector('button, input, textarea, select, a[href]');
            if (firstFocusable) {
                setTimeout(() => firstFocusable.focus(), 100);
            }
        }
    }

    closeModal(modal) {
        if (modal) {
            modal.classList.remove('active');
            const overlay = document.querySelector(`[data-modal-overlay="${modal.getAttribute('data-modal')}"]`);
            
            if (overlay) {
                overlay.classList.remove('active');
            }
            
            document.body.style.overflow = '';
        }
    }

    // Tooltip System
    setupTooltips() {
        document.querySelectorAll('[data-tooltip]').forEach(element => {
            const tooltip = document.createElement('div');
            tooltip.className = 'tooltip-popup';
            tooltip.textContent = element.getAttribute('data-tooltip');
            document.body.appendChild(tooltip);

            element.addEventListener('mouseenter', (e) => {
                this.showTooltip(e.target, tooltip);
            });

            element.addEventListener('mouseleave', () => {
                this.hideTooltip(tooltip);
            });

            element.addEventListener('focus', (e) => {
                this.showTooltip(e.target, tooltip);
            });

            element.addEventListener('blur', () => {
                this.hideTooltip(tooltip);
            });
        });
    }

    showTooltip(element, tooltip) {
        const rect = element.getBoundingClientRect();
        const tooltipRect = tooltip.getBoundingClientRect();
        
        tooltip.style.left = `${rect.left + (rect.width / 2) - (tooltipRect.width / 2)}px`;
        tooltip.style.top = `${rect.top - tooltipRect.height - 8}px`;
        tooltip.classList.add('active');
    }

    hideTooltip(tooltip) {
        tooltip.classList.remove('active');
    }

    // Progress Bar Animations
    setupProgressBars() {
        const progressBars = document.querySelectorAll('.progress-bar-fill');
        
        progressBars.forEach(bar => {
            const targetWidth = bar.getAttribute('data-progress') || '0';
            
            // Animate on scroll into view
            const observer = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        setTimeout(() => {
                            bar.style.width = `${targetWidth}%`;
                        }, 200);
                        observer.unobserve(entry.target);
                    }
                });
            }, { threshold: 0.5 });
            
            observer.observe(bar.parentElement);
        });
    }

    // Responsive Handlers
    setupResponsiveHandlers() {
        let resizeTimeout;
        
        window.addEventListener('resize', () => {
            clearTimeout(resizeTimeout);
            resizeTimeout = setTimeout(() => {
                this.handleResize();
            }, 250);
        });

        // Initial call
        this.handleResize();
    }

    handleResize() {
        const width = window.innerWidth;
        
        // Close mobile menu on desktop
        if (width >= 768) {
            this.closeMobileMenu();
        }

        // Adjust chart sizes
        this.adjustChartSizes();
        
        // Update grid layouts
        this.updateGridLayouts();
    }

    adjustChartSizes() {
        const charts = document.querySelectorAll('canvas');
        charts.forEach(chart => {
            if (chart.chart) {
                chart.chart.resize();
            }
        });
    }

    updateGridLayouts() {
        const grids = document.querySelectorAll('.responsive-grid');
        grids.forEach(grid => {
            const width = window.innerWidth;
            let columns = 1;
            
            if (width >= 1280) columns = 4;
            else if (width >= 1024) columns = 3;
            else if (width >= 640) columns = 2;
            
            grid.style.gridTemplateColumns = `repeat(${columns}, 1fr)`;
        });
    }

    // Animation System
    setupAnimations() {
        // Intersection Observer for scroll animations
        const animatedElements = document.querySelectorAll('[data-animate]');
        
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const animation = entry.target.getAttribute('data-animate');
                    const delay = entry.target.getAttribute('data-animate-delay') || '0';
                    
                    setTimeout(() => {
                        entry.target.classList.add(`animate-${animation}`);
                    }, parseInt(delay));
                    
                    observer.unobserve(entry.target);
                }
            });
        }, {
            threshold: 0.1,
            rootMargin: '0px 0px -50px 0px'
        });

        animatedElements.forEach(element => {
            observer.observe(element);
        });
    }

    // Accessibility Enhancements
    setupAccessibility() {
        // Skip link
        this.createSkipLink();
        
        // Focus management
        this.setupFocusManagement();
        
        // Keyboard navigation
        this.setupKeyboardNavigation();
        
        // Screen reader announcements
        this.setupScreenReaderAnnouncements();
    }

    createSkipLink() {
        const skipLink = document.createElement('a');
        skipLink.href = '#main-content';
        skipLink.textContent = 'Skip to main content';
        skipLink.className = 'skip-link sr-only focus:not-sr-only focus:absolute focus:top-4 focus:left-4 focus:z-50 focus:bg-primary-600 focus:text-white focus:px-4 focus:py-2 focus:rounded';
        document.body.insertBefore(skipLink, document.body.firstChild);
    }

    setupFocusManagement() {
        // Trap focus in modals
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Tab') {
                const activeModal = document.querySelector('[data-modal].active');
                if (activeModal) {
                    this.trapFocus(e, activeModal);
                }
            }
        });
    }

    trapFocus(e, container) {
        const focusableElements = container.querySelectorAll(
            'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
        );
        
        const firstFocusable = focusableElements[0];
        const lastFocusable = focusableElements[focusableElements.length - 1];

        if (e.shiftKey) {
            if (document.activeElement === firstFocusable) {
                lastFocusable.focus();
                e.preventDefault();
            }
        } else {
            if (document.activeElement === lastFocusable) {
                firstFocusable.focus();
                e.preventDefault();
            }
        }
    }

    setupKeyboardNavigation() {
        // Arrow key navigation for grids
        document.querySelectorAll('.responsive-grid').forEach(grid => {
            const items = grid.querySelectorAll('[tabindex]');
            
            items.forEach((item, index) => {
                item.addEventListener('keydown', (e) => {
                    let targetIndex = index;
                    
                    switch (e.key) {
                        case 'ArrowRight':
                            targetIndex = Math.min(index + 1, items.length - 1);
                            break;
                        case 'ArrowLeft':
                            targetIndex = Math.max(index - 1, 0);
                            break;
                        case 'ArrowDown':
                            targetIndex = Math.min(index + this.getGridColumns(grid), items.length - 1);
                            break;
                        case 'ArrowUp':
                            targetIndex = Math.max(index - this.getGridColumns(grid), 0);
                            break;
                        default:
                            return;
                    }
                    
                    e.preventDefault();
                    items[targetIndex].focus();
                });
            });
        });
    }

    getGridColumns(grid) {
        const style = window.getComputedStyle(grid);
        const columns = style.gridTemplateColumns.split(' ').length;
        return columns;
    }

    setupScreenReaderAnnouncements() {
        // Create live region for announcements
        const liveRegion = document.createElement('div');
        liveRegion.setAttribute('aria-live', 'polite');
        liveRegion.setAttribute('aria-atomic', 'true');
        liveRegion.className = 'sr-only';
        liveRegion.id = 'live-region';
        document.body.appendChild(liveRegion);
    }

    announce(message) {
        const liveRegion = document.getElementById('live-region');
        if (liveRegion) {
            liveRegion.textContent = message;
            
            // Clear after announcement
            setTimeout(() => {
                liveRegion.textContent = '';
            }, 1000);
        }
    }

    // Infinite Scroll
    setupInfiniteScroll() {
        const infiniteScrollContainers = document.querySelectorAll('[data-infinite-scroll]');
        
        infiniteScrollContainers.forEach(container => {
            const observer = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        const loadMore = container.getAttribute('data-infinite-scroll');
                        if (typeof window[loadMore] === 'function') {
                            window[loadMore]();
                        }
                    }
                });
            }, { threshold: 1.0 });

            const sentinel = document.createElement('div');
            sentinel.className = 'infinite-scroll-sentinel';
            container.appendChild(sentinel);
            observer.observe(sentinel);
        });
    }

    // Lazy Loading
    setupLazyLoading() {
        const lazyImages = document.querySelectorAll('img[data-src]');
        
        const imageObserver = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    img.src = img.getAttribute('data-src');
                    img.removeAttribute('data-src');
                    img.classList.add('loaded');
                    imageObserver.unobserve(img);
                }
            });
        });

        lazyImages.forEach(img => {
            imageObserver.observe(img);
        });
    }

    // Utility Methods
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    throttle(func, limit) {
        let inThrottle;
        return function() {
            const args = arguments;
            const context = this;
            if (!inThrottle) {
                func.apply(context, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        }
    }

    // Performance Monitoring
    measurePerformance(name, fn) {
        const start = performance.now();
        const result = fn();
        const end = performance.now();
        console.log(`${name} took ${end - start} milliseconds`);
        return result;
    }

    // Theme Management
    setTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        localStorage.setItem('zdimp-theme', theme);
        this.announce(`Theme changed to ${theme}`);
    }

    getTheme() {
        return localStorage.getItem('zdimp-theme') || 'light';
    }

    toggleTheme() {
        const currentTheme = this.getTheme();
        const newTheme = currentTheme === 'light' ? 'dark' : 'light';
        this.setTheme(newTheme);
    }

    // Error Handling
    handleError(error, context = '') {
        console.error(`ZDIMP UI Error ${context}:`, error);
        
        // Show user-friendly error message
        this.showNotification('An error occurred. Please try again.', 'error');
    }

    // Notification System
    showNotification(message, type = 'info', duration = 5000) {
        const notification = document.createElement('div');
        notification.className = `notification notification-${type} animate-slide-down`;
        notification.innerHTML = `
            <div class="notification-content">
                <span class="notification-message">${message}</span>
                <button class="notification-close" aria-label="Close notification">
                    <i class="fas fa-times"></i>
                </button>
            </div>
        `;

        // Add to container or create one
        let container = document.querySelector('.notification-container');
        if (!container) {
            container = document.createElement('div');
            container.className = 'notification-container';
            document.body.appendChild(container);
        }

        container.appendChild(notification);

        // Close button functionality
        notification.querySelector('.notification-close').addEventListener('click', () => {
            this.hideNotification(notification);
        });

        // Auto-hide
        if (duration > 0) {
            setTimeout(() => {
                this.hideNotification(notification);
            }, duration);
        }

        // Accessibility announcement
        this.announce(message);
    }

    hideNotification(notification) {
        notification.classList.add('animate-slide-up');
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 300);
    }
}

// Initialize ZDIMP UI when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.zdimpUI = new ZDIMPUI();
});

// Export for module usage
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ZDIMPUI;
}