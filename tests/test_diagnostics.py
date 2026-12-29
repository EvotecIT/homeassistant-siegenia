from copy import deepcopy

import pytest

from custom_components.siegenia.diagnostics import async_get_config_entry_diagnostics


async def test_diagnostics_redacts_credentials(hass, setup_integration):
    entry = setup_integration
    coordinator = entry.runtime_data
    coordinator.device_info["data"].update(
        devicelocation="Private room", devicefloor="Private floor"
    )
    before = deepcopy((dict(entry.data), coordinator.device_info, coordinator.data))
    data = await async_get_config_entry_diagnostics(hass, entry)
    assert data["entry"]["data"]["username"] == "**REDACTED**"
    assert data["entry"]["data"]["password"] == "**REDACTED**"
    assert data["entry"]["data"]["host"] == "**REDACTED**"
    for key in ("serialnr", "devicename", "devicelocation", "devicefloor"):
        assert data["device_info"]["data"][key] == "**REDACTED**"
    assert data["device_info"]["data"]["type"] == 6
    assert data["device_info"]["data"]["softwareversion"] == "1.7.2"
    assert data["last_params"]["data"]["states"] == {"0": "CLOSED"}
    assert (dict(entry.data), coordinator.device_info, coordinator.data) == before


async def test_transient_alias_and_bad_push_survive_in_safe_diagnostics(
    hass, setup_integration
):
    import json

    coordinator = setup_integration.runtime_data
    push = coordinator.client.push_cb
    raw = {"command": "getDeviceParams", "data": {"state": "CLOSED_NOT_LOCKED"}}
    push(raw)
    assert raw == {"command": "getDeviceParams", "data": {"state": "CLOSED_NOT_LOCKED"}}
    push(
        {
            "command": "getDeviceParams",
            "data": {"states": {"0": "OPEN", "1": "CLOSED"}, "state": "CLOSED"},
        }
    )
    push({"command": "getDeviceParams", "data": {"warnings": []}})
    coordinator.async_set_update_error(TimeoutError())
    push({"command": "getDeviceParams", "data": {"states": ["private-value"]}})
    assert not coordinator.last_update_success
    assert coordinator.data["data"]["states"] == {"0": "OPEN", "1": "CLOSED"}
    push(
        {
            "command": "getDeviceParams",
            "data": {"state": "private-value", "custom": "private-value"},
        }
    )
    assert coordinator.data["data"]["states"] == {"0": "private-value", "1": "CLOSED"}
    assert not coordinator.last_update_success
    coordinator.device_info = {"data": ["private-value"]}
    before = coordinator.client.get_device_params.call_count
    report = await async_get_config_entry_diagnostics(hass, setup_integration)
    assert coordinator.client.get_device_params.call_count == before
    assert "private-value" not in json.dumps(report)
    assert report["protocol"]["counts"]["closed_not_locked"] == 1
    assert report["protocol"]["counts"]["unknown_state"] == 1
    assert report["communication"]["push_active"]
    assert report["environment"]["integration_version"]
    assert report["diagnostic_schema_version"] == 1

    push({"command": "deviceParams", "data": {"states": {"0": "OPEN"}}})
    assert coordinator.last_update_success
    assert coordinator.data["data"]["states"] == {"0": "OPEN"}


async def test_repair_requires_repeated_bad_polls_and_clears_on_recovery(
    hass, setup_integration
):
    from homeassistant.helpers import issue_registry as ir

    coordinator = setup_integration.runtime_data
    registry = ir.async_get(hass)
    issue = f"unsupported_state_{setup_integration.entry_id}"
    coordinator.client.get_device_params.return_value = {
        "data": {"states": {"bad": "OPEN"}}
    }
    for _ in range(2):
        await coordinator.async_refresh()
        assert registry.async_get_issue("siegenia", issue) is None
    await coordinator.async_refresh()
    assert registry.async_get_issue("siegenia", issue)
    coordinator.client.get_device_params.return_value = {
        "data": {"states": {}, "state": "MOVING"}
    }
    await coordinator.async_refresh()
    assert coordinator.data["data"]["states"] == {"0": "MOVING"}
    assert registry.async_get_issue("siegenia", issue) is None


async def test_anomalies_are_bounded_and_coalesced(hass, setup_integration):
    push = setup_integration.runtime_data.client.push_cb
    for _ in range(20):
        push({"command": "getDeviceParams", "data": {"state": 1}})
        push({"command": "getDeviceParams", "data": {"state": "UNSUPPORTED"}})
    push({"command": "getDeviceParams", "data": {"state": "OTHER"}})
    report = await async_get_config_entry_diagnostics(hass, setup_integration)
    assert len(report["recent_events"]) == 25
    assert report["recent_events"][-1] == {
        "code": "unknown_state",
        "source": "push",
        "count": 2,
    }
    assert report["protocol"]["counts"]["unknown_state"] == 21


