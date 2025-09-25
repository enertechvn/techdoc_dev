/**
 * Vietnamese Translation System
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

    // Actions and buttons
    'Add': 'Thêm',
    'Change': 'Sửa',
    'Delete': 'Xóa',
    'Delete Document': 'Xóa tài liệu',
    'Save': 'Lưu',
    'Save and continue editing': 'Lưu và tiếp tục chỉnh sửa',
    'Save and add another': 'Lưu và thêm mới',
    'Cancel': 'Hủy',
    'Edit': 'Chỉnh sửa',
    'View': 'Xem',
    'View PDF in Browser': 'Xem PDF trong trình duyệt',
    'Search': 'Tìm kiếm',
    'Filter': 'Lọc',
    'Filters': 'Lọc',
    'Clear': 'Xóa',
    'Upload': 'Tải lên',
    'Download': 'Tải xuống',
    'Remove': 'Gỡ bỏ',
    'Active': 'Hoạt động',
    'Go': 'Thực hiện',
    'Show': 'Hiển thị',
    'Show Advanced Filters': 'Hiển thị lọc nâng cao',
    'Hide Advanced Filters': 'Ẩn lọc nâng cao',

    // Fields
    'Title': 'Tiêu đề',
    'Filename': 'Tên file',
    'Original filename': 'Tên file',
    'File size': 'Kích thước file',
    'Status': 'Trạng thái',
    'Created at': 'Tạo lúc',
    'Updated At': 'Cập nhật lúc',
    'Code': 'Mã',
    'Label': 'Nhãn',
    'Description': 'Mô tả',
    'Display order': 'Thứ tự hiển thị',
    'Is active': 'Đang hoạt động',
    'Username': 'Tên đăng nhập',
    'Password': 'Mật khẩu',
    'Email': 'Email',
    'First name': 'Tên',
    'Last name': 'Họ',

    // Status values
    'Processing': 'Đang xử lý',
    'Completed': 'Hoàn thành',
    'Duplicated': 'Trùng lặp',
    'Misnamed': 'Sai tên',
    'Dupnamed': 'Trùng tên',
    'Failed': 'Thất bại',

    // Sections
    'Basic Information': 'Thông tin cơ bản',
    'Metadata': 'Metadata',
    'Metadata Classification': 'Metadata',
    'File Information': 'Thông tin file',
    'Content': 'Nội dung',
    'Audit': 'Kiểm tra',
    'Permissions': 'Quyền hạn',
    'Upload status message': 'Trạng thái tải lên',

    // Navigation
    'Home': 'Trang chủ',
    'Administration': 'Quản trị hệ thống',
    'Recent actions': 'Hoạt động gần đây',
    'My actions': 'Hoạt động của tôi',
    'Change password': 'Đổi mật khẩu',
    'Log out': 'Đăng xuất',
    'Logout': 'Đăng xuất',
    'Dashboard': 'Bảng điều khiển',
    'Metadata': 'Metadata',
    'Upload Queue': 'Hàng đợi tải lên',
    'Admin Panel': 'Bảng quản trị',
    'Browse Documents': 'Duyệt tài liệu',
    'Document Management': 'Quản lý tài liệu',
    'Upload Documents': 'Tải lên tài liệu',
    'Welcome,': 'Chào mừng,',
    'Welcome': 'Chào mừng',

    // Messages
    'Are you sure?': 'Bạn có chắc chắn?',
    'No results found': 'Không tìm thấy kết quả',
    
    // Error messages
    'Please correct the metadata and try again.': 'Vui lòng sửa metadata và thử lại.',
    'Please modify the metadata to create a unique filename.': 'Vui lòng sửa metadata để tạo tên file không trùng lặp.',
    'was updated successfully.': 'đã được cập nhật thành công.',

    // Pagination
    'Previous': 'Trước',
    'Next': 'Tiếp theo',
    'Show all': 'Hiện tất cả',
    
    // Common words
    'all': 'tất cả',
    'All': 'Tất cả',
    'None': 'Không có',
    'none': 'không có',
    'Yes': 'Có',
    'No': 'Không',
    
    // Missing interface elements
    'System Configurations': 'Cấu hình hệ thống',
    'Show Advanced Filters': 'Hiển thị bộ lọc nâng cao',
    'Hide Advanced Filters': 'Ẩn bộ lọc nâng cao',
    'Advanced Filters': 'Bộ lọc nâng cao',
    'Basic Filters': 'Bộ lọc cơ bản',
    'Apply Filters': 'Áp dụng lọc',
    'Clear All': 'Xóa bộ lọc',
    'Clear Filters': 'Xóa bộ lọc',
    'Export': 'Xuất dữ liệu',
    'Import': 'Nhập dữ liệu',
    'Settings': 'Cài đặt',
    'Configuration': 'Cấu hình',
    'System': 'Hệ thống',
    'Administration': 'Quản trị',
    
    // Bulk actions and admin interface
    'Action': 'Hành động',
    'actions': 'hành động',
    'Actions': 'Hành động',
    'Select action': 'Chọn hành động',
    'Select all': 'Chọn tất cả',
    'selected': 'đã chọn',
    'items selected': 'mục đã chọn',
    'item selected': 'mục đã chọn',
    'Go': 'Thực hiện',
    
    // Bulk download actions
    'Download selected documents as ZIP': 'Tải xuống các tài liệu đã chọn dưới dạng ZIP',
    'Mark selected documents as completed': 'Đánh dấu các tài liệu đã chọn là hoàn thành',
    'Mark selected documents as active': 'Đánh dấu các tài liệu đã chọn là hoạt động',
    'Mark selected documents as inactive': 'Đánh dấu các tài liệu đã chọn là không hoạt động',
    'Mark selected items as active': 'Đánh dấu các mục đã chọn là hoạt động',
    'Mark selected items as inactive': 'Đánh dấu các mục đã chọn là không hoạt động',
    'Delete selected documents': 'Xóa các tài liệu đã chọn',
    'Delete selected Documents': 'Xóa các tài liệu đã chọn',
    'Delete selected items': 'Xóa các mục đã chọn',
    'Reprocess documents': 'Xử lý lại tài liệu',
    'Retry failed uploads': 'Thử lại tải lên thất bại',
    
    // Bulk action messages
    'No downloadable documents found. Only completed documents with files can be downloaded.': 'Không tìm thấy tài liệu có thể tải xuống. Chỉ có thể tải xuống các tài liệu đã hoàn thành và có file.',
    'documents were marked as completed.': 'tài liệu đã được đánh dấu là hoàn thành.',
    'documents were marked as active.': 'tài liệu đã được đánh dấu là hoạt động.',
    'documents were marked as inactive.': 'tài liệu đã được đánh dấu là không hoạt động.',
    'items were activated.': 'mục đã được kích hoạt.',
    'items were deactivated.': 'mục đã được vô hiệu hóa.',
    
    // Action confirmation
    'Are you sure you want to delete the selected documents?': 'Bạn có chắc chắn muốn xóa các tài liệu đã chọn?',
    'Are you sure you want to delete the selected items?': 'Bạn có chắc chắn muốn xóa các mục đã chọn?'
};

/**
 * Translate text content to Vietnamese
 */
