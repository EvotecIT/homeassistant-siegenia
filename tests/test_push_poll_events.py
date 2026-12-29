import asyncio


async def test_push_slows_poll_and_fires_event(hass, setup_integration):
    entry = setup_integration
    coordinator = entry.runtime_data

    # Initially default interval
    default_int = coordinator._default_interval  # noqa: SLF001

    # Listen for event first (to ensure we capture it)
    events = []
    fired = asyncio.Event()

    def _capture(event):
        events.append(event)
        fired.set()

    hass.bus.async_listen_once("siegenia_warning", _capture)

    # Simulate push
    if hasattr(coordinator.client, "push_cb"):
        coordinator.client.push_cb({"command": "getDeviceParams", "data": {"states": {"0": "OPEN"}, "warnings": ["Test"]}})
    else:
        # Call internal handler as fallback
        coordinator._handle_push_update({"command": "getDeviceParams", "data": {"states": {"0": "OPEN"}, "warnings": ["Test"]}})  # noqa: SLF001

    # Coordinator should switch to push interval
    assert coordinator.update_interval != default_int

    await asyncio.wait_for(fired.wait(), timeout=2.0)
    assert len(events) == 1
    assert events[0].data["warnings"] == ["Test"]
    assert events[0].data["cleared"] is False


async def test_single_state_is_mapped_to_states(hass, setup_integration):
    coordinator = setup_integration.runtime_data

    coordinator.client.get_device_params.return_value = {
        "status": "ok",
        "data": {"state": "OPEN", "warnings": []},
    }
    await coordinator.async_refresh()
    assert coordinator.data["data"]["states"] == {"0": "OPEN"}

    for raw, expected in (("CLOSED_NOT_LOCKED", "CLOSED_WO_LOCK"), ("CLOSED", "CLOSED")):
        coordinator.client.push_cb({"command": "getDeviceParams", "data": {"state": raw}})
        assert coordinator.data["data"]["states"] == {"0": expected}


async def test_partial_push_keeps_motion_polling_until_last_sash_stops(setup_integration):
    coordinator = setup_integration.runtime_data
    push = coordinator.client.push_cb
    push({"command": "deviceParams", "data": {"states": {"0": "MOVING", "1": "OPEN"}}})
    motion = coordinator.update_interval
    push({"command": "deviceParams", "data": {"states": {"1": "CLOSED"}}})
    assert coordinator.update_interval == motion
    push({"command": "deviceParams", "data": {"warnings": []}})
    assert coordinator.update_interval == motion
    push({"command": "deviceParams", "data": {"states": {"0": "CLOSED"}}})
    assert coordinator.update_interval > motion


async def test_invalid_states_still_deliver_warnings_and_timer(hass, setup_integration):
    coordinator = setup_integration.runtime_data
    events = []
    hass.bus.async_listen_once("siegenia_warning", events.append)
    coordinator.async_set_update_error(TimeoutError())
    coordinator.client.push_cb({
        "command": "deviceParams",
        "data": {"states": {}, "state": None, "warnings": ["Test"], "timer": 3},
    })
    await hass.async_block_till_done()
    assert [event.data["warnings"] for event in events] == [["Test"]]
    data = coordinator.data["data"]
    assert data["states"] == {"0": "CLOSED"}
    assert data["timer"] == 3
    assert "state" not in data
    assert not coordinator.last_update_success
