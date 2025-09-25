/**
 * Vietnamese Translation System - Production Fixed Version
 * Translates common admin interface elements to Vietnamese
 */

// Vietnamese translation dictionary
const VIETNAMESE_TRANSLATIONS = {
    // Models and sections
    'Documents': 'Tài liệu',
    'Document': 'Tài liệu', 
    'Series': 'Dòng SP',
    'Efficiency': 'Hiệu suất',
    'Efficiencies': 'Hiệu suất',
    'Output': 'Công suất',
    'Outputs': 'Công suất',
    'Pole': 'Số cực',
    'Poles': 'Số cực',
    'Mounting': 'Kiểu lắp',
    'Mountings': 'Kiểu lắp',
    'Frame size': 'Frame size',
    'Frame Size': 'Frame size',
    'Frame sizes': 'Frame size',
    'Frame Sizes': 'Frame size',
    'Document type': 'Loại tài liệu',
    'Document Type': 'Loại tài liệu',
    'Document types': 'Loại tài liệu',
    'Document Types': 'Loại tài liệu',
    'Upload queue': 'Hàng đợi tải lên',
    'Upload Queue': 'Hàng đợi tải lên',
    'Users': 'Người dùng',
    'User': 'Người dùng',
    'Groups': 'Nhóm',
    'Group': 'Nhóm',
    'Original filename': 'Tên file',
    'Updated At': 'Cập nhật lúc',
    'Authentication and Authorization': 'Quản lý Người dùng',
    'Upload Logs': 'Nhật ký tải lên',
    'Documents administration': 'Quản lý Tài liệu',

    // Breadcrumb navigation
    'Site administration': 'Quản trị trang web',
    'Administration': 'Quản trị',
    'Admin': 'Quản trị',
    'TechDoc': 'TechDoc',
    'Select Document to change': 'Chọn tài liệu để thay đổi',
    'Select user to change': 'Chọn người dùng để thay đổi',
    'Select group to change': 'Chọn nhóm để thay đổi',
    'Authentication and Authorization administration': 'Quản lý Người dùng',

    // Common UI elements
    'Home': 'Trang chủ',
    'Dashboard': 'Bảng điều khiển',
    'Add': 'Thêm',
    'Change': 'Thay đổi',
    'Delete': 'Xóa',
    'Save': 'Lưu',
    'Save and continue editing': 'Lưu và tiếp tục chỉnh sửa',
    'Save and add another': 'Lưu và thêm mới',
    'Delete selected': 'Xóa đã chọn',
    'Actions': 'Hành động',
    'Go': 'Thực hiện',
    'All': 'Tất cả',
    'Any date': 'Bất kỳ ngày nào',
    'Today': 'Hôm nay',
    'Past 7 days': '7 ngày trước',
    'Past 30 days': '30 ngày trước',
    'Past 3 months': '3 tháng trước',
    'Past year': 'Năm trước',
    'This month': 'Tháng này',
    'This year': 'Năm nay',
    'Search': 'Tìm kiếm',
    'Filter': 'Lọc',
    'Clear all filters': 'Xóa tất cả bộ lọc',
    'Show all': 'Hiển thị tất cả',
    'Apply Filters': 'Áp dụng lọc',
    'Clear Filters': 'Xóa bộ lọc',
    'Filters': 'Bộ lọc',
    'Show counts': 'Hiển thị số lượng',

    // Django admin filter sidebar
    'By series': 'Theo dòng SP',
    'By efficiency': 'Theo hiệu suất',  
    'By output': 'Theo công suất',
    'By frame size': 'Theo khung máy',
    'By mounting': 'Theo kiểu lắp',
    'By pole': 'Theo cực',
    'By document type': 'Theo loại tài liệu',
    'By created date': 'Theo ngày tạo',
    'By updated at': 'Theo ngày cập nhật',
    'By status': 'Theo trạng thái',
    'By is active': 'Theo trạng thái hoạt động',
    'Yes': 'Có',
    'No': 'Không',
    'Unknown': 'Không xác định',
    'Null': 'Trống',
    'Empty': 'Trống',

    // Form elements
    'Username': 'Tên đăng nhập',
    'Password': 'Mật khẩu',
    'Email': 'Email',
    'First name': 'Tên',
    'Last name': 'Họ',
    'Date joined': 'Ngày tham gia',
    'Last login': 'Đăng nhập cuối',
    'Active': 'Kích hoạt',
    'Staff status': 'Trạng thái nhân viên',
    'Superuser status': 'Trạng thái quản trị viên',

    // Pagination
    'Previous': 'Trước',
    'Next': 'Tiếp',
    'Page': 'Trang',
    'of': 'của',

    // Error messages
    'This field is required.': 'Trường này là bắt buộc.',
    'Please correct the error below.': 'Vui lòng sửa lỗi bên dưới.',
    'Please correct the errors below.': 'Vui lòng sửa các lỗi bên dưới.',

    // Action messages
    'Are you sure?': 'Bạn có chắc chắn?',
    'Yes, I\'m sure': 'Có, tôi chắc chắn',
    'No, take me back': 'Không, đưa tôi về',

    // Bulk actions
    'Delete selected items': 'Xóa các mục đã chọn',
    '0 of 0 selected': '0 trong 0 đã chọn',
    'All': 'Tất cả',
    'selected': 'đã chọn',
    'Clear selection': 'Bỏ chọn',

    // File upload
    'Choose File': 'Chọn file',
    'No file chosen': 'Chưa chọn file',
    'Currently': 'Hiện tại',
    'Change': 'Thay đổi',
    'Clear': 'Xóa',

    // Date/time
    'Date': 'Ngày',
    'Time': 'Giờ',
    'Now': 'Bây giờ',
    'Midnight': 'Nửa đêm',
    'Noon': 'Trưa',
    '6 a.m.': '6 giờ sáng',
    '6 p.m.': '6 giờ chiều'
};

