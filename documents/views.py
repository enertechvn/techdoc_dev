from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse, HttpResponse, Http404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.files.storage import default_storage
from django.core.files import File
from django.conf import settings
from django.db import transaction
from django.contrib import messages
from django.utils import timezone
import os
import hashlib
import json
import tempfile
import re
from .models import Document, UploadLog, UploadQueue, SystemHealth, UserSession, PasswordResetToken
from .services import FilenameParsingService, UserImportService
from .monitoring import SystemHealthMonitor
from .database_monitoring import DatabaseMonitor
from .user_activity_monitoring import UserActivityMonitor
from .performance_monitoring import PerformanceMonitor


@staff_member_required
def bulk_upload_view(request):
    """
    Main bulk upload page with drag-drop interface.
    """
    if request.method == 'POST':
        return redirect('admin:bulk_upload')
    
    context = {
        'title': 'Bulk Document Upload',
        'has_permission': True,
    }
    return render(request, 'admin/documents/bulk_upload.html', context)


@staff_member_required  
def rejected_uploads_view(request):
    """
    View for displaying rejected uploads from UploadLog.
    """
    rejected_logs = UploadLog.objects.filter(
        rejection_type__in=['content_duplicate', 'filename_duplicate', 'convention_violation']
    ).order_by('-created_at')
    
    # Calculate counts by rejection type
    content_duplicate_count = rejected_logs.filter(rejection_type='content_duplicate').count()
    filename_duplicate_count = rejected_logs.filter(rejection_type='filename_duplicate').count()
    convention_violation_count = rejected_logs.filter(rejection_type='convention_violation').count()
    
    context = {
        'title': 'Rejected Uploads',
        'rejected_logs': rejected_logs,
        'content_duplicate_count': content_duplicate_count,
        'filename_duplicate_count': filename_duplicate_count,
        'convention_violation_count': convention_violation_count,
        'has_permission': True,
    }
    return render(request, 'admin/documents/rejected_uploads.html', context)


@csrf_exempt
@staff_member_required
@require_http_methods(["POST"])
def file_upload_api(request):
    """
    API endpoint for handling file uploads via AJAX.
    Processes files and returns status information.
    """
    if not request.FILES.get('file'):
        return JsonResponse({
            'success': False, 
            'error': 'No file provided'
        }, status=400)
    
    uploaded_file = request.FILES['file']
    
    # Validate file size (2MB limit)
    if uploaded_file.size > 2 * 1024 * 1024:
        return JsonResponse({
            'success': False,
            'error': 'File size exceeds 2MB limit'
        }, status=400)
    
    # Validate file format
    allowed_extensions = ['.pdf', '.dwg', '.dxf']
    file_ext = os.path.splitext(uploaded_file.name)[1].lower()
    if file_ext not in allowed_extensions:
        return JsonResponse({
            'success': False,
            'error': f'File format not allowed. Only {", ".join(allowed_extensions)} files are permitted'
        }, status=400)
    
    try:
        # Calculate file hash
        file_hash = calculate_file_hash(uploaded_file)
        
        # Process the file
        result = process_uploaded_file(uploaded_file, file_hash, request.user)
        
        return JsonResponse(result)
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Upload processing failed: {str(e)}'
        }, status=500)


def calculate_file_hash(file_obj):
    """
    Calculate SHA-256 hash of uploaded file content.
    """
    hasher = hashlib.sha256()
    for chunk in file_obj.chunks():
        hasher.update(chunk)
    return hasher.hexdigest()


