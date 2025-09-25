from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User, Group
from django.utils.html import format_html
from django.contrib import messages
from django.db.models import Q, Max, Min
from django.urls import path, reverse
from django.shortcuts import get_object_or_404, render
from django.http import HttpResponseRedirect, JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from datetime import timedelta
import secrets
import string
from unfold.admin import ModelAdmin as UnfoldModelAdmin
from django.contrib.admin import ModelAdmin
from django.contrib.admin import SimpleListFilter
from django import forms
from django.core.exceptions import ValidationError
from datetime import datetime, date
from .models import (
    Series, Efficiency, Output, Pole, Mounting, FrameSize, DocumentType,
    Document, UploadQueue, SystemConfig, AuditLog, UploadLog, UserSession, SystemHealth,
    SystemHealthDashboard, DatabasePerformance, UserActivityMonitoring, PerformanceMonitoring,
    PasswordResetToken
)
from .services import UserImportService


class DateRangeFilter(SimpleListFilter):
    """Custom filter to allow date range filtering"""
    title = 'created date'
    parameter_name = 'created_at_range'
    
    def lookups(self, request, model_admin):
        return (
            ('today', 'Today'),
            ('week', 'Past 7 days'),
            ('month', 'Past 30 days'),
            ('quarter', 'Past 3 months'),
            ('year', 'Past year'),
        )
    
    def queryset(self, request, queryset):
        from datetime import datetime, timedelta
        from django.utils import timezone
        
        if self.value() == 'today':
            # Get current UTC+7 date and convert to UTC range for filtering
            utc_plus_7 = timezone.now() + timedelta(hours=7)
            today = utc_plus_7.date()
            # Convert to UTC range for database query
            start_utc = timezone.make_aware(datetime.combine(today, datetime.min.time())) - timedelta(hours=7)
            end_utc = timezone.make_aware(datetime.combine(today, datetime.max.time())) - timedelta(hours=7)
            return queryset.filter(created_at__gte=start_utc, created_at__lte=end_utc)
        elif self.value() == 'week':
            week_ago = timezone.now() - timedelta(days=7)
            return queryset.filter(created_at__gte=week_ago)
        elif self.value() == 'month':
            month_ago = timezone.now() - timedelta(days=30)
            return queryset.filter(created_at__gte=month_ago)
        elif self.value() == 'quarter':
            quarter_ago = timezone.now() - timedelta(days=90)
            return queryset.filter(created_at__gte=quarter_ago)
        elif self.value() == 'year':
            year_ago = timezone.now() - timedelta(days=365)
            return queryset.filter(created_at__gte=year_ago)
        
        return queryset


# Unregister default User admin
admin.site.unregister(User)
admin.site.unregister(Group)