// Debug logging that works in production
function debugLog(message, data = null) {
    try {
        if (data) {
            console.log('[Vietnamese Translator]', message, data);
        } else {
            console.log('[Vietnamese Translator]', message);
        }
    } catch (e) {
        // Ignore logging errors in production
    }
}

/**
 * Main translation function with error handling
 */
function translatePage() {
    try {
        debugLog('Starting page translation');
        
        translateTextContent();
        translateFormElements();
        translateAttributes();
        translateBulkActions();
        translateBreadcrumbs();
        
        debugLog('Page translation completed');
    } catch (error) {
        debugLog('Error during translation:', error);
    }
}

/**
 * Translate text content with safe error handling
 */
function translateTextContent() {
    try {
        // Common selectors for admin interface elements
        const selectors = [
            'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
            '.breadcrumbs a',
            '.breadcrumbs',
            '.breadcrumb a',
            '.breadcrumb',
            'nav.breadcrumb a',
            'nav.breadcrumb',
            '.model-name',
            '.object-name',
            'th a', 'th',
            'td',
            'label',
            'legend',
            '.help',
            '.helptext',
            '.button',
            '.submit-row input[type="submit"]',
            '.submit-row a',
            '.actions label',
            '.paginator',
            '.quiet',
            'caption',
            // Admin navigation and sidebar
            '.app-list .section h2',
            '.app-list .module th',
            '.app-list .model-auth a',
            '#navigation a',
            '.module h2',
            '.module caption',
            '.module th a',
            '.module td a',
            'nav a',
            'aside a',
            '.sidebar a',
            '.sidebar span',
            '.navigation a',
            '.navigation span',
            // Django admin filter sidebar (right side)
            '#changelist-filter h2',
            '#changelist-filter h3', 
            '#changelist-filter li a',
            '#changelist-filter .selected',
            '.filter h3',
            '.filter li a',
            '.filter .selected',
            '#changelist-filter ul li',
            '#changelist-filter ul li a',
            // Button elements
            '#changelist-filter button',
            '.filter button',
            '.actions button',
            // Filter sidebar specific elements
            '#changelist-filter .button',
            '#changelist-filter input[type="button"]',
            '#changelist-filter input[type="submit"]',
            '#changelist-filter-extra-actions a',
            '#changelist-filter .viewlink',
            '#changelist-filter .hidelink',
            '[x-on\\:click="filterOpen = true"]',
            '.filter .button',
            '.filter input[type="button"]',
            '.filter input[type="submit"]',
            '.viewlink',
            '.hidelink',
            
            // Unfold breadcrumb selectors (broader but protected from logo)
            '#header-inner h1 a',                    // Main breadcrumb titles
            '#header-inner h1',                      // Main breadcrumb titles (direct text)
            '.flex.flex-row.grow.font-semibold h1 a', // All breadcrumb links
            '.flex.flex-row.grow.font-semibold h1',   // All breadcrumb titles (direct text)
            'h1.overflow-hidden a',                   // All overflow-hidden breadcrumb links
            'h1.overflow-hidden'                      // All overflow-hidden breadcrumb titles
        ];

        selectors.forEach(selector => {
            try {
                document.querySelectorAll(selector).forEach(el => {
                    // Skip logo and branding elements more thoroughly
                    if (el.closest('#site-name') || 
                        el.closest('[data-logo]') ||
                        el.closest('nav#nav-sidebar') ||
                        (el.getAttribute('href') === '/admin/' && !el.closest('h1')) ||
                        el.textContent?.trim() === 'TechDoc' ||
                        el.textContent?.trim() === 'Tài liệu Kỹ Thuật' ||
                        el.closest('.site-logo') ||
                        el.closest('.navigation-header')) {
                        return;
                    }
                    
                    if (el && el.childNodes) {
                        el.childNodes.forEach(node => {
                            if (node.nodeType === Node.TEXT_NODE) {
                                const originalText = node.textContent.trim();
                                if (originalText && VIETNAMESE_TRANSLATIONS[originalText]) {
                                    node.textContent = node.textContent.replace(originalText, VIETNAMESE_TRANSLATIONS[originalText]);
                                }
                            }
                        });
                    }
                });
            } catch (e) {
                debugLog('Error translating selector:', selector, e);
            }
        });
    } catch (error) {
        debugLog('Error in translateTextContent:', error);
    }
}

