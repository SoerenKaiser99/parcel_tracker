"""Amazon's mail after the pickup ("Abgeholt: …", issue #125).

``pickup-point@amazon.de`` confirms that a parcel was taken out of an Amazon Locker (or
handed over at another pickup point): the order is "Zugestellt". The mail lists no items;
only the tracking link tells which box of the order it was. In doubt nothing is closed.
"""

from datetime import datetime, timedelta
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_mock_service,
)

from custom_components.parcel_tracker.carriers.base import BERLIN
from custom_components.parcel_tracker.const import (
    CONF_NOTIFY_TARGETS,
    DOMAIN,
    EVENT_STATUS_CHANGED,
)
from custom_components.parcel_tracker.coordinator import ParcelCoordinator
from custom_components.parcel_tracker.mail import parse_mail
from custom_components.parcel_tracker.mail.apply import apply_update
from custom_components.parcel_tracker.mail.base import MailUpdate
from custom_components.parcel_tracker.models import OrderItem, ParcelStatus
from custom_components.parcel_tracker.store import ParcelStore

ORDER_ID = "999-9999999-9999999"
ORDER = "AMZ99999999999999999"
SECOND = f"{ORDER}P2"
SENT = datetime(2026, 12, 29, 21, 37, 3, tzinfo=BERLIN)
PHONE = "notify.mobile_app_handy"
SENSOR = "Beispiel Bodenfeuchtesensor, 3er-Pack"
CUT = "Beispiel Bodenfeuchtesensor, 3er-Pa..."
LAMP = "Musterlampe mit Fernbedienung"

WAITS = ParcelStatus.AWAITING_PICKUP
MOVES = ParcelStatus.IN_TRANSIT
DONE = ParcelStatus.DELIVERED


def _mail(subject=f"Abgeholt: {CUT}", shipment=None, head="Dein Paket wurde abgeholt",
          sender="pickup-point@amazon.de", sent=SENT) -> EmailMessage:
    """The mail as issue #125 shows it: a text part and an HTML part, no list of items."""
    link = "https://www.amazon.de/gp/css/order-details?orderId=" + ORDER_ID
    if shipment:
        link = (
            "https://www.amazon.de/progress-tracker/package?orderId="
            f"{ORDER_ID}&shipmentId={shipment}"
        )
    lines = [
        "Meine Bestellungen", "Mein Konto", "Erneut kaufen", head, "Heute abgeholt",
        "Amazon Locker - Musterstraße Musterstraße 1 Musterstadt , 12345",
        "Bestellnr.\n" + ORDER_ID,
    ]
    msg = EmailMessage()
    msg["From"] = f'"Amazon" <{sender}>'
    msg["To"] = "adresse1@example.org"
    msg["Subject"] = subject
    msg["Date"] = sent
    msg["Message-ID"] = f"<collected-{shipment}@example.org>"
    msg.set_content("\n\n".join([*lines, f"Bestelldetails anzeigen\n{link}"]))
    html = "".join(f"<p>{line}</p>" for line in lines)
    html += f'<p><a href="{link.replace("&", "&amp;")}">Bestelldetails anzeigen</a></p>'
    msg.add_alternative(f"<html><body>{html}</body></html>", subtype="html")
    return BytesParser(policy=policy.default).parsebytes(msg.as_bytes())


def _collected(**fields) -> MailUpdate:
    [update] = parse_mail(_mail(**fields)).updates
    return update


def _told(parcels, status, title, shipment=None, days=3):
    """A mail about a box that came ``days`` days before the pickup."""
    at = SENT - timedelta(days=days)
    fields = {"delivered_at": at} if status is DONE else {}
    update = MailUpdate(ORDER, "amazon", status, at, title=title, shipment_id=shipment, **fields)
    return apply_update(parcels, update, at)


def _two_boxes(first, second, ids=(None, None), titles=(SENSOR, LAMP)):
    """An order in two boxes, sent one after the other, each now in the given status."""
    parcels = {}
    for title, shipment, days in zip(titles, ids, (6, 5), strict=True):
        _told(parcels, MOVES, title, shipment or f"Tmp{title[:3]}{days}", days)
    assert list(parcels) == [ORDER, SECOND]
    at = SENT - timedelta(days=1)
    for number, shipment, status in zip(parcels, ids, (first, second), strict=True):
        parcel = parcels[number]
        parcel.shipment_ids = [shipment] if shipment else []
        if status is not MOVES:
            update = MailUpdate(ORDER, "amazon", status, at, title=parcel.mail_title)
            if status is DONE:
                update.delivered_at = at
            parcels_of_it = {number: parcel}
            apply_update(parcels_of_it, update, at)
    assert _states(parcels) == (first, second)
    return parcels


def _states(parcels):
    return tuple(p.status for p in parcels.values())


