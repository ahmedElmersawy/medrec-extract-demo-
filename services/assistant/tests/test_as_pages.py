"""Page search: chunking, index-pages, embed-query, ranking, and page text in the chat. Every document is made up."""

from __future__ import annotations

import pytest
from as_helpers import KEY, H, Scripted, as_client, body, fact, one, record
from assistant import search
from assistant.embed import GeminiEmbedder, MockEmbedder, build_embedder
from assistant.pages import chunk_page

XRAY = ("CHEST X-RAY, PA VIEW\n\nPatient name: Sara Fictional\n\nFindings: The lungs are clear. No focal "
        "consolidation. Heart size is within normal limits.\n\nImpression: No acute cardiopulmonary abnormality.")
LETTER = ("Dear colleague,\n\nI saw this patient on 3 May 2026 for knee pain after a fall. Knee X-ray showed no "
          "fracture. Plan: physiotherapy twice weekly for 6 weeks and review in clinic.")


def passage(text=XRAY, user="u-1", doc="doc_xray_0503", page=1, **kw) -> dict:
    return {"chunk_id": f"{doc}:p{page}:1", "user_id": user, "document_id": doc, "page": page,
            "date": "2026-05-03", "title": "Chest X-ray report", "text": text, **kw}


# ---------- chunking ----------

def test_short_page_is_one_chunk_and_keeps_its_page():
    out = chunk_page(3, XRAY, 1000)
    assert [(c.page, c.n) for c in out] == [(3, 1)]
    assert "No focal consolidation." in out[0].text and "\n" in out[0].text


def test_long_page_is_cut_at_sentence_ends_within_the_limit():
    text = " ".join(f"Sentence number {i} about the left knee." for i in range(200))
    out = chunk_page(1, text, 300)
    assert len(out) > 10 and all(len(c.text) <= 300 for c in out)
    assert all(c.text.endswith(".") for c in out)
    assert [c.n for c in out] == list(range(1, len(out) + 1))
    # the last sentence of a chunk starts the next one, so a fact cut in two is still found
    assert out[1].text.split("\n")[0] == out[0].text.split("\n")[-1] or out[0].text.split(".")[-2] in out[1].text


def test_a_sentence_longer_than_the_limit_is_cut_at_a_space():
    out = chunk_page(1, "word " * 400, 200)
    assert all(len(c.text) <= 200 for c in out) and all(not c.text.endswith("wor") for c in out)


def test_blank_page_gives_no_chunk():
    assert chunk_page(1, "  \n\n \t") == []


# ---------- embeddings and ranking ----------

def test_mock_embedder_is_deterministic_and_normalised():
    e = MockEmbedder()
    a, b = e.embed(["no fracture of the knee", "no fracture of the knee"], "document")
    assert a == b and len(a) == 256 and abs(sum(x * x for x in a) - 1) < 1e-3


def test_rank_prefers_the_chunk_about_the_question_and_drops_unrelated_ones():
    e = MockEmbedder()
    chunks = [{"text": t, "embedding": v} for t, v in zip([XRAY, LETTER, "Invoice for parking"],
                                                          e.embed([XRAY, LETTER, "Invoice for parking"], "document"),
                                                          strict=True)]
    q = "What did the knee X-ray show about a fracture?"
    hits = search.rank(q, e.embed([q], "query")[0], chunks, min_score=e.min_score)
    assert hits[0].index == 1 and 2 not in [h.index for h in hits]


def test_gemini_embedder_sends_task_types_and_checks_the_answer():
    class Emb:
        def __init__(self, n, dims):
            self.embeddings = [type("E", (), {"values": [3.0, 4.0] + [0.0] * (dims - 2)})() for _ in range(n)]

    class Models:
        def __init__(self):
            self.calls = []

        def embed_content(self, model, contents, config):
            self.calls.append((model, len(contents), config.task_type, config.output_dimensionality))
            return Emb(len(contents), 8)

    client = type("C", (), {"models": Models()})()
    from as_helpers import as_settings

    g = GeminiEmbedder(as_settings(embed_dims=8), "k", client=client)
    vecs = g.embed(["a"] * 150, "document")
    assert len(vecs) == 150 and vecs[0][:2] == [0.6, 0.8]
    assert client.models.calls == [("gemini-embedding-001", 100, "RETRIEVAL_DOCUMENT", 8),
                                   ("gemini-embedding-001", 50, "RETRIEVAL_DOCUMENT", 8)]
    g.embed(["q"], "query")
    assert client.models.calls[-1][2] == "RETRIEVAL_QUERY"
    bad = GeminiEmbedder(as_settings(embed_dims=16), "k", client=client)  # provider returns 8 dims, not 16
    with pytest.raises(ValueError):
        bad.embed(["a"], "query")