/**
 * Translate breadcrumb navigation elements
 */
function translateBreadcrumbs() {
    try {
        const breadcrumbSelectors = [
            // Traditional Django admin selectors
            '.breadcrumbs',
            '.breadcrumbs a',
            '.breadcrumb',
            '.breadcrumb a',
            'nav.breadcrumb',
            'nav.breadcrumb a',
            '.breadcrumb-item',
            '.breadcrumb-item a',
            
            // Unfold breadcrumb selectors (broader but protected from logo)
            '#header-inner h1 a',                    // Main breadcrumb titles
            '#header-inner h1',                      // Main breadcrumb titles (direct text)
            '.flex.flex-row.grow.font-semibold h1 a', // All breadcrumb links
            '.flex.flex-row.grow.font-semibold h1',   // All breadcrumb titles (direct text)
            'h1.overflow-hidden a',                   // All overflow-hidden breadcrumb links
            'h1.overflow-hidden'                      // All overflow-hidden breadcrumb titles
        ];

        breadcrumbSelectors.forEach(selector => {
            try {
                document.querySelectorAll(selector).forEach(el => {
                    // Skip logo and branding elements more thoroughly
                    if (el.closest('#site-name') || 
                        el.closest('[data-logo]') ||
                        el.closest('nav#nav-sidebar') ||
                        (el.getAttribute('href') === '/admin/' && !el.closest('h1')) ||
                        el.textContent?.trim() === 'TechDoc' ||
                        el.textContent?.trim() === 'Tài liệu Kỹ Thuật' ||
                        el.closest('.site-logo') ||
                        el.closest('.navigation-header')) {
                        return;
                    }
                    
                    if (el && el.childNodes) {
                        el.childNodes.forEach(node => {
                            if (node.nodeType === Node.TEXT_NODE) {
                                const originalText = node.textContent.trim();
                                // Handle "Documents > Efficiencies" style breadcrumbs
                                if (originalText.includes(' › ') || originalText.includes(' > ')) {
                                    const separator = originalText.includes(' › ') ? ' › ' : ' > ';
                                    const parts = originalText.split(separator);
                                    const translatedParts = parts.map(part => {
                                        const trimmedPart = part.trim();
                                        return VIETNAMESE_TRANSLATIONS[trimmedPart] || trimmedPart;
                                    });
                                    node.textContent = node.textContent.replace(originalText, translatedParts.join(separator));
                                } else if (originalText && VIETNAMESE_TRANSLATIONS[originalText]) {
                                    node.textContent = node.textContent.replace(originalText, VIETNAMESE_TRANSLATIONS[originalText]);
                                }
                            }
                        });
                    }
                    
                    // Also translate direct text content
                    const directText = el.textContent?.trim();
                    if (directText && VIETNAMESE_TRANSLATIONS[directText]) {
                        el.textContent = VIETNAMESE_TRANSLATIONS[directText];
                    }
                });
            } catch (e) {
                debugLog('Error translating breadcrumb selector:', selector, e);
            }
        });
    } catch (error) {
        debugLog('Error in translateBreadcrumbs:', error);
    }
}

