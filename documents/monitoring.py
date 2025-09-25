"""
System Health Monitoring Service
Provides comprehensive monitoring of database, CPU, memory, disk, and application metrics
"""

import psutil
import time
from django.db import connection
from django.core.cache import cache
from django.contrib.sessions.models import Session
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta
from .models import SystemHealth, Document, UserSession, AuditLog
import logging

logger = logging.getLogger(__name__)


class SystemHealthMonitor:
    """Main monitoring class for system health checks"""
    
    @classmethod
    def check_all_components(cls):
        """Run health checks for all system components"""
        results = {}
        
        try:
            results['database'] = cls.check_database_health()
            results['memory'] = cls.check_memory_usage()
            results['cpu'] = cls.check_cpu_usage()
            results['disk'] = cls.check_disk_usage()
            results['sessions'] = cls.check_active_sessions()
            results['storage'] = cls.check_file_storage()
            results['uploads'] = cls.check_upload_queue()
            results['audit'] = cls.check_audit_logging()
            
            # Update SystemHealth records
            for component, data in results.items():
                cls.update_health_record(component, data)
                
        except Exception as e:
            logger.error(f"Error in system health check: {e}")
            
        return results
    
    @classmethod
    def check_database_health(cls):
        """Check database connection and performance"""
        start_time = time.time()
        
        try:
            # Test database connection
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            
            # Get connection time
            connection_time = (time.time() - start_time) * 1000  # Convert to ms
            
            # Get database size info
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT pg_size_pretty(pg_database_size(current_database())) as size,
                           pg_database_size(current_database()) as size_bytes
                """)
                db_size = cursor.fetchone()
            
            # Count active connections
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT count(*) FROM pg_stat_activity 
                    WHERE state = 'active' AND datname = current_database()
                """)
                active_connections = cursor.fetchone()[0]
            
            status = 'healthy'
            if connection_time > 1000:  # > 1 second
                status = 'critical'
            elif connection_time > 500:  # > 500ms
                status = 'warning'
            
            return {
                'status': status,
                'value': connection_time,
                'threshold_warning': 500,
                'threshold_critical': 1000,
                'message': f'Database connection time: {connection_time:.2f}ms',
                'details': {
                    'connection_time_ms': connection_time,
                    'database_size': db_size[0] if db_size else 'Unknown',
                    'database_size_bytes': db_size[1] if db_size else 0,
                    'active_connections': active_connections,
                    'last_check': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            return {
                'status': 'critical',
                'value': 9999,
                'threshold_warning': 500,
                'threshold_critical': 1000,
                'message': f'Database connection failed: {str(e)}',
                'details': {'error': str(e), 'last_check': timezone.now().isoformat()}
            }
    
    @classmethod
    def check_memory_usage(cls):
        """Check system memory usage"""
        try:
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            status = 'healthy'
            if memory_percent > 90:
                status = 'critical'
            elif memory_percent > 80:
                status = 'warning'
            
            return {
                'status': status,
                'value': memory_percent,
                'threshold_warning': 80.0,
                'threshold_critical': 90.0,
                'message': f'Memory usage: {memory_percent:.1f}%',
                'details': {
                    'used_gb': memory.used / (1024**3),
                    'total_gb': memory.total / (1024**3),
                    'available_gb': memory.available / (1024**3),
                    'percent': memory_percent,
                    'last_check': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            return {
                'status': 'critical',
                'value': 100,
                'threshold_warning': 80.0,
                'threshold_critical': 90.0,
                'message': f'Memory check failed: {str(e)}',
                'details': {'error': str(e), 'last_check': timezone.now().isoformat()}
            }
    
    @classmethod
    def check_cpu_usage(cls):
        """Check CPU usage"""
        try:
            # Get CPU usage over 1 second interval
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            load_avg = psutil.getloadavg() if hasattr(psutil, 'getloadavg') else (0, 0, 0)
            
            status = 'healthy'
            if cpu_percent > 90:
                status = 'critical'
            elif cpu_percent > 80:
                status = 'warning'
            
            return {
                'status': status,
                'value': cpu_percent,
                'threshold_warning': 80.0,
                'threshold_critical': 90.0,
                'message': f'CPU usage: {cpu_percent:.1f}%',
                'details': {
                    'cpu_percent': cpu_percent,
                    'cpu_count': cpu_count,
                    'load_avg_1min': load_avg[0],
                    'load_avg_5min': load_avg[1],
                    'load_avg_15min': load_avg[2],
                    'last_check': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            return {
                'status': 'critical',
                'value': 100,
                'threshold_warning': 80.0,
                'threshold_critical': 90.0,
                'message': f'CPU check failed: {str(e)}',
                'details': {'error': str(e), 'last_check': timezone.now().isoformat()}
            }
    
    @classmethod
    def check_disk_usage(cls):
        """Check disk space usage"""
        try:
            # Check main disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            
            # Check data directory if it exists
            data_disk = None
            try:
                data_disk = psutil.disk_usage('/data')
            except:
                pass
            
            status = 'healthy'
            if disk_percent > 95:
                status = 'critical'
            elif disk_percent > 85:
                status = 'warning'
            
            details = {
                'root_used_gb': disk.used / (1024**3),
                'root_total_gb': disk.total / (1024**3),
                'root_free_gb': disk.free / (1024**3),
                'root_percent': disk_percent,
                'last_check': timezone.now().isoformat()
            }
            
            if data_disk:
                data_percent = (data_disk.used / data_disk.total) * 100
                details.update({
                    'data_used_gb': data_disk.used / (1024**3),
                    'data_total_gb': data_disk.total / (1024**3),
                    'data_free_gb': data_disk.free / (1024**3),
                    'data_percent': data_percent,
                })
                # Use higher of the two percentages for overall status
                if data_percent > disk_percent:
                    disk_percent = data_percent
            
            return {
                'status': status,
                'value': disk_percent,
                'threshold_warning': 85.0,
                'threshold_critical': 95.0,
                'message': f'Disk usage: {disk_percent:.1f}%',
                'details': details
            }
            
        except Exception as e:
            return {
                'status': 'critical',
                'value': 100,
                'threshold_warning': 85.0,
                'threshold_critical': 95.0,
                'message': f'Disk check failed: {str(e)}',
                'details': {'error': str(e), 'last_check': timezone.now().isoformat()}
            }
    
    @classmethod
    def check_active_sessions(cls):
        """Check active user sessions"""
        try:
            # Count active sessions from Django sessions
            active_django_sessions = Session.objects.filter(
                expire_date__gt=timezone.now()
            ).count()
            
            # Count active UserSession records
            active_user_sessions = UserSession.objects.filter(
                is_active=True,
                last_activity__gt=timezone.now() - timedelta(minutes=30)
            ).count()
            
            # Count unique active users
            active_users = UserSession.objects.filter(
                is_active=True,
                last_activity__gt=timezone.now() - timedelta(minutes=30)
            ).values('user').distinct().count()
            
            status = 'healthy'
            if active_user_sessions > 100:
                status = 'warning'
            elif active_user_sessions > 200:
                status = 'critical'
            
            return {
                'status': status,
                'value': active_user_sessions,
                'threshold_warning': 100.0,
                'threshold_critical': 200.0,
                'message': f'Active sessions: {active_user_sessions}',
                'details': {
                    'active_user_sessions': active_user_sessions,
                    'active_django_sessions': active_django_sessions,
                    'unique_active_users': active_users,
                    'last_check': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            return {
                'status': 'critical',
                'value': 0,
                'threshold_warning': 100.0,
                'threshold_critical': 200.0,
                'message': f'Session check failed: {str(e)}',
                'details': {'error': str(e), 'last_check': timezone.now().isoformat()}
            }
    
    @classmethod
    def check_file_storage(cls):
        """Check file storage health"""
        try:
            import os
            from django.conf import settings
            
            # Check if media directory is accessible
            media_root = getattr(settings, 'MEDIA_ROOT', '/data')
            
            if not os.path.exists(media_root):
                return {
                    'status': 'critical',
                    'value': 0,
                    'threshold_warning': 1,
                    'threshold_critical': 0,
                    'message': f'Media directory does not exist: {media_root}',
                    'details': {'error': 'Media directory not found', 'path': media_root}
                }
            
            if not os.access(media_root, os.W_OK):
                return {
                    'status': 'critical',
                    'value': 0,
                    'threshold_warning': 1,
                    'threshold_critical': 0,
                    'message': f'Media directory not writable: {media_root}',
                    'details': {'error': 'Media directory not writable', 'path': media_root}
                }
            
            # Count documents and check file availability
            total_documents = Document.objects.count()
            documents_with_files = Document.objects.exclude(file='').count()
            missing_files = 0
            
            # Sample check of recent documents
            recent_docs = Document.objects.order_by('-created_at')[:20]
            for doc in recent_docs:
                if doc.file and not os.path.exists(doc.file.path):
                    missing_files += 1
            
            status = 'healthy'
            if missing_files > 5:
                status = 'critical'
            elif missing_files > 2:
                status = 'warning'
            
            return {
                'status': status,
                'value': missing_files,
                'threshold_warning': 2,
                'threshold_critical': 5,
                'message': f'File storage accessible, {missing_files} missing files in sample',
                'details': {
                    'media_root': media_root,
                    'total_documents': total_documents,
                    'documents_with_files': documents_with_files,
                    'missing_files_sample': missing_files,
                    'sample_size': len(recent_docs),
                    'last_check': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            return {
                'status': 'critical',
                'value': 999,
                'threshold_warning': 2,
                'threshold_critical': 5,
                'message': f'Storage check failed: {str(e)}',
                'details': {'error': str(e), 'last_check': timezone.now().isoformat()}
            }
    
    @classmethod
    def check_upload_queue(cls):
        """Check upload queue status"""
        try:
            from .models import UploadQueue
            
            # Count queues by status
            queued = UploadQueue.objects.filter(status='queued').count()
            processing = UploadQueue.objects.filter(status='started').count()
            failed = UploadQueue.objects.filter(status='failed').count()
            
            # Check for stuck processing jobs (older than 1 hour)
            stuck_jobs = UploadQueue.objects.filter(
                status='started',
                started_at__lt=timezone.now() - timedelta(hours=1)
            ).count()
            
            total_pending = queued + processing + stuck_jobs
            
            status = 'healthy'
            if stuck_jobs > 0:
                status = 'critical'
            elif total_pending > 10:
                status = 'warning'
            
            return {
                'status': status,
                'value': total_pending,
                'threshold_warning': 10,
                'threshold_critical': 20,
                'message': f'Upload queue: {total_pending} pending, {stuck_jobs} stuck',
                'details': {
                    'queued': queued,
                    'processing': processing,
                    'failed': failed,
                    'stuck_jobs': stuck_jobs,
                    'total_pending': total_pending,
                    'last_check': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            return {
                'status': 'critical',
                'value': 999,
                'threshold_warning': 10,
                'threshold_critical': 20,
                'message': f'Upload queue check failed: {str(e)}',
                'details': {'error': str(e), 'last_check': timezone.now().isoformat()}
            }
    
    @classmethod
    def check_audit_logging(cls):
        """Check audit logging status"""
        try:
            # Check recent audit log entries
            recent_logs = AuditLog.objects.filter(
                created_at__gt=timezone.now() - timedelta(hours=1)
            ).count()
            
            # Check total audit logs
            total_logs = AuditLog.objects.count()
            
            # Check for any critical errors in logs
            error_logs = AuditLog.objects.filter(
                created_at__gt=timezone.now() - timedelta(hours=24),
                additional_data__has_key='error'
            ).count()
            
            status = 'healthy'
            if error_logs > 10:
                status = 'warning'
            elif error_logs > 50:
                status = 'critical'
            
            return {
                'status': status,
                'value': error_logs,
                'threshold_warning': 10,
                'threshold_critical': 50,
                'message': f'Audit logging active, {error_logs} errors in 24h',
                'details': {
                    'recent_logs_1h': recent_logs,
                    'total_logs': total_logs,
                    'error_logs_24h': error_logs,
                    'last_check': timezone.now().isoformat()
                }
            }
            
        except Exception as e:
            return {
                'status': 'critical',
                'value': 999,
                'threshold_warning': 10,
                'threshold_critical': 50,
                'message': f'Audit logging check failed: {str(e)}',
                'details': {'error': str(e), 'last_check': timezone.now().isoformat()}
            }
    
    @classmethod
    def update_health_record(cls, component, health_data):
        """Update or create SystemHealth record"""
        try:
            health_record, created = SystemHealth.objects.get_or_create(
                component=component,
                defaults={
                    'status': health_data['status'],
                    'value': health_data['value'],
                    'threshold_warning': health_data.get('threshold_warning'),
                    'threshold_critical': health_data.get('threshold_critical'),
                    'message': health_data['message'],
                    'details': health_data.get('details', {})
                }
            )
            
            if not created:
                # Update existing record
                health_record.status = health_data['status']
                health_record.value = health_data['value']
                health_record.threshold_warning = health_data.get('threshold_warning')
                health_record.threshold_critical = health_data.get('threshold_critical')
                health_record.message = health_data['message']
                health_record.details = health_data.get('details', {})
                health_record.save()
                
            return health_record
            
        except Exception as e:
            logger.error(f"Error updating health record for {component}: {e}")
            return None
    
    @classmethod
    def get_system_overview(cls):
        """Get comprehensive system overview"""
        try:
            # Get all health records
            health_records = SystemHealth.objects.all()
            
            # Calculate overall status
            overall_status = SystemHealth.get_overall_status()
            
            # Get component counts
            status_counts = {
                'healthy': health_records.filter(status='healthy').count(),
                'warning': health_records.filter(status='warning').count(),
                'critical': health_records.filter(status='critical').count(),
                'maintenance': health_records.filter(status='maintenance').count(),
            }
            
            # Get recent activity
            recent_activity = {
                'new_users_today': User.objects.filter(
                    date_joined__date=timezone.now().date()
                ).count(),
                'documents_uploaded_today': Document.objects.filter(
                    created_at__date=timezone.now().date()
                ).count(),
                'active_sessions': UserSession.objects.filter(
                    is_active=True,
                    last_activity__gt=timezone.now() - timedelta(minutes=30)
                ).count(),
                'recent_audit_logs': AuditLog.objects.filter(
                    created_at__gt=timezone.now() - timedelta(hours=1)
                ).count(),
            }
            
            return {
                'overall_status': overall_status,
                'status_counts': status_counts,
                'recent_activity': recent_activity,
                'health_records': health_records,
                'last_update': timezone.now()
            }
            
        except Exception as e:
            logger.error(f"Error getting system overview: {e}")
            return {
                'overall_status': 'critical',
                'error': str(e),
                'last_update': timezone.now()
            }