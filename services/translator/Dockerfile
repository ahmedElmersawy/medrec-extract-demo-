# Layer 1: Plain-Language Report Translator. Build from the REPO ROOT (imports the shared `medrec` package):
#   docker build -f services/translator/Dockerfile -t medrec-translator .
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/srv:/srv/services/translator

WORKDIR /srv
COPY services/translator/requirements.txt services/translator/requirements.txt
RUN pip install -r services/translator/requirements.txt

COPY medrec/ medrec/
COPY config/ config/
COPY services/translator/translator/ services/translator/translator/

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin svc
USER svc
WORKDIR /srv/services/translator
EXPOSE 8001
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8001/health', timeout=4).status == 200 else 1)"
CMD ["uvicorn", "translator.main:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "2"]