def test_missing_gemini_key_falls_back_to_mock():
    from as_helpers import as_settings

    e, fell_back = build_embedder(as_settings(embed_provider="gemini"))
    assert e.name == "mock" and fell_back


# ---------- endpoints ----------

def index_body(**kw):
    return {"user_id": "u-1", "document_id": "doc_xray_0503", "date": "2026-05-03", "title": "Chest X-ray report",
            "pages": [{"page": 1, "text": XRAY}, {"page": 2, "text": LETTER}, {"page": 3, "text": "  "}], **kw}


def test_index_pages_returns_chunks_with_ids_pages_and_vectors_and_stores_nothing(client, caplog):
    r = client.post("/api/v1/ai/rag/index-pages", json=index_body(), headers=H)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["embedding"] == {"provider": "mock", "model": "mock-hash-256", "dims": 256}
    assert [c["chunk_id"] for c in out["chunks"]] == ["doc_xray_0503:p1:1", "doc_xray_0503:p2:1"]
    c = out["chunks"][0]
    assert c["user_id"] == "u-1" and c["page"] == 1 and c["title"] == "Chest X-ray report" and len(c["embedding"]) == 256
    assert "Sara Fictional" in c["text"]  # returned unchanged for the backend; only the embedding input is masked
    assert out["warnings"] == ["empty_pages"]
    logged = caplog.text
    assert "lungs" not in logged and "Sara" not in logged and "n_chunks=2" in logged


def test_embedding_input_is_masked():
    seen = []

    class Spy(MockEmbedder):
        def embed(self, texts, kind):
            seen.extend(texts)
            return super().embed(texts, kind)

    c = as_client(embedder=Spy())
    assert c.post("/api/v1/ai/rag/index-pages", json=index_body(), headers=H).status_code == 200
    assert c.post("/api/v1/ai/rag/embed-query", json={"question": "My ID is 1012345678, X-ray?"},
                  headers=H).status_code == 200
    assert seen and not any("Sara Fictional" in t or "1012345678" in t for t in seen)


def test_a_real_embedding_provider_needs_consent():
    class Real(MockEmbedder):
        name = "gemini"

    c = as_client(embedder=Real())
    r = c.post("/api/v1/ai/rag/index-pages", json=index_body(), headers={"X-Internal-API-Key": KEY})
    assert r.status_code == 403 and r.json()["error_code"] == "ai_consent_required"
    r = c.post("/api/v1/ai/rag/embed-query", json={"question": "x-ray?"},
               headers={"X-Internal-API-Key": KEY, "X-Patient-Consent": "store,ai"})
    assert r.status_code == 403
    assert c.post("/api/v1/ai/rag/embed-query", json={"question": "x-ray?"}, headers=H).status_code == 200


def test_embedding_failure_is_502_and_nothing_is_returned():
    class Broken(MockEmbedder):
        def embed(self, texts, kind):
            raise TimeoutError("boom")

    r = as_client(embedder=Broken()).post("/api/v1/ai/rag/index-pages", json=index_body(), headers=H)
    assert r.status_code == 502 and r.json()["error_code"] == "embedding_failed" and "chunks" not in r.json()


def test_index_pages_validates_ids_and_needs_the_key(client):
    assert client.post("/api/v1/ai/rag/index-pages", json=index_body(), headers={}).status_code == 401
    r = client.post("/api/v1/ai/rag/index-pages", json=index_body(user_id="bad id; drop"), headers=H)
    assert r.status_code == 422 and "drop" not in r.text
    assert client.post("/api/v1/ai/rag/index-pages", json=index_body(pages=[]), headers=H).status_code == 422