class UserAdmin(BaseUserAdmin, UnfoldModelAdmin):
    """EspoCRM-style User admin with email functionality"""
    
    # Clean list display
    list_display = ['username', 'email', 'first_name', 'last_name', 'groups_display', 'is_active', 'date_joined']
    list_filter = ['is_active', 'is_staff', 'groups', 'date_joined']
    search_fields = ['username', 'first_name', 'last_name', 'email']
    ordering = ['-date_joined']
    
    def groups_display(self, obj):
        """Display user groups"""
        groups = obj.groups.filter(name__startswith='TechDoc')
        if groups:
            group_names = [group.name.replace('TechDoc ', '') for group in groups]
            return format_html('<span class="badge badge-info">{}</span>', ', '.join(group_names))
        return format_html('<span class="badge badge-secondary">No Role</span>')
    groups_display.short_description = 'TechDoc Role'
    
    # EspoCRM-style fieldsets with required fields
    fieldsets = (
        ('User Information', {
            'fields': ('username', 'password', 'first_name', 'last_name', 'email')
        }),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'groups'),
        }),
        ('Important dates', {
            'fields': ('last_login', 'date_joined'),
            'classes': ('collapse',)
        }),
    )
    
    add_fieldsets = (
        ('Create New User', {
            'classes': ('wide',),
            'fields': ('username', 'first_name', 'last_name', 'email', 'password1', 'password2', 'groups', 'is_active', 'is_staff'),
            'description': 'Password fields are pre-filled with auto-generated secure password. System will email login credentials to user. Staff status is auto-set for TechDoc users.'
        }),
    )
    
    def get_form(self, request, obj=None, **kwargs):
        """Override to make required fields required and pre-fill passwords for new users"""
        form = super().get_form(request, obj, **kwargs)
        
        # For new users (obj is None), pre-fill password fields and set staff default
        if obj is None:
            generated_password = UserImportService.generate_password()
            if 'password1' in form.base_fields:
                form.base_fields['password1'].initial = generated_password
                form.base_fields['password1'].help_text = 'Auto-generated secure password (will be emailed to user)'
            if 'password2' in form.base_fields:
                form.base_fields['password2'].initial = generated_password
                form.base_fields['password2'].help_text = 'Confirm auto-generated password'
            # Default to staff=True for new users (will be adjusted based on groups)
            if 'is_staff' in form.base_fields:
                form.base_fields['is_staff'].initial = True
                form.base_fields['is_staff'].help_text = 'Required for admin access. Auto-managed for TechDoc users.'
        
        # Make required fields required for all users (new and existing)
        if 'email' in form.base_fields:
            form.base_fields['email'].required = True
            form.base_fields['email'].help_text = 'Required. Used for sending login credentials.'
        if 'first_name' in form.base_fields:
            form.base_fields['first_name'].required = True  
            form.base_fields['first_name'].help_text = 'Required. User\'s first name.'
        if 'last_name' in form.base_fields:
            form.base_fields['last_name'].required = True
            form.base_fields['last_name'].help_text = 'Required. User\'s last name.'
            
        return form
    
    def save_model(self, request, obj, form, change):
        """Override to handle password generation and saving"""
        # Generate password for new users
        if not change:
            password = UserImportService.generate_password()
            obj.set_password(password)
            # Store password in request for potential email sending
            request._generated_password = password
            
        # Ensure staff status for TechDoc users
        super().save_model(request, obj, form, change)
        
        # Handle groups after save to ensure user exists
        if obj.groups.filter(name__startswith='TechDoc').exists():
            obj.is_staff = True
            obj.save()
        
        # Send welcome email for new users if they have email
        if not change and obj.email and hasattr(request, '_generated_password'):
            success = UserImportService.send_welcome_email(obj, request._generated_password)
            if success:
                from django.contrib import messages
                messages.success(request, f'Welcome email sent to {obj.email}')
    
    
    
    def assign_admin_role(self, request, queryset):
        """Assign TechDoc Admin role"""
        try:
            admin_group = Group.objects.get(name='TechDoc Admin')
            for user in queryset:
                user.groups.clear()
                user.groups.add(admin_group)
                user.is_staff = True
                user.save()
            self.message_user(request, f'Assigned Admin role to {queryset.count()} users.')
        except Group.DoesNotExist:
            self.message_user(request, 'TechDoc Admin group not found.', level=messages.ERROR)
    assign_admin_role.short_description = 'Assign Admin role'
    
    def assign_user_role(self, request, queryset):
        """Assign TechDoc User role"""
        try:
            user_group = Group.objects.get(name='TechDoc User')
            for user in queryset:
                user.groups.clear()
                user.groups.add(user_group)
                user.is_staff = True
                user.save()
            self.message_user(request, f'Assigned User role to {queryset.count()} users.')
        except Group.DoesNotExist:
            self.message_user(request, 'TechDoc User group not found.', level=messages.ERROR)
    assign_user_role.short_description = 'Assign User role'
    
    def send_account_emails(self, request, queryset):
        """Send account info emails to selected users"""
        success_count = 0
        error_count = 0
        
        for user in queryset:
            if user.email:
                password = UserImportService.generate_password()
                user.set_password(password)
                user.save()
                
                if UserImportService.send_welcome_email(user, password):
                    success_count += 1
                else:
                    error_count += 1
            else:
                error_count += 1
        
        if success_count:
            self.message_user(request, f'✅ Generated new passwords and sent {success_count} account emails.')
        if error_count:
            self.message_user(request, f'❌ Failed to send {error_count} emails (missing email or send failures).', level=messages.ERROR)
    send_account_emails.short_description = '📧 Reset passwords & send account emails'
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        """Override to add CSS for wider email field"""
        extra_context = extra_context or {}
        extra_context['custom_css'] = """
        <style>
            input[name="email"], #id_email, .field-email input, input[type="email"] {
                min-width: 400px !important;
                width: 400px !important;
            }
        </style>
        """
        return super().change_view(request, object_id, form_url, extra_context)
    
    def add_view(self, request, form_url='', extra_context=None):
        """Override add view to include CSS"""
        extra_context = extra_context or {}
        extra_context['custom_css'] = """
        <style>
            input[name="email"], #id_email, .field-email input, input[type="email"] {
                min-width: 400px !important;
                width: 400px !important;
            }
        </style>
        """
        return super().add_view(request, form_url, extra_context)
    
    def get_urls(self):
        """Add custom URLs for password reset functionality"""
        urls = super().get_urls()
        custom_urls = [
            path(
                '<path:object_id>/send-password-reset/',
                self.admin_site.admin_view(self.send_password_reset_view),
                name='auth_user_send_password_reset',
            ),
        ]
        return custom_urls + urls
    
    def send_password_reset_view(self, request, object_id):
        """Handle password reset token generation and email sending"""
        if request.method != 'POST':
            return JsonResponse({'success': False, 'message': 'Method not allowed'}, status=405)
        
        try:
            user = get_object_or_404(User, pk=object_id)
            
            # Check if user has email
            if not user.email:
                return JsonResponse({
                    'success': False, 
                    'message': 'Người dùng không có địa chỉ email.'
                })
            
            # Generate secure token
            token_string = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(64))
            
            # Set expiration time (24 hours from now)
            expires_at = timezone.now() + timedelta(hours=24)
            
            # Create password reset token
            reset_token = PasswordResetToken.objects.create(
                user=user,
                token=token_string,
                created_by=request.user,
                expires_at=expires_at
            )
            
            # Send email
            email_sent = UserImportService.send_password_reset_email(user, reset_token, request)
            
            if email_sent:
                return JsonResponse({
                    'success': True,
                    'message': f'✅ Link đổi mật khẩu đã được gửi tới {user.email} thành công! Link sẽ hết hạn sau 24 giờ. Người dùng sẽ nhận được email với hướng dẫn thay đổi mật khẩu.'
                })
            else:
                # Delete the token if email failed
                reset_token.delete()
                return JsonResponse({
                    'success': False,
                    'message': 'Không thể gửi email. Vui lòng kiểm tra cấu hình email hệ thống.'
                })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Đã xảy ra lỗi: {str(e)}'
            })
    
    def save_related(self, request, form, formsets, change):
        """Override to handle group assignments and ensure staff status"""
        super().save_related(request, form, formsets, change)

        # After groups are saved, check if user needs staff status
        obj = form.instance
        if obj.groups.filter(name__startswith='TechDoc').exists():
            if not obj.is_staff:
                obj.is_staff = True
                obj.save()
                from django.contrib import messages
                messages.info(request, f'Automatically set staff status for {obj.username} (TechDoc user)')
        elif obj.is_staff and not obj.is_superuser:
            # If user is no longer in TechDoc groups and not a superuser, remove staff status
            if not obj.groups.filter(name__startswith='TechDoc').exists():
                obj.is_staff = False
                obj.save()
                from django.contrib import messages
                messages.info(request, f'Removed staff status for {obj.username} (no longer TechDoc user)')

    actions = ['delete_selected', 'assign_admin_role', 'assign_user_role', 'send_account_emails']


class GroupAdmin(UnfoldModelAdmin):
    """Simple Group admin"""
    list_display = ['name', 'permissions_count']
    search_fields = ['name']
    filter_horizontal = ['permissions']
    
    def permissions_count(self, obj):
        return obj.permissions.count()
    permissions_count.short_description = 'Permissions'


# Register User and Group admin
admin.site.register(User, UserAdmin)
admin.site.register(Group, GroupAdmin)


class SortableMetadataAdminMixin:
    """Mixin for adding move up/down functionality to sortable metadata models"""
    
    def move_actions(self, obj):
        """Display move up/down arrows"""
        up_url = reverse(f'admin:{obj._meta.app_label}_{obj._meta.model_name}_move_up', args=[obj.pk])
        down_url = reverse(f'admin:{obj._meta.app_label}_{obj._meta.model_name}_move_down', args=[obj.pk])
        
        return format_html(
            '<a href="{}" title="Move up" style="color: #2196F3; text-decoration: none; margin-right: 8px;">'
            '<span class="material-symbols-outlined" style="font-size: 18px;">keyboard_arrow_up</span></a>'
            '<a href="{}" title="Move down" style="color: #2196F3; text-decoration: none;">'
            '<span class="material-symbols-outlined" style="font-size: 18px;">keyboard_arrow_down</span></a>',
            up_url, down_url
        )
    move_actions.short_description = 'Move'
    move_actions.admin_order_field = 'display_order'
    
    def get_urls(self):
        """Add custom URLs for move up/down actions"""
        urls = super().get_urls()
        custom_urls = [
            path(
                '<path:object_id>/move_up/',
                self.admin_site.admin_view(self.move_up_view),
                name=f'{self.model._meta.app_label}_{self.model._meta.model_name}_move_up',
            ),
            path(
                '<path:object_id>/move_down/',
                self.admin_site.admin_view(self.move_down_view),
                name=f'{self.model._meta.app_label}_{self.model._meta.model_name}_move_down',
            ),
        ]
        return custom_urls + urls
    
    def move_up_view(self, request, object_id):
        """Move item up in display order"""
        obj = get_object_or_404(self.model, pk=object_id)
        
        # Find the item with the next smaller display_order
        previous_obj = self.model.objects.filter(
            display_order__lt=obj.display_order
        ).order_by('-display_order').first()
        
        if previous_obj:
            # Swap display_order values
            obj.display_order, previous_obj.display_order = previous_obj.display_order, obj.display_order
            obj.save()
            previous_obj.save()
        
        return HttpResponseRedirect(reverse(f'admin:{self.model._meta.app_label}_{self.model._meta.model_name}_changelist'))
    
    def move_down_view(self, request, object_id):
        """Move item down in display order"""
        obj = get_object_or_404(self.model, pk=object_id)
        
        # Find the item with the next larger display_order
        next_obj = self.model.objects.filter(
            display_order__gt=obj.display_order
        ).order_by('display_order').first()
        
        if next_obj:
            # Swap display_order values
            obj.display_order, next_obj.display_order = next_obj.display_order, obj.display_order
            obj.save()
            next_obj.save()
        
        return HttpResponseRedirect(reverse(f'admin:{self.model._meta.app_label}_{self.model._meta.model_name}_changelist'))