def process_uploaded_file(uploaded_file, file_hash, user):
    """
    Process uploaded file through validation pipeline.
    Returns result dictionary with success/error information.
    """
    filename = uploaded_file.name
    
    with transaction.atomic():
        # Check for content duplication (file hash)
        existing_content = Document.objects.filter(file_hash=file_hash).first()
        if existing_content:
            UploadLog.objects.create(
                filename=filename,
                rejection_type='content_duplicate',
                error_message=f'File content already exists in document: {existing_content.title}',
                duplicate_of=existing_content.title,
                file_size=uploaded_file.size,
                created_by=user
            )
            return {
                'success': False,
                'error': f'File content already exists in document: {existing_content.title}',
                'rejection_type': 'content_duplicate'
            }
        
        # Check for filename duplication (ignoring version part)
        core_filename = FilenameParsingService.extract_core_filename(filename)
        duplicate_of_filename = None
        
        # Check if any existing document has the same core filename
        existing_documents = Document.objects.all()
        for doc in existing_documents:
            existing_core = FilenameParsingService.extract_core_filename(doc.original_filename)
            if core_filename.lower() == existing_core.lower():
                duplicate_of_filename = doc.original_filename
                break
        
        # Check naming convention
        convention_error = validate_naming_convention(filename)
        if convention_error:
            UploadLog.objects.create(
                filename=filename,
                rejection_type='convention_violation',
                error_message=convention_error,
                file_size=uploaded_file.size,
                created_by=user
            )
            return {
                'success': False,
                'error': convention_error,
                'rejection_type': 'convention_violation'
            }
        
        # Check for invalid metadata codes in filename
        metadata_error = FilenameParsingService.validate_filename_metadata(filename)
        completeness_error = FilenameParsingService.validate_filename_completeness(filename)
        
        # Combine validation errors
        validation_error = None
        if metadata_error and completeness_error:
            validation_error = f"{metadata_error}. Also: {completeness_error}"
        elif metadata_error:
            validation_error = metadata_error
        elif completeness_error:
            validation_error = completeness_error
            
        if validation_error:
            # Accept file but set status as misnamed and log as convention violation
            document_status = 'misnamed'
            metadata_validation_failed = True
            # Create UploadLog entry for tracking this convention violation
            UploadLog.objects.create(
                filename=filename,
                rejection_type='convention_violation',
                error_message=f"Accepted with misnamed status: {validation_error}",
                file_size=uploaded_file.size,
                created_by=user
            )
        else:
            document_status = None  # Will be determined later
            metadata_validation_failed = False
        
        # File passed all validations - create Document directly
        base_name = os.path.splitext(filename)[0]
        
        # Determine document status based on validation results
        if metadata_validation_failed:
            document_status = 'misnamed'
        elif duplicate_of_filename:
            document_status = 'dupnamed'
        else:
            document_status = analyze_filename_for_status(base_name)
        
        # Parse filename to extract metadata
        parsed_data = FilenameParsingService.parse_filename(filename)
        
        # Create status message based on parsing results and duplication status
        parsed_fields = []
        if parsed_data['series_obj']:
            parsed_fields.append(f"Series: {parsed_data['parsed_series']}")
        if parsed_data['frame_size_obj']:
            parsed_fields.append(f"Frame: {parsed_data['parsed_frame_size']}")
        if parsed_data['pole_obj']:
            parsed_fields.append(f"Pole: {parsed_data['parsed_pole']}")
        if parsed_data['output_obj']:
            parsed_fields.append(f"Output: {parsed_data['parsed_output']}")
        if parsed_data['mounting_obj']:
            parsed_fields.append(f"Mounting: {parsed_data['parsed_mounting']}")
        if parsed_data['efficiency_obj']:
            parsed_fields.append(f"Efficiency: {parsed_data['parsed_efficiency']}")
        if parsed_data['document_type_obj']:
            parsed_fields.append(f"Type: {parsed_data['document_type_obj'].label}")
        
        if metadata_validation_failed:
            status_message = f"{validation_error}. Uploaded with misnamed status. Extracted metadata: {', '.join(parsed_fields) if parsed_fields else 'None'}"
        elif duplicate_of_filename:
            status_message = f'Filename already exists: "{duplicate_of_filename}". Uploaded with dupnamed status. Extracted metadata: {", ".join(parsed_fields) if parsed_fields else "None"}'
        else:
            status_message = f"Upload completed successfully. Extracted metadata: {', '.join(parsed_fields) if parsed_fields else 'None'}"
        
        # Create Document instance
        document = Document(
            title=base_name,
            original_filename=filename,
            file_hash=file_hash,
            status=document_status,
            created_by=user,
            updated_by=user,
            file_size=uploaded_file.size,
            upload_status_message=status_message,
            # Set extracted metadata
            series=parsed_data['series_obj'],
            efficiency=parsed_data['efficiency_obj'],
            output=parsed_data['output_obj'],
            pole=parsed_data['pole_obj'],
            mounting=parsed_data['mounting_obj'],
            frame_size=parsed_data['frame_size_obj'],
            document_type=parsed_data['document_type_obj'],
            # Set parsed filename components for reference
            parsed_series=parsed_data['parsed_series'],
            parsed_efficiency=parsed_data['parsed_efficiency'],
            parsed_output=parsed_data['parsed_output'],
            parsed_pole=parsed_data['parsed_pole'],
            parsed_mounting=parsed_data['parsed_mounting'],
            parsed_frame_size=parsed_data['parsed_frame_size'],
            parsed_version=parsed_data['parsed_version'],
        )
        
        # Save the file to the Document
        document.file.save(filename, uploaded_file, save=True)
        
        return {
            'success': True,
            'message': 'File uploaded successfully',
            'document_id': str(document.id),
            'status': document_status
        }


