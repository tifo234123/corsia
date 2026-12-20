"""Public defaults: no patient data unless asked for, and the model key reaches the provider."""

from __future__ import annotations

from corsia_bff.app import load_store, make_llm
from corsia_bff.settings import Settings


def test_no_data_dir_means_no_patients(monkeypatch):
    monkeypatch.delenv("CORSIA_DATA_DIR", raising=False)
    settings = Settings.from_env()
    assert settings.data_dir is None
    assert Settings().data_dir is None
    assert load_store(None).search("Patient") == []


def test_data_dir_is_used_when_set(monkeypatch, tmp_path):
    monkeypatch.setenv("CORSIA_DATA_DIR", str(tmp_path))
    assert Settings.from_env().data_dir == tmp_path


def test_api_key_is_read_from_env_and_hidden_from_repr(monkeypatch):
    monkeypatch.setenv("CORSIA_LLM_BASE_URL", "https://api.example.test/v1")
    monkeypatch.setenv("CORSIA_LLM_MODEL", "some-model")
    monkeypatch.setenv("CORSIA_LLM_API_KEY", "sk-test-not-real")
    settings = Settings.from_env()
    assert settings.llm_api_key == "sk-test-not-real"
    assert "sk-test-not-real" not in repr(settings)


def test_api_key_is_sent_as_bearer():
    llm = make_llm(Settings(llm_base_url="https://api.example.test/v1", llm_model="m", llm_api_key="k-123"))
    assert llm._client.headers["Authorization"] == "Bearer k-123"  # type: ignore[attr-defined]
