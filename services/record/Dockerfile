# Layer 1: Patient record & timeline. Build from the REPO ROOT (imports the shared `medrec` package):
#   docker build -f services/record/Dockerfile -t medrec-record .
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/srv:/srv/services/record

WORKDIR /srv
COPY services/record/requirements.txt services/record/requirements.txt
RUN pip install -r services/record/requirements.txt

COPY medrec/ medrec/
COPY config/ config/
COPY services/record/record/ services/record/record/

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin svc
USER svc
WORKDIR /srv/services/record
EXPOSE 8002
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8002/health', timeout=4).status == 200 else 1)"
CMD ["uvicorn", "record.main:app", "--host", "0.0.0.0", "--port", "8002", "--workers", "2"]
