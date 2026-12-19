"""Test xmltv_epg setup process."""

from datetime import date, timedelta
from unittest.mock import PropertyMock, patch

import pytest
from homeassistant.const import CONF_HOST
from homeassistant.helpers import device_registry, entity_registry
from pytest_homeassistant.common import MockConfigEntry

from custom_components.xmltv_epg.const import (
    DOMAIN,
    OPT_ENABLE_CURRENT_SENSOR,
    OPT_ENABLE_PRIMETIME_SENSOR,
    OPT_ENABLE_UPCOMING_SENSOR,
    OPT_PROGRAM_LOOKAHEAD,
    ChannelSensorMode,
)
from custom_components.xmltv_epg.helper import program_get_normalized_identification
from custom_components.xmltv_epg.model import TVChannel
from custom_components.xmltv_epg.sensor import XMLTVStatusSensor

from .const import (
    MOCK_NOW,
    MOCK_TV_GUIDE_NAME,
    MOCK_TV_GUIDE_URL,
    MOCK_TV_GUIDE_NO_GENERATOR_INFO,
)


@pytest.fixture()
def mock_coordinator_actual_now():
    """Fixture to replace 'XMLTVDataUpdateCoordinator.actual_now' method with a mock."""
    with patch(
        "custom_components.xmltv_epg.coordinator.XMLTVDataUpdateCoordinator.actual_now",
        new_callable=PropertyMock,
    ) as mock:
        mock.return_value = MOCK_NOW
        yield mock


@pytest.fixture()
def mock_coordinator_last_update_time():
    """Fixture to replace 'XMLTVDataUpdateCoordinator.last_update_time' property with a mock."""
    with patch(
        "custom_components.xmltv_epg.coordinator.XMLTVDataUpdateCoordinator.last_update_time",
        new_callable=PropertyMock,
    ) as mock:
        mock.return_value = MOCK_NOW
        yield mock


async def test_sensors_basic(
    hass,
    mock_xmltv_client_get_data,
    mock_coordinator_actual_now,
    mock_coordinator_last_update_time,
):
    """Test basic sensor setup and function."""
    # create a mock config entry to bypass the config flow
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: MOCK_TV_GUIDE_URL},
        options={
            OPT_PROGRAM_LOOKAHEAD: 0,  # 0 Minutes lookahead
            OPT_ENABLE_CURRENT_SENSOR: True,  # Enable current program sensor
            OPT_ENABLE_UPCOMING_SENSOR: True,  # Enable upcoming program sensor
            OPT_ENABLE_PRIMETIME_SENSOR: True,  # Enable primetime program sensor
        },
        entry_id="MOCK",
    )
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    # last_update sensor should be created
    state = hass.states.get("sensor.mock_xmltv_last_update")
    assert state
    assert state.state == MOCK_NOW.astimezone().isoformat()

    # from the data in MOCK_TV_GUIDE, the following sensors
    # with according native values should be created:
    # - sensor.mock_1_program_current   : "CH 1 Current"
    # - sensor.mock_1_program_upcoming  : "CH 1 Upcoming"
    # - sensor.mock_1_program_primetime : "CH 1 Primetime"
    # - sensor.mock_2_program_current   : "CH 2 Current"
    # - sensor.mock_2_program_upcoming  : "CH 2 Upcoming"
    # - sensor.mock_2_program_primetime : "CH 2 Primetime"
    # - sensor.mock_3_program_current   : "CH 3 Current"
    # - sensor.mock_3_program_upcoming  : "CH 3 Upcoming"
    # - sensor.mock_3_program_primetime : "CH 3 Primetime"

    state = hass.states.get("sensor.mock_1_program_current")
    assert state
    assert state.state == "CH 1 Current"

    state = hass.states.get("sensor.mock_1_program_upcoming")
    assert state
    assert state.state == "CH 1 Upcoming"

    state = hass.states.get("sensor.mock_1_program_primetime")
    assert state
    assert state.state == "CH 1 Primetime"

    state = hass.states.get("sensor.mock_2_program_current")
    assert state
    assert state.state == "CH 2 Current"

    state = hass.states.get("sensor.mock_2_program_upcoming")
    assert state
    assert state.state == "CH 2 Upcoming"

    state = hass.states.get("sensor.mock_2_program_primetime")
    assert state
    assert state.state == "CH 2 Primetime"

    state = hass.states.get("sensor.mock_3_program_current")
    assert state
    assert state.state == "CH 3 Current - Subtitle (S1E1)"

    state = hass.states.get("sensor.mock_3_program_upcoming")
    assert state
    assert state.state == "CH 3 Upcoming - Subtitle (S1E2)"

    state = hass.states.get("sensor.mock_3_program_primetime")
    assert state
    assert state.state == "CH 3 Primetime - Subtitle (S1E3)"


@pytest.mark.parametrize(
    "mock_xmltv_client_get_data",
    [MOCK_TV_GUIDE_NO_GENERATOR_INFO],
    indirect=True,
)
async def test_sensors_basic_no_generator_info(
    hass,
    mock_xmltv_client_get_data,
    mock_coordinator_actual_now,
    mock_coordinator_last_update_time,
):
    """Test sensor setup works even when no generator info is available, falling back to placeholders."""
    # create a mock config entry to bypass the config flow
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: MOCK_TV_GUIDE_URL},
        options={
            OPT_PROGRAM_LOOKAHEAD: 0,  # 0 Minutes lookahead
            OPT_ENABLE_CURRENT_SENSOR: True,  # Enable current program sensor
            OPT_ENABLE_UPCOMING_SENSOR: True,  # Enable upcoming program sensor
            OPT_ENABLE_PRIMETIME_SENSOR: True,  # Enable primetime program sensor
        },
        entry_id="MOCK",
    )
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    # last_update sensor should be created
    state = hass.states.get("sensor.xmltv_epg_last_update")
    assert state
    assert state.state == MOCK_NOW.astimezone().isoformat()

    # from the data in MOCK_TV_GUIDE, the following sensors
    # with according native values should be created:
    # - sensor.mock_1_program_current   : "CH 1 Current"
    # - sensor.mock_1_program_upcoming  : "CH 1 Upcoming"
    # (...)

    state = hass.states.get("sensor.mock_1_program_current")
    assert state
    assert state.state == "CH 1 Current"

    state = hass.states.get("sensor.mock_1_program_upcoming")
    assert state
    assert state.state == "CH 1 Upcoming"



