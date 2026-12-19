"""Configure pytest for all tests."""

from unittest.mock import patch

import pytest

from .const import MOCK_TV_GUIDE


@pytest.fixture()
def bypass_integration_setup():
    """Fixture to replace 'async_setup_entry' with a mock."""
    with (
        patch("custom_components.xmltv_epg.async_setup_entry", return_value=True),
        patch(
            "custom_components.xmltv_epg.async_unload_entry", return_value=True
        ) as mock,
    ):
        yield mock


@pytest.fixture()
def mock_xmltv_client_get_data(request):
    """Fixture to replace 'XMLTVClient.async_get_data' method with a mock."""
    return_value = getattr(request, "param", MOCK_TV_GUIDE)

    with patch(
        "custom_components.xmltv_epg.api.XMLTVClient.async_get_data",
        return_value=return_value,
    ) as mock:
        yield mock
