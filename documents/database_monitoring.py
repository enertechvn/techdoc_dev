"""
Database Performance Monitoring Service
Provides detailed database performance metrics and query analysis
"""

import time
from django.db import connection, connections
from django.conf import settings
from django.utils import timezone
from django.core.cache import cache
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class DatabaseMonitor:
    """Database performance monitoring and analysis"""
    
    @classmethod
    def get_database_stats(cls):
        """Get comprehensive database statistics"""
        stats = {}
        
        # Get stats for each database connection
        for alias in connections:
            db_stats = cls._get_db_connection_stats(alias)
            stats[alias] = db_stats
            
        return stats
    
    @classmethod
    def _get_db_connection_stats(cls, alias='default'):
        """Get statistics for a specific database connection"""
        try:
            connection_obj = connections[alias]
            
            with connection_obj.cursor() as cursor:
                # Basic connection test and timing
                start_time = time.time()
                cursor.execute("SELECT 1")
                cursor.fetchone()
                connection_time = (time.time() - start_time) * 1000
                
                # Database size information
                cursor.execute("""
                    SELECT 
                        pg_size_pretty(pg_database_size(current_database())) as db_size,
                        pg_database_size(current_database()) as db_size_bytes,
                        current_database() as db_name
                """)
                size_info = cursor.fetchone()
                
                # Connection and activity stats
                cursor.execute("""
                    SELECT 
                        count(*) as total_connections,
                        count(*) FILTER (WHERE state = 'active') as active_connections,
                        count(*) FILTER (WHERE state = 'idle') as idle_connections,
                        count(*) FILTER (WHERE state = 'idle in transaction') as idle_in_transaction
                    FROM pg_stat_activity 
                    WHERE datname = current_database()
                """)
                connection_stats = cursor.fetchone()
                
                # Table statistics
                table_stats = []
                index_stats = []
                try:
                    cursor.execute("""
                        SELECT 
                            schemaname,
                            relname as tablename,
                            n_tup_ins as inserts,
                            n_tup_upd as updates,
                            n_tup_del as deletes,
                            n_live_tup as live_tuples,
                            n_dead_tup as dead_tuples,
                            last_vacuum,
                            last_autovacuum,
                            last_analyze,
                            last_autoanalyze
                        FROM pg_stat_user_tables 
                        ORDER BY n_live_tup DESC 
                        LIMIT 10
                    """)
                    table_stats = cursor.fetchall()
                    
                    # Index usage statistics
                    cursor.execute("""
                        SELECT 
                            schemaname,
                            relname as tablename,
                            indexrelname as indexname,
                            idx_tup_read,
                            idx_tup_fetch,
                            idx_scan
                        FROM pg_stat_user_indexes 
                        WHERE idx_scan > 0
                        ORDER BY idx_scan DESC 
                        LIMIT 10
                    """)
                    index_stats = cursor.fetchall()
                except Exception as e:
                    logger.warning(f"Error getting table/index stats: {e}")
                    table_stats = []
                    index_stats = []
                
                # Slow queries (if available)
                slow_queries = cls._get_slow_queries(cursor)
                
                # Lock information
                cursor.execute("""
                    SELECT 
                        mode,
                        count(*) as count
                    FROM pg_locks 
                    WHERE database = (SELECT oid FROM pg_database WHERE datname = current_database())
                    GROUP BY mode
                """)
                lock_stats = cursor.fetchall()
                
                return {
                    'connection_time_ms': connection_time,
                    'database_info': {
                        'name': size_info[2],
                        'size_pretty': size_info[0],
                        'size_bytes': size_info[1]
                    },
                    'connection_stats': {
                        'total_connections': connection_stats[0],
                        'active_connections': connection_stats[1],
                        'idle_connections': connection_stats[2],
                        'idle_in_transaction': connection_stats[3]
                    },
                    'table_stats': [
                        {
                            'schema': row[0],
                            'table': row[1],
                            'inserts': row[2],
                            'updates': row[3],
                            'deletes': row[4],
                            'live_tuples': row[5],
                            'dead_tuples': row[6],
                            'dead_tuples_ratio': round((row[6] / max(row[5], 1)) * 100, 1) if row[5] and row[6] else 0,
                            'last_vacuum': row[7],
                            'last_autovacuum': row[8],
                            'last_analyze': row[9],
                            'last_autoanalyze': row[10]
                        }
                        for row in table_stats
                    ],
                    'index_stats': [
                        {
                            'schema': row[0],
                            'table': row[1],
                            'index': row[2],
                            'tup_read': row[3],
                            'tup_fetch': row[4],
                            'scans': row[5]
                        }
                        for row in index_stats
                    ],
                    'slow_queries': slow_queries,
                    'lock_stats': [
                        {'mode': row[0], 'count': row[1]}
                        for row in lock_stats
                    ],
                    'last_check': timezone.now().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Error getting database stats for {alias}: {e}")
            return {
                'error': str(e),
                'connection_time_ms': 9999,
                'last_check': timezone.now().isoformat()
            }
    
    @classmethod
    def _get_slow_queries(cls, cursor):
        """Get slow query information if pg_stat_statements is available"""
        try:
            # Check if pg_stat_statements extension is available
            cursor.execute("""
                SELECT 1 FROM pg_extension WHERE extname = 'pg_stat_statements'
            """)
            
            if not cursor.fetchone():
                return []
                
            # Get top slow queries
            cursor.execute("""
                SELECT 
                    query,
                    calls,
                    total_exec_time,
                    mean_exec_time,
                    max_exec_time,
                    rows
                FROM pg_stat_statements 
                WHERE query NOT LIKE '%pg_stat_statements%'
                ORDER BY mean_exec_time DESC 
                LIMIT 5
            """)
            
            slow_queries = cursor.fetchall()
            return [
                {
                    'query': row[0][:200] + '...' if len(row[0]) > 200 else row[0],
                    'calls': row[1],
                    'total_time': row[2],
                    'mean_time': row[3],
                    'max_time': row[4],
                    'rows': row[5]
                }
                for row in slow_queries
            ]
            
        except Exception:
            # pg_stat_statements not available or other error
            return []
    
    @classmethod
    def analyze_database_health(cls):
        """Analyze database health and return recommendations"""
        stats = cls.get_database_stats()
        analysis = {}
        
        for alias, db_stats in stats.items():
            if 'error' in db_stats:
                analysis[alias] = {
                    'status': 'critical',
                    'issues': [f"Database connection error: {db_stats['error']}"],
                    'recommendations': ["Check database connection settings", "Verify database server is running"]
                }
                continue
                
            issues = []
            recommendations = []
            
            # Check connection time
            conn_time = db_stats.get('connection_time_ms', 0)
            if conn_time > 1000:
                issues.append(f"High connection time: {conn_time:.2f}ms")
                recommendations.append("Check database server load and network latency")
            elif conn_time > 500:
                issues.append(f"Elevated connection time: {conn_time:.2f}ms")
                recommendations.append("Monitor database performance")
                
            # Check dead tuples
            if 'table_stats' in db_stats:
                for table in db_stats['table_stats']:
                    dead_tuples = table.get('dead_tuples', 0)
                    live_tuples = table.get('live_tuples', 1)
                    
                    if dead_tuples > 0 and (dead_tuples / live_tuples) > 0.1:  # More than 10% dead tuples
                        issues.append(f"High dead tuples in {table['table']}: {dead_tuples}")
                        recommendations.append(f"Consider manual VACUUM on {table['table']} table")
            
            # Check for unused indexes
            if 'index_stats' in db_stats:
                unused_indexes = [idx for idx in db_stats['index_stats'] if idx['scans'] == 0]
                if unused_indexes:
                    issues.append(f"Found {len(unused_indexes)} unused indexes")
                    recommendations.append("Review and consider dropping unused indexes")
            
            # Check locks
            if 'lock_stats' in db_stats:
                total_locks = sum(lock['count'] for lock in db_stats['lock_stats'])
                if total_locks > 100:
                    issues.append(f"High number of locks: {total_locks}")
                    recommendations.append("Monitor for lock contention issues")
            
            # Check active connections
            conn_stats = db_stats.get('connection_stats', {})
            active_conns = conn_stats.get('active_connections', 0)
            idle_in_trans = conn_stats.get('idle_in_transaction', 0)
            
            if idle_in_trans > 5:
                issues.append(f"High idle in transaction connections: {idle_in_trans}")
                recommendations.append("Check for long-running transactions")
                
            # Determine overall status
            if any('critical' in issue.lower() or 'error' in issue.lower() for issue in issues):
                status = 'critical'
            elif len(issues) > 3:
                status = 'warning'
            elif len(issues) > 0:
                status = 'warning'
            else:
                status = 'healthy'
                
            analysis[alias] = {
                'status': status,
                'issues': issues if issues else ['No issues detected'],
                'recommendations': recommendations if recommendations else ['Database is performing well'],
                'connection_time_ms': conn_time,
                'total_tables': len(db_stats.get('table_stats', [])),
                'total_indexes': len(db_stats.get('index_stats', [])),
                'database_size': db_stats.get('database_info', {}).get('size_pretty', 'Unknown')
            }
            
        return analysis
    
    @classmethod
    def get_query_performance(cls, limit=10):
        """Get query performance metrics"""
        try:
            with connection.cursor() as cursor:
                # Enable query logging temporarily if needed
                queries = []
                
                # Check if we can get query stats
                try:
                    cursor.execute("""
                        SELECT 1 FROM pg_extension WHERE extname = 'pg_stat_statements'
                    """)
                    
                    if cursor.fetchone():
                        cursor.execute(f"""
                            SELECT 
                                substring(query, 1, 100) as query_snippet,
                                calls,
                                total_exec_time,
                                mean_exec_time,
                                stddev_exec_time,
                                rows
                            FROM pg_stat_statements 
                            WHERE query NOT LIKE '%pg_stat%'
                            ORDER BY total_exec_time DESC 
                            LIMIT {limit}
                        """)
                        
                        results = cursor.fetchall()
                        queries = [
                            {
                                'query': row[0] + '...' if len(row[0]) >= 100 else row[0],
                                'calls': row[1],
                                'total_time_ms': round(row[2], 2),
                                'avg_time_ms': round(row[3], 2),
                                'stddev_ms': round(row[4], 2) if row[4] else 0,
                                'rows_affected': row[5]
                            }
                            for row in results
                        ]
                
                except Exception:
                    pass  # pg_stat_statements not available
                
                return {
                    'queries': queries,
                    'available': len(queries) > 0,
                    'message': 'Query statistics available' if queries else 'pg_stat_statements extension not available',
                    'last_check': timezone.now().isoformat()
                }
                
        except Exception as e:
            return {
                'queries': [],
                'available': False,
                'message': f'Error retrieving query performance: {str(e)}',
                'last_check': timezone.now().isoformat()
            }
    
    @classmethod
    def get_cache_performance(cls):
        """Get database cache performance metrics"""
        try:
            with connection.cursor() as cursor:
                # Buffer cache hit ratio
                cursor.execute("""
                    SELECT 
                        sum(heap_blks_read) as heap_read,
                        sum(heap_blks_hit)  as heap_hit,
                        sum(heap_blks_hit) / (sum(heap_blks_hit) + sum(heap_blks_read)) as ratio
                    FROM pg_statio_user_tables
                """)
                cache_stats = cursor.fetchone()
                
                # Index cache performance
                cursor.execute("""
                    SELECT 
                        sum(idx_blks_read) as idx_read,
                        sum(idx_blks_hit) as idx_hit,
                        case when sum(idx_blks_hit) + sum(idx_blks_read) = 0 then 0
                             else sum(idx_blks_hit) / (sum(idx_blks_hit) + sum(idx_blks_read))
                        end as idx_ratio
                    FROM pg_statio_user_indexes
                """)
                idx_cache_stats = cursor.fetchone()
                
                heap_hit_ratio = cache_stats[2] if cache_stats[2] else 0
                idx_hit_ratio = idx_cache_stats[2] if idx_cache_stats[2] else 0
                
                return {
                    'heap_cache': {
                        'blocks_read': cache_stats[0] or 0,
                        'blocks_hit': cache_stats[1] or 0,
                        'hit_ratio': round(heap_hit_ratio * 100, 2) if heap_hit_ratio else 0
                    },
                    'index_cache': {
                        'blocks_read': idx_cache_stats[0] or 0,
                        'blocks_hit': idx_cache_stats[1] or 0,
                        'hit_ratio': round(idx_hit_ratio * 100, 2) if idx_hit_ratio else 0
                    },
                    'overall_performance': 'Good' if (heap_hit_ratio > 0.95 and idx_hit_ratio > 0.95) else 
                                         'Fair' if (heap_hit_ratio > 0.90 and idx_hit_ratio > 0.90) else 'Poor',
                    'last_check': timezone.now().isoformat()
                }
                
        except Exception as e:
            return {
                'heap_cache': {'hit_ratio': 0, 'blocks_read': 0, 'blocks_hit': 0},
                'index_cache': {'hit_ratio': 0, 'blocks_read': 0, 'blocks_hit': 0},
                'overall_performance': 'Unknown',
                'error': str(e),
                'last_check': timezone.now().isoformat()
            }