def validate_naming_convention(filename):
    """
    Validate filename against TechDoc naming conventions.
    Returns error message if invalid, None if valid.
    """
    # Remove extension for validation
    base_name = os.path.splitext(filename)[0]
    
    # Check for minimum length
    if len(base_name) < 3:
        return 'Filename too short. Must be at least 3 characters'
    
    # Check for invalid characters
    invalid_chars = ['<', '>', ':', '"', '|', '?', '*', '\\', '/']
    for char in invalid_chars:
        if char in base_name:
            return f'Invalid character "{char}" in filename'
    
    # Check for spaces at beginning/end
    if base_name.startswith(' ') or base_name.endswith(' '):
        return 'Filename cannot start or end with spaces'
    
    # Additional convention checks can be added here
    # For now, basic validation is implemented
    
    return None


@staff_member_required
@require_http_methods(["POST"])
def process_upload_queue(request):
    """
    API endpoint to process pending uploads from the queue.
    This would typically be called by a background task or frontend trigger.
    """
    try:
        processed_count = 0
        pending_items = UploadQueue.objects.filter(status='pending')[:10]  # Process up to 10 at a time
        
        for queue_item in pending_items:
            result = process_queue_item(queue_item)
            if result['success']:
                processed_count += 1
        
        return JsonResponse({
            'success': True,
            'processed_count': processed_count,
            'message': f'Processed {processed_count} files successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Queue processing failed: {str(e)}'
        }, status=500)


def process_queue_item(queue_item):
    """
    Process a single queue item and create Document record.
    """
    try:
        with transaction.atomic():
            # Mark as processing
            queue_item.status = 'processing'
            queue_item.save()
            
            # Read the temporary file
            if not queue_item.temp_file_path or not default_storage.exists(queue_item.temp_file_path):
                queue_item.status = 'failed'
                queue_item.error_message = 'Temporary file not found'
                queue_item.save()
                return {'success': False, 'error': 'Temporary file not found'}
            
            # Create Document record
            document = create_document_from_queue(queue_item)
            
            if document:
                # Update queue item status
                queue_item.status = 'completed'
                queue_item.document = document
                queue_item.processed_at = timezone.now()
                queue_item.save()
                
                # Clean up temporary file
                try:
                    default_storage.delete(queue_item.temp_file_path)
                except:
                    pass  # File might already be deleted
                
                return {'success': True, 'document_id': document.id}
            else:
                queue_item.status = 'failed'
                queue_item.error_message = 'Document creation failed'
                queue_item.save()
                return {'success': False, 'error': 'Document creation failed'}
                
    except Exception as e:
        queue_item.status = 'failed'
        queue_item.error_message = str(e)
        queue_item.save()
        return {'success': False, 'error': str(e)}


