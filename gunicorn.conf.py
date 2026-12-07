# Server socket
bind = "0.0.0.0:8000"

# Worker processes
workers = 2
worker_class = "gthread"
threads = 2

# Timeouts
timeout = 30
graceful_timeout = 30

# Logging
accesslog = "-"
errorlog = "-"
loglevel = "info"

access_log_format = (
    '%(h)s %(t)s "%(m)s %(U)s %(H)s" '
    '%(s)s %(b)s %(L)s'
)