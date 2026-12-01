SEED ?= 42
APPROACH ?= all
OCR ?= paddle
VISION ?= claude-sonnet-5-5
RUN ?=
ARGS ?=

UV := uv

.PHONY: setup dataset run eval app test check-keys

setup:
	$(UV) sync --extra dataset --extra app --extra eval --extra ocr-paddle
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
