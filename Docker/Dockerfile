FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
ENV HF_HOME=/app/models

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8001
# Use gunicorn with preload to share embeddings across workers
# Preload loads the embedding model once in master, then forks workers
# This reduces memory from 8x to ~1.2x the model size
CMD ["gunicorn", "app.main:app", "-c", "gunicorn_conf.py"]

