SEED ?= 42
ARGS ?=

UV := uv

.PHONY: setup dataset test check-keys connect connect-test connect-directory record record-test brief brief-test brief-samples scribe scribe-test scribe-audio scribe-eval translator translator-test assistant assistant-test assistant-eval service service-test service-requirements service-docker datasets eval-ingestion try subset report

setup:
	$(UV) sync --extra dataset --extra app --extra eval --extra service --extra datasets
	$(UV) run playwright install chromium
	$(UV) run python -m medrec.cli check-keys

check-keys:
	$(UV) run python -m medrec.cli check-keys

dataset:
	$(UV) run python -m dataset.generate --seed $(SEED)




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

requirements:  ## pin every service's requirements.txt to uv.lock (Python 3.11 / linux); the images install these
	$(MAKE) service-requirements
	$(UV) export --frozen --no-hashes --all-extras --no-emit-project --format requirements-txt > .lock-constraints.tmp
	for s in record scribe brief assistant translator connect; do \
	  (cd services/$$s && $(UV) pip compile requirements.in --python-version 3.11 --python-platform x86_64-manylinux_2_28 -c ../../.lock-constraints.tmp --no-header --no-annotate -q -o requirements.txt) || exit 1; \
	done
	rm -f .lock-constraints.tmp

up:  ## all seven services in Docker on 127.0.0.1:8000-8006 (deploy/docker-compose.yml)
	docker compose -f deploy/docker-compose.yml up --build

contracts:  ## re-write docs/api/*.json after an API change (a test fails when they are out of date)
	$(UV) run python tools/export_openapi.py

service-docker:
	cd services/ingestion && docker compose up --build

# ---- Feature 0 datasets (skips anything that needs missing credentials; never fails on it) ----
DATASETS_FETCH ?= core,gap

datasets:
	$(UV) run python -m dataset.generate --seed $(SEED)
	$(UV) run python scripts/datasets/fetch_external.py --datasets $(DATASETS_FETCH)
	$(UV) run python scripts/datasets/check_text_layer.py $(wildcard data/external/*/raw/*.pdf) data/synthetic/*.pdf --pages --csv reports/text_layer_external.csv
	$(UV) run python scripts/datasets/inspect_truth.py data/external/egypt_labs/raw data/external/clinocr/raw data/external/clinocr_templates/raw
	$(UV) run python scripts/datasets/make_labeling_queue.py --src data/external/egypt_labs/raw
	$(UV) run python scripts/datasets/patient_data_check.py
	$(UV) run python -m dataset.f0.produce
	$(UV) run python scripts/datasets/build_manifest.py

# ---- Feature 0 evaluation (options as variables: make's own --dry-run would not reach the script, D34) ----
DATASETS ?=
LIMIT ?= 20
SPLIT ?= dev
DRY_YES ?=
PROVIDER ?= auto
PROFILE ?=
SUBSET ?=

eval-ingestion:
	$(UV) run python -m medrec.eval.ingestion --limit-per-dataset $(LIMIT) --split $(SPLIT) --provider $(PROVIDER) \
		$(if $(DATASETS),--datasets $(DATASETS),) $(if $(DRY_RUN),--dry-run,) $(if $(YES),--yes,) $(if $(PROFILE),--profile $(PROFILE),) $(if $(SUBSET),--subset,) $(ARGS)

# ---- Try your own files: service (port 8000) + tester page (http://localhost:8080); JSON saved to my_test_results/
try:
	$(UV) run python -m tools.tester.launch

# Stratified ~120-document test subset (dev split only): data/test_subset/
subset:
	$(UV) run python scripts/datasets/build_subset.py

# Charts + dashboard by file type from a run's trace (no RUN = latest run)
RUN ?=
report:
	$(UV) run python -m tools.report $(RUN)

# ---- Layer 1: Patient record & timeline (services/record) ----
record:  ## run locally with reload on port 8002; Swagger UI at http://localhost:8002/docs
	cd services/record && PYTHONPATH=.:../.. $(UV) run uvicorn record.main:app --reload --port 8002

record-test:
	$(UV) run pytest services/record/tests

# ---- US record connection: Epic MyChart, Oracle Health, athenahealth (services/connect) ----
connect:  ## run locally with reload on port 8006; Swagger UI at http://localhost:8006/docs
	cd services/connect && PYTHONPATH=.:../.. $(UV) run uvicorn connect.main:app --reload --port 8006

connect-test:
	$(UV) run pytest services/connect/tests

connect-directory:  ## the hospital list from the vendors' public files -> build/connect_directory.json.gz
	$(UV) run python tools/build_connect_directory.py build/connect_directory.json.gz

# ---- Layer 2: Doctor visit brief (services/brief) ----
brief:  ## run locally with reload on port 8004; Swagger UI at http://localhost:8004/docs
	cd services/brief && PYTHONPATH=. $(UV) run --extra brief uvicorn brief.main:app --reload --port 8004

brief-test:
	$(UV) run --extra brief pytest services/brief/tests

brief-samples:  ## sample PDFs of the made-up test patients -> services/brief/samples (git-ignored)
	$(UV) run --extra brief python services/brief/tools/make_samples.py

# ---- Feature 1: Visit scribe, audio -> JSON (services/scribe) ----
scribe:  ## run locally with reload on port 8003; Swagger UI at http://localhost:8003/docs
	cd services/scribe && PYTHONPATH=.:../.. $(UV) run uvicorn scribe.main:app --reload --port 8003

scribe-test:
	$(UV) run pytest services/scribe/tests

scribe-audio:  ## macOS: made-up test visits -> services/scribe/testset/audio (git-ignored)
	$(UV) run python services/scribe/tools/make_audio.py

scribe-eval:  ## free wiring check; real providers need --yes after the owner's OK
	$(UV) run python services/scribe/tools/eval_scribe.py --mock-truth

# ---- Feature 2: Health Assistant (services/assistant) ----
assistant:  ## run locally with reload on port 8005; Swagger UI at http://localhost:8005/docs
	cd services/assistant && PYTHONPATH=.:../.. $(UV) run uvicorn assistant.main:app --reload --port 8005

assistant-test:
	$(UV) run pytest services/assistant/tests

assistant-eval:  ## evaluation on the made-up patients; mock by default (EVAL_ARGS="--provider gemini --model ...")
	$(UV) run --extra service-gemini python services/assistant/tools/eval_assistant.py $(EVAL_ARGS)

# ---- Plain-Language Report Translator (services/translator; parked, belongs to layer 4) ----
translator:  ## run locally with reload on port 8001; Swagger UI at http://localhost:8001/docs
	cd services/translator && PYTHONPATH=.:../.. $(UV) run uvicorn translator.main:app --reload --port 8001

translator-test:
	$(UV) run pytest services/translator/tests