function translateText(text) {
    const trimmedText = text.trim();
    
    // Direct translation first
    if (VIETNAMESE_TRANSLATIONS[trimmedText]) {
        return VIETNAMESE_TRANSLATIONS[trimmedText];
    }
    
    // Pattern-based translations for dynamic messages
    return translatePatterns(trimmedText);
}

/**
 * Translate text using pattern matching for dynamic content
 */
function translatePatterns(text) {
    // Error message patterns
    if (text.includes('Cannot save document:') && text.includes('Please correct the metadata and try again.')) {
        return text.replace('Cannot save document:', 'Không thể lưu tài liệu:')
                  .replace('Please correct the metadata and try again.', 'Vui lòng sửa metadata và thử lại.');
    }
    
    if (text.includes('Cannot save document:') && text.includes('Please modify the metadata to create a unique filename.')) {
        return text.replace('Cannot save document:', 'Không thể lưu tài liệu:')
                  .replace('Please modify the metadata to create a unique filename.', 'Vui lòng sửa metadata để tạo tên file không trùng lặp.');
    }
    
    // Pattern: "Incomplete Enertech specification (found X, need 7: series frame pole output mounting efficiency document type)"
    const incompletePattern = /Incomplete Enertech specification \(found (\d+), need 7: series frame pole output mounting efficiency document type\)/;
    if (incompletePattern.test(text)) {
        return text.replace(incompletePattern, 'Thông số kỹ thuật Enertech chưa đầy đủ (có $1, cần 7: dòng-sp frame-size số-cực công-suất lắp-đặt hiệu-suất loại-tài-liệu)');
    }
    
    // Pattern: "Filename already exists: "filename" (used by document from date)"
    const filenameExistsPattern = /Filename already exists: "([^"]+)" \(used by document from ([^)]+)\)/;
    if (filenameExistsPattern.test(text)) {
        return text.replace(filenameExistsPattern, 'Tên file đã tồn tại: "$1" (được sử dụng bởi tài liệu từ $2)');
    }
    
    // Pattern: Document "filename" was updated successfully.
    const successPattern = /Document "([^"]+)" was updated successfully\./;
    if (successPattern.test(text)) {
        return text.replace(successPattern, 'Tài liệu "$1" đã được cập nhật thành công.');
    }
    
    // Simple standalone message
    if (text === 'Document updated successfully with new filename') {
        return 'Tài liệu đã được cập nhật thành công với tên file mới.';
    }
    
    // Bulk action result patterns (e.g., "5 documents were marked as completed.")
    const bulkActionPattern = /^(\d+)\s+(documents?\s+were\s+.+|items?\s+were\s+.+)\.?$/;
    if (bulkActionPattern.test(text)) {
        const match = text.match(bulkActionPattern);
        const count = match[1];
        const action = match[2];
        
        // Translate the action part
        const translatedAction = translateText(action);
        if (translatedAction !== action) {
            return `${count} ${translatedAction}`;
        }
    }
    
    // Selection counter pattern (e.g., "5 of 25 selected")
    const selectionPattern = /^(\d+)\s+of\s+(\d+)\s+selected$/;
    if (selectionPattern.test(text)) {
        const match = text.match(selectionPattern);
        return `${match[1]} trong số ${match[2]} được chọn`;
    }
    
    // Single item selection pattern (e.g., "1 of 25 selected")
    const singleSelectionPattern = /^1\s+of\s+(\d+)\s+selected$/;
    if (singleSelectionPattern.test(text)) {
        const match = text.match(singleSelectionPattern);
        return `1 trong số ${match[1]} được chọn`;
    }
    
    return text;
}

