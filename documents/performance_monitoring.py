"""
System Performance Monitoring Service
Provides detailed CPU, memory, disk, and process monitoring with historical tracking
"""

import psutil
import time
from django.utils import timezone
from django.core.cache import cache
from datetime import datetime, timedelta
from .models import SystemHealth
import logging
import threading
import json

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """Advanced system performance monitoring with historical data"""
    
    @classmethod
    def get_current_performance(cls):
        """Get current system performance metrics"""
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            cpu_freq = psutil.cpu_freq()
            load_avg = psutil.getloadavg() if hasattr(psutil, 'getloadavg') else (0, 0, 0)
            
            # Memory metrics
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Disk metrics
            disk_usage = psutil.disk_usage('/')
            disk_io = psutil.disk_io_counters()
            
            # Network metrics
            network_io = psutil.net_io_counters()
            
            # Process metrics
            process_count = len(psutil.pids())
            
            # Top processes by CPU
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    processes.append(proc.info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            top_cpu_processes = sorted(processes, key=lambda x: x['cpu_percent'] or 0, reverse=True)[:5]
            top_memory_processes = sorted(processes, key=lambda x: x['memory_percent'] or 0, reverse=True)[:5]
            
            return {
                'timestamp': timezone.now().isoformat(),
                'cpu': {
                    'percent': cpu_percent,
                    'count': cpu_count,
                    'frequency_mhz': cpu_freq.current if cpu_freq else 0,
                    'load_avg_1min': load_avg[0],
                    'load_avg_5min': load_avg[1],
                    'load_avg_15min': load_avg[2],
                },
                'memory': {
                    'total_gb': memory.total / (1024**3),
                    'available_gb': memory.available / (1024**3),
                    'used_gb': memory.used / (1024**3),
                    'percent': memory.percent,
                    'cached_gb': memory.cached / (1024**3) if hasattr(memory, 'cached') else 0,
                    'buffers_gb': memory.buffers / (1024**3) if hasattr(memory, 'buffers') else 0,
                },
                'swap': {
                    'total_gb': swap.total / (1024**3),
                    'used_gb': swap.used / (1024**3),
                    'free_gb': swap.free / (1024**3),
                    'percent': swap.percent,
                },
                'disk': {
                    'total_gb': disk_usage.total / (1024**3),
                    'used_gb': disk_usage.used / (1024**3),
                    'free_gb': disk_usage.free / (1024**3),
                    'percent': (disk_usage.used / disk_usage.total) * 100,
                    'read_bytes': disk_io.read_bytes if disk_io else 0,
                    'write_bytes': disk_io.write_bytes if disk_io else 0,
                    'read_count': disk_io.read_count if disk_io else 0,
                    'write_count': disk_io.write_count if disk_io else 0,
                },
                'network': {
                    'bytes_sent': network_io.bytes_sent if network_io else 0,
                    'bytes_recv': network_io.bytes_recv if network_io else 0,
                    'packets_sent': network_io.packets_sent if network_io else 0,
                    'packets_recv': network_io.packets_recv if network_io else 0,
                    'errin': network_io.errin if network_io else 0,
                    'errout': network_io.errout if network_io else 0,
                    'dropin': network_io.dropin if network_io else 0,
                    'dropout': network_io.dropout if network_io else 0,
                },
                'processes': {
                    'total_count': process_count,
                    'top_cpu': top_cpu_processes,
                    'top_memory': top_memory_processes,
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting current performance: {e}")
            return {
                'error': str(e),
                'timestamp': timezone.now().isoformat()
            }
    
    @classmethod
    def get_performance_history(cls, hours=24, interval_minutes=5):
        """Get performance history from cache"""
        try:
            history_key = f'performance_history_{hours}h_{interval_minutes}m'
            history = cache.get(history_key, [])
            
            # If no history, return current metrics
            if not history:
                current = cls.get_current_performance()
                return [current] if 'error' not in current else []
            
            # Filter history to requested time range
            cutoff_time = timezone.now() - timedelta(hours=hours)
            filtered_history = []
            
            for record in history:
                try:
                    record_time = datetime.fromisoformat(record['timestamp'].replace('Z', '+00:00'))
                    if record_time >= cutoff_time:
                        filtered_history.append(record)
                except (KeyError, ValueError):
                    continue
            
            return filtered_history[-100:]  # Limit to last 100 records for performance
            
        except Exception as e:
            logger.error(f"Error getting performance history: {e}")
            return []
    
    @classmethod
    def store_performance_metrics(cls):
        """Store current performance metrics for historical tracking"""
        try:
            current_metrics = cls.get_current_performance()
            if 'error' in current_metrics:
                return False
            
            # Store in cache for history
            history_key = 'performance_history_24h_5m'
            history = cache.get(history_key, [])
            
            # Add current metrics
            history.append(current_metrics)
            
            # Keep only last 288 records (24 hours * 12 records per hour)
            if len(history) > 288:
                history = history[-288:]
            
            # Store back in cache (expire in 25 hours)
            cache.set(history_key, history, timeout=25 * 3600)
            
            # Also update SystemHealth records for key metrics
            cls._update_system_health_records(current_metrics)
            
            return True
            
        except Exception as e:
            logger.error(f"Error storing performance metrics: {e}")
            return False
    
    @classmethod
    def _update_system_health_records(cls, metrics):
        """Update SystemHealth records with current performance data"""
        try:
            # Update CPU health record
            cpu_percent = metrics['cpu']['percent']
            SystemHealth.objects.update_or_create(
                component='cpu',
                defaults={
                    'value': cpu_percent,
                    'threshold_warning': 80.0,
                    'threshold_critical': 90.0,
                    'status': 'critical' if cpu_percent > 90 else 'warning' if cpu_percent > 80 else 'healthy',
                    'message': f'CPU usage: {cpu_percent:.1f}%',
                    'details': {
                        'cpu_percent': cpu_percent,
                        'cpu_count': metrics['cpu']['count'],
                        'frequency_mhz': metrics['cpu']['frequency_mhz'],
                        'load_avg_1min': metrics['cpu']['load_avg_1min'],
                        'load_avg_5min': metrics['cpu']['load_avg_5min'],
                        'load_avg_15min': metrics['cpu']['load_avg_15min'],
                        'top_processes': metrics['processes']['top_cpu'],
                        'last_check': timezone.now().isoformat()
                    }
                }
            )
            
            # Update Memory health record
            memory_percent = metrics['memory']['percent']
            SystemHealth.objects.update_or_create(
                component='memory',
                defaults={
                    'value': memory_percent,
                    'threshold_warning': 80.0,
                    'threshold_critical': 90.0,
                    'status': 'critical' if memory_percent > 90 else 'warning' if memory_percent > 80 else 'healthy',
                    'message': f'Memory usage: {memory_percent:.1f}%',
                    'details': {
                        'memory_percent': memory_percent,
                        'total_gb': metrics['memory']['total_gb'],
                        'used_gb': metrics['memory']['used_gb'],
                        'available_gb': metrics['memory']['available_gb'],
                        'cached_gb': metrics['memory']['cached_gb'],
                        'buffers_gb': metrics['memory']['buffers_gb'],
                        'swap_percent': metrics['swap']['percent'],
                        'swap_used_gb': metrics['swap']['used_gb'],
                        'top_processes': metrics['processes']['top_memory'],
                        'last_check': timezone.now().isoformat()
                    }
                }
            )
            
            # Update Disk health record
            disk_percent = metrics['disk']['percent']
            SystemHealth.objects.update_or_create(
                component='disk',
                defaults={
                    'value': disk_percent,
                    'threshold_warning': 85.0,
                    'threshold_critical': 95.0,
                    'status': 'critical' if disk_percent > 95 else 'warning' if disk_percent > 85 else 'healthy',
                    'message': f'Disk usage: {disk_percent:.1f}%',
                    'details': {
                        'disk_percent': disk_percent,
                        'total_gb': metrics['disk']['total_gb'],
                        'used_gb': metrics['disk']['used_gb'],
                        'free_gb': metrics['disk']['free_gb'],
                        'read_bytes': metrics['disk']['read_bytes'],
                        'write_bytes': metrics['disk']['write_bytes'],
                        'read_count': metrics['disk']['read_count'],
                        'write_count': metrics['disk']['write_count'],
                        'last_check': timezone.now().isoformat()
                    }
                }
            )
            
        except Exception as e:
            logger.error(f"Error updating system health records: {e}")
    
    @classmethod
    def get_performance_alerts(cls):
        """Get current performance alerts based on thresholds"""
        try:
            current = cls.get_current_performance()
            if 'error' in current:
                return [{'type': 'error', 'message': f"Performance monitoring error: {current['error']}"}]
            
            alerts = []
            
            # CPU alerts
            cpu_percent = current['cpu']['percent']
            if cpu_percent > 90:
                alerts.append({
                    'type': 'critical',
                    'component': 'cpu',
                    'message': f'Critical CPU usage: {cpu_percent:.1f}%',
                    'value': cpu_percent,
                    'threshold': 90
                })
            elif cpu_percent > 80:
                alerts.append({
                    'type': 'warning',
                    'component': 'cpu',
                    'message': f'High CPU usage: {cpu_percent:.1f}%',
                    'value': cpu_percent,
                    'threshold': 80
                })
            
            # Memory alerts
            memory_percent = current['memory']['percent']
            if memory_percent > 90:
                alerts.append({
                    'type': 'critical',
                    'component': 'memory',
                    'message': f'Critical memory usage: {memory_percent:.1f}%',
                    'value': memory_percent,
                    'threshold': 90
                })
            elif memory_percent > 80:
                alerts.append({
                    'type': 'warning',
                    'component': 'memory',
                    'message': f'High memory usage: {memory_percent:.1f}%',
                    'value': memory_percent,
                    'threshold': 80
                })
            
            # Disk alerts
            disk_percent = current['disk']['percent']
            if disk_percent > 95:
                alerts.append({
                    'type': 'critical',
                    'component': 'disk',
                    'message': f'Critical disk usage: {disk_percent:.1f}%',
                    'value': disk_percent,
                    'threshold': 95
                })
            elif disk_percent > 85:
                alerts.append({
                    'type': 'warning',
                    'component': 'disk',
                    'message': f'High disk usage: {disk_percent:.1f}%',
                    'value': disk_percent,
                    'threshold': 85
                })
            
            # Load average alerts
            load_1min = current['cpu']['load_avg_1min']
            cpu_count = current['cpu']['count']
            if load_1min > cpu_count * 2:
                alerts.append({
                    'type': 'critical',
                    'component': 'load',
                    'message': f'Very high system load: {load_1min:.2f} (CPUs: {cpu_count})',
                    'value': load_1min,
                    'threshold': cpu_count * 2
                })
            elif load_1min > cpu_count * 1.5:
                alerts.append({
                    'type': 'warning',
                    'component': 'load',
                    'message': f'High system load: {load_1min:.2f} (CPUs: {cpu_count})',
                    'value': load_1min,
                    'threshold': cpu_count * 1.5
                })
            
            # Swap usage alerts
            swap_percent = current['swap']['percent']
            if swap_percent > 50:
                alerts.append({
                    'type': 'warning',
                    'component': 'swap',
                    'message': f'High swap usage: {swap_percent:.1f}%',
                    'value': swap_percent,
                    'threshold': 50
                })
            
            return alerts
            
        except Exception as e:
            logger.error(f"Error getting performance alerts: {e}")
            return [{'type': 'error', 'message': f"Error getting performance alerts: {str(e)}"}]
    
    @classmethod
    def get_performance_summary(cls, hours=24):
        """Get performance summary with averages and peaks"""
        try:
            history = cls.get_performance_history(hours)
            if not history:
                return {'error': 'No performance history available'}
            
            # Calculate averages and peaks
            cpu_values = [record['cpu']['percent'] for record in history if 'cpu' in record]
            memory_values = [record['memory']['percent'] for record in history if 'memory' in record]
            disk_values = [record['disk']['percent'] for record in history if 'disk' in record]
            load_values = [record['cpu']['load_avg_1min'] for record in history if 'cpu' in record]
            
            if not cpu_values:
                return {'error': 'No valid performance data found'}
            
            return {
                'time_period_hours': hours,
                'data_points': len(history),
                'cpu': {
                    'average': sum(cpu_values) / len(cpu_values),
                    'peak': max(cpu_values),
                    'minimum': min(cpu_values),
                },
                'memory': {
                    'average': sum(memory_values) / len(memory_values) if memory_values else 0,
                    'peak': max(memory_values) if memory_values else 0,
                    'minimum': min(memory_values) if memory_values else 0,
                },
                'disk': {
                    'average': sum(disk_values) / len(disk_values) if disk_values else 0,
                    'peak': max(disk_values) if disk_values else 0,
                    'minimum': min(disk_values) if disk_values else 0,
                },
                'load': {
                    'average': sum(load_values) / len(load_values) if load_values else 0,
                    'peak': max(load_values) if load_values else 0,
                    'minimum': min(load_values) if load_values else 0,
                },
                'last_updated': timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting performance summary: {e}")
            return {
                'error': str(e),
                'last_updated': timezone.now().isoformat()
            }