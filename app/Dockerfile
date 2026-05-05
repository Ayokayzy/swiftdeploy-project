FROM python:3.11-slim

WORKDIR /app

# Run as non-root.
RUN addgroup --system appuser && \
    adduser --system --no-create-home --ingroup appuser appuser

# Keep dependency layer cacheable.
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN chown -R appuser:appuser /app

RUN mkdir -p /app/logs && chown -R appuser:appuser /app/logs

USER appuser

ENV MODE=stable \
    APP_VERSION=1.0.0 \
    APP_PORT=3000

EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:3000/healthz')"

# Use shell form so APP_PORT is expanded.
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port $APP_PORT"]