# ----- what the mail tells -----
@pytest.mark.parametrize(
    ("subject", "title"),
    [
        (f"Abgeholt: {CUT}", "Beispiel Bodenfeuchtesensor, 3er-Pa…"),
        (f"Abgeholt: {LAMP}", LAMP),
        (f"Abgeholt: „{LAMP}“", LAMP),
        ("Abgeholt: 2 Artikel", None),
        ("Abgeholt: 1 Artikel", None),
    ],
)
def test_the_mail_sets_the_order_delivered(subject, title):
    result = parse_mail(_mail(subject))
    assert result.amazon is True
    [u] = result.updates
    assert (u.number, u.carrier, u.status) == (ORDER, "amazon", DONE)
    assert (u.title, u.delivered_at, u.sent_at) == (title, SENT, SENT)
    assert (u.shipment_id, u.pickup_point, u.pickup_until, u.items) == (None, None, None, ())


def test_the_tracking_link_tells_the_box():
    assert _collected(shipment="Xyz123abc").shipment_id == "Xyz123abc"


@pytest.mark.parametrize(
    "subject",
    ["Nicht abgeholt: Musterlampe", "Dein Paket wurde noch nicht abgeholt", "Abgeholt"],
)
def test_other_subjects_close_nothing(subject):
    assert parse_mail(_mail(subject, head="Dein Paket wurde nicht abgeholt")).updates == []


# ----- one box -----
@pytest.mark.parametrize("shipment", [None, "Xyz123abc"])
def test_the_waiting_order_is_delivered_and_its_place_is_gone(shipment):
    parcels = {}
    _told(parcels, MOVES, SENSOR, "Xyz123abc")
    at = SENT - timedelta(days=1)
    apply_update(
        parcels,
        MailUpdate(ORDER, "amazon", WAITS, at, title=SENSOR, pickup_point="Amazon Locker"),
        at,
    )
    change = apply_update(parcels, _collected(shipment=shipment), SENT)
    assert change.old_status is WAITS
    [order] = parcels.values()
    assert (order.status, order.result.delivered_at) == (DONE, SENT)
    assert order.result.pickup_point is None
    assert order.name == SENSOR
    # The pickup mail read only afterwards never opens it again.
    late = MailUpdate(ORDER, "amazon", WAITS, at, title=SENSOR)
    assert apply_update(parcels, late, SENT) is None
    assert order.status is DONE


def test_number_of_items_never_becomes_the_name():
    parcels = {}
    _told(parcels, WAITS, SENSOR)
    apply_update(parcels, _collected(subject="Abgeholt: 2 Artikel"), SENT)
    assert [(p.name, p.status) for p in parcels.values()] == [(SENSOR, DONE)]


@pytest.mark.parametrize("shipment", [None, "BoxTwo2"])
def test_another_item_never_closes_the_only_box_known(shipment):
    """The mails about the box with the lamp were never read."""
    parcels = {}
    _told(parcels, WAITS, SENSOR)
    update = _collected(subject=f"Abgeholt: {LAMP}", shipment=shipment)
    assert apply_update(parcels, update, SENT) is None
    assert _states(parcels) == (WAITS,)


# ----- an order in two boxes -----
@pytest.mark.parametrize("subject", [f"Abgeholt: {CUT}", "Abgeholt: 2 Artikel"])
@pytest.mark.parametrize("titles", [(SENSOR, LAMP), (SENSOR, SENSOR)])
def test_with_the_id_only_that_box_is_delivered(subject, titles):
    parcels = _two_boxes(WAITS, WAITS, ("BoxOne1", "BoxTwo2"), titles)
    apply_update(parcels, _collected(subject=subject, shipment="BoxTwo2"), SENT)
    assert _states(parcels) == (WAITS, DONE)


def test_a_box_nobody_knew_of_leaves_the_others_waiting():
    parcels = _two_boxes(WAITS, MOVES, ("BoxOne1", "BoxTwo2"))
    apply_update(parcels, _collected(shipment="BoxThree3"), SENT)
    assert _states(parcels) == (WAITS, MOVES, DONE)


@pytest.mark.parametrize("states", [(WAITS, WAITS), (WAITS, MOVES), (MOVES, WAITS)])
@pytest.mark.parametrize("ids", [(None, None), ("BoxOne1", "BoxTwo2")])
def test_without_a_sure_hint_no_box_is_delivered(states, ids):
    """Two items in the subject, no id: either box may be meant (the pickup mail of the
    one on its way may never have been read)."""
    parcels = _two_boxes(*states, ids)
    assert apply_update(parcels, _collected(subject="Abgeholt: 2 Artikel"), SENT) is None
    assert _states(parcels) == states


def test_an_id_no_box_has_closes_none_of_two_without_one():
    parcels = _two_boxes(WAITS, WAITS)
    update = _collected(subject="Abgeholt: 2 Artikel", shipment="BoxThree3")
    assert apply_update(parcels, update, SENT) is None
    assert _states(parcels) == (WAITS, WAITS)


def test_two_boxes_of_one_item_without_an_id_stay_as_they_are():
    parcels = _two_boxes(WAITS, WAITS, titles=(SENSOR, SENSOR), ids=("BoxOne1", "BoxTwo2"))
    assert apply_update(parcels, _collected(), SENT) is None
    assert _states(parcels) == (WAITS, WAITS)


