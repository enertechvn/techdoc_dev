import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import FileExtensionValidator
from django.utils.translation import gettext_lazy as _
from django.db.models.signals import post_delete
from django.dispatch import receiver


class SortableMetadataModel(models.Model):
    """Abstract base class for sortable metadata models"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=50, unique=True)
    label = models.CharField(max_length=200)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ['display_order', 'label']

    def __str__(self):
        return self.label


class Series(SortableMetadataModel):
    """Motor product series (ESC, ESA, ESS, etc.)"""
    description = models.TextField(blank=True, help_text=_("Additional description for the series"))

    class Meta:
        verbose_name = _("Series")
        verbose_name_plural = _("Series")
        ordering = ['display_order', 'code']


class Efficiency(SortableMetadataModel):
    """Motor efficiency classification (IE1, IE2, IE3, etc.)"""
    
    class Meta:
        verbose_name = _("Efficiency")
        verbose_name_plural = _("Efficiencies")
        ordering = ['display_order', 'code']


class Output(SortableMetadataModel):
    """Motor power output (0.06kW, 0.09kW, etc.)"""
    power_kw = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text=_("Power in kW"))
    power_hp = models.DecimalField(max_digits=6, decimal_places=3, null=True, blank=True, help_text=_("Power in HP"))

    class Meta:
        verbose_name = _("Output")
        verbose_name_plural = _("Outputs")
        ordering = ['display_order', 'power_kw']


class Pole(SortableMetadataModel):
    """Number of motor poles and corresponding speed"""
    rpm = models.PositiveIntegerField(null=True, blank=True, help_text=_("Rotations per minute"))

    class Meta:
        verbose_name = _("Pole")
        verbose_name_plural = _("Poles")
        ordering = ['display_order', 'code']


class Mounting(SortableMetadataModel):
    """Motor mounting configuration (IEC standards)"""
    
    class Meta:
        verbose_name = _("Mounting")
        verbose_name_plural = _("Mountings")
        ordering = ['display_order', 'code']


class FrameSize(SortableMetadataModel):
    """Motor frame size (IEC standards)"""
    
    class Meta:
        verbose_name = _("Frame Size")
        verbose_name_plural = _("Frame Sizes")
        ordering = ['display_order', 'code']


class DocumentType(SortableMetadataModel):
    """Type of document (Datasheet, Manual, Certificate, etc.)"""
    file_extensions = models.CharField(
        max_length=200, 
        blank=True, 
        help_text="Allowed file extensions (comma-separated, e.g., pdf,dwg)"
    )
    
    class Meta:
        verbose_name = _("Document Type")
        verbose_name_plural = _("Document Types")
        ordering = ['display_order', 'code']


def document_upload_path(instance, filename):
    """Generate upload path for documents"""
    from django.utils import timezone
    now = instance.created_at if instance.created_at else timezone.now()
    return f"documents/{now.year}/{now.month:02d}/{filename}"


class Document(models.Model):
    """Main document model with metadata relationships"""
    
    # Status choices for simplified workflow
    STATUS_CHOICES = [
        ('completed', 'Completed'),       # Valid filename, unique content, successfully processed
        ('misnamed', 'Misnamed'),         # Invalid/incomplete filename format
        ('dupnamed', 'Dupnamed'),         # Valid filename but duplicate name exists
    ]
    
    # Primary fields
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=500)
    original_filename = models.CharField(max_length=500)
    
    # File fields
    file = models.FileField(
        upload_to=document_upload_path,
        validators=[FileExtensionValidator(['pdf', 'dwg', 'dxf'])],
        help_text="Main document file (PDF, DWG, DXF)"
    )
    file_size = models.PositiveIntegerField(help_text="File size in bytes")
    file_hash = models.CharField(max_length=64, unique=True, help_text="SHA-256 hash for duplicate detection")
    
    # Secondary files (e.g., DWG version of PDF document)
    secondary_files = models.JSONField(default=list, blank=True, help_text="Additional files related to this document")
    
    # Metadata relationships
    series = models.ForeignKey(Series, on_delete=models.SET_NULL, null=True, blank=True)
    efficiency = models.ForeignKey(Efficiency, on_delete=models.SET_NULL, null=True, blank=True)
    output = models.ForeignKey(Output, on_delete=models.SET_NULL, null=True, blank=True)
    pole = models.ForeignKey(Pole, on_delete=models.SET_NULL, null=True, blank=True)
    mounting = models.ForeignKey(Mounting, on_delete=models.SET_NULL, null=True, blank=True)
    frame_size = models.ForeignKey(FrameSize, on_delete=models.SET_NULL, null=True, blank=True)
    document_type = models.ForeignKey(DocumentType, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Processing status (SIMPLIFIED WORKFLOW: null → Completed/Misnamed/Dupnamed)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, null=True, blank=True)
    upload_status_message = models.TextField(blank=True, help_text="Status message or error details")
    
    # Content extraction
    extracted_text = models.TextField(blank=True, help_text="Text content extracted from document")
    thumbnail = models.ImageField(upload_to='thumbnails/', blank=True, null=True)
    
    # Parsed filename components
    parsed_series = models.CharField(max_length=50, blank=True, help_text="Series parsed from filename")
    parsed_output = models.CharField(max_length=50, blank=True, help_text="Output parsed from filename")
    parsed_frame_size = models.CharField(max_length=50, blank=True, help_text="Frame size parsed from filename")
    parsed_pole = models.CharField(max_length=50, blank=True, help_text="Pole count parsed from filename")
    parsed_mounting = models.CharField(max_length=50, blank=True, help_text="Mounting type parsed from filename")
    parsed_efficiency = models.CharField(max_length=50, blank=True, help_text="Efficiency parsed from filename")
    parsed_version = models.CharField(max_length=50, blank=True, help_text="Version string extracted from filename (for reference only, not part of convention validation)")
    
    # Audit fields
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='uploaded_documents')
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='updated_documents')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Flags
    is_active = models.BooleanField(default=True)
    is_processing = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = _("Document")
        verbose_name_plural = _("Documents")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['file_hash']),
            models.Index(fields=['series', 'output', 'frame_size']),
        ]

    def __str__(self):
        return self.title or self.original_filename

    @property
    def file_extension(self):
        """Get file extension"""
        return self.original_filename.split('.')[-1].lower() if '.' in self.original_filename else ''
    
    def save(self, *args, **kwargs):
        """Override save method to handle file processing"""
        import hashlib
        
        # Set title from original_filename if not provided
        if not self.title and self.original_filename:
            # Remove file extension and clean up filename for title
            name_without_ext = '.'.join(self.original_filename.split('.')[:-1])
            self.title = name_without_ext.replace('_', ' ').replace('-', ' ').title()
        
        # Set original filename from uploaded file if not set
        if self.file and not self.original_filename:
            self.original_filename = self.file.name
        
        # Calculate file size and hash if file exists
        if self.file:
            try:
                # Calculate file size
                self.file.seek(0)  # Go to beginning of file
                self.file_size = self.file.size
                
                # Calculate SHA-256 hash
                self.file.seek(0)
                hash_sha256 = hashlib.sha256()
                for chunk in iter(lambda: self.file.read(4096), b""):
                    hash_sha256.update(chunk)
                self.file_hash = hash_sha256.hexdigest()
                self.file.seek(0)  # Reset file pointer
                
            except Exception as e:
                print(f"Error processing file: {e}")
                # Set default values if calculation fails
                self.file_size = 0
                self.file_hash = ''
        
        # Set status to completed if not set (simplified workflow)
        if not self.status:
            self.status = 'completed'
        
        super().save(*args, **kwargs)

    def get_metadata_dict(self):
        """Return metadata as dictionary for API responses"""
        return {
            'series': {'code': self.series.code, 'label': self.series.label} if self.series else None,
            'efficiency': {'code': self.efficiency.code, 'label': self.efficiency.label} if self.efficiency else None,
            'output': {'code': self.output.code, 'label': self.output.label} if self.output else None,
            'pole': {'code': self.pole.code, 'label': self.pole.label} if self.pole else None,
            'mounting': {'code': self.mounting.code, 'label': self.mounting.label} if self.mounting else None,
            'frame_size': {'code': self.frame_size.code, 'label': self.frame_size.label} if self.frame_size else None,
            'document_type': {'code': self.document_type.code, 'label': self.document_type.label} if self.document_type else None,
        }


class UploadQueue(models.Model):
    """Queue for batch document upload processing"""
    
    STATUS_CHOICES = [
        ('queued', 'Queued'),
        ('started', 'Started'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    batch_name = models.CharField(max_length=200, help_text="Name for this upload batch")
    total_files = models.PositiveIntegerField(default=0)
    processed_files = models.PositiveIntegerField(default=0)
    successful_files = models.PositiveIntegerField(default=0)
    failed_files = models.PositiveIntegerField(default=0)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='queued')
    status_message = models.TextField(blank=True)
    
    # Processing details
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Audit fields
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='upload_batches')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Upload Queue"
        verbose_name_plural = "Upload Queues"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"{self.batch_name} ({self.processed_files}/{self.total_files})"

    @property
    def progress_percentage(self):
        """Calculate processing progress percentage"""
        if self.total_files == 0:
            return 0
        return (self.processed_files / self.total_files) * 100


class SystemConfig(models.Model):
    """System configuration settings"""
    
    CONFIG_TYPES = [
        ('string', 'String'),
        ('integer', 'Integer'),
        ('float', 'Float'),
        ('boolean', 'Boolean'),
        ('json', 'JSON'),
        ('password', 'Password'),
    ]
    
    key = models.CharField(max_length=100, unique=True, primary_key=True)
    value = models.TextField()
    config_type = models.CharField(max_length=20, choices=CONFIG_TYPES, default='string')
    category = models.CharField(max_length=50, default='general', help_text="Configuration category")
    description = models.TextField(blank=True, help_text="Description of this setting")
    is_sensitive = models.BooleanField(default=False, help_text="Mark as sensitive (e.g., passwords)")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "System Configuration"
        verbose_name_plural = "⚙️ System Configurations"
        ordering = ['category', 'key']

    def __str__(self):
        return f"{self.key} ({self.category})"

    def get_value(self):
        """Get typed value based on config_type"""
        if not self.value:
            return None
            
        try:
            if self.config_type == 'integer':
                return int(self.value)
            elif self.config_type == 'float':
                return float(self.value)
            elif self.config_type == 'boolean':
                return self.value.lower() in ('true', '1', 'yes', 'on')
            elif self.config_type == 'json':
                import json
                return json.loads(self.value)
            else:
                return self.value
        except (ValueError, TypeError, json.JSONDecodeError) as e:
            raise ValueError(f"Invalid {self.config_type} value for {self.key}: {e}")
    
    def set_value(self, value):
        """Set value with type conversion and validation"""
        if value is None:
            self.value = ''
            return
            
        if self.config_type == 'integer':
            try:
                self.value = str(int(value))
            except (ValueError, TypeError):
                raise ValueError(f"Invalid integer value: {value}")
        elif self.config_type == 'float':
            try:
                self.value = str(float(value))
            except (ValueError, TypeError):
                raise ValueError(f"Invalid float value: {value}")
        elif self.config_type == 'boolean':
            if isinstance(value, bool):
                self.value = str(value).lower()
            else:
                self.value = 'true' if str(value).lower() in ('true', '1', 'yes', 'on') else 'false'
        elif self.config_type == 'json':
            try:
                import json
                if isinstance(value, str):
                    json.loads(value)
                    self.value = value
                else:
                    self.value = json.dumps(value)
            except (json.JSONDecodeError, TypeError) as e:
                raise ValueError(f"Invalid JSON value: {e}")
        else:
            self.value = str(value)
    
    def clean(self):
        """Model validation"""
        from django.core.exceptions import ValidationError
        try:
            self.get_value()
        except ValueError as e:
            raise ValidationError({'value': str(e)})


class AuditLog(models.Model):
    """Audit trail for system changes"""
    
    ACTION_CHOICES = [
        ('create', 'Create'),
        ('update', 'Update'),
        ('delete', 'Delete'),
        ('upload', 'Upload'),
        ('download', 'Download'),
        ('search', 'Search'),
        ('login', 'Login'),
        ('logout', 'Logout'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    model_name = models.CharField(max_length=50, blank=True)
    object_id = models.CharField(max_length=50, blank=True)
    object_repr = models.CharField(max_length=200, blank=True)
    
    # Change details
    changes = models.JSONField(default=dict, blank=True, help_text="Details of what changed")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    # Additional context
    additional_data = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Audit Log"
        verbose_name_plural = "📋 Audit Logs"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['action', 'created_at']),
            models.Index(fields=['model_name', 'object_id']),
        ]

    def __str__(self):
        user_str = self.user.username if self.user else 'Anonymous'
        return f"{user_str} {self.action} {self.model_name} at {self.created_at}"


class UploadLog(models.Model):
    """Log for tracking rejected uploads (filename errors, content duplicates)"""
    
    REJECTION_TYPES = [
        ('filename_invalid', 'Invalid Filename'),
        ('filename_incomplete', 'Incomplete Filename'),
        ('content_duplicate', 'Duplicate Content'),
        ('filename_duplicate', 'Duplicate Filename'),
        ('convention_violation', 'Convention Violation'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    filename = models.CharField(max_length=500, help_text="Original filename that was rejected")
    rejection_type = models.CharField(max_length=25, choices=REJECTION_TYPES)
    error_message = models.TextField(help_text="Detailed error message explaining why file was rejected")
    
    # For content duplicates - reference to existing file
    duplicate_of = models.CharField(max_length=500, blank=True, help_text="Filename of existing file (for content duplicates)")
    
    # Upload attempt details
    file_size = models.PositiveIntegerField(null=True, blank=True, help_text="Size of rejected file in bytes")
    upload_batch = models.ForeignKey(UploadQueue, on_delete=models.CASCADE, null=True, blank=True, related_name='rejected_files')
    
    # Audit fields
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='upload_rejections')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Upload Log"
        verbose_name_plural = "Upload Logs"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['rejection_type', 'created_at']),
            models.Index(fields=['created_by', 'created_at']),
        ]
    
    def __str__(self):
        return f"Rejected: {self.filename} ({self.get_rejection_type_display()})"


class UserSession(models.Model):
    """Track user sessions for activity monitoring"""
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    session_key = models.CharField(max_length=40, unique=True)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    
    login_time = models.DateTimeField()
    logout_time = models.DateTimeField(null=True, blank=True)
    last_activity = models.DateTimeField(auto_now=True)
    
    # Session statistics
    page_views = models.PositiveIntegerField(default=0)
    documents_accessed = models.PositiveIntegerField(default=0)
    searches_performed = models.PositiveIntegerField(default=0)
    
    is_active = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = "User Session"
        verbose_name_plural = "👤 User Sessions"
        ordering = ['-login_time']
        indexes = [
            models.Index(fields=['user', 'login_time']),
            models.Index(fields=['session_key']),
            models.Index(fields=['is_active', 'last_activity']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.login_time.strftime('%Y-%m-%d %H:%M')}"
    
    def duration(self):
        """Calculate session duration"""
        end_time = self.logout_time or timezone.now()
        return end_time - self.login_time
    
    def is_expired(self):
        """Check if session is expired (inactive for more than 30 minutes)"""
        from django.utils import timezone
        from datetime import timedelta
        return self.last_activity < timezone.now() - timedelta(minutes=30)


class SystemHealth(models.Model):
    """System health monitoring and status"""
    
    HEALTH_STATUS_CHOICES = [
        ('healthy', 'Healthy'),
        ('warning', 'Warning'),
        ('critical', 'Critical'),
        ('maintenance', 'Under Maintenance'),
    ]
    
    COMPONENT_CHOICES = [
        ('database', 'Database'),
        ('storage', 'File Storage'),
        ('memory', 'Memory Usage'),
        ('cpu', 'CPU Usage'),
        ('disk', 'Disk Usage'),
        ('sessions', 'Active Sessions'),
        ('uploads', 'Upload Queue'),
        ('audit', 'Audit Logging'),
    ]
    
    component = models.CharField(max_length=20, choices=COMPONENT_CHOICES)
    status = models.CharField(max_length=20, choices=HEALTH_STATUS_CHOICES, default='healthy')
    
    # Metrics
    value = models.FloatField(help_text="Current metric value")
    threshold_warning = models.FloatField(null=True, blank=True, help_text="Warning threshold")
    threshold_critical = models.FloatField(null=True, blank=True, help_text="Critical threshold")
    
    # Status details
    message = models.TextField(blank=True, help_text="Status message or description")
    details = models.JSONField(default=dict, blank=True, help_text="Additional metric details")
    
    # Timestamps
    checked_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "System Health Check"
        verbose_name_plural = "🏥 System Health Monitoring"
        ordering = ['-checked_at']
        unique_together = ['component']
        indexes = [
            models.Index(fields=['component', 'status']),
            models.Index(fields=['status', 'checked_at']),
        ]
    
    def __str__(self):
        return f"{self.get_component_display()}: {self.get_status_display()}"
    
    def is_healthy(self):
        return self.status == 'healthy'
    
    def needs_attention(self):
        return self.status in ['warning', 'critical']
    
    def update_status(self):
        """Update status based on thresholds"""
        if self.threshold_critical and self.value >= self.threshold_critical:
            self.status = 'critical'
        elif self.threshold_warning and self.value >= self.threshold_warning:
            self.status = 'warning'
        else:
            self.status = 'healthy'
    
    @classmethod
    def get_overall_status(cls):
        """Get overall system health status"""
        critical_count = cls.objects.filter(status='critical').count()
        warning_count = cls.objects.filter(status='warning').count()
        
        if critical_count > 0:
            return 'critical'
        elif warning_count > 0:
            return 'warning'
        else:
            return 'healthy'


# Signal handlers for file cleanup
@receiver(post_delete, sender=Document)
def delete_document_files(sender, instance, **kwargs):
    """
    Delete document files from filesystem when Document instance is deleted.
    This ensures no orphaned files remain on disk.
    """
    if instance.file:
        try:
            # Delete the main file
            instance.file.delete(save=False)
        except Exception as e:
            # Log error but don't raise exception to avoid blocking deletion
            print(f"Error deleting file {instance.file.name}: {e}")
    
    if instance.thumbnail:
        try:
            # Delete the thumbnail file
            instance.thumbnail.delete(save=False)
        except Exception as e:
            print(f"Error deleting thumbnail {instance.thumbnail.name}: {e}")
    
    # Handle secondary files if they exist
    if instance.secondary_files:
        from django.core.files.storage import default_storage
        for file_path in instance.secondary_files:
            try:
                if default_storage.exists(file_path):
                    default_storage.delete(file_path)
            except Exception as e:
                print(f"Error deleting secondary file {file_path}: {e}")


# Proxy models for admin menu navigation
class SystemHealthDashboard(SystemHealth):
    """Proxy model for System Health Dashboard menu item"""
    class Meta:
        proxy = True
        verbose_name = "🏥 System Health Dashboard"
        verbose_name_plural = "🏥 System Health Dashboard"


class DatabasePerformance(SystemHealth):
    """Proxy model for Database Performance menu item"""
    class Meta:
        proxy = True
        verbose_name = "🗄️ Database Performance"
        verbose_name_plural = "🗄️ Database Performance"


class UserActivityMonitoring(SystemHealth):
    """Proxy model for User Activity Monitoring menu item"""
    class Meta:
        proxy = True
        verbose_name = "👥 User Activity Monitoring"
        verbose_name_plural = "👥 User Activity Monitoring"


class PerformanceMonitoring(SystemHealth):
    """Proxy model for Performance Monitoring menu item"""
    class Meta:
        proxy = True
        verbose_name = "📊 Performance Monitoring"
        verbose_name_plural = "📊 Performance Monitoring"


class PasswordResetToken(models.Model):
    """Password reset tokens for secure password reset links"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='password_reset_tokens')
    token = models.CharField(max_length=64, unique=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_password_resets')
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    class Meta:
        verbose_name = "Password Reset Token"
        verbose_name_plural = "Password Reset Tokens"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Password reset for {self.user.username}"
    
    def is_expired(self):
        """Check if token is expired"""
        return timezone.now() > self.expires_at
    
    def is_valid(self):
        """Check if token is valid (not used and not expired)"""
        return not self.is_used and not self.is_expired()
    
    def mark_as_used(self, ip_address=None):
        """Mark token as used"""
        self.is_used = True
        self.used_at = timezone.now()
        if ip_address:
            self.ip_address = ip_address
        self.save()
