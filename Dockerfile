FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NAV_SITE_HOST=0.0.0.0 \
    NAV_SITE_PORT=18080 \
    NAV_DB_PATH=/data/nav.db

WORKDIR /app

COPY server.py /app/server.py
COPY static /app/static

RUN mkdir -p /data

VOLUME ["/data"]
EXPOSE 18080

CMD ["python", "server.py"]
