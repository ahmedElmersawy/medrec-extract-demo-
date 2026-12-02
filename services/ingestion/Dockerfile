# AI Document Ingestion Microservice (Feature 0 MVP).
# Build from the REPO ROOT (the service imports the shared `medrec` package):
#   docker build -f services/ingestion/Dockerfile -t medrec-ingestion .
# or: cd services/ingestion && docker compose up --build
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/srv:/srv/services/ingestion

WORKDIR /srv

COPY services/ingestion/requirements.txt services/ingestion/requirements.txt
RUN pip install -r services/ingestion/requirements.txt

COPY medrec/ medrec/
COPY config/ config/
COPY services/ingestion/app/ services/ingestion/app/

# Non-root user; the code is owned by root and read-only for the service user.
RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin svc
USER svc
WORKDIR /srv/services/ingestion

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--no-access-log"]
