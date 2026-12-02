"""Sent parcels by hand (issue #101): ``add_parcel`` with ``outgoing``, and ``set_outgoing``
turns the direction of a parcel both ways. Switching tells nobody anything (no push, no
status event), is stored, and the user's choice wins over a later mail."""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    async_capture_events,
    async_mock_service,
)

from custom_components.parcel_tracker.const import (
    CONF_NOTIFY_TARGETS,
    DOMAIN,
    EVENT_PARCEL_ADDED,
    EVENT_STATUS_CHANGED,
)
from custom_components.parcel_tracker.mail.apply import apply_update
from custom_components.parcel_tracker.mail.base import MailUpdate
from custom_components.parcel_tracker.models import Parcel, ParcelStatus, TrackingResult
from custom_components.parcel_tracker.schedule import summarize

from .conftest import DAYTIME
from .test_coordinator_notify import PHONE, _change, _sent, _setup, result
from .test_outgoing import FETCH, OTHER, SENT, _entry, _store_sent

IN_TRANSIT = TrackingResult(
    ParcelStatus.IN_TRANSIT, "x", None, None, None, None, None, None, None, []
)
ORDER = "AMZ99999999999999901"


async def _add(hass, **data):
    with patch(FETCH, return_value=IN_TRANSIT):
        await hass.services.async_call(DOMAIN, "add_parcel", data, blocking=True)
    await hass.async_block_till_done()


async def _set(hass, number, outgoing):
    await hass.services.async_call(
        DOMAIN, "set_outgoing", {"number": number, "outgoing": outgoing}, blocking=True
    )
    await hass.async_block_till_done()


async def _refresh(hass, coordinator):
    with patch(FETCH, return_value=IN_TRANSIT):
        await coordinator.async_refresh()
        await hass.async_block_till_done()


# ----- add_parcel with outgoing -----
async def test_add_parcel_outgoing_is_like_a_receipt(hass):
    entry = await _entry(hass)
    coordinator = entry.runtime_data
    added = async_capture_events(hass, EVENT_PARCEL_ADDED)
    await _add(hass, number=SENT, carrier="dhl", name="Paket an Oma", outgoing=True)
    parcel = coordinator.store.parcels[SENT]
    assert parcel.outgoing is True
    assert added[-1].data["outgoing"] is True
    await _refresh(hass, coordinator)
    assert hass.states.get("sensor.pakete_unterwegs").state == "0"
    assert hass.states.get(f"sensor.paket_{SENT}").attributes["outgoing"] is True


async def test_add_parcel_without_outgoing_is_incoming(hass):
    entry = await _entry(hass)
    await _add(hass, number=OTHER, carrier="dhl")
    assert entry.runtime_data.store.parcels[OTHER].outgoing is False
    await _refresh(hass, entry.runtime_data)
    assert hass.states.get("sensor.pakete_unterwegs").state == "1"


async def test_add_parcel_outgoing_in_gift_mode_is_no_gift(hass):
    entry = await _entry(hass)
    coordinator = entry.runtime_data
    coordinator.store.gift_mode = True
    await _add(hass, number=SENT, carrier="dhl", outgoing=True)
    await _add(hass, number=OTHER, carrier="dhl")
    assert coordinator.store.parcels[SENT].gift is False
    assert coordinator.store.parcels[OTHER].gift is True


async def test_add_parcel_outgoing_for_a_known_number_is_a_duplicate(hass):
    entry = await _entry(hass)
    await _add(hass, number=OTHER, carrier="dhl")
    with pytest.raises(ServiceValidationError) as err:
        await _add(hass, number=OTHER, carrier="dhl", outgoing=True)
    assert err.value.translation_key == "duplicate"
    assert entry.runtime_data.store.parcels[OTHER].outgoing is False


# ----- set_outgoing -----
async def test_switch_both_ways_is_stored_over_a_reload(hass):
    entry = await _entry(hass)
    await _add(hass, number=OTHER, carrier="dhl")
    await _set(hass, OTHER, True)
    parcel = entry.runtime_data.store.parcels[OTHER]
    assert parcel.outgoing is True and parcel.outgoing_manual is True
    with patch(FETCH, return_value=IN_TRANSIT):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    parcel = entry.runtime_data.store.parcels[OTHER]
    assert parcel.outgoing is True and parcel.outgoing_manual is True
    await _set(hass, OTHER, False)
    with patch(FETCH, return_value=IN_TRANSIT):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    parcel = entry.runtime_data.store.parcels[OTHER]
    assert parcel.outgoing is False and parcel.outgoing_manual is True