def create_document_from_queue(queue_item):
    """
    Create a Document record from a validated queue item.
    Determines appropriate status based on filename analysis.
    """
    try:
        filename = queue_item.filename
        base_name = os.path.splitext(filename)[0]
        
        # Analyze filename to determine status
        document_status = analyze_filename_for_status(base_name)
        
        # Open the temporary file
        with default_storage.open(queue_item.temp_file_path, 'rb') as temp_file:
            # Create Document instance
            document = Document(
                title=base_name,
                file_hash=queue_item.file_hash,
                status=document_status,
                created_by=queue_item.created_by,
                updated_by=queue_item.created_by,
                upload_status_message='',  # Clear since this passed validation
            )
            
            # Save the file to the Document
            document.file.save(filename, File(temp_file), save=False)
            document.save()
            
            return document
            
    except Exception as e:
        return None


def analyze_filename_for_status(filename):
    """
    Analyze filename to determine appropriate Document status.
    Returns 'completed', 'misnamed', or 'dupnamed' based on naming patterns.
    """
    # Convert to lowercase for analysis
    name_lower = filename.lower()
    
    # Check for duplicate naming patterns (copy, duplicate, etc.)
    duplicate_patterns = [
        r'copy\s*\(\d+\)',  # copy (1), copy(2)
        r'duplicate',
        r'\(\d+\)$',       # filename (1), filename (2)
        r'_copy',
        r'_duplicate'
    ]
    
    for pattern in duplicate_patterns:
        if re.search(pattern, name_lower):
            return 'dupnamed'
    
    # Check for common misnaming patterns
    misnaming_patterns = [
        r'^untitled',
        r'^document\d*$',
        r'^file\d*$',
        r'^temp',
        r'^test',
        r'[0-9]{8,}',      # Long number sequences
        r'[a-z]{1,2}$',    # Very short names like 'a', 'x', 'ab'
    ]
    
    for pattern in misnaming_patterns:
        if re.search(pattern, name_lower):
            return 'misnamed'
    
    # If no issues found, mark as completed
    return 'completed'


@staff_member_required
def queue_status_api(request):
    """
    API endpoint to check upload queue status.
    """
    pending_count = UploadQueue.objects.filter(status='pending').count()
    processing_count = UploadQueue.objects.filter(status='processing').count()
    completed_count = UploadQueue.objects.filter(status='completed').count()
    failed_count = UploadQueue.objects.filter(status='failed').count()
    
    return JsonResponse({
        'queue_status': {
            'pending': pending_count,
            'processing': processing_count,
            'completed': completed_count,
            'failed': failed_count,
        }
    })


@staff_member_required
def system_health_dashboard(request):
    """
    System health monitoring dashboard showing all components and metrics
    """
    # Check if user has permission to view health data
    if not (request.user.is_superuser or request.user.groups.filter(name='TechDoc Admin').exists()):
        messages.error(request, 'You do not have permission to view system health data.')
        return redirect('admin:index')
    
    # Get system overview
    overview = SystemHealthMonitor.get_system_overview()
    
    # Get detailed health records
    health_records = SystemHealth.objects.all().order_by('component')
    
    # Get recent activity metrics
    now = timezone.now()
    recent_activity = {
        'documents_uploaded_today': Document.objects.filter(created_at__date=now.date()).count(),
        'active_sessions_now': UserSession.objects.filter(
            is_active=True, 
            last_activity__gt=now - timezone.timedelta(minutes=30)
        ).count(),
        'total_users': User.objects.count(),
        'total_documents': Document.objects.count(),
        'documents_uploaded_this_week': Document.objects.filter(
            created_at__gte=now - timezone.timedelta(days=7)
        ).count(),
    }
    
    context = {
        'title': 'System Health Dashboard',
        'overview': overview,
        'health_records': health_records,
        'recent_activity': recent_activity,
        'has_permission': True,
    }
    
    return render(request, 'admin/system_health_dashboard.html', context)


