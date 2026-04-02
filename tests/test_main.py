from datetime import datetime, UTC
import main


def test_calculate_launch_windows_should_not_allow_unknown_space_weather(monkeypatch):
    monkeypatch.setattr(main, "fetch_kp_forecast", lambda: {})
    monkeypatch.setattr(main, "fetch_27day_outlook", lambda: {})

    # Integration bug: UNKNOWN is currently treated like GO
    monkeypatch.setattr(main, "evaluate_days", lambda a, b: [
        {"date": "2026-04-01", "status": "UNKNOWN"}
    ])

    monkeypatch.setattr(main, "get_weather_go_days", lambda: {
        "2026-04-01": "GO"
    })

    monkeypatch.setattr(main, "get_pad_block_windows", lambda: [])

    class FakeISSPassAPI:
        def __init__(self, api_key):
            self.api_key = api_key

        def get_candidate_passes(self):
            return [
                {
                    "start_time_utc": datetime(2026, 4, 1, 12, 0, tzinfo=UTC),
                    "max_elevation": 55
                }
            ]

    monkeypatch.setattr(main, "ISSPassAPI", FakeISSPassAPI)

    result = main.calculate_launch_windows("fake_key")

    # Expected behavior:
    # A launch should NOT be approved if space weather is UNKNOWN.
    assert result == []