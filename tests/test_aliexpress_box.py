"""#76: an AliExpress box of several orders - the mails on its way and the carrier's "announced"."""

from datetime import timedelta

import pytest

from custom_components.parcel_tracker.carriers.base import NotFound
from custom_components.parcel_tracker.coordinator import _ParsedMail
from custom_components.parcel_tracker.mail import parse_mail
from custom_components.parcel_tracker.mail.apply import apply_update, close_unconfirmed
from custom_components.parcel_tracker.models import ParcelStatus, TrackingEvent

from .conftest import load_mail
from .test_coordinator_notify import _start
from .test_mail_aliexpress import LINK, _msg
from .test_order_closing import (
    DHL,
    NOW,
    ORDER,
    TODAY,
    FakeCarrier,
    _coordinator,
    _days,
    _order,
    _prepared,
    _refresh,
    _result,
)
from .test_review_shared import ALI_A, ALI_B, _ali

BOX = "00340999999999990041"
ORDERS = [f"ALI99999999999900{n}" for n in (41, 42, 43, 44, 45, 46)]
LEFT_WAREHOUSE = "238_aliexpress_bestellung_lager_verlassen.eml"
SORTING = "239_aliexpress_bestellung_sortierzentrum_erreicht.eml"
EXPORT_STARTED = "240_aliexpress_paket_exportverzollung_gestartet.eml"
EXPORT_DONE = "241_aliexpress_paket_exportverzollung_abgeschlossen.eml"
AIRLINE = "242_aliexpress_paket_an_fluggesellschaft_uebergeben.eml"
AT_CUSTOMS = "243_aliexpress_packst_ck_beim_zoll.eml"
IMPORT_DONE = "244_aliexpress_paket_importverzollung_abgeschlossen.eml"

PRE = ParcelStatus.PRE_TRANSIT
MOVING = ParcelStatus.IN_TRANSIT


# ----- the mails -----
@pytest.mark.parametrize(
    ("name", "number", "words"),
    [
        (LEFT_WAREHOUSE, ORDERS[0], "Lager verlassen"),
        (SORTING, ORDERS[4], "Sortierzentrum erreicht"),
    ],
)
def test_order_steps_in_the_country_of_departure(name, number, words):
    [u] = parse_mail(load_mail(name)).updates
    assert (u.number, u.carrier, u.status, u.status_text) == (number, "aliexpress", MOVING, words)
    assert (u.tracking_ref, u.delivered_at, u.eta_date) == (None, None, None)


@pytest.mark.parametrize(
    ("name", "orders", "words"),
    [
        (EXPORT_STARTED, ORDERS[4:5], "Exportverzollung gestartet"),
        (EXPORT_DONE, ORDERS, "Exportverzollung abgeschlossen"),
        (AIRLINE, ORDERS[4:5], "An Fluggesellschaft übergeben"),
        # (the body: "wird derzeit zollabgefertigt"; on its way, no problem)
        (AT_CUSTOMS, ORDERS[4:5], "Beim Zoll"),
        (IMPORT_DONE, ORDERS, "Importverzollung abgeschlossen"),
    ],
)
def test_parcel_steps_on_the_way(name, orders, words):
    updates = parse_mail(load_mail(name)).updates
    assert [u.number for u in updates] == orders
    assert {(u.status, u.status_text) for u in updates} == {(MOVING, words)}
    assert {(u.tracking_ref, u.tracking_carrier) for u in updates} == {(BOX, "dhl")}


def test_the_new_steps_tell_the_history_and_make_no_second_entry():
    parcels = {}
    for name in (LEFT_WAREHOUSE, SORTING, EXPORT_STARTED, EXPORT_DONE, AIRLINE, AT_CUSTOMS,
                 IMPORT_DONE):
        for update in parse_mail(load_mail(name)).updates:
            apply_update(parcels, update, update.sent_at + timedelta(minutes=5))
    assert sorted(parcels) == ORDERS
    assert {(p.status, p.tracking_ref) for p in parcels.values()} == {(MOVING, BOX)}
    assert [e.text for e in parcels[ORDERS[4]].result.events] == [
        "Importverzollung abgeschlossen", "Beim Zoll", "An Fluggesellschaft übergeben",
        "Exportverzollung abgeschlossen", "Exportverzollung gestartet",
    ]  # (MAX_EVENTS: the newest five)