async def test_switch_changes_the_counters_on_the_next_refresh(hass):
    entry = await _entry(hass)
    coordinator = entry.runtime_data
    tomorrow = dt_util.now().date() + timedelta(days=1)
    _store_sent(coordinator, eta=tomorrow)
    await _refresh(hass, coordinator)
    assert hass.states.get("sensor.pakete_unterwegs").state == "0"
    await _set(hass, SENT, False)
    await _refresh(hass, coordinator)
    assert hass.states.get("sensor.pakete_unterwegs").state == "1"
    assert hass.states.get(f"sensor.paket_{SENT}").attributes["outgoing"] is False
    answer = await hass.services.async_call(
        "calendar", "get_events",
        {"entity_id": "calendar.pakete", "duration": {"days": 3}},
        blocking=True, return_response=True,
    )
    assert len(answer["calendar.pakete"]["events"]) == 1
    await _set(hass, SENT, True)
    await _refresh(hass, coordinator)
    assert hass.states.get("sensor.pakete_unterwegs").state == "0"


def test_summarize_follows_the_direction():
    now = datetime(2026, 10, 2, 10, 0, tzinfo=UTC)
    res = TrackingResult(ParcelStatus.OUT_FOR_DELIVERY, None, now.date(), None, None, None,
                         None, None, None, [])
    parcel = Parcel(SENT, "dhl", "manual", None, now, now, result=res)
    summary = summarize([parcel], now.date())
    assert summary.sure == [parcel] and summary.active == [parcel]
    parcel.outgoing = True
    summary = summarize([parcel], now.date())
    assert summary.sure == [] and summary.active == []


async def test_switch_unknown_number_is_refused(hass):
    await _entry(hass)
    with pytest.raises(ServiceValidationError) as err:
        await _set(hass, SENT, True)
    assert err.value.translation_key == "not_tracked"


async def test_switch_is_refused_for_an_order(hass):
    entry = await _entry(hass)
    coordinator = entry.runtime_data
    now = dt_util.utcnow()
    coordinator.store.add(Parcel(ORDER, "amazon", "mail", "Regal", now, now, result=IN_TRANSIT))
    for wanted in (True, False):
        with pytest.raises(ServiceValidationError) as err:
            await _set(hass, ORDER, wanted)
        assert err.value.translation_key == "outgoing_order"
    assert coordinator.store.parcels[ORDER].outgoing is False


async def test_switch_is_refused_for_a_gift(hass):
    entry = await _entry(hass)
    await _add(hass, number=OTHER, carrier="dhl")
    parcel = entry.runtime_data.store.parcels[OTHER]
    parcel.gift = True
    with pytest.raises(ServiceValidationError) as err:
        await _set(hass, OTHER, True)
    assert err.value.translation_key == "gift_outgoing"
    assert parcel.outgoing is False and parcel.outgoing_manual is False


# ----- switching tells nothing -----
async def test_delivered_sent_parcel_switched_to_incoming_tells_nothing(hass, freezer):
    freezer.move_to(DAYTIME)
    coord, carrier, parcel = await _setup(hass, {CONF_NOTIFY_TARGETS: [PHONE]})
    parcel.outgoing = True
    calls = async_mock_service(hass, "notify", "send_message")
    await _change(hass, coord, carrier, freezer, result(ParcelStatus.DELIVERED))
    assert len(_sent(calls)) == 1  # its arrival
    events = async_capture_events(hass, EVENT_STATUS_CHANGED)
    added = async_capture_events(hass, EVENT_PARCEL_ADDED)
    history = list(parcel.result.events)
    await coord.async_set_outgoing(parcel.number, False)
    await _change(hass, coord, carrier, freezer, result(ParcelStatus.DELIVERED))
    assert parcel.outgoing is False
    assert len(_sent(calls)) == 1 and events == [] and added == []
    assert parcel.result.events == history
    assert parcel.delivery_announced is True


async def test_first_status_delivered_switched_to_incoming_is_told_as_known(hass, freezer):
    freezer.move_to(DAYTIME)
    coord, _carrier, parcel = await _setup(hass, {CONF_NOTIFY_TARGETS: [PHONE]})
    parcel.outgoing = True
    parcel.result = result(ParcelStatus.DELIVERED)
    parcel.delivery_announced = False
    coord._untold_delivery.add(parcel.number)
    await coord.async_set_outgoing(parcel.number, False)
    # (an order taking it in later must not push its delivery as news)
    assert parcel.delivery_announced is True
    assert parcel.number not in coord._untold_delivery


async def test_incoming_parcel_with_pickup_switched_to_sent_pushes_no_arrival(hass, freezer):
    freezer.move_to(DAYTIME)
    coord, carrier, parcel = await _setup(hass, {CONF_NOTIFY_TARGETS: [PHONE]})
    calls = async_mock_service(hass, "notify", "send_message")
    await _change(
        hass, coord, carrier, freezer,
        result(ParcelStatus.AWAITING_PICKUP, pickup_point="Packstation 123"),
    )
    assert len(_sent(calls)) == 1  # "liegt zur Abholung bereit"
    events = async_capture_events(hass, EVENT_STATUS_CHANGED)
    await coord.async_set_outgoing(parcel.number, True)
    await hass.async_block_till_done()
    assert events == [] and len(_sent(calls)) == 1
    assert parcel.arrival_told is True  # already at the recipient: arrived
    assert coord.delivery_code(parcel, dt_util.now().date()) is None
    # Delivered later: the carrier's change is an event, but no second arrival push.
    await _change(hass, coord, carrier, freezer, result(ParcelStatus.DELIVERED))
    assert len(_sent(calls)) == 1
    assert [e.data["outgoing"] for e in events] == [True]


