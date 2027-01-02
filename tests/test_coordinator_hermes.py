"""Hermes parcel redirected to a PaketShop (issue #18): "Abholbereit" is announced
once, the collection afterwards is "Zugestellt"."""

from dataclasses import replace
from datetime import date, timedelta

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_mock_service,
)

from custom_components.parcel_tracker.carriers import hermes as hermes_module
from custom_components.parcel_tracker.carriers.hermes import HermesCarrier, parse_hermes
from custom_components.parcel_tracker.const import (
    CONF_NOTIFY_EVENTS,
    CONF_NOTIFY_TARGETS,
    DOMAIN,
    EVENT_STATUS_CHANGED,
    NOTIFY_EVENTS,
)
from custom_components.parcel_tracker.coordinator import ParcelCoordinator
from custom_components.parcel_tracker.models import ParcelStatus
from custom_components.parcel_tracker.schedule import today_group
from custom_components.parcel_tracker.store import ParcelStore

from .conftest import DAYTIME
from .test_coordinator_mail import FakeMailbox
from .test_hermes import CODE, DELIVERED_FLAG, _event, _shop_history

PHONE = "notify.mobile_app_handy"
NUMBER = "H9999999999999999901"


class AnsweringHermes(HermesCarrier):
    """The real parser behind a canned answer (no network)."""

    def __init__(self):
        self.payload: list = []

    async def fetch(self, number, postcode):
        return parse_hermes(self.payload)


@pytest.mark.parametrize(
    ("waiting", "collected", "flag"),
    [
        ("SHOP_CODE_NOBODY_KNOWS", "COLLECTION_CODE_NOBODY_KNOWS", None),
        ("DELIVERED_PARCELSHOP", "PICKED_UP_BY_RECIPIENT", None),
        ("DELIVERED_PARCELSHOP", "DELIVERED_PARCELSHOP", DELIVERED_FLAG),
        ("PARCELSHOP_ITEMS_FOR_COLLECTION", "COLLECTED", DELIVERED_FLAG),
    ],
    ids=["unknown", "delivered-shop", "delivered-shop-with-flag", "known-with-flag"],
)
async def test_shop_parcel_is_announced_as_ready_once_and_then_as_delivered(
    hass, freezer, waiting, collected, flag
):
    hermes_module._WARNED.clear()
    freezer.move_to(DAYTIME)
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"postcode": "10115"},
        options={CONF_NOTIFY_TARGETS: [PHONE], CONF_NOTIFY_EVENTS: list(NOTIFY_EVENTS)},
    )
    entry.add_to_hass(hass)
    hass.states.async_set(PHONE, "unknown")
    store = ParcelStore(hass)
    await store.async_load()
    carrier = AnsweringHermes()
    coord = ParcelCoordinator(hass, entry, store, {"hermes": carrier})
    carrier.payload = _shop_history("DELIVERY_TOUR_STARTED")
    parcel = await coord.async_add(NUMBER, "hermes", "Schuhe")
    await coord.async_refresh()
    await hass.async_block_till_done()
    assert parcel.status is ParcelStatus.OUT_FOR_DELIVERY
    calls = async_mock_service(hass, "notify", "send_message")
    events = async_capture_events(hass, EVENT_STATUS_CHANGED)

    async def poll(payload):
        carrier.payload = payload
        freezer.tick(timedelta(minutes=10))
        await coord.async_refresh()
        await hass.async_block_till_done()

    for _ in range(3):  # the step is seen on several polls, told once
        await poll(_shop_history("DELIVERY_TOUR_STARTED", waiting, attributes=flag))
    assert parcel.status is ParcelStatus.AWAITING_PICKUP
    assert [e.data["new_status"] for e in events] == ["awaiting_pickup"]
    assert [c.data["message"] for c in calls] == ["📍 Schuhe (Hermes) liegt zur Abholung bereit"]

    for _ in range(2):
        await poll(_shop_history("DELIVERY_TOUR_STARTED", waiting, collected, flag))
    assert parcel.status is ParcelStatus.DELIVERED
    assert [e.data["new_status"] for e in events] == ["awaiting_pickup", "delivered"]
    assert [c.data["message"] for c in calls] == [
        "📍 Schuhe (Hermes) liegt zur Abholung bereit",
        "✅ Schuhe (Hermes) wurde zugestellt",
    ]


