FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN python -m pip install --upgrade pip

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app ./app

# Copy Alembic migrations and config (required for alembic upgrade head)
COPY alembic.ini .
COPY alembic ./alembic

# Copy utility scripts (run_migrations.py, start_render.sh)
COPY scripts ./scripts

EXPOSE 8000

# Runs migrations then starts Uvicorn.
# If migrations fail, the server never starts (Render keeps old instance alive).
CMD ["sh", "scripts/start_render.sh"]
