"""scripts/datasets/fetch_external.py helpers (no network)."""

from __future__ import annotations

import importlib.util
import zipfile

import pytest

from medrec import REPO_ROOT


@pytest.fixture(scope="module")
def fx():
    spec = importlib.util.spec_from_file_location("fetch_external", REPO_ROOT / "scripts" / "datasets" / "fetch_external.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_select_groups(fx):
    ids = lambda spec: {i["id"] for i in fx.select(spec)}  # noqa: E731
    assert ids("core") == {"egypt_labs", "arabic_rx", "clinocr", "clinocr_templates"}
    assert "misraj_dococr" not in ids("core,gap") and "misraj_dococr" in ids("+extras")
    assert ids("+extras") >= ids("core,gap")
    assert ids("clinocr") == {"clinocr"}


def test_user_agent_has_no_personal_detail_by_default(fx, monkeypatch):
    monkeypatch.delenv("DATA_CONTACT_EMAIL", raising=False)
    assert "@" not in fx.user_agent()
    monkeypatch.setenv("DATA_CONTACT_EMAIL", "team@example.org")
    assert "team@example.org" in fx.user_agent()


def test_https_only(fx, tmp_path):
    with pytest.raises(ValueError):
        fx.download("http://example.org/x.pdf", tmp_path / "x.pdf", 10)


def test_safe_extract_blocks_traversal_and_bombs(fx, tmp_path):
    z = tmp_path / "a.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("ok/inner.txt", "fine")
        f.writestr("../escape.txt", "bad")
    with pytest.raises(ValueError, match="unsafe path"):
        fx.safe_extract(z, tmp_path / "out", 10**6)
    z2 = tmp_path / "b.zip"
    with zipfile.ZipFile(z2, "w", compression=zipfile.ZIP_DEFLATED) as f:
        f.writestr("big.txt", "0" * 100_000)
    with pytest.raises(ValueError, match="size cap"):
        fx.safe_extract(z2, tmp_path / "out2", 1000)
    assert [p.name for p in fx.safe_extract(z2, tmp_path / "out3", 10**6)] == ["big.txt"]


def test_manifest_merge_keeps_other_datasets(fx, tmp_path, monkeypatch):
    monkeypatch.setattr(fx, "MANIFEST", tmp_path / "m.csv")
    row = lambda i, p: {k: "" for k in fx.FIELDS} | {"id": i, "path": p}  # noqa: E731
    fx.save_manifest({("a", "x"): row("a", "x"), ("b", "y"): row("b", "y")})
    m = fx.load_manifest()
    m = {k: v for k, v in m.items() if k[0] != "a"} | {("a", "z"): row("a", "z")}  # re-fetch of "a" only
    fx.save_manifest(m)
    assert set(fx.load_manifest()) == {("a", "z"), ("b", "y")}