async def test_diagnostics_before_initial_setup(hass):
    """Retrying entries have no runtime and must not expose configuration."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(domain="siegenia", data={"host": "private-host"})
    entry.add_to_hass(hass)
    report = await async_get_config_entry_diagnostics(hass, entry)
    assert report["entry_state"] == entry.state.value
    assert report["communication"] == {
        "has_snapshot": False,
        "last_update_success": None,
    }
    assert "private-host" not in str(report)


async def test_only_recognized_push_clears_existing_repair(hass, setup_integration):
    from homeassistant.helpers import issue_registry as ir

    issue = f"unsupported_state_{setup_integration.entry_id}"
    registry = ir.async_get(hass)
    ir.async_create_issue(
        hass,
        "siegenia",
        issue,
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="unsupported_state",
    )
    push = setup_integration.runtime_data.client.push_cb
    push({"command": "deviceParams", "data": {"warnings": []}})
    assert registry.async_get_issue("siegenia", issue)
    push({"command": "deviceParams", "data": {"state": "UNSUPPORTED"}})
    assert registry.async_get_issue("siegenia", issue)
    push({"command": "deviceParams", "data": {"state": "CLOSED_NOT_LOCKED"}})
    assert registry.async_get_issue("siegenia", issue) is None


async def test_only_distinct_states_count_as_conflicts(hass, setup_integration):
    push = setup_integration.runtime_data.client.push_cb
    for scalar, mapped in (
        ("CLOSED_NOT_LOCKED", "CLOSED_WO_LOCK"),
        ("CLOSED_WO_LOCK", "CLOSED_NOT_LOCKED"),
        ("CLOSED", "OPEN"),
    ):
        push(
            {
                "command": "deviceParams",
                "data": {"state": scalar, "states": {"0": mapped}},
            }
        )
    report = await async_get_config_entry_diagnostics(hass, setup_integration)
    assert report["protocol"]["counts"]["conflicting_state"] == 1


@pytest.mark.parametrize("source", ["poll", "push"])
async def test_connection_recovery_requires_recognized_state(
    hass, setup_integration, source
):
    from homeassistant.helpers import issue_registry as ir

    from custom_components.siegenia.const import DOMAIN, ISSUE_UNREACHABLE

    coordinator = setup_integration.runtime_data
    registry = ir.async_get(hass)
    connection = f"{ISSUE_UNREACHABLE}_{setup_integration.entry_id}"
    protocol = f"unsupported_state_{setup_integration.entry_id}"
    request = coordinator.client.get_device_params
    request.side_effect = TimeoutError()
    await coordinator.async_refresh()
    assert not coordinator.last_update_success
    assert registry.async_get_issue(DOMAIN, connection)

    request.side_effect = None
    for data in ({"warnings": []}, {"state": "UNSUPPORTED"}, {"states": {}}):
        request.return_value = {"status": "ok", "data": data}
        await coordinator.async_refresh()
        assert not coordinator.last_update_success
        assert registry.async_get_issue(DOMAIN, connection)
    assert registry.async_get_issue(DOMAIN, protocol)
    report = await async_get_config_entry_diagnostics(hass, setup_integration)
    assert "recovered" not in report["protocol"]["counts"]

    if source == "push":
        push = coordinator.client.push_cb
        for data in ({"warnings": []}, {"state": "UNSUPPORTED"}):
            push({"command": "deviceParams", "data": data})
            assert not coordinator.last_update_success
            assert registry.async_get_issue(DOMAIN, connection)
        push({"command": "deviceParams", "data": {"state": "CLOSED_NOT_LOCKED"}})
    else:
        request.return_value = {"status": "ok", "data": {"state": "CLOSED_NOT_LOCKED"}}
        await coordinator.async_refresh()
    assert coordinator.last_update_success
    assert coordinator.data["data"]["states"] == {"0": "CLOSED_WO_LOCK"}
    assert registry.async_get_issue(DOMAIN, connection) is None
    assert registry.async_get_issue(DOMAIN, protocol) is None
    report = await async_get_config_entry_diagnostics(hass, setup_integration)
    assert report["protocol"]["counts"]["recovered"] == 1
    assert report["communication"]["consecutive_failed_polls"] == 0
    assert report["recent_events"][-1] == {
        "code": "recovered",
        "source": source,
        "count": 1,
    }

    request.side_effect = TimeoutError()
    await coordinator.async_refresh()
    assert registry.async_get_issue(DOMAIN, connection)
