import multiprocessing
import os

# Workers: (2 × CPUs) + 1, ou usa variável de ambiente GUNICORN_WORKERS
workers = int(os.getenv("GUNICORN_WORKERS", multiprocessing.cpu_count() * 2 + 1))

# Porta: usa PORT do ambiente (Render/Railway) ou padrão 5000
port = os.getenv("PORT", "5000")
bind = f"0.0.0.0:{port}"

timeout = 120
accesslog = "logs/access.log"
errorlog = "logs/error.log"
loglevel = "info"
