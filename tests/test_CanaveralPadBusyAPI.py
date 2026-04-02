from unittest.mock import Mock
import pytest
import CanaveralPadBusyAPI


def test_get_pad_block_windows_does_not_handle_http_error_cleanly(monkeypatch):
    fake_response = Mock()
    fake_response.json.side_effect = ValueError("Invalid JSON because request failed")

    monkeypatch.setattr(
        CanaveralPadBusyAPI.requests,
        "get",
        lambda url, params=None: fake_response
    )

    with pytest.raises(ValueError):
        CanaveralPadBusyAPI.get_pad_block_windows()