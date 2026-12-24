import pytest

from src.google_auth import GoogleCredentialsError, get_google_client


def test_missing_google_credentials(monkeypatch):
    monkeypatch.delenv("GOOGLE_SERVICE_ACCOUNT_JSON", raising=False)
    monkeypatch.delenv("GOOGLE_SERVICE_ACCOUNT_FILE", raising=False)

    with pytest.raises(GoogleCredentialsError, match="not configured"):
        get_google_client()


def test_malformed_google_json(monkeypatch, tmp_path):
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_JSON", "{not-json")
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_FILE", str(tmp_path / "missing.json"))

    with pytest.raises(GoogleCredentialsError, match="not valid JSON"):
        get_google_client()