def test_health_shows_the_embedder(client):
    h = client.get("/health").json()
    assert h["embedding"]["provider"] == "mock" and h["embedding_fallback_to_mock"] is False


# ---------- page text in the chat ----------

def test_mock_answers_from_a_passage_with_its_page_and_title(client):
    rec = record()
    r = client.post("/api/v1/ai/chat", headers=H, json=body("What did my x-ray say about the lungs?", rec=rec,
                                                            user_id="u-1", passages=[passage()]))
    out = r.json()
    assert out["answer_type"] == "from_record", out
    assert "The lungs are clear." in out["answer"] and out["answer"].endswith("[1]")
    assert out["citations"] == [{"n": 1, "document_id": "doc_xray_0503", "document_type": None, "organization": None,
                                 "date": "2026-05-03", "page": 1, "title": "Chest X-ray report"}]


def test_passages_of_another_patient_are_dropped_before_the_model():
    s = Scripted(lambda ask: {"answer_type": "not_in_record", "sentences": []})
    c = as_client(answerer=s)
    out = c.post("/api/v1/ai/chat", headers=H, json=body("What did my x-ray say?", user_id="u-1", passages=[
        passage(), passage(LETTER, user="u-2", doc="doc_other")])).json()
    assert "passage_dropped" in out["warnings"]
    texts = [f["text"] for f in s.asks[0].facts if f["kind"] == "page_text"]
    assert len(texts) == 1 and "lungs" in texts[0] and not any("knee" in t for t in texts)


def test_passages_without_a_user_id_are_all_dropped():
    s = Scripted(lambda ask: {"answer_type": "not_in_record", "sentences": []})
    out = as_client(answerer=s).post("/api/v1/ai/chat", headers=H, json=body("x-ray?", passages=[passage()])).json()
    assert out["warnings"] == ["passage_dropped"]
    assert not [f for f in s.asks[0].facts if f["kind"] == "page_text"]


def test_passage_text_is_masked_before_the_model():
    s = Scripted(lambda ask: {"answer_type": "not_in_record", "sentences": []})
    as_client(answerer=s).post("/api/v1/ai/chat", headers=H, json=body("x-ray?", user_id="u-1", passages=[passage()]))
    f = fact(s.asks[0], "page_text")
    assert "Sara Fictional" not in f["text"] and "lungs are clear" in f["text"]


def test_a_quoted_judgement_word_from_the_page_passes_but_an_invented_one_does_not():
    def good(ask):
        return one("The X-ray report of 2026-05-03 says: Heart size is within normal limits.",
                   fact(ask, "page_text")["id"])

    def bad(ask):
        return one("The X-ray report of 2026-05-03 shows a good result.", fact(ask, "page_text")["id"])

    for make, kind in ((good, "from_record"), (bad, "unavailable")):
        out = as_client(answerer=Scripted(make)).post("/api/v1/ai/chat", headers=H, json=body(
            "What did the x-ray say about my heart?", user_id="u-1", passages=[passage()])).json()
        assert out["answer_type"] == kind, out


def test_a_number_not_on_the_page_is_never_shown():
    def make(ask):
        return one("The letter says physiotherapy for 8 weeks.", fact(ask, "page_text")["id"])

    out = as_client(answerer=Scripted(make)).post("/api/v1/ai/chat", headers=H, json=body(
        "How long is my physiotherapy?", user_id="u-1", passages=[passage(LETTER, doc="doc_letter")])).json()
    assert "8 weeks" not in str(out) and "value_corrected" in out["warnings"]
    assert out["blocks"] == [{"kind": "unconfirmed", "text": "Medora couldn't confirm this value — open the document.",
                              "results": [], "citations": [1]}]
    assert out["citations"][0]["document_id"] == "doc_letter"


def test_urgent_still_wins_with_passages(client):
    out = client.post("/api/v1/ai/chat", headers=H, json=body("I have chest pain, what did my x-ray say?",
                                                              user_id="u-1", passages=[passage()])).json()
    assert out["answer_type"] == "urgent"


def test_too_many_passages_is_a_validation_error(client):
    r = client.post("/api/v1/ai/chat", headers=H, json=body("x-ray?", user_id="u-1", passages=[passage()] * 9))
    assert r.status_code == 422