/**
 * Translate bulk action elements
 */
function translateBulkActions() {
    try {
        // Handle selection counter
        const counter = document.querySelector('.action-counter');
        if (counter) {
            const text = counter.textContent;
            const patterns = [
                { regex: /(\d+) of (\d+) selected/, replacement: '$1 trong $2 đã chọn' },
                { regex: /0 of 0 selected/, replacement: '0 trong 0 đã chọn' },
                { regex: /All (\d+) selected/, replacement: 'Tất cả $1 đã chọn' }
            ];
            
            patterns.forEach(pattern => {
                if (pattern.regex.test(text)) {
                    counter.textContent = text.replace(pattern.regex, pattern.replacement);
                }
            });
        }
    } catch (error) {
        debugLog('Error in translateBulkActions:', error);
    }
}

/**
 * Set up handlers for bulk action updates
 */
function setupBulkActionHandlers() {
    try {
        const checkboxes = document.querySelectorAll('input[name="_selected_action"]');
        const toggleCheckbox = document.querySelector('#action-toggle');
        
        checkboxes.forEach(checkbox => {
            checkbox.addEventListener('change', () => {
                setTimeout(translateBulkActions, 50);
            });
        });
        
        if (toggleCheckbox) {
            toggleCheckbox.addEventListener('change', () => {
                setTimeout(translateBulkActions, 50);
            });
        }
    } catch (error) {
        debugLog('Error in setupBulkActionHandlers:', error);
    }
}

/**
 * Translate form elements (placeholders, values, etc.)
 */
function translateFormElements() {
    try {
        // Translate placeholders
        document.querySelectorAll('input[placeholder], textarea[placeholder]').forEach(el => {
            try {
                const placeholder = el.getAttribute('placeholder');
                if (placeholder && VIETNAMESE_TRANSLATIONS[placeholder]) {
                    el.setAttribute('placeholder', VIETNAMESE_TRANSLATIONS[placeholder]);
                }
            } catch (e) {
                debugLog('Error translating placeholder:', e);
            }
        });

        // Translate button values and text content
        document.querySelectorAll('input[type="submit"], input[type="button"], button').forEach(el => {
            try {
                if (el.value && VIETNAMESE_TRANSLATIONS[el.value]) {
                    el.value = VIETNAMESE_TRANSLATIONS[el.value];
                }
                if (el.textContent && VIETNAMESE_TRANSLATIONS[el.textContent.trim()]) {
                    el.textContent = VIETNAMESE_TRANSLATIONS[el.textContent.trim()];
                }
            } catch (e) {
                debugLog('Error translating button:', e);
            }
        });

        // Translate select options
        document.querySelectorAll('option').forEach(el => {
            try {
                const text = el.textContent.trim();
                if (text && VIETNAMESE_TRANSLATIONS[text]) {
                    el.textContent = VIETNAMESE_TRANSLATIONS[text];
                }
            } catch (e) {
                debugLog('Error translating option:', e);
            }
        });
    } catch (error) {
        debugLog('Error in translateFormElements:', error);
    }
}