@pytest.mark.parametrize(
    "status", [ParcelStatus.OUT_FOR_DELIVERY, ParcelStatus.AWAITING_PICKUP, ParcelStatus.DELIVERED]
)
def test_a_new_step_never_takes_an_order_back(status):
    order = _ali(ORDERS[4], BOX, status=status)
    parcels = {order.number: order}
    for name in (SORTING, AT_CUSTOMS, IMPORT_DONE):
        for update in parse_mail(load_mail(name)).updates:
            apply_update(parcels, update, NOW)
    assert order.status is status


# ----- the carrier's "announced" -----
def _announced(events=()):
    return _result(PRE, "Die Sendung wurde elektronisch angekündigt.", events=events)


def _parcel_mail(*orders, words="im Versandzentrum", when="Wed, 07 Oct 2026 12:30:00 +0200"):
    ids = ",".join(order[3:] for order in orders)
    html = f'<html><body><a href="{LINK}{ids}">Paket verfolgen</a></body></html>'
    return parse_mail(_msg(f"Paket {DHL}: {words}", html=html, when=when))


def _import(coord, result, at, message_id="<1@synthetic.example>"):
    coord._handle_mail(_ParsedMail(message_id=message_id, result=result), at)


async def test_announced_at_the_carrier_does_not_take_a_box_on_its_way_back_to_ordered(
    hass, hass_storage, freezer
):
    """DHL knows the number of a box that still flies only as announced, another box's not
    at all: the first one stood as "Bestellt", the second one as "Unterwegs"."""
    calls, events = await _prepared(hass, freezer)
    words = TrackingEvent(NOW - _days(1), "Importverzollung abgeschlossen", None)
    line = TrackingEvent(NOW - _days(5), "Die Sendung wurde elektronisch angekündigt.", None)
    carrier = FakeCarrier(_announced([line]))
    orders = [_ali(ALI_A), _ali(ALI_B)]
    for order in orders:
        order.result.status_text = words.text
        order.result.events.append(words)
    coord = await _coordinator(hass, hass_storage, orders, carrier)
    await _refresh(hass, coord)
    await _start(hass)
    assert carrier.calls == 1
    for order in coord.store.parcels.values():
        assert (order.status, order.result.status_text) == (MOVING, words.text)
        # (the history holds both, newest first)
        assert order.result.events == [words, line]
        # What the carrier said is kept as said, and it is asked as rarely as before.
        assert order.carrier_status is PRE
        assert order.next_poll_at - order.last_poll_at == timedelta(hours=1)
    changed = [p.last_change_at for p in coord.store.parcels.values()]

    # The same answer again changes nothing, and the history does not grow.
    freezer.tick(timedelta(minutes=61))
    await _refresh(hass, coord)
    assert carrier.calls == 2
    assert [p.last_change_at for p in coord.store.parcels.values()] == changed
    assert [len(p.result.events) for p in coord.store.parcels.values()] == [2, 2]

    # From the carrier's first scan on it tells the status again.
    carrier.answer = _result(MOVING, "Im Start-Paketzentrum bearbeitet.")
    freezer.tick(timedelta(minutes=61))
    await _refresh(hass, coord)
    assert {p.result.status_text for p in coord.store.parcels.values()} == {
        "Im Start-Paketzentrum bearbeitet."
    }
    assert events == [] and calls == []
    await coord.async_shutdown()


@pytest.mark.parametrize(
    ("day", "track17_day", "shown"),
    [
        (TODAY - _days(1), None, None),  # over: no day any more
        (TODAY, None, TODAY),
        (TODAY + _days(2), None, TODAY + _days(2)),
        (TODAY - _days(1), TODAY + _days(3), TODAY + _days(3)),  # 17track's newer day
        (TODAY + _days(2), TODAY + _days(3), TODAY + _days(2)),  # the mail's, still ahead
        (None, TODAY + _days(3), TODAY + _days(3)),
    ],
)
async def test_the_day_of_a_mail_is_kept_as_for_any_answer_of_the_carrier(
    hass, hass_storage, freezer, day, track17_day, shown
):
    """Only status, words and history stay the shop's: the day is DHL's usual handling."""
    await _prepared(hass, freezer)
    order = _ali(ALI_A, first=day)
    if track17_day:
        order.track17_result = _result(MOVING, "In transit", first=track17_day)
    carrier = FakeCarrier(_announced())
    coord = await _coordinator(hass, hass_storage, [order], carrier)
    for _ in range(2):
        await _refresh(hass, coord)
        result = coord.store.get(ALI_A).result
        assert (result.status, result.eta_date) == (MOVING, shown)
        freezer.tick(timedelta(minutes=61))
    assert carrier.calls == 2
    await coord.async_shutdown()


