SEED ?= 42
APPROACH ?= all
OCR ?= paddle
VISION ?= claude-sonnet-5-5
RUN ?=
ARGS ?=

UV := uv

.PHONY: setup dataset run eval app test check-keys service service-test service-requirements service-docker

setup:
	$(UV) sync --extra dataset --extra app --extra eval --extra ocr-paddle --extra service
	$(UV) run playwright install chromium
	$(UV) run python -m medrec.cli check-keys

check-keys:
	$(UV) run python -m medrec.cli check-keys

dataset:
	$(UV) run python -m dataset.generate --seed $(SEED)

run:
	$(UV) run python -m medrec.cli run --approach $(APPROACH) --ocr $(OCR) --vision $(VISION) $(ARGS)

eval:
	$(UV) run python -m medrec.cli eval $(if $(RUN),--run $(RUN),--latest)

app:
	$(UV) run streamlit run app/streamlit_app.py

test:
	$(UV) run pytest

# ---- Feature 0: AI Document Ingestion Microservice (services/ingestion) ----
PORT ?= 8000

service:  ## run locally with reload; Swagger UI at http://localhost:$(PORT)/docs
	cd services/ingestion && $(UV) run uvicorn app.main:app --reload --port $(PORT)

service-test:
	$(UV) run pytest services/ingestion/tests

service-requirements:  ## re-pin services/ingestion/requirements*.txt to the versions in uv.lock (Python 3.11 / linux)
	$(UV) export --frozen --no-hashes --all-extras --no-emit-project --format requirements-txt > .lock-constraints.tmp
	cd services/ingestion && $(UV) pip compile requirements.in --python-version 3.11 --python-platform x86_64-manylinux_2_28 -c ../../.lock-constraints.tmp --no-header --no-annotate -q -o requirements.txt
	cd services/ingestion && $(UV) pip compile requirements-dev.in --python-version 3.11 --python-platform x86_64-manylinux_2_28 -c ../../.lock-constraints.tmp --no-header --no-annotate -q -o requirements-dev.txt
	rm -f .lock-constraints.tmp

service-docker:
	cd services/ingestion && docker compose up --build
