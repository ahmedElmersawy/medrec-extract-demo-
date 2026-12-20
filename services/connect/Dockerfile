# US record connection (SMART on FHIR patient access). Build from the REPO ROOT (imports the shared `medrec` package):
#   docker build -f services/connect/Dockerfile -t medrec-connect .
# The hospital list is not in the image: build it with tools/build_connect_directory.py and mount it read-only at
# CONNECT_DIRECTORY_PATH (deploy/docker-compose.yml does), so it can be refreshed without a new image.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/srv:/srv/services/connect

WORKDIR /srv
COPY services/connect/requirements.txt services/connect/requirements.txt
RUN pip install -r services/connect/requirements.txt

COPY medrec/ medrec/
COPY services/connect/connect/ services/connect/connect/

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin svc
USER svc
WORKDIR /srv/services/connect
EXPOSE 8006
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8006/health', timeout=4).status == 200 else 1)"
CMD ["uvicorn", "connect.main:app", "--host", "0.0.0.0", "--port", "8006", "--workers", "2"]
