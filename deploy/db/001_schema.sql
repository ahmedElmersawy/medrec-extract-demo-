-- Medora backend: the starting database schema (PostgreSQL 16+ with pgvector).
-- Made from the app's data model (medora-app src/store.tsx) and docs/INTEGRATION.md. A starting point for the
-- backend team, not a finished design: change it freely, through migrations, once the backend stack is chosen.
--
-- Rules it follows:
--   * One deployment per legal area (REGION SA, AE or US): never two areas' patients in one database.
--   * user_id on every row, and row-level security on every table, so one user can never read another's rows.
--   * Files (pages, audio, PDFs, share packets) live in object storage; the database keeps only their keys.
--   * Consents and the audit log are append-only. The audit log holds ids and actions, never health content.
--   * Values the patient typed are kept apart from values read from a document (added_by / by).
--   * Deleting a user deletes everything of theirs (ON DELETE CASCADE), after the files are removed.

CREATE EXTENSION IF NOT EXISTS vector;

-- ------------------------------------------------------------------------------------------- accounts
CREATE TABLE users (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  region           text NOT NULL CHECK (region IN ('SA', 'AE', 'US')),
  email            text UNIQUE,
  phone            text UNIQUE,
  ui_lang          text NOT NULL DEFAULT 'en' CHECK (ui_lang IN ('en', 'ar')),
  notify           jsonb NOT NULL DEFAULT '{"results": true, "visits": true, "reminders": true}',
  created_at       timestamptz NOT NULL DEFAULT now(),
  deletion_due_at  timestamptz,                 -- the person asked to delete the account; the job runs at this time
  CHECK (email IS NOT NULL OR phone IS NOT NULL)
);

CREATE TABLE devices (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id      uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  name         text NOT NULL,                   -- "iPhone 15", shown in Settings so the person can sign it out
  push_token   text,
  created_at   timestamptz NOT NULL DEFAULT now(),
  last_seen_at timestamptz
);