async def test_switch_on_the_way_then_arrival_is_pushed_once(hass, freezer):
    freezer.move_to(DAYTIME)
    coord, carrier, parcel = await _setup(hass, {CONF_NOTIFY_TARGETS: [PHONE]})
    calls = async_mock_service(hass, "notify", "send_message")
    await coord.async_set_outgoing(parcel.number, True)
    await _change(hass, coord, carrier, freezer, result(ParcelStatus.IN_TRANSIT))
    assert calls == []
    await _change(hass, coord, carrier, freezer, result(ParcelStatus.DELIVERED))
    assert [m for _, _, m in _sent(calls)] == [
        "✅ Dein verschicktes Paket Kopfhörer (DHL) wurde zugestellt"
    ]


async def test_switch_to_the_same_direction_only_pins_it(hass, freezer):
    freezer.move_to(DAYTIME)
    coord, _carrier, parcel = await _setup(hass, {CONF_NOTIFY_TARGETS: [PHONE]})
    with patch.object(coord.store, "async_save") as save:
        await coord.async_set_outgoing(parcel.number, False)
    assert parcel.outgoing is False
    assert parcel.outgoing_manual is True
    save.assert_called_once()
    with patch.object(coord.store, "async_save") as save:
        await coord.async_set_outgoing(parcel.number, False)
    save.assert_not_called()


async def test_switching_drops_a_push_held_back_for_the_old_direction(hass, freezer):
    freezer.move_to(DAYTIME)
    coord, _carrier, parcel = await _setup(hass, {CONF_NOTIFY_TARGETS: [PHONE]})
    parcel.unannounced_from = ParcelStatus.IN_TRANSIT
    await coord.async_set_outgoing(parcel.number, True)
    assert parcel.unannounced_from is None


# ----- the user's choice wins over a later mail -----
def _receipt() -> MailUpdate:
    sent_at = datetime(2026, 10, 2, 9, 0, tzinfo=UTC)
    return MailUpdate(SENT, "dhl", ParcelStatus.IN_TRANSIT, sent_at, outgoing=True)


def _known(outgoing: bool, manual: bool) -> Parcel:
    now = datetime(2026, 10, 2, 8, 0, tzinfo=UTC)
    parcel = Parcel(SENT, "dhl", "mail", None, now, now, result=IN_TRANSIT)
    parcel.outgoing = outgoing
    parcel.outgoing_manual = manual
    return parcel


def test_a_receipt_does_not_undo_a_parcel_switched_to_incoming():
    parcel = _known(outgoing=False, manual=True)
    parcels = {SENT: parcel}
    apply_update(parcels, _receipt(), datetime(2026, 10, 2, 10, 0, tzinfo=UTC))
    assert parcel.outgoing is False


def test_a_receipt_still_marks_a_parcel_nobody_switched():
    parcel = _known(outgoing=False, manual=False)
    parcels = {SENT: parcel}
    apply_update(parcels, _receipt(), datetime(2026, 10, 2, 10, 0, tzinfo=UTC))
    assert parcel.outgoing is True


def test_a_carrier_mail_keeps_a_parcel_switched_to_sent():
    parcel = _known(outgoing=True, manual=True)
    parcels = {SENT: parcel}
    update = MailUpdate(SENT, "dhl", ParcelStatus.OUT_FOR_DELIVERY,
                        datetime(2026, 10, 2, 9, 0, tzinfo=UTC))
    apply_update(parcels, update, datetime(2026, 10, 2, 10, 0, tzinfo=UTC))
    assert parcel.outgoing is True


def test_outgoing_manual_is_stored_and_old_stores_load_without_it():
    parcel = _known(outgoing=False, manual=True)
    assert Parcel.from_dict(parcel.to_dict()).outgoing_manual is True
    data = parcel.to_dict()
    del data["outgoing_manual"]
    assert Parcel.from_dict(data).outgoing_manual is False


def test_set_outgoing_texts_are_there():
    import json
    from pathlib import Path

    base = Path(__file__).parents[1] / "custom_components" / "parcel_tracker"
    for name in ("strings.json", "translations/de.json", "translations/en.json"):
        data = json.loads((base / name).read_text(encoding="utf-8"))
        assert data["exceptions"]["outgoing_order"]["message"].endswith(".")
        assert set(data["services"]["set_outgoing"]["fields"]) == {"number", "outgoing"}
        assert "outgoing" in data["services"]["add_parcel"]["fields"]
