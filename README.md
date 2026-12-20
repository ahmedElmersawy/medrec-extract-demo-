# Medical Records AI: the AI services

The AI part of a consumer app that gathers a patient's medical records (Arabic and English) and helps them
understand and use them. **US first, then Saudi Arabia and the Gulf.** Seven stateless services; the backend owns
storage, users and consent.

> Tested on made-up patients. The doctor review, the regulator's classification and the final test on the held-back
> documents are still to come (see "Before launch").

## Start here

| You are | Read | Then |
|---|---|---|
| **Backend** | [docs/INTEGRATION.md](docs/INTEGRATION.md): calls, headers, flows, deploying | Contracts in [docs/api/](docs/api/); run all seven with [deploy/docker-compose.yml](deploy/docker-compose.yml) |
| **Mobile / web** | [docs/FRONTEND.md](docs/FRONTEND.md): what each screen gets and how to show it | Try every screen on the test page (`/demo`) |
| **AI team** | [services/README.md](services/README.md) and each service's README | [DECISIONS.md](DECISIONS.md) for why things are as they are |

## The seven services

| Layer / feature | Service | Port | In one line |
|---|---|---|---|
| Layer 0 | [ingestion](services/ingestion/README.md) | 8000 | Any medical file, photo, FHIR, Apple Health, health link or e-mail → structured JSON |
| Layer 1 | [translator](services/translator/README.md) | 8001 | Explains results and medicines in plain Arabic or English |
| Layer 1 | [record](services/record/README.md) | 8002 | Many documents → one record: timeline, tests over time, medicine history, FHIR summary |
| Feature 1 | [scribe](services/scribe/README.md) | 8003 | Audio of a doctor visit → structured visit notes |
| Layer 2 / Feature 3 | [brief](services/brief/README.md) | 8004 | One-page visit brief PDF with suggested questions; records request letter |
| Feature 2 | [assistant](services/assistant/README.md) | 8005 | Questions about the record, summary, charts, page search |
| US records | [connect](services/connect/README.md) | 8006 | Connect hospitals and practices (Epic MyChart, Oracle Health, athenahealth…) and import their records |

## Run it

```bash
uv sync --extra service --extra brief            # Python 3.11 tools (https://docs.astral.sh/uv/)
uv run pytest -p no:warnings                     # every test; no keys, no network
make connect-directory                           # the US hospital list for connect (public vendor files)
docker compose -f deploy/docker-compose.yml up --build    # all seven services on 127.0.0.1:8000-8006
```

Each service also runs alone (`make record`, `make brief`, …; see the [Makefile](Makefile)). Settings: each
service's `.env.example`. `APP_ENV=production` refuses to start with a stand-in provider or a missing key (D141).

## Folders

| Folder | What is in it |
|---|---|
| `services/<name>/` | One service each: code, tests, Dockerfile, pinned `requirements.txt`, `.env.example`, README |
| `medrec/` | Shared code: parsing, catalog of test names, consent, identifier masking, text checks, launch checks |
| `docs/` | [Index](docs/README.md): integration, frontend, API contracts, designs and specs per layer |
| `deploy/` | Docker Compose for all seven services |
| `tests/` | Tests across services (launch checks, packaging, contracts) and the evaluation harness |
| `tools/`, `scripts/` | Evaluation, test patients, sample reports, dataset scripts, API contract export |
| `dataset/`, `data/`, `config/` | Made-up and public test documents, answer keys, catalog settings |
| `reports/`, `test_results/` | Research reports, evaluation results and evidence |
| `DECISIONS.md` | Every decision (D1…), with the reason |

Patient data never goes into git: real test files stay local (git-ignored).

## Before launch

Done by the AI team: the seven services, their tests (CI: lint, tests, FHIR validation, image builds), launch
checks, contracts and guides. Still needed: the final test on the held-back documents (owner's go), the doctor
review of the brief, assistant and scribe wording, the regulatory adviser (SFDA classification, FDA intended
use), the lawyer (PDPL transfer basis, request letter), paid model accounts, the app's registration with each EHR vendor (Epic, Oracle Health, athenahealth: free, see
[services/connect](services/connect/README.md)), and the backend and app themselves.
