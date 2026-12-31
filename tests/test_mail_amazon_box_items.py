"""Issue #55: Amazon packs several orders into one box, and the box's mails name only one
of them (and maybe a second one in the tracking link). An order the mail shows only by
its items comes along as well, if its stored items (article number and quantity) all lie
in the box. In doubt nothing is closed.

All order numbers, ids and items are made up.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    async_capture_events,
    async_mock_service,
)

from custom_components.parcel_tracker.carriers.base import BERLIN
from custom_components.parcel_tracker.const import EVENT_STATUS_CHANGED
from custom_components.parcel_tracker.coordinator import _ParsedMail
from custom_components.parcel_tracker.mail import parse_mail
from custom_components.parcel_tracker.mail.apply import along_by_items, apply_update
from custom_components.parcel_tracker.mail.base import MailResult, MailUpdate
from custom_components.parcel_tracker.models import OrderItem, ParcelStatus

from .test_coordinator_notify import _start
from .test_mail_amazon_items import _item, _msg, _page
from .test_order_closing import _coordinator, _refresh

A, B, C = "AMZ99911111111111111", "AMZ99922222222222222", "AMZ99933333333333333"
OTHER_CARRIER_ORDER = "EBAY12-34567-89012"
ID_A, ID_B, ID_C = "TaAaAa9aA", "TbBbBb9bB", "TcCcCc9cC"
NOW = datetime(2026, 12, 24, 18, 0, tzinfo=BERLIN)
ORDERED = ParcelStatus.PRE_TRANSIT
SHIPPED = ParcelStatus.IN_TRANSIT
OUT = ParcelStatus.OUT_FOR_DELIVERY
DELIVERED = ParcelStatus.DELIVERED
# Made-up items, one article each.
LAMP = OrderItem("B0LAMP0001", 1, "Alphamarke Leselampe")
CABLE = OrderItem("B0CABLE002", 1, "Betamarke Kabel 2 m")
SOAP = OrderItem("B0SOAP0003", 1, "Gammamarke Seife")
SOAP_2 = OrderItem("B0SOAP0003", 2, "Gammamarke Seife")
PLAIN = OrderItem(None, 1, "Betamarke Kabel 2 m")


def _shipped(number: str, shipment: str | None, *items: OrderItem, hour: int = 9):
    return MailUpdate(
        number,
        "amazon",
        SHIPPED,
        NOW.replace(day=22, hour=hour),
        title=items[0].title if items else None,
        shipment_id=shipment,
        items=tuple(items),
    )


def _ordered(number: str, *items: OrderItem):
    return MailUpdate(
        number,
        "amazon",
        ORDERED,
        NOW.replace(day=21),
        title=items[0].title,
        items=tuple(items),
    )


def _box(status, *items: OrderItem, number: str = A, shipment: str | None = ID_A, **more):
    """The mail about the box: it names order ``number`` and lists the box's items."""
    return MailUpdate(
        number,
        "amazon",
        status,
        more.pop("sent_at", NOW),
        title=items[0].title if items else None,
        shipment_id=shipment,
        delivered_at=NOW if status is DELIVERED else None,
        items=tuple(items),
        **more,
    )


def _run(*updates: MailUpdate, parcels: dict | None = None) -> dict:
    parcels = {} if parcels is None else parcels
    for update in updates:
        apply_update(parcels, update, NOW)
    return parcels


def _mail(parcels: dict, *updates: MailUpdate) -> list:
    """Apply one mail's updates as the coordinator does: with the orders that came along."""
    return [apply_update(parcels, u, NOW) for u in along_by_items(parcels, list(updates))]


def _along(parcels: dict, updates: list) -> list:
    """The updates along_by_items adds to the mail's own."""
    return along_by_items(parcels, updates)[len(updates) :]


def _status(parcels: dict) -> dict:
    return {n: p.status for n, p in parcels.items()}