def test_the_item_tells_the_box_without_an_id():
    parcels = _two_boxes(WAITS, WAITS, ("BoxOne1", "BoxTwo2"))
    apply_update(parcels, _collected(subject=f"Abgeholt: {LAMP}"), SENT)
    assert _states(parcels) == (WAITS, DONE)


def test_an_item_no_box_names_closes_none():
    parcels = _two_boxes(WAITS, MOVES)
    assert apply_update(parcels, _collected(subject="Abgeholt: Beispielbuch"), SENT) is None
    assert _states(parcels) == (WAITS, MOVES)


@pytest.mark.parametrize("subject", ["Abgeholt: 2 Artikel", f"Abgeholt: {CUT}"])
@pytest.mark.parametrize("state", [WAITS, MOVES])
def test_the_last_open_box_is_not_taken_for_the_one_collected(subject, state):
    """The box collected may be the closed one: its carrier told the delivery first."""
    parcels = _two_boxes(DONE, state, titles=(SENSOR, SENSOR))
    assert apply_update(parcels, _collected(subject=subject), SENT) is None
    assert _states(parcels) == (DONE, state)


# ----- an order that is only ordered: the mail lists no items -----
def _ordered(title, *items):
    at = SENT - timedelta(days=8)
    parcels = {}
    update = MailUpdate(ORDER, "amazon", ParcelStatus.PRE_TRANSIT, at, title=title, items=items)
    apply_update(parcels, update, at)
    return parcels


@pytest.mark.parametrize("shipment", [None, "BoxOne1"])
@pytest.mark.parametrize(
    ("title", "items"),
    [
        (SENSOR, (OrderItem("B0AAAAAAA1", 1, SENSOR), OrderItem("B0AAAAAAA2", 1, LAMP))),
        (SENSOR, (OrderItem("B0AAAAAAA1", 2, SENSOR),)),
        (f"{SENSOR} und 2 weitere Artikel", ()),
    ],
)
def test_what_is_still_to_come_is_not_delivered(title, items, shipment):
    parcels = _ordered(title, *items)
    assert apply_update(parcels, _collected(shipment=shipment), SENT) is None
    assert _states(parcels) == (ParcelStatus.PRE_TRANSIT,)


@pytest.mark.parametrize("shipment", [None, "BoxOne1"])
@pytest.mark.parametrize(
    ("subject", "items"),
    [
        (f"Abgeholt: {CUT}", (OrderItem("B0AAAAAAA1", 1, SENSOR),)),
        (f"Abgeholt: {CUT}", ()),
        ("Abgeholt: 2 Artikel",
         (OrderItem("B0AAAAAAA1", 1, SENSOR), OrderItem("B0AAAAAAA2", 1, LAMP))),
    ],
)
def test_an_order_collected_as_a_whole_is_delivered(subject, items, shipment):
    """Its "Versendet" and pickup mails were never read."""
    parcels = _ordered(SENSOR, *items)
    apply_update(parcels, _collected(subject=subject, shipment=shipment), SENT)
    assert _states(parcels) == (DONE,)


def test_a_copy_of_the_mail_does_not_close_the_other_box():
    """Forwarded by hand, without the link: the same mail once more."""
    parcels = _two_boxes(WAITS, WAITS, ("BoxOne1", "BoxTwo2"))
    subject = "Abgeholt: 2 Artikel"
    apply_update(parcels, _collected(subject=subject, shipment="BoxOne1"), SENT)
    assert _states(parcels) == (DONE, WAITS)
    assert apply_update(parcels, _collected(subject=subject), SENT) is None
    assert _states(parcels) == (DONE, WAITS)


# ----- mailbox to notification -----
class _Mailbox:
    def __init__(self):
        self.mails = []

    def fetch_unseen(self):
        mails, self.mails = self.mails, []
        return mails

    def finish(self, dispositions, move):
        pass


async def test_the_pickup_is_told_once(hass, freezer):
    freezer.move_to(SENT + timedelta(minutes=5))
    mailbox = _Mailbox()
    entry = MockConfigEntry(
        domain=DOMAIN, data={"postcode": "10115"}, options={CONF_NOTIFY_TARGETS: [PHONE]}
    )
    entry.add_to_hass(hass)
    hass.states.async_set(PHONE, "unknown")
    store = ParcelStore(hass)
    await store.async_load()
    store.parcels.update(_two_boxes(WAITS, WAITS, ("BoxOne1", "BoxTwo2")))
    coord = ParcelCoordinator(hass, entry, store, {}, mailbox)
    calls = async_mock_service(hass, "notify", "send_message")
    events = async_capture_events(hass, EVENT_STATUS_CHANGED)
    await coord.async_refresh()  # the first refresh: no mail import
    mailbox.mails = [("1", _mail(shipment="BoxOne1").as_bytes())]
    await coord.async_refresh()
    await hass.async_block_till_done()
    assert _states(store.parcels) == (DONE, WAITS)
    assert [(e.data["old_status"], e.data["new_status"]) for e in events] == [
        ("awaiting_pickup", "delivered")
    ]
    assert [c.data["message"] for c in calls] == [f"✅ {SENSOR} (Amazon) wurde zugestellt"]