@staff_member_required
def system_health_api(request):
    """
    API endpoint for system health data (for AJAX updates)
    """
    if not (request.user.is_superuser or request.user.groups.filter(name='TechDoc Admin').exists()):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'POST' and request.POST.get('action') == 'refresh':
        # Run health checks and return updated data
        results = SystemHealthMonitor.check_all_components()
        overview = SystemHealthMonitor.get_system_overview()
        
        return JsonResponse({
            'success': True,
            'overview': {
                'overall_status': overview['overall_status'],
                'status_counts': overview['status_counts'],
                'recent_activity': overview['recent_activity'],
                'last_update': overview['last_update'].isoformat()
            },
            'components': results
        })
    
    elif request.method == 'GET':
        # Return current health data
        overview = SystemHealthMonitor.get_system_overview()
        health_records = SystemHealth.objects.all()
        
        components_data = {}
        for record in health_records:
            components_data[record.component] = {
                'status': record.status,
                'value': record.value,
                'message': record.message,
                'details': record.details,
                'checked_at': record.checked_at.isoformat()
            }
        
        return JsonResponse({
            'overview': {
                'overall_status': overview['overall_status'],
                'status_counts': overview['status_counts'],
                'recent_activity': overview['recent_activity'],
                'last_update': overview['last_update'].isoformat()
            },
            'components': components_data
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


@staff_member_required 
def activity_monitoring_view(request):
    """
    Enhanced user activity and system metrics monitoring view
    """
    if not (request.user.is_superuser or request.user.groups.filter(name='TechDoc Admin').exists()):
        messages.error(request, 'You do not have permission to view activity monitoring.')
        return redirect('admin:index')
    
    # Get time range from request (default to last 24 hours)
    hours = int(request.GET.get('hours', 24))
    
    # Get comprehensive activity data
    activity_summary = UserActivityMonitor.get_activity_summary(hours)
    session_analytics = UserActivityMonitor.get_session_analytics(hours)
    security_events = UserActivityMonitor.get_security_events(hours)
    activity_timeline = UserActivityMonitor.get_user_activity_timeline(hours)
    
    # Active sessions for real-time display
    active_sessions = UserSession.objects.filter(
        is_active=True,
        last_activity__gt=timezone.now() - timezone.timedelta(minutes=30)
    ).order_by('-last_activity')[:20]
    
    context = {
        'title': 'User Activity Monitoring',
        'activity_summary': activity_summary,
        'session_analytics': session_analytics,
        'security_events': security_events,
        'activity_timeline': activity_timeline,
        'active_sessions': active_sessions,
        'time_period_hours': hours,
        'has_permission': True,
    }
    
    return render(request, 'admin/activity_monitoring.html', context)


@staff_member_required
def activity_monitoring_api(request):
    """
    API endpoint for activity monitoring data
    """
    if not (request.user.is_superuser or request.user.groups.filter(name='TechDoc Admin').exists()):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    hours = int(request.GET.get('hours', 24))
    
    if request.method == 'POST' and request.POST.get('action') == 'refresh':
        # Refresh activity monitoring data
        activity_summary = UserActivityMonitor.get_activity_summary(hours)
        session_analytics = UserActivityMonitor.get_session_analytics(hours)
        security_events = UserActivityMonitor.get_security_events(hours)
        
        return JsonResponse({
            'success': True,
            'activity_summary': activity_summary,
            'session_analytics': session_analytics,
            'security_events': security_events,
            'last_update': timezone.now().isoformat()
        })
    
    elif request.method == 'GET':
        # Return current activity data
        activity_summary = UserActivityMonitor.get_activity_summary(hours)
        session_analytics = UserActivityMonitor.get_session_analytics(hours)
        security_events = UserActivityMonitor.get_security_events(hours)
        activity_timeline = UserActivityMonitor.get_user_activity_timeline(hours)
        
        return JsonResponse({
            'activity_summary': activity_summary,
            'session_analytics': session_analytics,
            'security_events': security_events,
            'activity_timeline': activity_timeline,
            'last_update': timezone.now().isoformat()
        })
    
    elif request.method == 'POST' and request.POST.get('action') == 'cleanup':
        # Clean up old session data
        days = int(request.POST.get('days', 30))
        deleted_count = UserActivityMonitor.cleanup_old_sessions(days)
        
        return JsonResponse({
            'success': True,
            'message': f'Cleaned up {deleted_count} old sessions',
            'deleted_count': deleted_count
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


@staff_member_required
def performance_monitoring_view(request):
    """
    System performance monitoring dashboard with real-time metrics
    """
    if not (request.user.is_superuser or request.user.groups.filter(name='TechDoc Admin').exists()):
        messages.error(request, 'You do not have permission to view performance monitoring.')
        return redirect('admin:index')
    
    # Get time range from request (default to last 4 hours for performance)
    hours = int(request.GET.get('hours', 4))
    
    # Get current performance metrics
    current_performance = PerformanceMonitor.get_current_performance()
    
    # Get performance history
    performance_history = PerformanceMonitor.get_performance_history(hours)
    
    # Get performance alerts
    performance_alerts = PerformanceMonitor.get_performance_alerts()
    
    # Get performance summary
    performance_summary = PerformanceMonitor.get_performance_summary(hours)
    
    context = {
        'title': 'System Performance Monitoring',
        'current_performance': current_performance,
        'performance_history': performance_history,
        'performance_alerts': performance_alerts,
        'performance_summary': performance_summary,
        'time_period_hours': hours,
        'has_permission': True,
    }
    
    return render(request, 'admin/performance_monitoring.html', context)


@staff_member_required
def performance_monitoring_api(request):
    """
    API endpoint for performance monitoring data
    """
    if not (request.user.is_superuser or request.user.groups.filter(name='TechDoc Admin').exists()):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    hours = int(request.GET.get('hours', 4))
    
    if request.method == 'POST' and request.POST.get('action') == 'refresh':
        # Get fresh performance data
        current_performance = PerformanceMonitor.get_current_performance()
        performance_alerts = PerformanceMonitor.get_performance_alerts()
        performance_summary = PerformanceMonitor.get_performance_summary(hours)
        
        # Store current metrics for history
        PerformanceMonitor.store_performance_metrics()
        
        return JsonResponse({
            'success': True,
            'current_performance': current_performance,
            'performance_alerts': performance_alerts,
            'performance_summary': performance_summary,
            'last_update': timezone.now().isoformat()
        })
    
    elif request.method == 'GET':
        # Return current performance data
        current_performance = PerformanceMonitor.get_current_performance()
        performance_history = PerformanceMonitor.get_performance_history(hours)
        performance_alerts = PerformanceMonitor.get_performance_alerts()
        performance_summary = PerformanceMonitor.get_performance_summary(hours)
        
        return JsonResponse({
            'current_performance': current_performance,
            'performance_history': performance_history,
            'performance_alerts': performance_alerts,
            'performance_summary': performance_summary,
            'last_update': timezone.now().isoformat()
        })
    
    elif request.method == 'POST' and request.POST.get('action') == 'store':
        # Manually store performance metrics
        success = PerformanceMonitor.store_performance_metrics()
        
        return JsonResponse({
            'success': success,
            'message': 'Performance metrics stored' if success else 'Failed to store metrics'
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


def _calculate_avg_session_duration(time_threshold):
    """Calculate average session duration for the given time period"""
    sessions = UserSession.objects.filter(login_time__gt=time_threshold)
    if not sessions:
        return 0
    
    total_duration = timezone.timedelta()
    count = 0
    
    for session in sessions:
        duration = session.duration()
        if duration.total_seconds() > 0:  # Only count valid durations
            total_duration += duration
            count += 1
    
    if count == 0:
        return 0
    
    avg_seconds = total_duration.total_seconds() / count
    return int(avg_seconds / 60)  # Return average in minutes


@staff_member_required
def database_performance_view(request):
    """
    Database performance monitoring dashboard
    """
    if not (request.user.is_superuser or request.user.groups.filter(name='TechDoc Admin').exists()):
        messages.error(request, 'You do not have permission to view database performance data.')
        return redirect('admin:index')
    
    # Get database statistics
    db_stats = DatabaseMonitor.get_database_stats()
    db_analysis = DatabaseMonitor.analyze_database_health()
    query_performance = DatabaseMonitor.get_query_performance()
    cache_performance = DatabaseMonitor.get_cache_performance()
    
    context = {
        'title': 'Database Performance Monitor',
        'db_stats': db_stats,
        'db_analysis': db_analysis,
        'query_performance': query_performance,
        'cache_performance': cache_performance,
        'has_permission': True,
    }
    
    return render(request, 'admin/database_performance.html', context)


@staff_member_required
def database_performance_api(request):
    """
    API endpoint for database performance data
    """
    if not (request.user.is_superuser or request.user.groups.filter(name='TechDoc Admin').exists()):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'POST' and request.POST.get('action') == 'refresh':
        # Refresh database performance data
        db_stats = DatabaseMonitor.get_database_stats()
        db_analysis = DatabaseMonitor.analyze_database_health()
        query_performance = DatabaseMonitor.get_query_performance()
        cache_performance = DatabaseMonitor.get_cache_performance()
        
        return JsonResponse({
            'success': True,
            'db_stats': db_stats,
            'db_analysis': db_analysis,
            'query_performance': query_performance,
            'cache_performance': cache_performance,
            'last_update': timezone.now().isoformat()
        })
    
    elif request.method == 'GET':
        # Return current database performance data
        db_stats = DatabaseMonitor.get_database_stats()
        db_analysis = DatabaseMonitor.analyze_database_health()
        query_performance = DatabaseMonitor.get_query_performance()
        cache_performance = DatabaseMonitor.get_cache_performance()
        
        return JsonResponse({
            'db_stats': db_stats,
            'db_analysis': db_analysis,
            'query_performance': query_performance,
            'cache_performance': cache_performance,
            'last_update': timezone.now().isoformat()
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)



def serve_pdf(request, document_id):
    """
    Securely serve PDF files for authenticated users only.
    This bypasses Nginx restrictions on media files.
    """
    # Check authentication - allow both staff and regular authenticated users
    if not request.user.is_authenticated:
        from django.contrib.auth.views import redirect_to_login
        return redirect_to_login(request.get_full_path())
    
    try:
        document = get_object_or_404(Document, id=document_id)
        
        if not document.file:
            raise Http404("Document file not found")
        
        # Check if file exists
        if not document.file.storage.exists(document.file.name):
            raise Http404("Physical file not found")
        
        # Open and serve the file
        file_content = document.file.read()
        
        response = HttpResponse(file_content, content_type="application/pdf")
        response["Content-Disposition"] = f"inline; filename=\"{document.original_filename}\""
        response["Content-Length"] = len(file_content)
        
        # Add CORS headers for PDF.js - but restrict origin for security
        protocol = 'https' if request.is_secure() else 'http'
        response["Access-Control-Allow-Origin"] = f"{protocol}://{request.get_host()}"
        response["Access-Control-Allow-Methods"] = "GET"
        response["Access-Control-Allow-Headers"] = "Content-Type, X-CSRFToken"
        response["Access-Control-Allow-Credentials"] = "true"
        
        # Add cache headers for better performance
        response["Cache-Control"] = "private, max-age=3600"
        
        return response
        
    except Exception as e:
        # More detailed error for debugging
        if hasattr(e, 'response'):
            return HttpResponse(f"Error serving PDF: {str(e)}", status=500, content_type="text/plain")
        raise Http404(f"Error serving PDF: {str(e)}")


def serve_file_download(request, document_id):
    """
    Securely serve files for download by authenticated users.
    This bypasses Nginx restrictions on media files.
    """
    # Check authentication - allow both staff and regular authenticated users
    if not request.user.is_authenticated:
        from django.contrib.auth.views import redirect_to_login
        return redirect_to_login(request.get_full_path())
    
    try:
        document = get_object_or_404(Document, id=document_id)
        
        if not document.file:
            raise Http404("Document file not found")
        
        # Check if file exists
        if not document.file.storage.exists(document.file.name):
            raise Http404("Physical file not found")
        
        # Get file content and info
        file_content = document.file.read()
        file_name = document.original_filename or document.file.name.split('/')[-1]
        
        # Determine content type based on file extension
        import mimetypes
        content_type, _ = mimetypes.guess_type(file_name)
        if not content_type:
            content_type = 'application/octet-stream'
        
        response = HttpResponse(file_content, content_type=content_type)
        response["Content-Disposition"] = f"attachment; filename=\"{file_name}\""
        response["Content-Length"] = len(file_content)
        
        # Add cache headers for better performance
        response["Cache-Control"] = "private, max-age=3600"
        
        return response
        
    except Exception as e:
        # More detailed error for debugging
        if hasattr(e, 'response'):
            return HttpResponse(f"Error downloading file: {str(e)}", status=500, content_type="text/plain")
        raise Http404(f"Error downloading file: {str(e)}")


def get_client_ip(request):
    """Get the client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def validate_password_strength(password):
    """Validate password strength requirements"""
    if len(password) < 8:
        return False
    
    has_upper = bool(re.search(r'[A-Z]', password))
    has_lower = bool(re.search(r'[a-z]', password))
    has_digit = bool(re.search(r'\d', password))
    has_special = bool(re.search(r'[!@#$%^&*(),.?":{}|<>]', password))
    
    return has_upper and has_lower and has_digit and has_special


def password_reset_view(request, token):
    """Handle password reset form and processing"""
    try:
        # Get the reset token
        reset_token = get_object_or_404(PasswordResetToken, token=token)
        
        # Check if token is valid
        if not reset_token.is_valid():
            return render(request, 'password_reset/reset_form.html', {
                'token_valid': False,
                'error_message': 'Link đã hết hạn hoặc đã được sử dụng.'
            })
        
        user = reset_token.user
        
        if request.method == 'POST':
            new_password = request.POST.get('new_password', '').strip()
            confirm_password = request.POST.get('confirm_password', '').strip()
            
            # Validate passwords
            if not new_password or not confirm_password:
                messages.error(request, 'Vui lòng nhập đầy đủ mật khẩu mới và xác nhận mật khẩu.')
            elif new_password != confirm_password:
                messages.error(request, 'Mật khẩu xác nhận không khớp.')
            elif len(new_password) < 8:
                messages.error(request, 'Mật khẩu phải có ít nhất 8 ký tự.')
            elif not validate_password_strength(new_password):
                messages.error(request, 'Mật khẩu phải bao gồm chữ hoa, chữ thường, số và ký tự đặc biệt.')
            else:
                try:
                    # Update user password
                    user.set_password(new_password)
                    user.save()
                    
                    # Mark token as used
                    client_ip = get_client_ip(request)
                    reset_token.mark_as_used(ip_address=client_ip)
                    
                    # Send confirmation email
                    UserImportService.send_password_change_confirmation_email(user, new_password)
                    
                    # Success message and redirect
                    messages.success(request, 
                        'Mật khẩu đã được cập nhật thành công! ' +
                        'Thông tin đăng nhập mới đã được gửi tới email của bạn.')
                    
                    return render(request, 'password_reset/reset_form.html', {
                        'token_valid': False,
                        'success': True,
                        'password_changed': True,
                        'user': user
                    })
                    
                except Exception as e:
                    messages.error(request, f'Đã xảy ra lỗi khi cập nhật mật khẩu: {str(e)}')
        
        return render(request, 'password_reset/reset_form.html', {
            'token_valid': True,
            'user': user,
            'token': token
        })
        
    except Exception as e:
        return render(request, 'password_reset/reset_form.html', {
            'token_valid': False,
            'error_message': f'Đã xảy ra lỗi: {str(e)}'
        })
