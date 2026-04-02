from datetime import UTC, datetime
from unittest.mock import Mock
import pytest
from ISSPassAPI import ISSPassAPI


def test_get_candidate_passes_returns_formatted_passes(monkeypatch):
    fake_json = {
        "passes": [
            {
                "startUTC": 1712000000,
                "maxUTC": 1712000300,
                "endUTC": 1712000600,
                "maxEl": 52
            }
        ]
    }

    fake_response = Mock()
    fake_response.raise_for_status.return_value = None
    fake_response.json.return_value = fake_json

    monkeypatch.setattr("ISSPassAPI.requests.get", lambda url, timeout=20: fake_response)

    api = ISSPassAPI("fake_key")
    result = api.get_candidate_passes()

    assert len(result) == 1
    assert result[0]["max_elevation"] == 52
    assert result[0]["duration_seconds"] == 600
    assert isinstance(result[0]["start_time_utc"], datetime)
    assert result[0]["start_time_utc"].tzinfo == UTC


def test_get_candidate_passes_raises_on_api_error(monkeypatch):
    fake_json = {"error": "Invalid API key"}

    fake_response = Mock()
    fake_response.raise_for_status.return_value = None
    fake_response.json.return_value = fake_json

    monkeypatch.setattr("ISSPassAPI.requests.get", lambda url, timeout=20: fake_response)

    api = ISSPassAPI("bad_key")

    with pytest.raises(ValueError, match="N2YO API error"):
        api.get_candidate_passes()


def test_get_candidate_passes_returns_empty_list_when_no_passes(monkeypatch):
    fake_json = {"passes": []}

    fake_response = Mock()
    fake_response.raise_for_status.return_value = None
    fake_response.json.return_value = fake_json

    monkeypatch.setattr("ISSPassAPI.requests.get", lambda url, timeout=20: fake_response)

    api = ISSPassAPI("fake_key")
    result = api.get_candidate_passes()

    assert result == []


def test_get_candidate_passes_uses_correct_api_key_url(monkeypatch):
    captured = {}

    def fake_get(url, timeout=20):
        captured["url"] = url
        fake_response = Mock()
        fake_response.raise_for_status.return_value = None
        fake_response.json.return_value = {"passes": []}
        return fake_response

    monkeypatch.setattr("ISSPassAPI.requests.get", fake_get)

    api = ISSPassAPI("TESTKEY")
    api.get_candidate_passes()

    assert "?apiKey=TESTKEY" in captured["url"]