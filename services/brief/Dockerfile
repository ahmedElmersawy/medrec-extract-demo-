# Layer 2: Doctor visit brief. Build from the REPO ROOT:
#   docker build -f services/brief/Dockerfile -t medrec-brief .
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/srv/services/brief:/srv

# DejaVu Sans has Latin and Arabic letters (incl. presentation forms): the PDF needs both.
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY services/brief/requirements.txt services/brief/requirements.txt
RUN pip install -r services/brief/requirements.txt

COPY services/brief/brief/ services/brief/brief/
# Only the identifier masking, consent rules and text checks of the shared package (standard library only).
COPY medrec/__init__.py medrec/deid.py medrec/consent.py medrec/region.py medrec/textcheck.py medrec/parsing.py medrec/launch.py medrec/

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin svc
USER svc
WORKDIR /srv/services/brief
EXPOSE 8004
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8004/health', timeout=4).status == 200 else 1)"
CMD ["uvicorn", "brief.main:app", "--host", "0.0.0.0", "--port", "8004", "--workers", "2"]
