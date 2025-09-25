"""
Django management command to check system health
Usage: python manage.py check_system_health
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from documents.monitoring import SystemHealthMonitor
import json


class Command(BaseCommand):
    help = 'Check system health and update monitoring records'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--component',
            type=str,
            help='Check specific component (database, memory, cpu, disk, sessions, storage, uploads, audit)'
        )
        parser.add_argument(
            '--json',
            action='store_true',
            help='Output results in JSON format'
        )
        parser.add_argument(
            '--quiet',
            action='store_true',
            help='Only output errors'
        )
    
    def handle(self, *args, **options):
        if options['component']:
            # Check specific component
            component = options['component'].lower()
            method_map = {
                'database': SystemHealthMonitor.check_database_health,
                'memory': SystemHealthMonitor.check_memory_usage,
                'cpu': SystemHealthMonitor.check_cpu_usage,
                'disk': SystemHealthMonitor.check_disk_usage,
                'sessions': SystemHealthMonitor.check_active_sessions,
                'storage': SystemHealthMonitor.check_file_storage,
                'uploads': SystemHealthMonitor.check_upload_queue,
                'audit': SystemHealthMonitor.check_audit_logging,
            }
            
            if component not in method_map:
                self.stdout.write(
                    self.style.ERROR(f'Unknown component: {component}')
                )
                return
            
            if not options['quiet']:
                self.stdout.write(f'Checking {component}...')
            
            result = method_map[component]()
            
            # Update database record
            SystemHealthMonitor.update_health_record(component, result)
            
            if options['json']:
                self.stdout.write(json.dumps(result, indent=2, default=str))
            elif not options['quiet']:
                self.display_result(component, result)
        
        else:
            # Check all components
            if not options['quiet']:
                self.stdout.write('Running comprehensive system health check...')
            
            results = SystemHealthMonitor.check_all_components()
            
            if options['json']:
                self.stdout.write(json.dumps(results, indent=2, default=str))
            elif not options['quiet']:
                for component, result in results.items():
                    self.display_result(component, result)
                
                # Show overall status
                from documents.models import SystemHealth
                overall_status = SystemHealth.get_overall_status()
                self.stdout.write(f'\nOverall System Status: {self.get_status_style(overall_status)}{overall_status.upper()}')
    
    def display_result(self, component, result):
        """Display health check result in human-readable format"""
        status = result['status']
        message = result['message']
        
        status_style = self.get_status_style(status)
        
        self.stdout.write(f'{component.upper()}: {status_style}{status.upper()} - {message}')
        
        # Show additional details if they exist
        if 'details' in result and isinstance(result['details'], dict):
            for key, value in result['details'].items():
                if key != 'last_check' and not key.endswith('_check'):
                    self.stdout.write(f'  {key}: {value}')
    
    def get_status_style(self, status):
        """Get appropriate style for status"""
        status_styles = {
            'healthy': self.style.SUCCESS,
            'warning': self.style.WARNING,
            'critical': self.style.ERROR,
            'maintenance': self.style.NOTICE,
        }
        return status_styles.get(status, self.style.NOTICE)