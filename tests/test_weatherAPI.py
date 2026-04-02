import json
import io
import pytest
import weatherAPI


class MockURLResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return io.StringIO(json.dumps(self.payload))

    def __exit__(self, exc_type, exc_val, exc_tb):
        return False


def test_get_weather_go_days_fails_when_conditions_is_none(monkeypatch):
    fake_payload = {
        "days": [
            {
                "datetime": "2026-04-01",
                "windspeed": 10,
                "windgust": 15,
                "precip": 0.0,
                "visibility": 10,
                "cloudcover": 20,
                "conditions": None
            }
        ]
    }

    monkeypatch.setattr(weatherAPI.os, "getenv", lambda key: "fake_key")
    monkeypatch.setattr(
        weatherAPI.urllib.request,
        "urlopen",
        lambda url: MockURLResponse(fake_payload)
    )

    with pytest.raises(AttributeError):
        weatherAPI.get_weather_go_days()