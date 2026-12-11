FROM python:3.14-slim-bookworm AS dependencies
WORKDIR /build
COPY requirements-runtime.txt .
RUN python -m venv /opt/venv \
    && /opt/venv/bin/python -m pip install --no-cache-dir -r requirements-runtime.txt

FROM python:3.14-slim-bookworm
WORKDIR /app
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    BAYIT_DB_PATH="/app/data/bayit_mesudar.db"
RUN groupadd --gid 10001 bayit \
    && useradd --uid 10001 --gid bayit --no-create-home --shell /usr/sbin/nologin bayit \
    && install -d -o bayit -g bayit -m 0750 /app/data
COPY --from=dependencies /opt/venv /opt/venv
COPY app/ app/
COPY static/ static/
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=5s --retries=3 \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health/live', timeout=3).close()"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-graceful-shutdown", "15"]
