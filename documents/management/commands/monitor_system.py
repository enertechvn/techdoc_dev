"""
Comprehensive system monitoring command
Runs all monitoring components: health checks, database monitoring, user activity, and performance
Usage: python manage.py monitor_system
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from documents.monitoring import SystemHealthMonitor
from documents.database_monitoring import DatabaseMonitor
from documents.user_activity_monitoring import UserActivityMonitor
from documents.performance_monitoring import PerformanceMonitor
from documents.models import SystemHealth
import json


class Command(BaseCommand):
    help = 'Run comprehensive system monitoring and display results'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--json',
            action='store_true',
            help='Output results in JSON format'
        )
        parser.add_argument(
            '--alerts-only',
            action='store_true',
            help='Show only alerts and issues'
        )
        parser.add_argument(
            '--store-metrics',
            action='store_true',
            help='Store performance metrics in cache'
        )
    
    def handle(self, *args, **options):
        self.stdout.write('Running comprehensive system monitoring...\n')
        
        # Collect all monitoring data
        monitoring_data = self.collect_monitoring_data(options.get('store_metrics', False))
        
        if options['json']:
            # Output JSON format
            self.stdout.write(json.dumps(monitoring_data, indent=2, default=str))
        elif options['alerts_only']:
            # Show only alerts and issues
            self.display_alerts_only(monitoring_data)
        else:
            # Display comprehensive report
            self.display_comprehensive_report(monitoring_data)
    
    def collect_monitoring_data(self, store_metrics=False):
        """Collect data from all monitoring components"""
        data = {
            'timestamp': timezone.now(),
            'overall_status': 'unknown',
            'components': {}
        }
        
        try:
            # System Health Check
            self.stdout.write('Checking system health...')
            health_results = SystemHealthMonitor.check_all_components()
            overall_status = SystemHealth.get_overall_status()
            data['overall_status'] = overall_status
            data['components']['health'] = {
                'results': health_results,
                'overall_status': overall_status
            }
            
            # Database Performance
            self.stdout.write('Analyzing database performance...')
            db_stats = DatabaseMonitor.get_database_stats()
            db_analysis = DatabaseMonitor.analyze_database_health()
            data['components']['database'] = {
                'stats': db_stats,
                'analysis': db_analysis
            }
            
            # User Activity
            self.stdout.write('Collecting user activity metrics...')
            activity_summary = UserActivityMonitor.get_activity_summary(24)
            security_events = UserActivityMonitor.get_security_events(24)
            data['components']['activity'] = {
                'summary': activity_summary,
                'security': security_events
            }
            
            # Performance Monitoring
            self.stdout.write('Gathering performance metrics...')
            current_performance = PerformanceMonitor.get_current_performance()
            performance_alerts = PerformanceMonitor.get_performance_alerts()
            performance_summary = PerformanceMonitor.get_performance_summary(4)
            
            if store_metrics:
                PerformanceMonitor.store_performance_metrics()
            
            data['components']['performance'] = {
                'current': current_performance,
                'alerts': performance_alerts,
                'summary': performance_summary
            }
            
        except Exception as e:
            data['error'] = str(e)
            self.stdout.write(self.style.ERROR(f'Error during monitoring: {e}'))
        
        return data
    
    def display_comprehensive_report(self, data):
        """Display comprehensive monitoring report"""
        self.stdout.write(f'\n{"="*60}')
        self.stdout.write(f'SYSTEM MONITORING REPORT - {data["timestamp"].strftime("%Y-%m-%d %H:%M:%S")}')
        self.stdout.write(f'{"="*60}\n')
        
        # Overall Status
        overall_status = data['overall_status']
        status_style = self.get_status_style(overall_status)
        self.stdout.write(f'Overall System Status: {status_style}{overall_status.upper()}\n')
        
        # System Health
        if 'health' in data['components']:
            self.stdout.write(f'{"-"*40}')
            self.stdout.write('SYSTEM HEALTH COMPONENTS')
            self.stdout.write(f'{"-"*40}')
            
            health_results = data['components']['health']['results']
            for component, result in health_results.items():
                status = result.get('status', 'unknown')
                message = result.get('message', 'No message')
                style = self.get_status_style(status)
                self.stdout.write(f'{component.upper()}: {style}{status.upper()} - {message}')
        
        # Database Analysis
        if 'database' in data['components']:
            self.stdout.write(f'\n{"-"*40}')
            self.stdout.write('DATABASE ANALYSIS')
            self.stdout.write(f'{"-"*40}')
            
            db_analysis = data['components']['database']['analysis']
            for alias, analysis in db_analysis.items():
                status = analysis.get('status', 'unknown')
                issues = analysis.get('issues', [])
                style = self.get_status_style(status)
                self.stdout.write(f'{alias.upper()}: {style}{status.upper()}')
                
                if issues and len(issues) > 0:
                    for issue in issues[:3]:  # Show first 3 issues
                        self.stdout.write(f'  - {issue}')
        
        # User Activity
        if 'activity' in data['components']:
            self.stdout.write(f'\n{"-"*40}')
            self.stdout.write('USER ACTIVITY (24H)')
            self.stdout.write(f'{"-"*40}')
            
            activity = data['components']['activity']['summary']
            self.stdout.write(f'Active Sessions: {activity.get("current_active_sessions", 0)}')
            self.stdout.write(f'Total Sessions: {activity.get("total_sessions_period", 0)}')
            self.stdout.write(f'Unique Users: {activity.get("unique_users_period", 0)}')
            self.stdout.write(f'Page Views: {activity.get("total_page_views", 0)}')
            self.stdout.write(f'Documents Accessed: {activity.get("total_documents_accessed", 0)}')
            
            # Security events
            security = data['components']['activity']['security']
            security_score = security.get('security_score', 100)
            if security_score < 80:
                self.stdout.write(
                    self.style.WARNING(f'Security Score: {security_score}/100')
                )
        
        # Performance Metrics
        if 'performance' in data['components']:
            self.stdout.write(f'\n{"-"*40}')
            self.stdout.write('PERFORMANCE METRICS')
            self.stdout.write(f'{"-"*40}')
            
            current = data['components']['performance']['current']
            if 'cpu' in current:
                self.stdout.write(f'CPU Usage: {current["cpu"]["percent"]:.1f}%')
                self.stdout.write(f'Memory Usage: {current["memory"]["percent"]:.1f}%')
                self.stdout.write(f'Disk Usage: {current["disk"]["percent"]:.1f}%')
                self.stdout.write(f'Load Average: {current["cpu"]["load_avg_1min"]:.2f}')
                self.stdout.write(f'Active Processes: {current["processes"]["total_count"]}')
            
            # Performance alerts
            alerts = data['components']['performance']['alerts']
            if alerts:
                self.stdout.write(f'\nPerformance Alerts: {len(alerts)}')
                for alert in alerts[:5]:  # Show first 5 alerts
                    alert_type = alert.get('type', 'info')
                    message = alert.get('message', 'No message')
                    if alert_type == 'critical':
                        self.stdout.write(self.style.ERROR(f'  CRITICAL: {message}'))
                    elif alert_type == 'warning':
                        self.stdout.write(self.style.WARNING(f'  WARNING: {message}'))
        
        self.stdout.write(f'\n{"="*60}')
        self.stdout.write('Monitoring completed successfully')
        self.stdout.write(f'{"="*60}')
    
    def display_alerts_only(self, data):
        """Display only alerts and issues"""
        self.stdout.write(f'\nSYSTEM ALERTS - {data["timestamp"].strftime("%Y-%m-%d %H:%M:%S")}')
        self.stdout.write(f'{"="*50}')
        
        alert_count = 0
        
        # System Health Alerts
        if 'health' in data['components']:
            health_results = data['components']['health']['results']
            for component, result in health_results.items():
                status = result.get('status', 'unknown')
                if status in ['warning', 'critical']:
                    message = result.get('message', 'No message')
                    style = self.get_status_style(status)
                    self.stdout.write(f'{style}[{status.upper()}] {component.upper()}: {message}')
                    alert_count += 1
        
        # Database Alerts
        if 'database' in data['components']:
            db_analysis = data['components']['database']['analysis']
            for alias, analysis in db_analysis.items():
                status = analysis.get('status', 'unknown')
                if status in ['warning', 'critical']:
                    issues = analysis.get('issues', [])
                    style = self.get_status_style(status)
                    self.stdout.write(f'{style}[{status.upper()}] DATABASE {alias.upper()}:')
                    for issue in issues[:3]:
                        self.stdout.write(f'  - {issue}')
                    alert_count += 1
        
        # Performance Alerts
        if 'performance' in data['components']:
            alerts = data['components']['performance']['alerts']
            for alert in alerts:
                alert_type = alert.get('type', 'info')
                message = alert.get('message', 'No message')
                if alert_type in ['warning', 'critical']:
                    style = self.get_status_style(alert_type)
                    self.stdout.write(f'{style}[{alert_type.upper()}] PERFORMANCE: {message}')
                    alert_count += 1
        
        # Security Alerts
        if 'activity' in data['components']:
            security = data['components']['activity']['security']
            security_score = security.get('security_score', 100)
            if security_score < 80:
                self.stdout.write(
                    self.style.WARNING(f'[WARNING] SECURITY: Security score is {security_score}/100')
                )
                alert_count += 1
        
        if alert_count == 0:
            self.stdout.write(self.style.SUCCESS('✓ No alerts found - system is healthy'))
        else:
            self.stdout.write(f'\nTotal alerts: {alert_count}')
    
    def get_status_style(self, status):
        """Get appropriate style for status"""
        status_styles = {
            'healthy': self.style.SUCCESS,
            'warning': self.style.WARNING,
            'critical': self.style.ERROR,
            'maintenance': self.style.NOTICE,
        }
        return status_styles.get(status, self.style.NOTICE)