from unittest.mock import Mock
import pytest
import spaceWeatherAPI


def test_fetch_current_kp_fails_when_latest_kp_index_is_none(monkeypatch):
    fake_json = [
        {"kp_index": "2.0"},
        {"kp_index": None}
    ]

    fake_response = Mock()
    fake_response.raise_for_status.return_value = None
    fake_response.json.return_value = fake_json

    monkeypatch.setattr(spaceWeatherAPI.requests, "get", lambda url, timeout=10: fake_response)

    with pytest.raises(TypeError):
        spaceWeatherAPI.fetch_current_kp()