/**
 * Translate all text nodes in the document
 */
function translatePage() {
    let translationCount = 0;
    
    // First translate Django messages specifically
    translateMessages();
    
    // Get all text nodes
    const walker = document.createTreeWalker(
        document.body,
        NodeFilter.SHOW_TEXT,
        null,
        false
    );

    const textNodes = [];
    let node;
    while (node = walker.nextNode()) {
        // Skip script and style tags
        const parent = node.parentElement;
        if (parent && (parent.tagName === 'SCRIPT' || parent.tagName === 'STYLE')) {
            continue;
        }
        // Skip very short or whitespace-only text
        if (node.textContent.trim().length > 0) {
            textNodes.push(node);
        }
    }

    // Translate text nodes
    textNodes.forEach(node => {
        const originalText = node.textContent.trim();
        const translatedText = translateText(originalText);
        if (translatedText !== originalText) {
            node.textContent = node.textContent.replace(originalText, translatedText);
            translationCount++;
        }
    });

    // Translate common attributes
    translateAttributes();
    
    // Translate form elements
    translateFormElements();
    
    // Translate bulk actions
    translateBulkActions();
}

/**
 * Specifically translate Django messages and form field values
 */
function translateMessages() {
    // Translate Django admin messages (success, error, warning, info)
    const messageSelectors = [
        '.messages .success',
        '.messages .error', 
        '.messages .warning',
        '.messages .info',
        '.messagelist .success',
        '.messagelist .error',
        '.messagelist .warning', 
        '.messagelist .info',
        '.alerts .alert',
        'li.success',
        'li.error',
        'li.warning',
        'li.info'
    ];
    
    messageSelectors.forEach(selector => {
        document.querySelectorAll(selector).forEach(element => {
            const originalText = element.textContent.trim();
            const translatedText = translateText(originalText);
            if (translatedText !== originalText) {
                element.textContent = translatedText;
            }
        });
    });
    
    // Translate form field values (like upload status message field)
    document.querySelectorAll('input[readonly], textarea[readonly]').forEach(element => {
        if (element.value) {
            const translatedValue = translateText(element.value);
            if (translatedValue !== element.value) {
                element.value = translatedValue;
            }
        }
    });
}

/**
 * Translate bulk action interface elements
 */