def _tour(*codes):
    """An answer with the given steps, newest first."""
    return [{"barcode": CODE, "parcelProgress": [
        _event(code, f"2026-12-30T{20 - n:02d}:00:00Z", code) for n, code in enumerate(codes)
    ]}]


@pytest.mark.parametrize(
    ("code", "status", "keeps_day"),
    [
        ("DELIVERY_ABORTED_LACK_OF_TIME", ParcelStatus.EXCEPTION, False),
        # What must not happen: a parcel still on its way loses the day of its mail.
        ("ARRIVED_AT_DELIVERY_DEPOT", ParcelStatus.AT_DELIVERY_DEPOT, True),
    ],
)
async def test_an_aborted_tour_no_longer_comes_today(hass, freezer, code, status, keeps_day):
    """Issue #123: the day and window of the mail are gone once Hermes gave up for today."""
    hermes_module._WARNED.clear()
    freezer.move_to(DAYTIME)
    entry = MockConfigEntry(domain=DOMAIN, data={"postcode": "10115"})
    entry.add_to_hass(hass)
    store = ParcelStore(hass)
    await store.async_load()
    carrier = AnsweringHermes()
    coord = ParcelCoordinator(hass, entry, store, {"hermes": carrier})
    carrier.payload = _tour("DELIVERY_TOUR_STARTED")
    parcel = await coord.async_add(NUMBER, "hermes", "Schuhe")
    await coord.async_refresh()
    now = dt_util.now()
    today = now.date()
    parcel.result = replace(
        parcel.result, eta_date=today, eta_from=now, eta_to=now + timedelta(hours=4)
    )
    assert today_group(parcel, today) is not None

    async def poll(*codes):
        carrier.payload = _tour(*codes)
        freezer.tick(timedelta(minutes=10))
        await coord.async_refresh()
        await hass.async_block_till_done()

    await poll(code, "DELIVERY_TOUR_STARTED")
    assert parcel.status is status
    window = (parcel.result.eta_date, parcel.result.eta_from, parcel.result.eta_to)
    if keeps_day:
        assert window == (today, now, now + timedelta(hours=4))
        assert today_group(parcel, today) is not None
        return
    assert window == (None, None, None)
    assert today_group(parcel, today) is None

    freezer.tick(timedelta(days=1))
    await poll("DELIVERY_TOUR_STARTED", code, "DELIVERY_TOUR_STARTED")
    assert parcel.status is ParcelStatus.OUT_FOR_DELIVERY
    assert today_group(parcel, dt_util.now().date()) is not None


ABORTED = ("DELIVERY_ABORTED_LACK_OF_TIME", "2026-09-29T16:00:00Z")
TUESDAY, WEDNESDAY, FRIDAY = date(2026, 9, 29), date(2026, 9, 30), date(2026, 10, 2)


def _hermes_mail(body, sent):
    return (
        "From: Hermes <noreply@paketankuendigung.myhermes.de>\r\n"
        f"Message-ID: <{sent[5:7]}-{sent[17:19]}@example.org>\r\n"
        f"Subject: Wichtige Information zur Zustellung deiner Hermes Sendung\r\nDate: {sent}\r\n"
        "Content-Type: text/plain; charset=utf-8\r\nContent-Transfer-Encoding: 8bit\r\n\r\n"
        f"{body}\r\nSendungsnummer {NUMBER}\r\n"
    ).encode()


NEW_DAY = _hermes_mail(
    "wir schaffen es heute leider nicht.\r\nNeuer Zustelltermin am\r\nMittwoch, 30.09.2026",
    "Tue, 29 Sep 2026 18:05:00 +0200",
)


