# Base image
FROM python:3.14-slim-trixie

# Python environment
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Working directory
WORKDIR /app

# System dependencies
RUN apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt

# Application user
RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid appuser \
        --create-home --shell /usr/sbin/nologin appuser

# Application source code
COPY . .

# Writable application directories
RUN mkdir -p /app/staticfiles /app/media /app/runtime \
    && chown -R appuser:appuser \
        /app/staticfiles /app/media /app/runtime

# Run application as non-root user
USER appuser

# Collect static files using build-only settings
RUN --network=none \
    DJANGO_ENV=development \
    DJANGO_SECRET_KEY=build-only-placeholder \
    DJANGO_DEBUG=False \
    EMAIL_MODE=console \
    USE_CLOUDINARY=False \
    PUBLIC_BASE_URL=http://localhost \
    python manage.py collectstatic --noinput

# Application port
EXPOSE 8000

# Default application command
CMD ["gunicorn", "--config", "gunicorn.conf.py", "Control_measurements.wsgi:application"]