async def test_program_sensor_attributes(
    hass,
    mock_xmltv_client_get_data,
    mock_coordinator_actual_now,
    mock_coordinator_last_update_time,
):
    """Test program sensor state and attributes."""
    # create a mock config entry to bypass the config flow
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: MOCK_TV_GUIDE_URL},
        options={
            OPT_PROGRAM_LOOKAHEAD: 0,  # 0 Minutes lookahead
            OPT_ENABLE_CURRENT_SENSOR: True,  # Enable current program sensor
        },
        entry_id="MOCK",
    )
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    # check CH 3 Current sensor attributes match the program
    state = hass.states.get("sensor.mock_3_program_current")
    assert state
    assert state.state == "CH 3 Current - Subtitle (S1E1)"

    assert state.attributes["start"] == (MOCK_NOW - timedelta(minutes=15))
    assert state.attributes["end"] == (MOCK_NOW + timedelta(minutes=15))
    assert state.attributes["duration"] == "00:30"
    assert state.attributes["title"] == "CH 3 Current"
    assert state.attributes["description"] == "Description"
    assert state.attributes["episode"] == "S1E1"
    assert state.attributes["subtitle"] == "Subtitle"
    assert state.attributes["category"] == ["Drama", "Action"]
    assert state.attributes["release_date"] == date(2020, 1, 1)
    assert state.attributes["language"] == "English"


async def test_program_sensor_device(
    hass,
    mock_xmltv_client_get_data,
    mock_coordinator_actual_now,
    mock_coordinator_last_update_time,
):
    """Test program sensor state and attributes."""
    # create a mock config entry to bypass the config flow
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: MOCK_TV_GUIDE_URL},
        options={
            OPT_PROGRAM_LOOKAHEAD: 0,  # 0 Minutes lookahead
            OPT_ENABLE_CURRENT_SENSOR: True,  # Enable current program sensor
        },
        entry_id="MOCK",
    )
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    # get device entry for CH3 current sensor
    er = entity_registry.async_get(hass)
    dr = device_registry.async_get(hass)

    entity = er.async_get("sensor.mock_3_program_current")
    assert entity is not None
    assert entity.device_id is not None

    device = dr.async_get(entity.device_id)
    assert device is not None
    assert device.name == "Mock Channel 3"


async def test_last_update_sensor_attributes(
    hass,
    mock_xmltv_client_get_data,
    mock_coordinator_actual_now,
    mock_coordinator_last_update_time,
):
    """Test last_update sensor state and attributes."""
    # create a mock config entry to bypass the config flow
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: MOCK_TV_GUIDE_URL},
        options={
            OPT_PROGRAM_LOOKAHEAD: 0,  # 0 Minutes lookahead
            OPT_ENABLE_CURRENT_SENSOR: True,  # Enable current program sensor
        },
        entry_id="MOCK",
    )
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    # check sensor attributes
    state = hass.states.get("sensor.mock_xmltv_last_update")
    assert state
    assert state.state == MOCK_NOW.astimezone().isoformat()

    assert state.attributes["generator_name"] == MOCK_TV_GUIDE_NAME
    assert state.attributes["generator_url"] == MOCK_TV_GUIDE_URL

    # check translation placeholders
    er = entity_registry.async_get(hass)
    entity = er.async_get("sensor.mock_xmltv_last_update")
    assert entity is not None
    assert entity.original_name == f"{MOCK_TV_GUIDE_NAME} Last Update"


def test_sensor_entity_ids():
    """Test sensor entity ids match the expected values."""
    # status sensor
    translation_key, entity_id = XMLTVStatusSensor.get_normalized_identification(
        "TVXML.ORG"
    )

    assert translation_key == "last_update"
    assert entity_id == "sensor.tvxml_org_last_update"

    # program sensor, current
    translation_key, entity_id = program_get_normalized_identification(
        TVChannel(id="CH 1", name="Channel 1"),
        ChannelSensorMode.CURRENT,
        "program_sensor",
    )

    assert translation_key == "program_current"
    assert entity_id == "sensor.ch_1_program_current"

    # program sensor, upcoming
    translation_key, entity_id = program_get_normalized_identification(
        TVChannel(id="CH 1", name="Channel 1"), ChannelSensorMode.NEXT, "program_sensor"
    )

    assert translation_key == "program_upcoming"
    assert entity_id == "sensor.ch_1_program_upcoming"

    # program sensor, primetime
    translation_key, entity_id = program_get_normalized_identification(
        TVChannel(id="CH 1", name="Channel 1"),
        ChannelSensorMode.PRIMETIME,
        "program_sensor",
    )

    assert translation_key == "program_primetime"
    assert entity_id == "sensor.ch_1_program_primetime"

    # program sensor, with special characters and umlauts
    translation_key, entity_id = program_get_normalized_identification(
        TVChannel(id="DE: WDR (Münster)", name="WDR (Münster)"),
        ChannelSensorMode.CURRENT,
        "program_sensor",
    )

    assert translation_key == "program_current"
    assert entity_id == "sensor.de_wdr_muenster_program_current"
