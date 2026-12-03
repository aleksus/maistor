FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir "gunicorn>=23,<24"

COPY --chown=10001:10001 . .

RUN mkdir -p /app/staticfiles /app/media \
    && chown -R 10001:10001 /app

USER 10001:10001

EXPOSE 8000

CMD ["gunicorn", "maistor.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "1", "--timeout", "60"]
