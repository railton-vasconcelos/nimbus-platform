FROM python:3.12-slim

# Dependencies for python-magic
RUN apt-get update && apt-get install -y --no-install-recommends libmagic1 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create data directories
RUN mkdir -p /app/data/cache /app/data/uploads /app/data/logs

# Collect static files
RUN SECRET_KEY=build-placeholder DEBUG=True python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["gunicorn", "nimbus.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120", "--access-logfile", "-", "--error-logfile", "-"]