# ----- what comes along -----
def test_an_order_with_its_own_box_id_comes_along_by_its_items():
    # (RPomsel: A and B each had their own "Versendet" with their own id; the box's mails
    # name A only, B only as an item)
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    _mail(parcels, _box(DELIVERED, LAMP, CABLE))
    assert _status(parcels) == {A: DELIVERED, B: DELIVERED}


def test_two_orders_shown_only_by_their_items_come_along():
    # (Sven242: B and C only as items in the box of A)
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE), _shipped(C, None, SOAP))
    _mail(parcels, _box(DELIVERED, LAMP, CABLE, SOAP))
    assert _status(parcels) == {A: DELIVERED, B: DELIVERED, C: DELIVERED}


def test_out_for_delivery_takes_the_order_along_as_well():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    _mail(parcels, _box(OUT, LAMP, CABLE))
    assert _status(parcels) == {A: OUT, B: OUT}
    _mail(parcels, _box(DELIVERED, LAMP, CABLE))
    assert _status(parcels) == {A: DELIVERED, B: DELIVERED}


def test_the_order_that_came_along_keeps_its_name_id_and_items():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    before = parcels[B].name
    _mail(parcels, _box(DELIVERED, LAMP, CABLE))
    assert (parcels[B].name, parcels[B].shipment_ids, parcels[B].items) == (
        before,
        [ID_B],
        [CABLE],
    )
    assert parcels[A].shipment_ids == [ID_A]


def test_the_order_of_the_text_keeps_only_its_own_items():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    _mail(parcels, _box(OUT, LAMP, CABLE))
    assert parcels[A].items == [LAMP]


def test_without_an_order_coming_along_the_updates_stay_as_they_are():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    updates = [_box(DELIVERED, LAMP, SOAP)]
    assert along_by_items(parcels, updates) is updates


def test_the_update_comes_along_without_id_title_and_items():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    [extra] = _along(parcels, [_box(DELIVERED, LAMP, CABLE)])
    assert (extra.number, extra.status, extra.along) == (B, DELIVERED, True)
    assert (extra.shipment_id, extra.title, extra.items, extra.seller) == (None, None, (), None)


def test_an_order_whose_link_the_mail_names_is_not_taken_twice():
    # B came along by the tracking link already (``parse_amazon``): no second update.
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    linked = _box(DELIVERED, number=B, shipment=ID_B, along=True)
    assert _along(parcels, [_box(DELIVERED, LAMP, CABLE), linked]) == []


# ----- in doubt nothing -----
def test_an_order_whose_item_is_not_in_the_box_stays():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    _mail(parcels, _box(DELIVERED, LAMP, SOAP))
    assert _status(parcels) == {A: DELIVERED, B: SHIPPED}


def test_an_order_with_more_than_the_box_holds_stays():
    # B ordered two, the box holds one ("Menge: 2" may come as 1 + 1 in two boxes).
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, SOAP_2))
    _mail(parcels, _box(DELIVERED, LAMP, SOAP))
    assert _status(parcels) == {A: DELIVERED, B: SHIPPED}


def test_an_order_only_partly_in_the_box_stays():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE, SOAP))
    _mail(parcels, _box(DELIVERED, LAMP, CABLE))
    assert _status(parcels) == {A: DELIVERED, B: SHIPPED}


def test_a_box_whose_items_have_no_article_number_takes_nothing_along():
    # (a mail without HTML part, or an item the mail names only by its name)
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    _mail(parcels, _box(DELIVERED, LAMP, PLAIN))
    assert _status(parcels) == {A: DELIVERED, B: SHIPPED}


def test_an_order_without_stored_article_numbers_stays():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, PLAIN))
    _mail(parcels, _box(DELIVERED, LAMP, CABLE))
    assert _status(parcels) == {A: DELIVERED, B: SHIPPED}


def test_an_order_without_stored_items_stays():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B))
    _mail(parcels, _box(DELIVERED, LAMP, CABLE))
    assert _status(parcels) == {A: DELIVERED, B: SHIPPED}


