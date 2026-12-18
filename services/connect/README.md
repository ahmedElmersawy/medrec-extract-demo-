# connect: US record connection (port 8006)

Lets a US patient connect the hospitals and practices that hold their records, as in "Connect your health
records": they search for their hospital, sign in to its patient portal (Epic MyChart, Oracle Health, athenahealth
and others) and choose what to share. Their results, reports, vital signs, allergies, conditions, medicines and
notes then come into the app, and keep coming without a new sign-in.

It uses the US standard every certified EHR must offer patients' apps: **SMART on FHIR patient access** (HL7
SMART App Launch, standalone patient launch, PKCE S256, US Core FHIR R4). One code path serves every vendor; a
vendor is only a client id and a list of its hospitals' servers. Code only, no AI model. Stores nothing: the
backend keeps the tokens and the records.

## Calls (all under `/api/v1/connect`, `X-Internal-API-Key` required)

| Call | What it does | Consent |
|---|---|---|
| `GET /providers?q=&state=&vendor=` | Search hospitals and practices by name, facility or city. `available` is false where the vendor's client id is not set yet. | none (no patient data) |
| `POST /start` | `{provider_id, redirect_uri}` → `authorize_url` to open in the system browser, plus `state` and `code_verifier` for the backend to keep 10 minutes with the patient's session | `store` |
| `POST /token` | `{provider_id, code, code_verifier, redirect_uri}` → `access_token`, `refresh_token`, `expires_in`, `patient` (their id on that server). Check `state` first. | `store` |
| `POST /refresh` | `{provider_id, refresh_token}` → a new access token without a new sign-in | `store` |
| `POST /fetch` | `{provider_id, access_token, patient, since?}` → `documents` (small dated FHIR bundles: one per report, lab results and vital signs per day, one summary of allergies, conditions and medicines), `attachments` (notes and report PDFs to download), `skipped`, `next_since` | `store` |
| `POST /attachment` | `{provider_id, access_token, url, content_type?}` → the file's bytes | `store` |
| `POST /disconnect` | `{provider_id, token}` → revokes the access where the server offers revocation | none |
| `GET /.well-known/jwks.json` | The public half of the signing key, for the vendors (no internal key: public by design) | none |

Errors: `{status, error_code, message, request_id}`. `token_expired` (422): call `/refresh`, then retry.
`authorization_failed` (422): the code or refresh token was refused: the patient connects again.
`provider_unavailable` (503): retry later with backoff. `provider_error` (502): the hospital's server answered
wrongly; show "this hospital's connection is not working right now". `consent_required` (403),
`provider_not_configured` (422), `unknown_provider` (404), `redirect_not_allowed` (400).

## What the backend does (flow G in docs/INTEGRATION.md)

1. **Connect:** `/providers` for the search screen → `/start` → open `authorize_url` in the system browser (an
   in-app web view is refused by some portals) → the portal sends the patient to the app's return address with
   `code` and `state` → check `state` → `/token` → store `refresh_token`, `access_token`, `expires_in`,
   `patient` and `provider_id` encrypted, per patient.
2. **Read:** `/fetch` → send each `documents[i].bundle` to ingestion (`POST /api/v1/ai/ingest-fhir`,
   `Content-Type: application/fhir+json`, `document_id` = `documents[i].document_id`) → store the JSON, replacing
   any document with the same id → for each attachment with `layer0_reads: true`, `/attachment` then ingestion
   as a file; keep the others for the patient to open → `record: build-record` as in flow A.
3. **Keep it up to date:** once a day per connection (a job), `/refresh` if the access token has expired, then
   `/fetch` with `since` = the last `next_since`. Ids are stable, so the overlap replaces, never duplicates.
4. **Disconnect:** `/disconnect`, delete the tokens; the patient chooses whether to keep the imported documents.

## Making it live: what each vendor needs (people, not code)

| Vendor | Reach | Registration | Cost | Notes |
|---|---|---|---|---|
| **Epic** (MyChart) | 783 US health systems on the list (about half of US hospital beds) | Free app on fhir.epic.com: patient-facing, US Core read-only APIs only, confidential client with this service's JWKS, "Ready for production" | Free | Distributed automatically to Epic hospitals in about 48 hours; a hospital can opt out. Sandbox: test patient `fhircamila` / `epicepic1`. |
| **Oracle Health** (Cerner) | 1,326 servers on the list | Oracle Health code Console (free account), accept the API terms; CARIN code of conduct recommended | Free (paid extras optional) | Provisioned to all active Millennium and Soarian patient endpoints. |
| **athenahealth** | Every athenaOne practice (one server for all) | athenahealth Developer Portal, "Certified APIs" (patient access) | Free | The patient picks their practice when signing in. |
| MEDITECH, NextGen, eClinicalWorks (healow), Veradigm | Their customers | One registration each (MEDITECH also per hospital) | Mostly free | Add the client id and the vendor's endpoint list to `tools/build_connect_directory.py`. |
| Insurers, Medicare (Blue Button 2.0), the national network (TEFCA) | Claims; hospitals not on the above | CMS, each insurer, or an aggregator (for example Flexpa) | Aggregator from about $20,000 a year | Plan items R4 and R5; not in this service yet. |

IBM does not make an EHR (its health unit was sold and renamed Merative in 2022), so there is no IBM patient
portal to connect.

**One signing key for all vendors:** make an RSA key (`openssl genpkey -algorithm RSA -pkeyopt
rsa_keygen_bits:3072`), put it in the secret manager as `CONNECT_PRIVATE_KEY_PEM`, and have the backend serve
`/.well-known/jwks.json` from this service at a public address (for example
`https://api.<app>/.well-known/jwks.json`), which is registered with each vendor. A confidential client is what
gets refresh tokens, so records keep coming without a new sign-in.

## The hospital list

`uv run python tools/build_connect_directory.py build/connect_directory.json.gz` reads the vendors' public
endpoint files (Epic's user-access brands bundle, Oracle Health's Millennium and Soarian patient lists) into one
1.2 MB file: 2,109 servers and 92,435 facilities on 18 December 2026. Rebuild it every release (the lists change
weekly) and set `CONNECT_DIRECTORY_PATH`. It is also the allowlist: the service talks only to servers on it.

## Safety

- Tokens, codes, patient ids and record content are never logged or stored; answers carry `Cache-Control: no-store`.
- Only https, only public addresses (DNS checked and pinned), only servers on the list; sign-in and token
  addresses come from the server's own `/.well-known/smart-configuration`; redirects only to the same host.
- PKCE S256 always; a server without it is refused. Return addresses must be on `CONNECT_REDIRECT_URIS`.
- Reads only what the app uses (US Core read scopes: allergies, conditions, medicines, observations, reports,
  documents). The Patient resource (name, address, identifiers) is never returned.
- Production refuses to start without the key, return addresses, hospital list, signing key and a vendor client
  id; the test hospitals (made-up patients) are hidden there.

## Run and test

```bash
make connect            # port 8006, /docs
make connect-test       # offline tests (a fake hospital); no network
```

The team test page has a **Connect a hospital (US)** tab: the SMART test hospital works with no registration
(pick a made-up patient and allow); the Epic and Oracle test hospitals need their sandbox client ids.