-- The person and each family member they manage (self, daughter, father...).
CREATE TABLE people (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  relation    text NOT NULL CHECK (relation IN ('self', 'daughter', 'son', 'father', 'mother', 'spouse', 'other')),
  name        jsonb NOT NULL,                   -- {"en": "...", "ar": "..."}
  short_name  jsonb NOT NULL,
  born        date,
  photo_key   text,                             -- object storage key
  blood_type  text,                             -- typed by the person; the packet says so
  emergency   jsonb,                            -- {"name", "phone"}
  er          jsonb,                            -- emergency-room details typed by the person: implants, surgeries,
                                                -- pregnant, baseline, language, insurance, doctor, decider, wishes_doc
  -- Who agreed to keep this person's record: themselves (adult) or a guardian (child). NULL for 'self'.
  agreement   jsonb,                            -- {"by": "self" | "guardian", "at": "..."}
  created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX people_one_self ON people (user_id) WHERE relation = 'self';

-- Append-only: a change of mind is a new row. The newest row per (person, key) is the current answer.
CREATE TABLE consents (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id    uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  person_id  uuid REFERENCES people ON DELETE CASCADE,
  key        text NOT NULL CHECK (key IN ('storage', 'ai', 'abroad', 'recording', 'family', 'family-withdrawn')),
  is_on      boolean NOT NULL,
  text       text NOT NULL,                     -- the exact words the person saw
  version    text NOT NULL,                     -- e.g. 2026-12-22
  lang       text NOT NULL CHECK (lang IN ('en', 'ar')),
  at         timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX consents_current ON consents (user_id, person_id, key, at DESC);

-- ------------------------------------------------------------------------------------------- documents
CREATE TABLE documents (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  person_id   uuid NOT NULL REFERENCES people ON DELETE CASCADE,
  kind        text NOT NULL CHECK (kind IN ('lab', 'prescription', 'visit', 'discharge', 'imaging', 'ecg', 'other')),
  title       jsonb NOT NULL,
  source      jsonb NOT NULL,                   -- lab, clinic or doctor, as printed
  doc_date    date NOT NULL,                    -- the date on the paper, not the upload date
  pages       int NOT NULL CHECK (pages > 0),
  origin      text NOT NULL CHECK (origin IN ('upload', 'camera', 'share', 'email', 'whatsapp', 'link', 'hospital', 'fhir')),
  file_key    text,                             -- object storage key of the original (pages or PDF)
  sha256      text,                             -- to spot the same file added twice
  extraction  jsonb,                            -- ingestion service output (document JSON v2), as returned
  provenance  jsonb,                            -- D122: provided_by, channel, received_at...
  checked_at  timestamptz,                      -- the person checked the values read from it
  added_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX documents_by_person ON documents (person_id, doc_date DESC);
CREATE UNIQUE INDEX documents_no_twins ON documents (person_id, sha256) WHERE sha256 IS NOT NULL;

-- One value read from a document, and what the person did with it on the check screen.
CREATE TABLE document_values (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id      uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  document_id  uuid NOT NULL REFERENCES documents ON DELETE CASCADE,
  kind         text NOT NULL CHECK (kind IN ('lab', 'med', 'allergy', 'condition')),
  label        text NOT NULL,
  value        text NOT NULL,
  unit         text,
  range        text,
  flag         text,                            -- the flag printed on the paper, word for word
  page         int NOT NULL,
  box          real[4],                         -- where on the page, for "show me on the paper"
  status       text NOT NULL CHECK (status IN ('pending', 'ok', 'fixed', 'removed')),
  original     text                             -- what was read, when the person fixed it
);

-- Long work, run by workers from the queue. The app polls or gets a push when the stage changes.
CREATE TABLE jobs (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id      uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  person_id    uuid REFERENCES people ON DELETE CASCADE,
  type         text NOT NULL CHECK (type IN ('ingest', 'scribe', 'index', 'record', 'connect-fetch', 'export', 'delete')),
  document_id  uuid REFERENCES documents ON DELETE CASCADE,
  stage        text NOT NULL CHECK (stage IN ('waiting', 'sending', 'reading', 'check', 'done', 'failed')),
  progress     real NOT NULL DEFAULT 0,
  error_code   text,                            -- the service's error_code, or offline / needs-abroad...
  attempts     int NOT NULL DEFAULT 0,
  created_at   timestamptz NOT NULL DEFAULT now(),
  updated_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX jobs_open ON jobs (stage, updated_at) WHERE stage NOT IN ('done', 'failed');

-- ------------------------------------------------------------------------------------------- the record
-- record service output, rebuilt (not patched) after every document change.
CREATE TABLE records (
  person_id  uuid PRIMARY KEY REFERENCES people ON DELETE CASCADE,
  user_id    uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  data       jsonb NOT NULL,
  built_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE medications (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  person_id   uuid NOT NULL REFERENCES people ON DELETE CASCADE,
  name        text NOT NULL,
  dose        jsonb NOT NULL,                   -- {"en", "ar"} or the printed text
  printed     text,
  document_id uuid REFERENCES documents ON DELETE SET NULL,
  added_by    text NOT NULL CHECK (added_by IN ('document', 'patient')),
  prescriber  jsonb,
  started     date,
  supply      jsonb,                            -- {"days", "start"}
  stopped_at  date,
  history     jsonb NOT NULL DEFAULT '[]'
);

CREATE TABLE allergies (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  person_id   uuid NOT NULL REFERENCES people ON DELETE CASCADE,
  name        jsonb NOT NULL,
  reaction    jsonb,
  document_id uuid REFERENCES documents ON DELETE SET NULL,
  added_by    text NOT NULL CHECK (added_by IN ('document', 'patient'))
);

CREATE TABLE conditions (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  person_id   uuid NOT NULL REFERENCES people ON DELETE CASCADE,
  name        jsonb NOT NULL,
  document_id uuid REFERENCES documents ON DELETE SET NULL,
  added_by    text NOT NULL CHECK (added_by IN ('document', 'patient'))
);

CREATE TABLE appointments (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  person_id  uuid NOT NULL REFERENCES people ON DELETE CASCADE,
  doctor     jsonb NOT NULL,
  place      text,
  on_date    date NOT NULL,
  at_time    time,
  reminder   boolean NOT NULL DEFAULT true
);

-- ------------------------------------------------------------------------------------------- visits (scribe)
CREATE TABLE visits (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id      uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  person_id    uuid NOT NULL REFERENCES people ON DELETE CASCADE,
  doctor       jsonb NOT NULL,
  visit_date   date NOT NULL,
  seconds      int NOT NULL DEFAULT 0,
  audio_key    text,                            -- object storage; deleted when the person says so
  audio_state  text NOT NULL CHECK (audio_state IN ('kept', 'deleted', 'none')),
  consent      jsonb,                           -- the words agreed before recording: {"text", "version", "at", "lang"}
  typed        boolean NOT NULL DEFAULT false,  -- typed notes, no recording
  status       text NOT NULL CHECK (status IN ('preparing', 'failed', 'check', 'saved')),
  fail_reason  text CHECK (fail_reason IN ('code', 'offline', 'consent', 'audio', 'busy', 'server')),
  sections     jsonb NOT NULL DEFAULT '[]',     -- reason, said, meds, tests, next: lines with times and check state
  created_at   timestamptz NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------------------------------------- Medical Share & Packet
CREATE TABLE briefs (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id       uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  person_id     uuid NOT NULL REFERENCES people ON DELETE CASCADE,
  type          text NOT NULL CHECK (type IN ('brief', 'packet')),
  lang          text NOT NULL CHECK (lang IN ('en', 'ar', 'both')),
  days          int NOT NULL CHECK (days IN (0, 30, 90, 365)),  -- 0 = all dates, or the person's own dates below
  date_from     date,
  date_to       date,
  appointment_id uuid REFERENCES appointments ON DELETE SET NULL,
  include       jsonb NOT NULL,                 -- {"allergies", "meds", "labs", "visits"}
  questions     jsonb NOT NULL DEFAULT '[]',
  note          text NOT NULL DEFAULT '',
  document_ids  uuid[] NOT NULL DEFAULT '{}',   -- packet: the documents attached, frozen when made
  last_ecg      boolean NOT NULL DEFAULT false,
  discharge     boolean NOT NULL DEFAULT false,
  pdf_key       text,                           -- the final PDF from the brief service
  checked_at    timestamptz,                    -- nothing can be shared before this is set
  created_at    timestamptz NOT NULL DEFAULT now(),
  CHECK ((date_from IS NULL) = (date_to IS NULL) AND (date_from IS NULL OR date_from <= date_to))
);

-- A link for a doctor or hospital. The packet is encrypted on the phone: the key is in the link's # part and the
-- access code, which never reach the server. The server keeps only the ciphertext (in object storage).
CREATE TABLE share_tokens (
  id                   text PRIMARY KEY,        -- random, 96 bits or more, URL-safe
  user_id              uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  person_id            uuid NOT NULL REFERENCES people ON DELETE CASCADE,
  brief_id             uuid REFERENCES briefs ON DELETE SET NULL,
  packet_type          text NOT NULL CHECK (packet_type IN ('brief', 'full_packet')),
  included_record_ids  uuid[] NOT NULL DEFAULT '{}',
  ciphertext_key       text,                    -- object storage key; removed on revoke, expiry or first open of 'once'
  size_bytes           bigint NOT NULL CHECK (size_bytes <= 41943040),
  expiry               text NOT NULL CHECK (expiry IN ('24h', '7d', 'once', 'manual')),
  expires_at           timestamptz NOT NULL,    -- 24h, 7 days, once (7 days), manual (90 days at most)
  revoked_at           timestamptz,
  used_up_at           timestamptz,
  view_count           int NOT NULL DEFAULT 0,
  created_at           timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX share_tokens_to_sweep ON share_tokens (expires_at) WHERE ciphertext_key IS NOT NULL;

-- Each opening, shown to the patient ("Opened 2 times"). Append-only.
CREATE TABLE share_opens (
  id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id   uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  token_id  text NOT NULL REFERENCES share_tokens ON DELETE CASCADE,
  at        timestamptz NOT NULL DEFAULT now(),
  device    text NOT NULL                       -- coarse: "Chrome on Windows"; no IP address kept
);

-- ------------------------------------------------------------------------------------------- assistant
CREATE TABLE chats (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  person_id  uuid NOT NULL REFERENCES people ON DELETE CASCADE,
  question   text NOT NULL,
  answer     jsonb,                             -- parts with sources (document, page)
  status     text NOT NULL CHECK (status IN ('loading', 'done', 'failed', 'offline', 'no-ai')),
  at         timestamptz NOT NULL DEFAULT now()
);

-- Page search (assistant rag/index-pages). 768 numbers per page piece: ASSISTANT_EMBED_DIMS in the service.
-- A search must always filter on person_id first.
CREATE TABLE page_vectors (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id      uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  person_id    uuid NOT NULL REFERENCES people ON DELETE CASCADE,
  document_id  uuid NOT NULL REFERENCES documents ON DELETE CASCADE,
  page         int NOT NULL,
  chunk        int NOT NULL,
  text         text NOT NULL,
  model        text NOT NULL,                   -- the embedding model; re-index when it changes
  embedding    vector(768) NOT NULL
);
CREATE INDEX page_vectors_person ON page_vectors (person_id);
CREATE INDEX page_vectors_hnsw ON page_vectors USING hnsw (embedding vector_cosine_ops);

-- ------------------------------------------------------------------------------------------- US hospital connections
CREATE TABLE connections (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id         uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  person_id       uuid NOT NULL REFERENCES people ON DELETE CASCADE,
  provider_id     text NOT NULL,                -- from connect GET /providers
  fhir_patient    text NOT NULL,
  tokens          bytea NOT NULL,               -- refresh and access tokens, encrypted with a key from the KMS
  access_expires  timestamptz,
  next_since      timestamptz,
  status          text NOT NULL CHECK (status IN ('ok', 'sign-in-again', 'disconnected')),
  created_at      timestamptz NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------------------------------------- notices and audit
CREATE TABLE notifications (
  id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id  uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  at       timestamptz NOT NULL DEFAULT now(),
  title    jsonb NOT NULL,
  body     jsonb NOT NULL,
  go       text,                                -- the screen to open
  read     boolean NOT NULL DEFAULT false
);

-- Who did what to which object, for the person's "activity" page and for incidents. Never health content.
CREATE TABLE audit_log (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id      uuid REFERENCES users ON DELETE CASCADE,
  actor        text NOT NULL CHECK (actor IN ('user', 'system', 'support', 'share-viewer')),
  action       text NOT NULL,                   -- e.g. document.add, share.create, share.open, share.revoke, export
  object_type  text NOT NULL,
  object_id    text,
  request_id   text,
  at           timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX audit_by_user ON audit_log (user_id, at DESC);

-- Append-only tables: no updates or deletes except through the user's own deletion (CASCADE).
CREATE FUNCTION refuse_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION '% is append-only', TG_TABLE_NAME;
END $$;
CREATE TRIGGER consents_append_only BEFORE UPDATE ON consents FOR EACH ROW EXECUTE FUNCTION refuse_change();
CREATE TRIGGER share_opens_append_only BEFORE UPDATE ON share_opens FOR EACH ROW EXECUTE FUNCTION refuse_change();
CREATE TRIGGER audit_append_only BEFORE UPDATE ON audit_log FOR EACH ROW EXECUTE FUNCTION refuse_change();

-- ------------------------------------------------------------------------------------------- row-level security
-- The backend sets the signed-in user on each transaction:  SET LOCAL app.user_id = '<uuid>';
-- Its database role must not own the tables and must not have BYPASSRLS. Workers that act for many users use a
-- separate role, and still set app.user_id per job.
DO $$
DECLARE t text;
BEGIN
  FOR t IN SELECT unnest(ARRAY['devices', 'people', 'consents', 'documents', 'document_values', 'jobs', 'records',
    'medications', 'allergies', 'conditions', 'appointments', 'visits', 'briefs', 'share_tokens', 'share_opens',
    'chats', 'page_vectors', 'connections', 'notifications', 'audit_log'])
  LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY own_rows ON %I USING (user_id = NULLIF(current_setting(''app.user_id'', true), '''')::uuid) '
                   'WITH CHECK (user_id = NULLIF(current_setting(''app.user_id'', true), '''')::uuid)', t);
  END LOOP;
END $$;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_row ON users USING (id = NULLIF(current_setting('app.user_id', true), '')::uuid)
  WITH CHECK (id = NULLIF(current_setting('app.user_id', true), '')::uuid);