@pytest.fixture
async def aborted_tour(hass, freezer):
    """A parcel out for delivery on Tuesday 2026-09-29; every message is chosen."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to("2026-09-29 08:00:00+00:00")
    hass.states.async_set(PHONE, "unknown")
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"postcode": "10115"},
        options={CONF_NOTIFY_TARGETS: [PHONE], CONF_NOTIFY_EVENTS: list(NOTIFY_EVENTS)},
    )
    entry.add_to_hass(hass)
    store = ParcelStore(hass)
    await store.async_load()
    carrier, box = AnsweringHermes(), FakeMailbox()
    coord = ParcelCoordinator(hass, entry, store, {"hermes": carrier}, box)
    steps = [_event("DELIVERY_TOUR_STARTED", "2026-09-29T05:10:00Z", "In Zustellung.")]
    carrier.payload = [{"barcode": NUMBER, "parcelProgress": steps}]
    parcel = await coord.async_add(NUMBER, "hermes", "Schuhe")
    await coord.async_refresh()
    parcel.result = replace(parcel.result, eta_date=TUESDAY)
    await hass.async_block_till_done()

    async def poll(at, step=None):
        if step:
            steps.insert(0, _event(*step, step[0]))
        freezer.move_to(at)
        await coord.async_refresh()
        await hass.async_block_till_done()

    async def read(raw):
        box.mails = [("1", raw)]
        for mailbox in coord._mailboxes:
            mailbox.next = dt_util.utcnow()
        await coord.async_import_mail()
        await hass.async_block_till_done()

    return parcel, poll, read


@pytest.mark.parametrize("mail_first", [False, True])
async def test_the_new_day_of_a_mail_outlives_the_aborted_tour(hass, aborted_tour, mail_first):
    """Hermes goes on answering "aborted" until the next tour: the new day stays, and the
    problem is told once at most (never if the mail was read first)."""
    parcel, poll, read = aborted_tour
    calls = async_mock_service(hass, "notify", "send_message")
    if not mail_first:
        await poll("2026-09-29 16:10:00+00:00", ABORTED)
        assert (parcel.status, parcel.result.eta_date) == (ParcelStatus.EXCEPTION, None)
    await read(NEW_DAY)
    await poll("2026-09-29 18:00:00+00:00", ABORTED if mail_first else None)
    await poll("2026-09-29 20:00:00+00:00")
    assert (parcel.status, parcel.result.eta_date) == (ParcelStatus.IN_TRANSIT, WEDNESDAY)
    problems = [c for c in calls if "⚠️" in c.data["message"]]
    assert len(problems) == (0 if mail_first else 1)

    # The next tour fails as well: now that day no longer holds either.
    await poll("2026-09-30 06:00:00+00:00", ("DELIVERY_TOUR_STARTED", "2026-09-30T05:10:00Z"))
    assert (parcel.status, parcel.result.eta_date) == (ParcelStatus.OUT_FOR_DELIVERY, WEDNESDAY)
    await poll("2026-09-30 16:10:00+00:00", (ABORTED[0], "2026-09-30T16:00:00Z"))
    assert (parcel.status, parcel.result.eta_date) == (ParcelStatus.EXCEPTION, None)


async def test_a_mail_that_it_comes_today_beats_the_abort_of_the_day_before(hass, aborted_tour):
    """Hermes may still answer yesterday's "aborted" when the mail of the new tour is read."""
    parcel, poll, read = aborted_tour
    calls = async_mock_service(hass, "notify", "send_message")
    await poll("2026-09-29 16:10:00+00:00", ABORTED)
    await poll("2026-09-30 06:00:00+00:00")
    today = _hermes_mail("Deine Sendung kommt heute.", "Wed, 30 Sep 2026 07:55:00 +0200")
    await read(today.replace(b"Wichtige Information zur Zustellung deiner Hermes Sendung",
                             b"Deine Sendung kommt heute."))
    await poll("2026-09-30 07:30:00+00:00")
    assert (parcel.status, parcel.result.eta_date) == (ParcelStatus.OUT_FOR_DELIVERY, WEDNESDAY)
    assert len([c for c in calls if "⚠️" in c.data["message"]]) == 1


@pytest.mark.parametrize(
    ("code", "day"), [(ABORTED[0], FRIDAY), ("RETURN_TO_SENDER", None)]
)
async def test_a_problem_without_a_new_mail_stays_a_problem(aborted_tour, code, day):
    """A tour before the day announced: "out for delivery" is over, the later day holds.
    A parcel on its way back comes on no day."""
    parcel, poll, _ = aborted_tour
    parcel.result = replace(parcel.result, eta_date=FRIDAY)
    for at in ("2026-09-29 16:10:00+00:00", "2026-09-29 18:00:00+00:00"):
        await poll(at, (code, ABORTED[1]) if "16:10" in at else None)
        assert (parcel.status, parcel.result.eta_date) == (ParcelStatus.EXCEPTION, day)