def test_an_order_not_shipped_yet_stays():
    parcels = _run(_shipped(A, ID_A, LAMP), _ordered(B, CABLE))
    _mail(parcels, _box(DELIVERED, LAMP, CABLE))
    assert _status(parcels) == {A: DELIVERED, B: ORDERED}


def test_an_order_delivered_already_is_not_touched():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    parcels[B].result.status = DELIVERED
    assert _along(parcels, [_box(OUT, LAMP, CABLE)]) == []


def test_an_order_further_on_than_the_mail_is_not_taken_back():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    parcels[B].result.status = OUT
    assert _along(parcels, [_box(OUT, LAMP, CABLE)]) == []


def test_two_orders_of_the_same_article_with_one_in_the_box_both_stay():
    # Which of them is in the box is not told: none.
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, SOAP), _shipped(C, ID_C, SOAP))
    _mail(parcels, _box(DELIVERED, LAMP, SOAP))
    assert _status(parcels) == {A: DELIVERED, B: SHIPPED, C: SHIPPED}


def test_an_unknown_order_of_the_text_takes_nothing_along():
    # What the order of the text holds is not known: the box's items may all be its own.
    parcels = _run(_shipped(B, ID_B, CABLE))
    _mail(parcels, _box(DELIVERED, LAMP, CABLE))
    assert parcels[B].status is SHIPPED


def test_the_items_of_the_order_of_the_text_are_its_own():
    # The box holds only A's items, B ordered the same article: B stays.
    parcels = _run(_shipped(A, ID_A, CABLE), _shipped(B, ID_B, CABLE))
    _mail(parcels, _box(DELIVERED, CABLE))
    assert _status(parcels) == {A: DELIVERED, B: SHIPPED}


def test_a_box_mail_sent_before_the_orders_own_mail_takes_nothing_along():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE, hour=12))
    early = _box(DELIVERED, LAMP, CABLE, sent_at=NOW.replace(day=22, hour=10))
    assert _along(parcels, [early]) == []


def test_an_order_with_two_open_entries_stays():
    # Which of its boxes was in it is not told.
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE), _shipped(B, ID_C, SOAP))
    assert len([n for n in parcels if n.startswith(B)]) == 2
    assert _along(parcels, [_box(DELIVERED, LAMP, CABLE)]) == []


def test_a_mail_about_several_orders_in_the_text_takes_nothing_along():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE), _shipped(C, ID_C, SOAP))
    updates = [_box(DELIVERED, LAMP, SOAP), _box(DELIVERED, CABLE, number=B, shipment=ID_B)]
    assert _along(parcels, updates) == []


def test_a_mail_that_is_no_delivery_takes_nothing_along():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    assert _along(parcels, [_box(SHIPPED, LAMP, CABLE)]) == []


def test_another_shop_takes_nothing_along():
    update = MailUpdate(OTHER_CARRIER_ORDER, "ebay", DELIVERED, NOW, items=(LAMP, CABLE))
    parcels = _run(_shipped(B, ID_B, CABLE))
    assert _along(parcels, [update]) == []


def test_a_mail_without_items_takes_nothing_along():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    assert _along(parcels, [_box(DELIVERED)]) == []


# ----- the box must be known as one of the order of the text -----
def test_an_unknown_further_box_of_the_order_takes_nothing_along():
    # A's first box is known, the "Versendet" of its second one was never read: all in it
    # may be A's own, though B has the same article on its way.
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    _mail(parcels, _box(DELIVERED, CABLE, shipment=ID_C))
    assert parcels[B].status is SHIPPED


def test_an_unknown_further_box_with_the_same_article_again_takes_nothing_along():
    # The second box holds the lamp once more: its id says that it is another box.
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    _mail(parcels, _box(DELIVERED, LAMP, CABLE, shipment=ID_C))
    assert parcels[B].status is SHIPPED


def test_a_box_without_id_and_without_the_orders_items_takes_nothing_along():
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    _mail(parcels, _box(DELIVERED, CABLE, shipment=None))
    assert parcels[B].status is SHIPPED