function translateBulkActions() {
    // Translate action selector dropdown
    const actionSelect = document.querySelector('select[name="action"]');
    if (actionSelect) {
        actionSelect.querySelectorAll('option').forEach(option => {
            const text = option.textContent.trim();
            const translated = translateText(text);
            if (translated !== text) {
                option.textContent = translated;
            }
        });
    }
    
    // Translate action buttons (Go button)
    document.querySelectorAll('button[name="index"], input[name="index"]').forEach(button => {
        if (button.value && translateText(button.value) !== button.value) {
            button.value = translateText(button.value);
        }
        if (button.textContent && translateText(button.textContent.trim()) !== button.textContent.trim()) {
            button.textContent = translateText(button.textContent.trim());
        }
    });
    
    // Translate selection counter text
    document.querySelectorAll('.action-counter').forEach(counter => {
        const text = counter.textContent.trim();
        const translated = translateText(text);
        if (translated !== text) {
            counter.textContent = translated;
        }
    });
    
    // Translate "Select all" checkbox labels and related text
    document.querySelectorAll('label').forEach(label => {
        if (label.textContent.includes('Select all') || label.textContent.includes('select all')) {
            const text = label.textContent.trim();
            const translated = translateText(text);
            if (translated !== text) {
                label.textContent = translated;
            }
        }
    });
    
    // Translate any span or div elements that contain bulk action text
    document.querySelectorAll('.actions span, .actions div, .action-row span').forEach(element => {
        const text = element.textContent.trim();
        if (text) {
            const translated = translateText(text);
            if (translated !== text) {
                element.textContent = translated;
            }
        }
    });
}

/**
 * Translate form elements (placeholders, values, etc.)
 */
function translateFormElements() {
    // Translate placeholders
    document.querySelectorAll('input[placeholder], textarea[placeholder]').forEach(el => {
        const placeholder = el.getAttribute('placeholder');
        if (placeholder && VIETNAMESE_TRANSLATIONS[placeholder]) {
            el.setAttribute('placeholder', VIETNAMESE_TRANSLATIONS[placeholder]);
        }
    });

    // Translate button values
    document.querySelectorAll('input[type="submit"], input[type="button"], button').forEach(el => {
        if (el.value && VIETNAMESE_TRANSLATIONS[el.value]) {
            el.value = VIETNAMESE_TRANSLATIONS[el.value];
        }
        if (el.textContent && VIETNAMESE_TRANSLATIONS[el.textContent.trim()]) {
            el.textContent = VIETNAMESE_TRANSLATIONS[el.textContent.trim()];
        }
    });

    // Translate select options
    document.querySelectorAll('option').forEach(el => {
        const text = el.textContent.trim();
        if (text && VIETNAMESE_TRANSLATIONS[text]) {
            el.textContent = VIETNAMESE_TRANSLATIONS[text];
        }
    });
}

/**
 * Translate common attributes like title, alt, etc.
 */
function translateAttributes() {
    document.querySelectorAll('[title]').forEach(el => {
        const title = el.getAttribute('title');
        if (title && VIETNAMESE_TRANSLATIONS[title]) {
            el.setAttribute('title', VIETNAMESE_TRANSLATIONS[title]);
        }
    });

    document.querySelectorAll('[alt]').forEach(el => {
        const alt = el.getAttribute('alt');
        if (alt && VIETNAMESE_TRANSLATIONS[alt]) {
            el.setAttribute('alt', VIETNAMESE_TRANSLATIONS[alt]);
        }
    });
}

/**
 * Handle bulk action interface interactions
 */
function setupBulkActionHandlers() {
    // Handle checkbox changes for selection counter
    document.addEventListener('change', function(event) {
        if (event.target.type === 'checkbox' && (event.target.name === '_selected_action' || event.target.classList.contains('action-select'))) {
            // Delay translation to allow counter to update
            setTimeout(translateBulkActions, 50);
        }
    });
    
    // Handle select all checkbox
    document.addEventListener('change', function(event) {
        if (event.target.id === 'action-toggle') {
            // Delay translation to allow counter to update
            setTimeout(translateBulkActions, 50);
        }
    });
    
    // Handle action dropdown changes
    document.addEventListener('change', function(event) {
        if (event.target.name === 'action') {
            setTimeout(translateBulkActions, 50);
        }
    });
}

/**
 * Initialize translation system
 */
function initVietnameseTranslation() {
    // Initial translation
    translatePage();
    
    // Set up bulk action handlers
    setupBulkActionHandlers();
    
    // Set up observer for dynamically loaded content
    const observer = new MutationObserver(function(mutations) {
        let shouldTranslate = false;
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
        
        if (shouldTranslate) {
            // Delay translation to let DOM settle
            setTimeout(translatePage, 100);
        }
    });

    // Start observing
    observer.observe(document.body, {
        childList: true,
        subtree: true,
        characterData: true
    });
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initVietnameseTranslation);
} else {
    initVietnameseTranslation();
}