/**
 * Translate common attributes like title, alt, etc.
 */
function translateAttributes() {
    try {
        document.querySelectorAll('[title]').forEach(el => {
            try {
                const title = el.getAttribute('title');
                if (title && VIETNAMESE_TRANSLATIONS[title]) {
                    el.setAttribute('title', VIETNAMESE_TRANSLATIONS[title]);
                }
            } catch (e) {
                debugLog('Error translating title attribute:', e);
            }
        });

        document.querySelectorAll('[alt]').forEach(el => {
            try {
                const alt = el.getAttribute('alt');
                if (alt && VIETNAMESE_TRANSLATIONS[alt]) {
                    el.setAttribute('alt', VIETNAMESE_TRANSLATIONS[alt]);
                }
            } catch (e) {
                debugLog('Error translating alt attribute:', e);
            }
        });
    } catch (error) {
        debugLog('Error in translateAttributes:', error);
    }
}

/**
 * Initialize translation system with robust error handling
 */
function initVietnameseTranslation() {
    try {
        debugLog('Initializing Vietnamese translation system');
        
        // Initial translation with delay to ensure DOM is ready
        setTimeout(() => {
            translatePage();
        }, 100);
        
        // Set up bulk action handlers
        setTimeout(() => {
            setupBulkActionHandlers();
        }, 200);
        
        // Set up observer for dynamically loaded content with error handling
        try {
            const observer = new MutationObserver(function(mutations) {
                let shouldTranslate = false;
                
                try {
                    mutations.forEach(mutation => {
                        if (mutation.type === 'childList' && mutation.addedNodes.length > 0) {
                            // Check if new content was added
                            for (let node of mutation.addedNodes) {
                                if (node.nodeType === Node.ELEMENT_NODE) {
                                    shouldTranslate = true;
                                    break;
                                }
                            }
                        }
                        
                        // Also check for text changes (like selection counter updates)
                        if (mutation.type === 'characterData' || 
                            (mutation.type === 'childList' && mutation.target.classList && 
                             (mutation.target.classList.contains('action-counter') || 
                              mutation.target.closest('.actions')))) {
                            shouldTranslate = true;
                        }
                    });
                } catch (e) {
                    debugLog('Error processing mutations:', e);
                }
                
                if (shouldTranslate) {
                    // Delay translation to let DOM settle
                    setTimeout(() => {
                        try {
                            translatePage();
                        } catch (e) {
                            debugLog('Error in delayed translation:', e);
                        }
                    }, 100);
                }
            });

            // Start observing with error handling
            if (document.body) {
                observer.observe(document.body, {
                    childList: true,
                    subtree: true,
                    characterData: true
                });
                debugLog('MutationObserver started');
            } else {
                debugLog('Error: document.body not available');
            }
        } catch (error) {
            debugLog('Error setting up MutationObserver:', error);
        }
        
    } catch (error) {
        debugLog('Error in initVietnameseTranslation:', error);
    }
}

// Initialize when DOM is ready with multiple fallbacks
function startTranslation() {
    try {
        debugLog('Starting translation initialization');
        
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', initVietnameseTranslation);
            // Fallback timeout in case DOMContentLoaded doesn't fire
            setTimeout(initVietnameseTranslation, 2000);
        } else {
            initVietnameseTranslation();
        }
        
        // Additional fallback for production environments
        window.addEventListener('load', () => {
            setTimeout(initVietnameseTranslation, 500);
        });
        
    } catch (error) {
        debugLog('Error in startTranslation:', error);
        // Last resort fallback
        setTimeout(initVietnameseTranslation, 3000);
    }
}

// Start the translation system
startTranslation();