def test_a_box_without_id_is_known_by_the_orders_items_in_it():
    # (the tracking link may name another order: the text's order has no id then)
    parcels = _run(_shipped(A, ID_A, LAMP), _shipped(B, ID_B, CABLE))
    _mail(parcels, _box(DELIVERED, LAMP, CABLE, shipment=None))
    assert _status(parcels) == {A: DELIVERED, B: DELIVERED}


def test_an_order_known_without_an_id_is_known_by_its_items():
    parcels = _run(_shipped(A, None, LAMP), _shipped(B, ID_B, CABLE))
    _mail(parcels, _box(DELIVERED, LAMP, CABLE))
    assert _status(parcels) == {A: DELIVERED, B: DELIVERED}


def test_an_item_linked_only_by_its_picture_still_comes_along():
    """RPomsel's mails: the links to the items go through Amazon's redirect, and the
    delivery mail links an item only by its picture, its name is plain text."""

    def mail(kind, order, shipment, *items, hour):
        link = f"https://www.amazon.de/progress-tracker/package?orderId={order}&amp;shipmentId={shipment}"
        return parse_mail(_msg((order, items), subject=f"{kind}: „Alphamarke...“", links=(link,),
                               when=f"Sun, 11 Oct 2026 {hour:02d}:00:00 +0200")).updates

    def picture_only(asin, title):
        return (
            f'<tr><td><a href="{_page(asin)}"><img src="x.jpg" alt="{title}"></a></td></tr>'
            f"<tr><td>{title}</td></tr><tr><td>Menge: 1</td></tr>"
        )

    order_a, order_b = "999-1111111-1111111", "999-2222222-2222222"
    lamp, cable = ("B0LAMP0001", "Alphamarke Leselampe"), ("B0CABLE002", "Betamarke Kabel 2 m")
    parcels = _run(
        *mail("Versendet", order_a, ID_A, _item(lamp[0], title=lamp[1]), hour=6),
        *mail("Versendet", order_b, ID_B, _item(cable[0], title=cable[1]), hour=7),
    )
    both = (_item(lamp[0], title=lamp[1]), _item(cable[0], title=cable[1]))
    _mail(parcels, *mail("In Zustellung", order_a, ID_A, *both, hour=9))
    assert _status(parcels) == {A: OUT, B: OUT}
    pictures = (picture_only(*lamp), picture_only(*cable))
    _mail(parcels, *mail("Zugestellt", order_a, ID_A, *pictures, hour=12))
    assert _status(parcels) == {A: DELIVERED, B: DELIVERED}


# ----- through the coordinator: one box, one push -----
async def test_a_box_with_an_order_shown_by_its_items_is_one_notification(
    hass, hass_storage, freezer
):
    freezer.move_to(NOW + timedelta(minutes=5))
    await hass.config.async_set_time_zone("Europe/Berlin")
    calls = async_mock_service(hass, "notify", "send_message")
    events = async_capture_events(hass, EVENT_STATUS_CHANGED)
    coord = await _coordinator(hass, hass_storage, [])
    await _refresh(hass, coord)
    await _start(hass)
    await _handle(hass, coord, "a", _shipped(A, ID_A, LAMP))
    await _handle(hass, coord, "b", _shipped(B, ID_B, CABLE))
    pushed, told = len(calls), len(events)
    await _handle(hass, coord, "box", _box(DELIVERED, LAMP, CABLE))
    await coord.async_shutdown()
    assert sorted((e.data["number"], e.data["new_status"]) for e in events[told:]) == [
        (A, "delivered"),
        (B, "delivered"),
    ]
    assert len(calls) - pushed == 1


async def _handle(hass, coord, name: str, *updates: MailUpdate) -> None:
    mail = _ParsedMail(message_id=f"<{name}@example.org>", result=MailResult(list(updates)))
    async with coord._lock:
        coord._handle_mail(mail, dt_util.utcnow())
    await hass.async_block_till_done()
