# Feature 1: Visit scribe. Build from the REPO ROOT (imports the shared `medrec` package):
#   docker build -f services/scribe/Dockerfile -t medrec-scribe .
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/srv:/srv/services/scribe

WORKDIR /srv
COPY services/scribe/requirements.txt services/scribe/requirements.txt
RUN pip install -r services/scribe/requirements.txt

COPY medrec/ medrec/
COPY config/ config/
COPY services/scribe/scribe/ services/scribe/scribe/

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin svc
USER svc
WORKDIR /srv/services/scribe
EXPOSE 8003
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8003/health', timeout=4).status == 200 else 1)"
CMD ["uvicorn", "scribe.main:app", "--host", "0.0.0.0", "--port", "8003", "--workers", "2", "--no-access-log"]
