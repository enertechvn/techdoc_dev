import multiprocessing

bind = "127.0.0.1:8003"
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "sync"
worker_connections = 1000
max_requests = 1000
max_requests_jitter = 100
timeout = 30
keepalive = 2
preload_app = True
user = "ubuntu"
group = "ubuntu"
tmp_upload_dir = None
errorlog = "/var/www/techdoc_dev2/logs/gunicorn_error.log"
accesslog = "/var/www/techdoc_dev2/logs/gunicorn_access.log"
loglevel = "info"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s"'