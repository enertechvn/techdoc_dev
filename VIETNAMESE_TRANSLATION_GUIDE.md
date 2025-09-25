# Vietnamese Translation System - User Guide

## Overview
TechDoc now includes a comprehensive Vietnamese translation system using JavaScript-based real-time DOM translation. This provides instant Vietnamese translations for all admin interface elements.

## Translation Dictionary File
**File:** `/static/js/vietnamese_translator.js`

This file contains a comprehensive dictionary with 179+ Vietnamese translations covering:
- Model names and sections  
- Admin interface buttons and actions
- Form fields and labels
- Status messages and notifications
- Navigation elements
- Bulk operation interfaces

## Key Features

### 1. Real-Time Translation
- Automatically translates page content as it loads
- No page refresh required
- Works with dynamically loaded content (AJAX)

### 2. Comprehensive Coverage
- **Models**: Documents → Tài liệu, Series → Dòng SP, etc.
- **Actions**: Add → Thêm, Delete → Xóa, Save → Lưu
- **Fields**: Title → Tiêu đề, Description → Mô tả
- **Status**: Active → Hoạt động, Inactive → Không hoạt động
- **Navigation**: Home → Trang chủ, Administration → Quản trị

### 3. Dynamic Content Support
Uses MutationObserver to detect and translate new content added to the page, ensuring AJAX-loaded elements are also translated.

### 4. Pattern Matching
Supports complex message patterns with variables, such as:
- "Selected {count} items" → "Đã chọn {count} mục"
- "Are you sure you want to delete" → "Bạn có chắc muốn xóa"

## How to Add New Translations

### Step 1: Edit the Dictionary
Open `/static/js/vietnamese_translator.js` and add new entries to the `VIETNAMESE_TRANSLATIONS` object:

```javascript
const VIETNAMESE_TRANSLATIONS = {
    // Existing translations...
    'New English Term': 'Thuật ngữ tiếng Việt mới',
    'Another Term': 'Thuật ngữ khác',
};
```

### Step 2: Collect Static Files
Run the Django command to update static files:
```bash
python manage.py collectstatic --noinput
```

### Step 3: Refresh Page
The new translations will be active immediately when you refresh the admin interface.

## Translation Examples

### Common Admin Terms
- **Documents**: Tài liệu
- **Add**: Thêm  
- **Edit**: Sửa
- **Delete**: Xóa
- **Save**: Lưu
- **Cancel**: Hủy
- **View**: Xem
- **Search**: Tìm kiếm

### Status and Actions
- **Active**: Hoạt động
- **Inactive**: Không hoạt động
- **Published**: Đã xuất bản
- **Draft**: Bản nháp
- **Completed**: Hoàn thành
- **Pending**: Chờ xử lý

### Form Fields
- **Title**: Tiêu đề
- **Description**: Mô tả
- **Created at**: Ngày tạo
- **Updated at**: Ngày cập nhật
- **File**: Tập tin
- **Status**: Trạng thái

## System Integration

### Template Integration
The translation script is automatically loaded via `templates/admin/base_site.html`:
```html
{% block extrahead %}
    {{ block.super }}
    <script src="{% static 'js/vietnamese_translator.js' %}"></script>
{% endblock %}
```

### Performance
- **Client-side processing**: No server overhead
- **Cached translations**: Dictionary loaded once per session  
- **Efficient DOM scanning**: Only processes visible text elements
- **Memory optimized**: Uses efficient string replacement algorithms

## Maintenance

### Adding Missing Terms
1. Notice untranslated text in the interface
2. Add the exact English text as a key in the dictionary
3. Provide the Vietnamese translation as the value
4. Collect static files and refresh

### Best Practices  
- Use exact text matches (case-sensitive)
- Keep translations concise and consistent
- Test translations in context
- Update dictionary regularly as new features are added

## Technical Notes

### Browser Compatibility
Works in all modern browsers supporting:
- ES6 JavaScript features
- MutationObserver API  
- DOM manipulation methods

### Fallback Behavior
- Missing translations display original English text
- No errors thrown for untranslated content
- Graceful degradation if script fails to load

The Vietnamese translation system provides a seamless, maintainable solution for localizing the TechDoc admin interface without requiring Django template modifications or server-side changes.