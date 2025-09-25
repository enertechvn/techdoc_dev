"""
User Activity Monitoring Service
Provides comprehensive user activity tracking and analytics
"""

from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import Count, Avg, Sum, Q, Max
from datetime import datetime, timedelta
from .models import UserSession, AuditLog, Document
import logging

logger = logging.getLogger(__name__)


class UserActivityMonitor:
    """Comprehensive user activity monitoring and analytics"""
    
    @classmethod
    def get_activity_summary(cls, hours=24):
        """Get activity summary for the specified time period"""
        time_threshold = timezone.now() - timedelta(hours=hours)
        
        try:
            # Active sessions
            active_sessions = UserSession.objects.filter(
                is_active=True,
                last_activity__gt=timezone.now() - timedelta(minutes=30)
            )
            
            # Recent sessions
            recent_sessions = UserSession.objects.filter(
                login_time__gt=time_threshold
            )
            
            # User activity metrics
            total_sessions = recent_sessions.count()
            unique_users = recent_sessions.values('user').distinct().count()
            total_page_views = recent_sessions.aggregate(total=Sum('page_views'))['total'] or 0
            total_documents_accessed = recent_sessions.aggregate(total=Sum('documents_accessed'))['total'] or 0
            total_searches = recent_sessions.aggregate(total=Sum('searches_performed'))['total'] or 0
            
            # Calculate average session duration
            avg_duration = cls._calculate_average_session_duration(recent_sessions)
            
            # Most active users
            active_users = cls.get_most_active_users(hours)
            
            # Popular pages/documents
            popular_documents = cls.get_popular_documents(hours)
            
            # Login/logout events
            login_events = AuditLog.objects.filter(
                action='login',
                created_at__gt=time_threshold
            ).count()
            
            logout_events = AuditLog.objects.filter(
                action='logout',
                created_at__gt=time_threshold
            ).count()
            
            return {
                'time_period_hours': hours,
                'current_active_sessions': active_sessions.count(),
                'total_sessions_period': total_sessions,
                'unique_users_period': unique_users,
                'total_page_views': total_page_views,
                'total_documents_accessed': total_documents_accessed,
                'total_searches': total_searches,
                'average_session_duration_minutes': avg_duration,
                'login_events': login_events,
                'logout_events': logout_events,
                'most_active_users': active_users,
                'popular_documents': popular_documents,
                'last_updated': timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting activity summary: {e}")
            return {
                'error': str(e),
                'last_updated': timezone.now().isoformat()
            }
    
    @classmethod
    def get_most_active_users(cls, hours=24, limit=10):
        """Get most active users in the specified time period"""
        time_threshold = timezone.now() - timedelta(hours=hours)
        
        try:
            # Get sessions from the time period
            sessions = UserSession.objects.filter(
                login_time__gt=time_threshold
            ).values('user__username', 'user__first_name', 'user__last_name').annotate(
                total_page_views=Sum('page_views'),
                total_documents_accessed=Sum('documents_accessed'),
                total_searches=Sum('searches_performed'),
                total_sessions=Count('id'),
                last_activity=Max('last_activity')
            ).order_by('-total_page_views')[:limit]
            
            return [
                {
                    'username': session['user__username'],
                    'full_name': f"{session['user__first_name']} {session['user__last_name']}".strip(),
                    'total_page_views': session['total_page_views'] or 0,
                    'total_documents_accessed': session['total_documents_accessed'] or 0,
                    'total_searches': session['total_searches'] or 0,
                    'total_sessions': session['total_sessions'] or 0,
                    'last_activity': session['last_activity']
                }
                for session in sessions
            ]
            
        except Exception as e:
            logger.error(f"Error getting most active users: {e}")
            return []
    
    @classmethod
    def get_popular_documents(cls, hours=24, limit=10):
        """Get most popular documents based on access patterns"""
        time_threshold = timezone.now() - timedelta(hours=hours)
        
        try:
            # Get document access from audit logs
            popular_docs = AuditLog.objects.filter(
                action='download',
                created_at__gt=time_threshold,
                model_name='document'
            ).values('object_repr').annotate(
                access_count=Count('id')
            ).order_by('-access_count')[:limit]
            
            return [
                {
                    'document_name': doc['object_repr'],
                    'access_count': doc['access_count']
                }
                for doc in popular_docs
            ]
            
        except Exception as e:
            logger.error(f"Error getting popular documents: {e}")
            return []
    
    @classmethod
    def get_user_activity_timeline(cls, hours=24):
        """Get hourly activity breakdown"""
        time_threshold = timezone.now() - timedelta(hours=hours)
        
        try:
            # Create hourly buckets
            timeline = []
            current_time = time_threshold.replace(minute=0, second=0, microsecond=0)
            end_time = timezone.now()
            
            while current_time < end_time:
                next_hour = current_time + timedelta(hours=1)
                
                # Count activities in this hour
                sessions_started = UserSession.objects.filter(
                    login_time__gte=current_time,
                    login_time__lt=next_hour
                ).count()
                
                page_views = UserSession.objects.filter(
                    last_activity__gte=current_time,
                    last_activity__lt=next_hour
                ).aggregate(total=Sum('page_views'))['total'] or 0
                
                documents_accessed = UserSession.objects.filter(
                    last_activity__gte=current_time,
                    last_activity__lt=next_hour
                ).aggregate(total=Sum('documents_accessed'))['total'] or 0
                
                timeline.append({
                    'hour': current_time.isoformat(),
                    'sessions_started': sessions_started,
                    'page_views': page_views,
                    'documents_accessed': documents_accessed
                })
                
                current_time = next_hour
            
            return timeline
            
        except Exception as e:
            logger.error(f"Error getting activity timeline: {e}")
            return []
    
    @classmethod
    def get_session_analytics(cls, hours=24):
        """Get detailed session analytics"""
        time_threshold = timezone.now() - timedelta(hours=hours)
        
        try:
            sessions = UserSession.objects.filter(login_time__gt=time_threshold)
            
            # Session duration analytics
            session_durations = []
            for session in sessions:
                duration = session.duration()
                if duration.total_seconds() > 0:
                    session_durations.append(duration.total_seconds() / 60)  # Convert to minutes
            
            if session_durations:
                avg_duration = sum(session_durations) / len(session_durations)
                max_duration = max(session_durations)
                min_duration = min(session_durations)
            else:
                avg_duration = max_duration = min_duration = 0
            
            # Device/browser analytics (from user agent)
            device_stats = {}
            browser_stats = {}
            
            for session in sessions:
                user_agent = session.user_agent.lower()
                
                # Simple device detection
                if 'mobile' in user_agent:
                    device_stats['Mobile'] = device_stats.get('Mobile', 0) + 1
                elif 'tablet' in user_agent:
                    device_stats['Tablet'] = device_stats.get('Tablet', 0) + 1
                else:
                    device_stats['Desktop'] = device_stats.get('Desktop', 0) + 1
                
                # Simple browser detection
                if 'chrome' in user_agent:
                    browser_stats['Chrome'] = browser_stats.get('Chrome', 0) + 1
                elif 'firefox' in user_agent:
                    browser_stats['Firefox'] = browser_stats.get('Firefox', 0) + 1
                elif 'safari' in user_agent:
                    browser_stats['Safari'] = browser_stats.get('Safari', 0) + 1
                elif 'edge' in user_agent:
                    browser_stats['Edge'] = browser_stats.get('Edge', 0) + 1
                else:
                    browser_stats['Other'] = browser_stats.get('Other', 0) + 1
            
            # Geographic distribution (based on IP - simplified)
            ip_stats = sessions.values('ip_address').annotate(
                count=Count('id')
            ).order_by('-count')[:10]
            
            return {
                'total_sessions': sessions.count(),
                'session_duration': {
                    'average_minutes': round(avg_duration, 2),
                    'max_minutes': round(max_duration, 2),
                    'min_minutes': round(min_duration, 2)
                },
                'device_breakdown': device_stats,
                'browser_breakdown': browser_stats,
                'top_ip_addresses': [
                    {'ip': ip['ip_address'], 'sessions': ip['count']}
                    for ip in ip_stats
                ],
                'last_updated': timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting session analytics: {e}")
            return {
                'error': str(e),
                'last_updated': timezone.now().isoformat()
            }
    
    @classmethod
    def get_security_events(cls, hours=24):
        """Get security-related events and suspicious activities"""
        time_threshold = timezone.now() - timedelta(hours=hours)
        
        try:
            # Failed login attempts (would need to be implemented in login view)
            failed_logins = AuditLog.objects.filter(
                created_at__gt=time_threshold,
                additional_data__has_key='failed_login'
            ).count()
            
            # Multiple IP addresses for same user
            suspicious_users = UserSession.objects.filter(
                login_time__gt=time_threshold
            ).values('user__username').annotate(
                ip_count=Count('ip_address', distinct=True)
            ).filter(ip_count__gt=1)
            
            # Long-running sessions (over 8 hours)
            long_sessions = UserSession.objects.filter(
                login_time__gt=time_threshold,
                is_active=True
            ).extra(
                where=["EXTRACT(epoch FROM (NOW() - login_time)) > %s"],
                params=[8 * 3600]  # 8 hours in seconds
            )
            
            # Rapid successive logins from different IPs
            rapid_logins = AuditLog.objects.filter(
                action='login',
                created_at__gt=time_threshold
            ).values('user__username').annotate(
                login_count=Count('id'),
                ip_count=Count('ip_address', distinct=True)
            ).filter(login_count__gt=5, ip_count__gt=2)
            
            return {
                'failed_login_attempts': failed_logins,
                'users_multiple_ips': [
                    {
                        'username': user['user__username'],
                        'ip_count': user['ip_count']
                    }
                    for user in suspicious_users
                ],
                'long_running_sessions': [
                    {
                        'username': session.user.username,
                        'duration_hours': round(session.duration().total_seconds() / 3600, 2),
                        'ip_address': session.ip_address
                    }
                    for session in long_sessions
                ],
                'rapid_login_users': [
                    {
                        'username': login['user__username'],
                        'login_count': login['login_count'],
                        'ip_count': login['ip_count']
                    }
                    for login in rapid_logins
                ],
                'security_score': cls._calculate_security_score(failed_logins, len(suspicious_users), len(long_sessions)),
                'last_updated': timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting security events: {e}")
            return {
                'error': str(e),
                'last_updated': timezone.now().isoformat()
            }
    
    @classmethod
    def _calculate_average_session_duration(cls, sessions):
        """Calculate average session duration in minutes"""
        total_duration = timedelta()
        valid_sessions = 0
        
        for session in sessions:
            duration = session.duration()
            if duration.total_seconds() > 0:  # Only count valid durations
                total_duration += duration
                valid_sessions += 1
        
        if valid_sessions == 0:
            return 0
        
        avg_seconds = total_duration.total_seconds() / valid_sessions
        return round(avg_seconds / 60, 2)  # Return average in minutes
    
    @classmethod
    def _calculate_security_score(cls, failed_logins, suspicious_users, long_sessions):
        """Calculate a simple security score (0-100, higher is better)"""
        base_score = 100
        
        # Deduct points for security issues
        base_score -= min(failed_logins * 2, 20)  # Max 20 points deduction
        base_score -= min(suspicious_users * 5, 25)  # Max 25 points deduction
        base_score -= min(long_sessions * 3, 15)  # Max 15 points deduction
        
        return max(base_score, 0)
    
    @classmethod
    def cleanup_old_sessions(cls, days=30):
        """Clean up old session records to maintain performance"""
        try:
            cutoff_date = timezone.now() - timedelta(days=days)
            
            # Delete old inactive sessions
            old_sessions = UserSession.objects.filter(
                Q(logout_time__lt=cutoff_date) | 
                Q(is_active=False, last_activity__lt=cutoff_date)
            )
            
            deleted_count = old_sessions.count()
            old_sessions.delete()
            
            logger.info(f"Cleaned up {deleted_count} old user sessions")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up old sessions: {e}")
            return 0