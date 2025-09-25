"""
Django management command to collect system performance metrics
Usage: python manage.py collect_performance_metrics [--interval SECONDS]
"""

from django.core.management.base import BaseCommand
from documents.performance_monitoring import PerformanceMonitor
import time
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Collect system performance metrics and store them for monitoring'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--interval',
            type=int,
            default=300,  # 5 minutes
            help='Collection interval in seconds (default: 300)'
        )
        parser.add_argument(
            '--once',
            action='store_true',
            help='Run once and exit (don\'t loop continuously)'
        )
        parser.add_argument(
            '--quiet',
            action='store_true',
            help='Only output errors'
        )
    
    def handle(self, *args, **options):
        interval = options['interval']
        run_once = options['once']
        quiet = options['quiet']
        
        if not quiet:
            self.stdout.write(f'Starting performance metrics collection (interval: {interval}s)')
        
        try:
            while True:
                # Collect and store metrics
                success = PerformanceMonitor.store_performance_metrics()
                
                if not quiet:
                    if success:
                        self.stdout.write(
                            self.style.SUCCESS(f'✓ Performance metrics collected at {time.strftime("%Y-%m-%d %H:%M:%S")}')
                        )
                    else:
                        self.stdout.write(
                            self.style.ERROR(f'✗ Failed to collect metrics at {time.strftime("%Y-%m-%d %H:%M:%S")}')
                        )
                
                # Check for alerts
                alerts = PerformanceMonitor.get_performance_alerts()
                if alerts and not quiet:
                    for alert in alerts:
                        if alert['type'] == 'critical':
                            self.stdout.write(
                                self.style.ERROR(f'CRITICAL ALERT: {alert["message"]}')
                            )
                        elif alert['type'] == 'warning':
                            self.stdout.write(
                                self.style.WARNING(f'WARNING: {alert["message"]}')
                            )
                
                # Exit if running once
                if run_once:
                    break
                
                # Wait for next collection
                time.sleep(interval)
                
        except KeyboardInterrupt:
            if not quiet:
                self.stdout.write('\nPerformance metrics collection stopped')
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error in performance metrics collection: {e}')
            )
            logger.error(f'Performance metrics collection error: {e}')
            raise