@admin.register(Series)
class SeriesAdmin(SortableMetadataAdminMixin, UnfoldModelAdmin):
    list_display = ['code', 'label', 'display_order', 'move_actions', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['code', 'label', 'description']
    ordering = ['display_order', 'code']
    actions = ['delete_selected']


@admin.register(Efficiency)
class EfficiencyAdmin(SortableMetadataAdminMixin, UnfoldModelAdmin):
    list_display = ['code', 'label', 'display_order', 'move_actions', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['code', 'label']
    ordering = ['display_order', 'code']
    actions = ['delete_selected']


@admin.register(Output)
class OutputAdmin(SortableMetadataAdminMixin, UnfoldModelAdmin):
    list_display = ['code', 'label', 'power_kw', 'power_hp', 'display_order', 'move_actions', 'is_active']
    list_filter = ['is_active', 'created_at']
    search_fields = ['code', 'label']
    ordering = ['display_order', 'power_kw']
    actions = ['delete_selected']


@admin.register(Pole)
class PoleAdmin(SortableMetadataAdminMixin, UnfoldModelAdmin):
    list_display = ['code', 'label', 'rpm', 'display_order', 'move_actions', 'is_active']
    list_filter = ['is_active', 'created_at']
    search_fields = ['code', 'label']
    ordering = ['display_order', 'code']


@admin.register(Mounting)
class MountingAdmin(SortableMetadataAdminMixin, UnfoldModelAdmin):
    list_display = ['code', 'label', 'display_order', 'move_actions', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['code', 'label']
    ordering = ['display_order', 'code']


@admin.register(FrameSize)
class FrameSizeAdmin(SortableMetadataAdminMixin, UnfoldModelAdmin):
    list_display = ['code', 'label', 'display_order', 'move_actions', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['code', 'label']
    ordering = ['display_order', 'code']


@admin.register(DocumentType)
class DocumentTypeAdmin(SortableMetadataAdminMixin, UnfoldModelAdmin):
    list_display = ['code', 'label', 'file_extensions', 'display_order', 'move_actions', 'is_active']
    list_filter = ['is_active', 'created_at']
    search_fields = ['code', 'label', 'file_extensions']
    ordering = ['display_order', 'code']


class DocumentAdminForm(forms.ModelForm):
    """Custom form for Document with metadata validation"""
    
    class Meta:
        model = Document
        fields = '__all__'
    
    def clean(self):
        """Validate that all 7 metadata fields are present"""
        cleaned_data = super().clean()
        
        # Check for missing metadata fields
        metadata_fields = [
            ('series', 'Series'),
            ('efficiency', 'Efficiency'),
            ('output', 'Output'),
            ('pole', 'Pole'),
            ('mounting', 'Mounting'),
            ('frame_size', 'Frame Size'),
            ('document_type', 'Document Type'),
        ]
        
        missing_fields = []
        for field_name, field_display in metadata_fields:
            if not cleaned_data.get(field_name):
                missing_fields.append(field_display)
        
        if missing_fields:
            error_msg = f"Missing {', '.join(missing_fields)}."
            raise forms.ValidationError(error_msg)
        
        # If all metadata fields are present, prepare for filename recomposition
        if len(missing_fields) == 0:
            from .services import FilenameParsingService
            new_filename = FilenameParsingService.recompose_filename(
                cleaned_data.get('series'),
                cleaned_data.get('frame_size'),
                cleaned_data.get('pole'),
                cleaned_data.get('output'),
                cleaned_data.get('mounting'),
                cleaned_data.get('efficiency'),
                cleaned_data.get('document_type'),
                cleaned_data.get('original_filename')
            )
            
            if new_filename:
                # Step 3b: Validate if newly recomposed filename is duplicated (ignoring version part)
                current_instance = self.instance
                new_core_filename = FilenameParsingService.extract_core_filename(new_filename)
                duplicate_of_filename = None
                
                # Check if any existing document has the same core filename (ignoring version)
                existing_documents = Document.objects.all()
                # Exclude current document if this is an update (not a new document)
                if current_instance and current_instance.pk:
                    existing_documents = existing_documents.exclude(pk=current_instance.pk)
                
                for doc in existing_documents:
                    existing_core = FilenameParsingService.extract_core_filename(doc.original_filename)
                    if new_core_filename.lower() == existing_core.lower():
                        duplicate_of_filename = doc.original_filename
                        break
                
                # Step 3c: If duplicated, show error message
                if duplicate_of_filename:
                    error_msg = f"Filename conflict: The recomposed filename '{new_filename}' has the same core components (ignoring version) as existing document '{duplicate_of_filename}'. Please modify one of the metadata fields to create a unique filename."
                    raise forms.ValidationError(error_msg)
                
                # Set filename and status to completed
                cleaned_data['original_filename'] = new_filename
                # The status will be set in the save_model method of DocumentAdmin
        
        return cleaned_data


@admin.register(Document)
class DocumentAdmin(UnfoldModelAdmin):
    # Use custom form for validation
    form = DocumentAdminForm
    
    # Base columns for admin (with status)
    admin_base_columns = ['original_filename', 'series_code', 'efficiency_code', 'output_code', 'pole_code', 'mounting_code', 'frame_size_code', 'status_display']
    # Base columns for user (with document_type instead of status)
    user_base_columns = ['original_filename', 'series_code', 'efficiency_code', 'output_code', 'pole_code', 'mounting_code', 'frame_size_code', 'document_type_code']
    
    # Role-specific list_display will be set dynamically in get_list_display()
    # list_filter will be set dynamically in get_list_filter() based on user role
    search_fields = ['title', 'original_filename', 'extracted_text', 'parsed_series', 'parsed_output', 'parsed_frame_size', 'series__label', 'document_type__label']
    ordering = ['original_filename']
    readonly_fields = ['file_hash', 'file_size', 'created_at', 'updated_at', 'file_size_display', 'file_preview']
    # Actions will be set dynamically in get_actions() based on user role
    
    def file_preview(self, obj):
        """Display file preview with download/view links"""
        if obj.file:
            from django.urls import reverse
            download_url = reverse('documents:serve_file_download', args=[obj.id])
            file_ext = obj.file_extension.lower()
            preview_html = f'<a href="{download_url}" target="_blank" title="Download file">'
            
            if file_ext == 'pdf':
                preview_html += '📄 PDF'
            elif file_ext in ['dwg', 'dxf']:
                preview_html += '📐 CAD'
            else:
                preview_html += '📎 File'
            
            preview_html += '</a>'
            
            # Add PDF viewer button for PDF files
            if file_ext == 'pdf':
                secure_pdf_url = f'/documents/pdf/{obj.id}/'
                preview_html += f' | <a href="javascript:void(0)" onclick="openPDFViewer(\'{secure_pdf_url}\', \'{obj.original_filename}\')" title="View PDF">👁️ View</a>'
            
            return format_html(preview_html)
        return format_html('<span style="color: #999;">No file</span>')
    file_preview.short_description = 'File'
    file_preview.admin_order_field = 'original_filename'
    
    def status_display(self, obj):
        """Display status with color coding"""
        status_colors = {
            'completed': '#28a745',
            'misnamed': '#ffc107', 
            'dupnamed': '#dc3545',
        }
        color = status_colors.get(obj.status, '#6c757d')
        status_text = obj.get_status_display() if obj.status else 'Processing'
        return format_html('<span style="color: {}; font-weight: bold;">{}</span>', color, status_text)
    status_display.short_description = 'Status'
    status_display.admin_order_field = 'status'
    
    def file_size_display(self, obj):
        """Display file size in human readable format"""
        if obj.file_size:
            if obj.file_size < 1024:
                return f"{obj.file_size} B"
            elif obj.file_size < 1024 * 1024:
                return f"{obj.file_size / 1024:.1f} KB"
            else:
                return f"{obj.file_size / (1024 * 1024):.1f} MB"
        return "-"
    file_size_display.short_description = 'Size'
    file_size_display.admin_order_field = 'file_size'
    
    def series_code(self, obj):
        """Display series code instead of label"""
        return obj.series.code if obj.series else '-'
    series_code.short_description = 'Series'
    series_code.admin_order_field = 'series__code'
    
    def efficiency_code(self, obj):
        """Display efficiency code instead of label"""
        return obj.efficiency.code if obj.efficiency else '-'
    efficiency_code.short_description = 'Efficiency'
    efficiency_code.admin_order_field = 'efficiency__code'
    
    def output_code(self, obj):
        """Display output code instead of label"""
        return obj.output.code if obj.output else '-'
    output_code.short_description = 'Output'
    output_code.admin_order_field = 'output__code'
    
    def pole_code(self, obj):
        """Display pole code instead of label"""
        return obj.pole.code if obj.pole else '-'
    pole_code.short_description = 'Pole'
    pole_code.admin_order_field = 'pole__code'
    
    def mounting_code(self, obj):
        """Display mounting code instead of label"""
        return obj.mounting.code if obj.mounting else '-'
    mounting_code.short_description = 'Mounting'
    mounting_code.admin_order_field = 'mounting__code'
    
    def frame_size_code(self, obj):
        """Display frame size code instead of label"""
        return obj.frame_size.code if obj.frame_size else '-'
    frame_size_code.short_description = 'Frame Size'
    frame_size_code.admin_order_field = 'frame_size__code'
    
    def document_type_code(self, obj):
        """Display document type code instead of label"""
        return obj.document_type.code if obj.document_type else '-'
    document_type_code.short_description = 'Document Type'
    document_type_code.admin_order_field = 'document_type__code'
    
    def is_active_display(self, obj):
        """Display is_active as checkmark for admin view"""
        if obj.is_active:
            return format_html('<span style="color: #28a745;">✓</span>')
        else:
            return format_html('<span style="color: #dc3545;">✗</span>')
    is_active_display.short_description = 'Active'
    is_active_display.admin_order_field = 'is_active'
    
    def download_link(self, obj):
        """Display download link for user view"""
        if obj.file:
            from django.urls import reverse
            download_url = reverse('documents:serve_file_download', args=[obj.id])
            return format_html(
                '<a href="{}" title="Download {}" style="color: #2196F3; text-decoration: none;">📥</a>',
                download_url,
                obj.original_filename
            )
        return format_html('<span style="color: #999;">-</span>')
    download_link.short_description = 'Download'
    download_link.admin_order_field = 'original_filename'
    
    def updated_at_display(self, obj):
        """Display formatted updated_at timestamp for admin view in UTC+7"""
        if obj.updated_at:
            from datetime import timedelta
            # Convert UTC to UTC+7 by adding 7 hours
            local_time = obj.updated_at + timedelta(hours=7)
            return local_time.strftime('%d/%m/%y %H:%M')
        return '-'
    updated_at_display.short_description = 'Updated At'
    updated_at_display.admin_order_field = 'updated_at'
    
    def get_list_display(self, request):
        """Return different list_display based on user role"""
        # Check if user is admin (superuser or in TechDoc Admin group)
        is_admin = (request.user.is_superuser or 
                   request.user.groups.filter(name='TechDoc Admin').exists())
        
        if is_admin:
            # Admin view: admin base columns + is_active with checkmarks + updated_at
            return self.admin_base_columns + ['is_active_display', 'updated_at_display']
        else:
            # User view: user base columns (with document_type instead of status) + download link
            return self.user_base_columns + ['download_link']
    
    def get_list_filter(self, request):
        """Return different list_filter based on user role"""
        # Check if user is admin (superuser or in TechDoc Admin group)
        is_admin = (request.user.is_superuser or 
                   request.user.groups.filter(name='TechDoc Admin').exists())
        
        if is_admin:
            # Admin view: Show only status, created_at with date range, and is_active filters
            return ['status', DateRangeFilter, 'is_active']
        else:
            # User view: Show only created_at filter or hide filters completely
            return [DateRangeFilter]  # Change to [] to hide all filters for users
    
    def get_sortable_by(self, request):
        """Return different sortable fields based on user role"""
        # Check if user is admin
        is_admin = (request.user.is_superuser or 
                   request.user.groups.filter(name='TechDoc Admin').exists())
        
        if is_admin:
            # Admin sortable: includes status_display
            admin_sortable = ['original_filename', 'series_code', 'efficiency_code', 'output_code', 
                            'pole_code', 'mounting_code', 'frame_size_code', 'status_display']
            return admin_sortable + ['is_active_display', 'updated_at_display']
        else:
            # User sortable: includes document_type_code instead of status_display
            user_sortable = ['original_filename', 'series_code', 'efficiency_code', 'output_code', 
                           'pole_code', 'mounting_code', 'frame_size_code', 'document_type_code']
            return user_sortable + ['download_link']
    
    def mark_as_completed(self, request, queryset):
        """Mark selected documents as completed"""
        updated = queryset.update(status='completed')
        self.message_user(request, f'Marked {updated} documents as completed.')
    mark_as_completed.short_description = 'Mark as completed'
    
    def mark_as_misnamed(self, request, queryset):
        """Mark selected documents as misnamed"""
        updated = queryset.update(status='misnamed')
        self.message_user(request, f'Marked {updated} documents as misnamed.')
    mark_as_misnamed.short_description = 'Mark as misnamed'
    
    fieldsets = (
        (None, {  # Headless section at the top
            'fields': ('original_filename', 'status')
        }),
        ('Metadata Classification', {
            'fields': ('series', 'efficiency', 'output', 'pole', 'mounting', 'frame_size', 'document_type')
        }),
        ('Basic Information', {
            'fields': ('title', 'file', 'upload_status_message')
        }),
        ('File Information', {
            'fields': ('file_size_display', 'file_hash', 'thumbnail'),
            'classes': ('collapse',)
        }),
        ('Content Extraction', {
            'fields': ('extracted_text',),
            'classes': ('collapse',),
            'description': 'Text content extracted from the document for search purposes'
        }),
        ('Filename Analysis', {
            'fields': ('parsed_series', 'parsed_output', 'parsed_frame_size', 'parsed_pole', 
                      'parsed_mounting', 'parsed_efficiency', 'parsed_version'),
            'classes': ('collapse',),
            'description': 'Components parsed from the original filename'
        }),
        ('Additional Files', {
            'fields': ('secondary_files',),
            'classes': ('collapse',),
            'description': 'Related files (e.g., DWG version of PDF document)'
        }),
        ('System Information', {
            'fields': ('is_active', 'is_processing', 'created_by', 'updated_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    # Custom templates for PDF viewing and bulk upload functionality
    change_form_template = 'admin/documents/document/change_form.html'
    change_list_template = 'admin/documents/document/change_list.html'
    
    def save_model(self, request, obj, form, change):
        """Override save method to set user fields, handle status updates, and success messages"""
        # Set user fields for audit trail
        if not change:  # New object
            obj.created_by = request.user
        obj.updated_by = request.user
        
        # Check if filename was recomposed (comparing with original)
        original_filename = None
        if hasattr(form, 'initial') and 'original_filename' in form.initial:
            original_filename = form.initial['original_filename']
        
        filename_changed = (original_filename and 
                          obj.original_filename != original_filename)
        
        # If filename was recomposed successfully (passed all validations), set status to completed
        if filename_changed:
            obj.status = 'completed'
        
        super().save_model(request, obj, form, change)
        
        # Success messages
        if not change and obj.file:
            messages.success(request, f'Document "{obj.title}" uploaded successfully!')
        elif change and filename_changed:
            messages.success(request, f'Document updated with standardized filename: "{obj.original_filename}" and status set to Completed.')
        elif change:
            messages.success(request, f'Document "{obj.title}" updated successfully!')

    def response_change(self, request, obj):
        """Override to stay on the same page after save instead of redirecting to changelist"""
        if "_save" in request.POST:
            # Stay on the same page after saving
            return HttpResponseRedirect(request.get_full_path())
        else:
            # Use default behavior for "Save and continue editing" and "Save and add another"
            return super().response_change(request, obj)
    
    def get_form(self, request, obj=None, **kwargs):
        """Customize the form for better user experience"""
        form = super().get_form(request, obj, **kwargs)
        
        # Make title field not required since it can be auto-generated
        if 'title' in form.base_fields:
            form.base_fields['title'].required = False
            form.base_fields['title'].help_text = 'Leave blank to auto-generate from filename'
        
        # Add help text for file field
        if 'file' in form.base_fields:
            form.base_fields['file'].help_text = 'Upload PDF, DWG, or DXF files. File size and hash will be calculated automatically.'
        
        return form
    
    def get_navigation_context(self, request, obj):
        """Get previous and next document for navigation"""
        if not obj:
            return {}
        
        # Get the current queryset with same filtering/ordering as list view
        queryset = self.get_queryset(request)
        
        # Apply any filters from the changelist view
        if hasattr(request, '_saved_custom_params') and request._saved_custom_params:
            queryset = self.apply_custom_filters(request, queryset)
        
        # Get search query if exists
        search_query = request.GET.get('q', '')
        if search_query:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(title__icontains=search_query) |
                Q(original_filename__icontains=search_query) |
                Q(extracted_text__icontains=search_query)
            )
        
        # Order by the same field as list view (original_filename by default)
        queryset = queryset.order_by('original_filename')
        
        # Get all IDs in order
        doc_ids = list(queryset.values_list('id', flat=True))
        
        try:
            current_index = doc_ids.index(obj.id)
            prev_id = doc_ids[current_index - 1] if current_index > 0 else None
            next_id = doc_ids[current_index + 1] if current_index < len(doc_ids) - 1 else None
            
            navigation_context = {
                'has_navigation': True,
                'current_position': current_index + 1,
                'total_documents': len(doc_ids),
            }
            
            if prev_id:
                navigation_context['prev_url'] = f'/admin/documents/document/{prev_id}/change/'
                # Preserve changelist filters in navigation URL
                if request.GET:
                    params = request.GET.copy()
                    # Remove change-specific params
                    params.pop('_changelist_filters', None)
                    if params:
                        navigation_context['prev_url'] += f'?{params.urlencode()}'
            
            if next_id:
                navigation_context['next_url'] = f'/admin/documents/document/{next_id}/change/'
                # Preserve changelist filters in navigation URL
                if request.GET:
                    params = request.GET.copy()
                    params.pop('_changelist_filters', None)
                    if params:
                        navigation_context['next_url'] += f'?{params.urlencode()}'
                        
            return navigation_context
            
        except ValueError:
            # Current object not found in queryset
            return {}
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        """Override change view to add navigation context"""
        extra_context = extra_context or {}
        
        # Get the object
        try:
            obj = self.get_object(request, object_id)
            if obj:
                navigation_context = self.get_navigation_context(request, obj)
                extra_context.update(navigation_context)
        except:
            pass  # Continue without navigation if there's an error
        
        return super().change_view(request, object_id, form_url, extra_context)
    
    def changelist_view(self, request, extra_context=None):
        """Add filter choices to the template context"""
        extra_context = extra_context or {}
        
        # Add filter choices for the advanced filter panel
        extra_context.update({
            'series_choices': Series.objects.filter(is_active=True).order_by('display_order', 'label'),
            'efficiency_choices': Efficiency.objects.filter(is_active=True).order_by('display_order', 'label'),
            'output_choices': Output.objects.filter(is_active=True).order_by('display_order', 'power_kw'),
            'pole_choices': Pole.objects.filter(is_active=True).order_by('display_order', 'label'),
            'mounting_choices': Mounting.objects.filter(is_active=True).order_by('display_order', 'label'),
            'frame_size_choices': FrameSize.objects.filter(is_active=True).order_by('display_order', 'label'),
            'document_type_choices': DocumentType.objects.filter(is_active=True).order_by('display_order', 'label'),
        })
        
        return super().changelist_view(request, extra_context)
    
    def get_changelist_instance(self, request):
        """Clean custom parameters before Django admin processes them"""
        # Save custom parameters that would confuse Django admin
        custom_params = ['series_filter', 'efficiency_filter', 'output_filter', 
                        'frame_size_filter', 'mounting_filter', 'pole_filter', 'document_type_filter']
        
        saved_params = {}
        for param in custom_params:
            if param in request.GET:
                saved_params[param] = request.GET.getlist(param)
        
        # Store for later use
        request._saved_custom_params = saved_params
        
        # Clean request.GET for Django admin processing
        from django.http import QueryDict
        new_get = request.GET.copy()
        for param in saved_params.keys():
            if param in new_get:
                del new_get[param]
        
        # Temporarily modify request.GET
        original_get = request.GET
        request.GET = new_get
        
        try:
            changelist = super().get_changelist_instance(request)
        finally:
            # Restore original GET parameters  
            request.GET = original_get
            
        return changelist
    
    def get_queryset(self, request):
        """Apply advanced filters and role-based filtering to the queryset"""
        queryset = super().get_queryset(request)
        
        # Apply role-based filtering for TechDoc Users
        is_admin = (request.user.is_superuser or 
                   request.user.groups.filter(name='TechDoc Admin').exists())
        
        if not is_admin:
            # TechDoc Users only see completed and active documents
            queryset = queryset.filter(status='completed', is_active=True)
        
        # Apply custom filters if they exist
        if hasattr(request, '_saved_custom_params') and request._saved_custom_params:
            queryset = self.apply_custom_filters(request, queryset)
        
        return queryset
    
    def apply_custom_filters(self, request, queryset):
        """Apply the custom multi-select filters"""
        saved_params = request._saved_custom_params
        
        # Helper function to validate UUIDs
        import uuid
        def validate_uuids(uuid_list):
            valid_uuids = []
            for uid in uuid_list:
                try:
                    uuid.UUID(uid)
                    valid_uuids.append(uid)
                except (ValueError, TypeError):
                    continue
            return valid_uuids
        
        filter_mappings = {
            'series_filter': 'series__id__in',
            'efficiency_filter': 'efficiency__id__in', 
            'output_filter': 'output__id__in',
            'frame_size_filter': 'frame_size__id__in',
            'mounting_filter': 'mounting__id__in',
            'pole_filter': 'pole__id__in',
            'document_type_filter': 'document_type__id__in'
        }
        
        for param_name, field_lookup in filter_mappings.items():
            values = saved_params.get(param_name, [])
            if values:
                valid_values = validate_uuids(values)
                if valid_values:
                    filter_kwargs = {field_lookup: valid_values}
                    queryset = queryset.filter(**filter_kwargs)
        
        return queryset
    
    def get_actions(self, request):
        """Return different actions based on user role"""
        actions = super().get_actions(request)
        
        # Check if user is TechDoc Admin
        is_admin = (request.user.is_superuser or 
                   request.user.groups.filter(name='TechDoc Admin').exists())
        
        if is_admin:
            # TechDoc Admin gets all actions (keep existing delete_selected from super())
            # Add our custom actions
            actions['download_selected_zip'] = (DocumentAdmin.download_selected_zip, 'download_selected_zip', 'Download selected documents in ZIP')
            actions['mark_as_active'] = (DocumentAdmin.mark_as_active, 'mark_as_active', 'Mark selected documents as active')
            actions['mark_as_inactive'] = (DocumentAdmin.mark_as_inactive, 'mark_as_inactive', 'Mark selected documents as inactive')
        else:
            # TechDoc User gets limited actions - remove delete_selected and keep only our custom ones
            if 'delete_selected' in actions:
                del actions['delete_selected']
            actions['download_selected_zip'] = (DocumentAdmin.download_selected_zip, 'download_selected_zip', 'Download selected documents in ZIP')
        
        return actions
    
    def download_selected_zip(self, request, queryset):
        """Download selected documents as ZIP file"""
        import zipfile
        from django.http import HttpResponse
        from io import BytesIO
        import os
        
        # Create in-memory zip file
        zip_buffer = BytesIO()
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for document in queryset:
                if document.file:
                    try:
                        # Add file to zip with original filename
                        zip_file.write(document.file.path, document.original_filename)
                    except FileNotFoundError:
                        # Skip files that don't exist on disk
                        continue
        
        # Prepare response
        zip_buffer.seek(0)
        response = HttpResponse(zip_buffer, content_type='application/zip')
        response['Content-Disposition'] = f'attachment; filename="documents_{len(queryset)}_files.zip"'
        
        self.message_user(request, f'Downloaded {queryset.count()} documents as ZIP file.')
        return response
    
    download_selected_zip.short_description = 'Download selected documents in ZIP'
    
    def mark_as_active(self, request, queryset):
        """Mark selected documents as active"""
        updated = queryset.update(is_active=True)
        self.message_user(request, f'Marked {updated} documents as active.')
    
    mark_as_active.short_description = 'Mark selected documents as active'
    
    def mark_as_inactive(self, request, queryset):
        """Mark selected documents as inactive"""
        updated = queryset.update(is_active=False)
        self.message_user(request, f'Marked {updated} documents as inactive.')
    
    mark_as_inactive.short_description = 'Mark selected documents as inactive'
    
    def add_view(self, request, form_url='', extra_context=None):
        """Redirect add requests to bulk upload page"""
        from django.http import HttpResponseRedirect
        from django.urls import reverse
        return HttpResponseRedirect(reverse('admin:documents_document_bulk_upload'))
    
    def get_urls(self):
        """Add custom URLs for bulk upload functionality"""
        urls = super().get_urls()
        from django.urls import path
        from .views import bulk_upload_view, rejected_uploads_view
        
        custom_urls = [
            path('bulk-upload/', self.admin_site.admin_view(bulk_upload_view), name='documents_document_bulk_upload'),
            path('rejected-uploads/', self.admin_site.admin_view(rejected_uploads_view), name='documents_document_rejected_uploads'),
        ]
        return custom_urls + urls


@admin.register(UploadQueue)
class UploadQueueAdmin(UnfoldModelAdmin):
    list_display = ['batch_name', 'status', 'progress_display', 'created_by', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['batch_name', 'status_message']
    ordering = ['-created_at']
    readonly_fields = ['progress_percentage', 'created_at', 'updated_at']
    
    def progress_display(self, obj):
        return f"{obj.processed_files}/{obj.total_files} ({obj.progress_percentage:.1f}%)"
    progress_display.short_description = 'Progress'


@admin.register(SystemConfig)
class SystemConfigAdmin(UnfoldModelAdmin):
    list_display = ['key', 'category', 'config_type', 'value_preview', 'is_sensitive', 'updated_at']
    list_filter = ['category', 'config_type', 'is_sensitive']
    search_fields = ['key', 'description', 'value']
    ordering = ['category', 'key']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = [
        ('Basic Information', {
            'fields': ['key', 'category', 'config_type', 'description']
        }),
        ('Value Configuration', {
            'fields': ['value', 'is_sensitive'],
            'description': 'Enter the configuration value. The format depends on the selected type.'
        }),
        ('Timestamps', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        
        # Customize value field widget based on config_type
        if obj:
            config_type = obj.config_type
            if config_type == 'boolean':
                form.base_fields['value'].widget = forms.Select(choices=[
                    ('true', 'True'),
                    ('false', 'False')
                ])
                form.base_fields['value'].help_text = "Select true or false"
            elif config_type == 'password':
                form.base_fields['value'].widget = forms.PasswordInput()
                form.base_fields['value'].help_text = "Enter password (will be hidden)"
            elif config_type == 'json':
                form.base_fields['value'].widget = forms.Textarea(attrs={
                    'rows': 8, 
                    'cols': 80,
                    'placeholder': '{"key": "value"}'
                })
                form.base_fields['value'].help_text = "Enter valid JSON format"
            elif config_type in ['integer', 'float']:
                form.base_fields['value'].widget = forms.NumberInput()
                form.base_fields['value'].help_text = f"Enter a valid {config_type}"
            else:
                form.base_fields['value'].help_text = "Enter a string value"
        
        return form
    
    def value_preview(self, obj):
        """Show preview of value with type indication"""
        if obj.is_sensitive:
            return "••••••••"
        
        value = obj.value
        if len(value) > 50:
            value = value[:47] + "..."
        
        if obj.config_type == 'json':
            return f"JSON: {value}"
        elif obj.config_type == 'boolean':
            return f"Bool: {value}"
        elif obj.config_type in ['integer', 'float']:
            return f"{obj.config_type.title()}: {value}"
        else:
            return value
    value_preview.short_description = 'Value'
    
    def save_model(self, request, obj, form, change):
        # Validate the value before saving
        try:
            obj.clean()
            super().save_model(request, obj, form, change)
        except ValidationError as e:
            messages.error(request, f"Validation error: {e}")
            return
    
    actions = ['backup_configurations', 'export_configurations']
    
    def backup_configurations(self, request, queryset):
        """Create a backup of selected configurations"""
        import json
        from django.http import JsonResponse
        from datetime import datetime
        
        backup_data = {
            'backup_created': datetime.now().isoformat(),
            'backup_by': request.user.username,
            'configurations': []
        }
        
        for config in queryset:
            backup_data['configurations'].append({
                'key': config.key,
                'value': config.value,
                'config_type': config.config_type,
                'category': config.category,
                'description': config.description,
                'is_sensitive': config.is_sensitive,
            })
        
        # Store backup in SystemConfig itself
        backup_key = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        SystemConfig.objects.create(
            key=backup_key,
            value=json.dumps(backup_data),
            config_type='json',
            category='backups',
            description=f'Configuration backup created by {request.user.username}',
            is_sensitive=False
        )
        
        self.message_user(request, f"Backup created for {queryset.count()} configurations as '{backup_key}'")
    backup_configurations.short_description = "Backup selected configurations"
    
    def export_configurations(self, request, queryset):
        """Export configurations as JSON file"""
        import json
        from django.http import HttpResponse
        from datetime import datetime
        
        export_data = {
            'export_created': datetime.now().isoformat(),
            'export_by': request.user.username,
            'configurations': []
        }
        
        for config in queryset:
            config_data = {
                'key': config.key,
                'value': config.value if not config.is_sensitive else '***SENSITIVE***',
                'config_type': config.config_type,
                'category': config.category,
                'description': config.description,
                'is_sensitive': config.is_sensitive,
            }
            export_data['configurations'].append(config_data)
        
        response = HttpResponse(
            json.dumps(export_data, indent=2),
            content_type='application/json'
        )
        filename = f"system_config_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
    export_configurations.short_description = "Export configurations to JSON"
    
    def get_urls(self):
        """Add custom URLs for restore functionality"""
        urls = super().get_urls()
        custom_urls = [
            path('restore/', self.admin_site.admin_view(self.restore_configurations_view), name='documents_systemconfig_restore'),
        ]
        return custom_urls + urls
    
    def restore_configurations_view(self, request):
        """View for restoring configurations from backup"""
        if request.method == 'POST' and 'backup_key' in request.POST:
            backup_key = request.POST['backup_key']
            try:
                backup_config = SystemConfig.objects.get(key=backup_key, category='backups')
                import json
                backup_data = json.loads(backup_config.value)
                
                restored_count = 0
                for config_data in backup_data['configurations']:
                    config, created = SystemConfig.objects.get_or_create(
                        key=config_data['key'],
                        defaults=config_data
                    )
                    if not created:
                        # Update existing configuration
                        for field, value in config_data.items():
                            setattr(config, field, value)
                        config.save()
                    restored_count += 1
                
                messages.success(request, f"Restored {restored_count} configurations from backup '{backup_key}'")
                return HttpResponseRedirect(reverse('admin:documents_systemconfig_changelist'))
                
            except SystemConfig.DoesNotExist:
                messages.error(request, f"Backup '{backup_key}' not found")
            except json.JSONDecodeError:
                messages.error(request, "Invalid backup data format")
        
        # Get available backups
        backups = SystemConfig.objects.filter(category='backups').order_by('-created_at')
        
        context = {
            'title': 'Restore System Configurations',
            'backups': backups,
            'opts': self.model._meta,
            'has_view_permission': self.has_view_permission(request),
        }
        
        return render(request, 'admin/documents/systemconfig/restore.html', context)


@admin.register(AuditLog)
class AuditLogAdmin(UnfoldModelAdmin):
    list_display = ['user', 'action', 'model_name', 'object_repr', 'created_at']
    list_filter = ['action', 'model_name', 'created_at']
    search_fields = ['user__username', 'object_repr', 'model_name']
    ordering = ['-created_at']
    readonly_fields = ['user', 'action', 'model_name', 'object_id', 'object_repr', 
                      'changes', 'ip_address', 'user_agent', 'additional_data', 'created_at']


@admin.register(UploadLog)
class UploadLogAdmin(UnfoldModelAdmin):
    list_display = ['filename', 'rejection_type', 'created_by', 'created_at']
    list_filter = ['rejection_type', 'created_at']
    search_fields = ['filename', 'error_message', 'duplicate_of']
    ordering = ['-created_at']
    readonly_fields = ['created_at']


@admin.register(UserSession)
class UserSessionAdmin(UnfoldModelAdmin):
    list_display = ['user', 'ip_address', 'login_time', 'logout_time', 'duration_display', 'page_views', 'is_active']
    list_filter = ['is_active', 'login_time', 'logout_time']
    search_fields = ['user__username', 'ip_address', 'user_agent']
    ordering = ['-login_time']
    readonly_fields = ['session_key', 'login_time', 'logout_time', 'last_activity', 'duration_display', 'is_expired_display']
    
    fieldsets = [
        ('Session Information', {
            'fields': ['user', 'session_key', 'ip_address', 'user_agent']
        }),
        ('Activity Tracking', {
            'fields': ['login_time', 'logout_time', 'last_activity', 'is_active']
        }),
        ('Statistics', {
            'fields': ['page_views', 'documents_accessed', 'searches_performed']
        }),
        ('Status', {
            'fields': ['duration_display', 'is_expired_display']
        })
    ]
    
    def duration_display(self, obj):
        """Display session duration in a readable format"""
        duration = obj.duration()
        hours, remainder = divmod(duration.total_seconds(), 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{int(hours):02d}:{int(minutes):02d}:{int(seconds):02d}"
    duration_display.short_description = 'Duration'
    
    def is_expired_display(self, obj):
        """Display if session is expired"""
        return "Yes" if obj.is_expired() else "No"
    is_expired_display.short_description = 'Expired'
    is_expired_display.boolean = True


@admin.register(SystemHealth)
class SystemHealthAdmin(UnfoldModelAdmin):
    list_display = ['component', 'status_display', 'value', 'threshold_warning', 'threshold_critical', 'checked_at']
    list_filter = ['status', 'component', 'checked_at']
    search_fields = ['component', 'message']
    ordering = ['component']
    readonly_fields = ['checked_at', 'created_at']
    
    fieldsets = [
        ('Component Information', {
            'fields': ['component', 'status']
        }),
        ('Metrics & Thresholds', {
            'fields': ['value', 'threshold_warning', 'threshold_critical']
        }),
        ('Status Details', {
            'fields': ['message', 'details']
        }),
        ('Timestamps', {
            'fields': ['checked_at', 'created_at'],
            'classes': ['collapse']
        })
    ]
    
    actions = ['refresh_health_status', 'mark_as_maintenance']
    
    def status_display(self, obj):
        """Display status with color coding"""
        colors = {
            'healthy': '#28a745',
            'warning': '#ffc107', 
            'critical': '#dc3545',
            'maintenance': '#6c757d'
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="color: {}; font-weight: bold;">● {}</span>',
            color, obj.get_status_display()
        )
    status_display.short_description = 'Status'
    
    def refresh_health_status(self, request, queryset):
        """Refresh health status for selected components"""
        for obj in queryset:
            obj.update_status()
            obj.save()
        self.message_user(request, f"Refreshed status for {queryset.count()} components.")
    refresh_health_status.short_description = "Refresh health status"
    
    def mark_as_maintenance(self, request, queryset):
        """Mark selected components as under maintenance"""
        queryset.update(status='maintenance', message='Marked for maintenance')
        self.message_user(request, f"Marked {queryset.count()} components as under maintenance.")
    mark_as_maintenance.short_description = "Mark as under maintenance"
    
    def changelist_view(self, request, extra_context=None):
        """Add overall system health status to the changelist view"""
        extra_context = extra_context or {}
        
        # Get overall system status
        overall_status = SystemHealth.get_overall_status()
        
        # Get component counts by status
        status_counts = {}
        for status in ['healthy', 'warning', 'critical', 'maintenance']:
            status_counts[status] = SystemHealth.objects.filter(status=status).count()
        
        # Add dashboard link
        dashboard_url = '/documents/health/'
        activity_url = '/documents/activity/'
        
        extra_context.update({
            'overall_status': overall_status,
            'status_counts': status_counts,
            'dashboard_url': dashboard_url,
            'activity_url': activity_url,
        })
        
        return super().changelist_view(request, extra_context)
    
    def get_urls(self):
        """Add custom URLs for health monitoring"""
        urls = super().get_urls()
        custom_urls = [
            path('dashboard/', self.admin_site.admin_view(self.dashboard_view), name='documents_systemhealth_dashboard'),
            path('activity/', self.admin_site.admin_view(self.activity_view), name='documents_systemhealth_activity'),
        ]
        return custom_urls + urls
    
    def dashboard_view(self, request):
        """Redirect to the main health dashboard"""
        return HttpResponseRedirect('/documents/health/')
    
    def activity_view(self, request):
        """Redirect to the activity monitoring view"""
        return HttpResponseRedirect('/documents/activity/')


# Proxy Admin Classes for Dashboard Menu Items
class DashboardProxyAdmin(UnfoldModelAdmin):
    """Base class for dashboard proxy admins"""
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False
    
    def has_module_permission(self, request):
        # Only show to TechDoc Admin users
        return (request.user.is_superuser or 
                request.user.groups.filter(name='TechDoc Admin').exists())
    
    def changelist_view(self, request, extra_context=None):
        """Override to redirect to the appropriate dashboard"""
        return self.dashboard_redirect(request)
    
    def dashboard_redirect(self, request):
        """Override in subclasses"""
        return HttpResponseRedirect('/admin/')


@admin.register(SystemHealthDashboard)
class SystemHealthDashboardAdmin(DashboardProxyAdmin):
    """Admin for System Health Dashboard menu item"""
    
    def dashboard_redirect(self, request):
        return HttpResponseRedirect('/documents/health/')


@admin.register(DatabasePerformance)  
class DatabasePerformanceAdmin(DashboardProxyAdmin):
    """Admin for Database Performance menu item"""
    
    def dashboard_redirect(self, request):
        return HttpResponseRedirect('/documents/database/')


@admin.register(UserActivityMonitoring)
class UserActivityMonitoringAdmin(DashboardProxyAdmin):
    """Admin for User Activity Monitoring menu item"""
    
    def dashboard_redirect(self, request):
        return HttpResponseRedirect('/documents/activity/')


@admin.register(PerformanceMonitoring)
class PerformanceMonitoringAdmin(DashboardProxyAdmin):
    """Admin for Performance Monitoring menu item"""
    
    def dashboard_redirect(self, request):
        return HttpResponseRedirect('/documents/performance/')
