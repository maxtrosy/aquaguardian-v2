FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY alembic.ini .
COPY alembic ./alembic
COPY scripts ./scripts

# The API never needs to write to its own code or run as root.
RUN useradd --no-create-home --shell /usr/sbin/nologin aquaguardian
USER aquaguardian

EXPOSE 8000

# Runs migrations then starts Uvicorn.
# If migrations fail, the server never starts (Render keeps old instance alive).
CMD ["sh", "scripts/start_render.sh"]