async def test_a_mail_about_one_order_of_the_box_does_not_part_it(hass, hass_storage, freezer):
    """Some mails about a box name one of its orders only. The card groups by status, so
    that order left the row until the next lookup."""
    await _prepared(hass, freezer)
    carrier = FakeCarrier(_announced())
    coord = await _coordinator(hass, hass_storage, [_ali(ALI_A), _ali(ALI_B)], carrier)
    await _refresh(hass, coord)
    seen = [{p.status for p in coord.store.parcels.values()}]
    freezer.tick(timedelta(minutes=30))
    async with coord._lock:
        _import(coord, _parcel_mail(ALI_B), NOW + timedelta(minutes=30))
    seen.append({p.status for p in coord.store.parcels.values()})
    freezer.tick(timedelta(minutes=61))
    await _refresh(hass, coord)
    seen.append({p.status for p in coord.store.parcels.values()})
    assert seen == [{MOVING}] * 3
    await coord.async_shutdown()


async def test_a_box_an_older_version_set_back_comes_together_again(hass, hass_storage, freezer):
    """Stored as "Bestellt" by an older version; a mail brings one order forward: with the
    next answer of the carrier the others follow, instead of taking it back."""
    await _prepared(hass, freezer)
    carrier = FakeCarrier(_announced())
    orders = [_ali(ALI_A, status=PRE), _ali(ALI_B, status=PRE)]
    coord = await _coordinator(hass, hass_storage, orders, carrier)
    await _refresh(hass, coord)
    assert {p.status for p in coord.store.parcels.values()} == {PRE}
    freezer.tick(timedelta(minutes=30))
    async with coord._lock:
        _import(coord, _parcel_mail(ALI_B), NOW + timedelta(minutes=30))
    freezer.tick(timedelta(minutes=61))
    await _refresh(hass, coord)
    assert {(p.status, p.result.status_text) for p in coord.store.parcels.values()} == {
        (MOVING, "Im Versandzentrum")
    }
    await coord.async_shutdown()


async def test_an_order_that_is_only_ordered_follows_the_carrier(hass, hass_storage, freezer):
    await _prepared(hass, freezer)
    coord = await _coordinator(
        hass, hass_storage, [_ali(ALI_A, status=PRE)], FakeCarrier(_announced())
    )
    await _refresh(hass, coord)
    assert coord.store.get(ALI_A).result.status_text == _announced().status_text
    await coord.async_shutdown()


async def test_another_box_on_its_way_says_nothing_about_this_one(hass, hass_storage, freezer):
    await _prepared(hass, freezer)
    other = _ali(ALI_B, "00340999999999999902")
    coord = await _coordinator(
        hass, hass_storage, [_ali(ALI_A, status=PRE), other], FakeCarrier(_announced())
    )
    await _refresh(hass, coord)
    assert coord.store.get(ALI_A).status is PRE
    assert coord.store.get(ALI_B).status is MOVING
    await coord.async_shutdown()


async def test_other_shops_still_follow_the_carrier(hass, hass_storage, freezer):
    """A label bought is "versandt" for many sellers: there the carrier knows better."""
    await _prepared(hass, freezer)
    order = _order(ORDER)
    order.tracking_ref, order.tracking_carrier = DHL, "dhl"
    coord = await _coordinator(hass, hass_storage, [order], FakeCarrier(_announced()))
    await _refresh(hass, coord)
    assert coord.store.get(ORDER).status is PRE
    await coord.async_shutdown()


async def test_an_order_closed_on_its_own_is_not_kept_delivered_by_it(
    hass, hass_storage, freezer
):
    """Only "on its way" is kept: an assumed delivery is opened as before."""
    await _prepared(hass, freezer)
    order = _ali(ALI_A)
    close_unconfirmed(order, NOW - _days(1))
    coord = await _coordinator(hass, hass_storage, [order], FakeCarrier(_announced()))
    await _refresh(hass, coord)
    assert (coord.store.get(ALI_A).status, coord.store.get(ALI_A).assumed_delivered) == (
        PRE, False
    )
    await coord.async_shutdown()


async def test_a_number_the_carrier_does_not_know_yet_leaves_the_status(
    hass, hass_storage, freezer
):
    await _prepared(hass, freezer)

    class Unknown(FakeCarrier):
        async def fetch(self, number, postcode):
            raise NotFound(number)

    coord = await _coordinator(hass, hass_storage, [_ali(ALI_A)], Unknown())
    await _refresh(hass, coord)
    assert coord.store.get(ALI_A).status is MOVING
    await coord.async_shutdown()
