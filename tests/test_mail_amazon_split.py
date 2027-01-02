"""An Amazon order split into its boxes by article number and quantity.

The order's mail lists every item of the order, a box's mail the items in that box (see
test_mail_amazon_items.py). The order's first box keeps the order's own entry ("AMZ…"),
so a sensor never changes its number; what the box does not hold stays "Bestellt" in an
entry of its own ("…P2"), which the next box takes over in turn. All values are invented,
those of the real sequence at the end by the anonymiser.
"""

from dataclasses import replace
from datetime import date, datetime, timedelta

import pytest
from pytest_homeassistant_custom_component.common import (
    async_capture_events,
    async_mock_service,
)

from custom_components.parcel_tracker.carriers.base import BERLIN
from custom_components.parcel_tracker.const import EVENT_PARCEL_ADDED, EVENT_STATUS_CHANGED
from custom_components.parcel_tracker.mail import parse_mail
from custom_components.parcel_tracker.mail.apply import (
    apply_update,
    close_unconfirmed,
    fold_delivered,
)
from custom_components.parcel_tracker.mail.base import MailUpdate
from custom_components.parcel_tracker.models import OrderItem, Parcel, ParcelStatus, name_parts

from .test_coordinator_notify import _start
from .test_mail_amazon_items import NUMBER, ORDER, _item, _msg, _redirect
from .test_mail_amazon_shipment import _replay
from .test_order_closing import _coordinator, _refresh

CABLE, LAMP, TAPE = "B0KABEL001", "B0LAMPE001", "B0MASSBAND"
TITLES = {
    TAPE: "Beispiel-Maßband 5 m mit Feststellknopf",
    CABLE: "Beispiel-Kabel 2 m geflochten",
    LAMP: "Beispiel-Lampe mit Klemme",
}
P2, P3 = f"{NUMBER}P2", f"{NUMBER}P3"
NOW = datetime(2026, 10, 11, 9, 0, tzinfo=BERLIN)
DAY = {n: f"{d} Oct 2026 08:00:00 +0200" for n, d in enumerate(("Fri, 09", "Sat, 10",
                                                               "Sun, 11", "Mon, 12"))}


def _items(*articles: tuple[str, int]) -> tuple[str, ...]:
    return tuple(_item(a, n, TITLES[a]) for a, n in articles)


def _ordered(*articles: tuple[str, int], when: int = 0):
    return _msg((ORDER, _items(*articles)), subject="Bestellt: „Beispiel…“", when=DAY[when])


def _box(*articles: tuple[str, int], shipment: str | None, when: int = 1,
         subject: str = "Versendet: „Beispiel…“", html: bool = True):
    links = ()
    if shipment:
        page = f"https://www.amazon.de/progress-tracker/package?orderId={ORDER}"
        links = (_redirect(f"{page}&shipmentId={shipment}"),)
    return _msg((ORDER, _items(*articles)), subject=subject, links=links, when=DAY[when],
                html=html)


def _read(parcels: dict, *mails) -> None:
    for msg in mails:
        for update in parse_mail(msg).updates:
            apply_update(parcels, update, NOW)


def _state(parcels: dict) -> dict:
    """Per entry: status and the items it holds, (article, quantity)."""
    return {
        number: (p.status, [(i.article_id, i.quantity) for i in p.items])
        for number, p in sorted(parcels.items())
    }


ORDERED, SHIPPED = ParcelStatus.PRE_TRANSIT, ParcelStatus.IN_TRANSIT
CANCELLED = ParcelStatus.CANCELLED


# ----- what a box leaves stays ordered -----
def test_the_first_box_keeps_the_order_and_the_rest_stays_ordered():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)))
    order_day = parcels[NUMBER].result.eta_date
    _read(parcels, _box((TAPE, 1), shipment="TAbCdE9fG"))
    assert _state(parcels) == {
        NUMBER: (SHIPPED, [(TAPE, 1)]),
        P2: (ORDERED, [(CABLE, 1), (LAMP, 1)]),
    }
    # Each is named after what it really holds, with how many more there are.
    assert name_parts(parcels[NUMBER]) == (TITLES[TAPE], 0)
    assert name_parts(parcels[P2]) == (TITLES[CABLE], 1)
    rest = parcels[P2]
    # (what the order was: its history, its day, its seller)
    assert [e.text for e in rest.result.events] == ["Bestellt"]
    assert rest.result.eta_date == order_day
    assert rest.sellers == parcels[NUMBER].sellers[:1]
    assert rest.shipment_ids == [] and rest.tracking_ref is None


def test_the_next_box_takes_the_rest_over_and_leaves_what_it_does_not_hold():
    parcels: dict = {}
    _read(
        parcels,
        _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)),
        _box((TAPE, 1), shipment="TAbCdE9fG"),
        _box((CABLE, 1), shipment="TBbCdE9fG", when=2),
    )
    assert _state(parcels) == {
        NUMBER: (SHIPPED, [(TAPE, 1)]),
        P2: (SHIPPED, [(CABLE, 1)]),
        P3: (ORDERED, [(LAMP, 1)]),
    }
    _read(parcels, _box((LAMP, 1), shipment="TCbCdE9fG", when=3))
    assert _state(parcels)[P3] == (SHIPPED, [(LAMP, 1)])
    assert len(parcels) == 3


def test_a_quantity_split_over_two_boxes_is_taken_away_piece_by_piece():
    # "Menge: 2" sent as 1 + 1: the rest holds the second piece.
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 2), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"))
    assert _state(parcels)[P2] == (ORDERED, [(TAPE, 1), (CABLE, 1)])
    _read(parcels, _box((TAPE, 1), (CABLE, 1), shipment="TBbCdE9fG", when=2))
    assert _state(parcels) == {
        NUMBER: (SHIPPED, [(TAPE, 1)]),
        P2: (SHIPPED, [(TAPE, 1), (CABLE, 1)]),
    }


def test_a_box_with_everything_leaves_nothing():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 2), (CABLE, 1)),
          _box((CABLE, 1), (TAPE, 2), shipment="TAbCdE9fG"))
    assert list(parcels) == [NUMBER]


def test_without_article_numbers_nothing_is_split():
    # A box's mail without HTML part: what the box holds is not known for sure.
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment=None, html=False))
    assert list(parcels) == [NUMBER]


def test_a_box_whose_mail_lists_fewer_items_than_its_title_tells_leaves_nothing():
    # What the list leaves out would stay ordered in a rest that never comes.
    parcels: dict = {}
    subject = "Versendet: „Beispiel…“ und 1 weiterer Artikel"
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)),
          _box((TAPE, 1), shipment="TAbCdE9fG", subject=subject))
    assert _state(parcels) == {NUMBER: (SHIPPED, [(TAPE, 1)])}


def test_a_box_whose_mail_lists_as_many_items_as_its_title_tells_leaves_the_rest():
    parcels: dict = {}
    subject = "Versendet: „Beispiel…“ und 1 weiterer Artikel"
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)),
          _box((TAPE, 1), (CABLE, 1), shipment="TAbCdE9fG", subject=subject))
    assert _state(parcels)[P2] == (ORDERED, [(LAMP, 1)])


def test_a_box_that_holds_none_of_the_orders_articles_leaves_nothing():
    # (it is not this order's box: Amazon put another order's items under this number)
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((LAMP, 1), shipment="TAbCdE9fG"))
    assert list(parcels) == [NUMBER]


def test_the_rest_belongs_to_whom_the_order_belongs_and_is_a_gift_if_it_is():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)))
    order = parcels[NUMBER]
    order.owner, order.owner_manual = "person.anna", True
    order.gift, order.gift_for = True, ["person.ben"]
    _read(parcels, _box((TAPE, 1), shipment="TAbCdE9fG"))
    rest = parcels[P2]
    assert (rest.owner, rest.owner_manual, rest.gift, rest.gift_for) == (
        "person.anna", True, True, ["person.ben"]
    )


def test_making_the_rest_is_no_change_of_its_own():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)))
    [update] = parse_mail(_box((TAPE, 1), shipment="TAbCdE9fG")).updates
    change = apply_update(parcels, update, NOW)
    assert (change.parcel.number, change.old_status, change.created) == (NUMBER, ORDERED, False)
    assert not change.announce


# ----- the order of the mails -----
def test_the_orders_mail_read_after_the_box_makes_no_rest():
    # Read late, nothing tells what was cancelled in between: no rest, as before.
    parcels: dict = {}
    _read(parcels, _box((TAPE, 1), shipment="TAbCdE9fG"), _ordered((TAPE, 1), (CABLE, 2)))
    assert _state(parcels) == {NUMBER: (SHIPPED, [(TAPE, 1)])}


def test_the_orders_mail_read_after_all_boxes_leaves_nothing():
    parcels: dict = {}
    _read(
        parcels,
        _box((TAPE, 1), shipment="TAbCdE9fG"),
        _box((CABLE, 1), shipment="TBbCdE9fG", when=2),
        _ordered((TAPE, 1), (CABLE, 1)),
    )
    assert _state(parcels) == {NUMBER: (SHIPPED, [(TAPE, 1)]), P2: (SHIPPED, [(CABLE, 1)])}


def test_the_orders_mail_read_late_makes_no_rest_while_a_box_holds_no_items():
    # The first box's mail had no HTML part: what it holds is not known.
    parcels: dict = {}
    _read(parcels, _box((TAPE, 1), shipment=None, html=False), _ordered((TAPE, 1), (CABLE, 1)))
    assert list(parcels) == [NUMBER]


# ----- mails without Amazon's id -----
def test_shipped_without_id_goes_to_the_rest_by_its_articles():
    parcels: dict = {}
    _read(
        parcels,
        _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)),
        _box((TAPE, 1), shipment="TAbCdE9fG"),
        _box((LAMP, 1), shipment=None, when=2),
    )
    assert _state(parcels) == {
        NUMBER: (SHIPPED, [(TAPE, 1)]),
        P2: (SHIPPED, [(LAMP, 1)]),
        P3: (ORDERED, [(CABLE, 1)]),
    }


def test_a_later_mail_without_id_goes_to_the_box_with_its_articles():
    parcels: dict = {}
    _read(
        parcels,
        _ordered((TAPE, 1), (CABLE, 1)),
        _box((TAPE, 1), shipment="TAbCdE9fG"),
        _box((TAPE, 1), shipment=None, when=2, subject="Zugestellt: „Beispiel…“"),
    )
    assert _state(parcels) == {
        NUMBER: (ParcelStatus.DELIVERED, [(TAPE, 1)]),
        P2: (ORDERED, [(CABLE, 1)]),
    }


def test_shipped_without_id_and_items_goes_to_the_rest():
    # (no further box "…P3" next to a rest that waits for exactly this box)
    parcels: dict = {}
    _read(
        parcels,
        _ordered((TAPE, 1), (CABLE, 1)),
        _box((TAPE, 1), shipment="TAbCdE9fG"),
        _box((CABLE, 1), shipment=None, when=2, html=False,
             subject="Versendet: „Beispiel-Kabel…“"),
    )
    assert [(n, p.status) for n, p in sorted(parcels.items())] == [
        (NUMBER, SHIPPED), (P2, SHIPPED)
    ]


# ----- carriers' mails -----
def _carrier_mail(day: date | None, status=SHIPPED, sent: datetime = NOW) -> MailUpdate:
    return MailUpdate("00340434161234567890", "dhl", status, sent, eta_date=day, shop="amazon")


def _split_order(parcels: dict) -> None:
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"))
    # (the order's mail named the same day as the box's: common for both)
    parcels[P2].result = replace(parcels[P2].result, eta_date=parcels[NUMBER].result.eta_date)


def test_a_carriers_mail_goes_to_the_box_not_to_the_rest_of_the_same_day():
    parcels: dict = {}
    _split_order(parcels)
    day = parcels[NUMBER].result.eta_date
    apply_update(parcels, _carrier_mail(day), NOW)
    assert parcels[NUMBER].tracking_ref == "00340434161234567890"
    assert parcels[P2].tracking_ref is None and parcels[P2].status is ORDERED


def test_a_carriers_mail_for_the_rests_day_alone_is_a_parcel_of_its_own():
    # A carrier carries a box: what is not shipped yet never takes its mail.
    parcels: dict = {}
    _split_order(parcels)
    later = parcels[NUMBER].result.eta_date + timedelta(days=5)
    parcels[P2].result = replace(parcels[P2].result, eta_date=later)
    apply_update(parcels, _carrier_mail(later), NOW)
    assert "00340434161234567890" in parcels
    assert parcels[P2].tracking_ref is None


def test_a_delivered_carrier_parcel_is_folded_into_the_box_not_the_rest():
    parcels: dict = {}
    _split_order(parcels)
    day = parcels[NUMBER].result.eta_date
    delivered = datetime.combine(day, datetime.min.time(), BERLIN) + timedelta(hours=14)
    mail = _carrier_mail(None, ParcelStatus.DELIVERED, delivered)
    # (made before Amazon's box was known: a parcel of its own)
    parcels["00340434161234567890"] = Parcel(
        "00340434161234567890", "dhl", "mail", "Amazon", delivered, delivered
    )
    apply_update(parcels, mail, delivered)
    order = fold_delivered(parcels, parcels["00340434161234567890"], delivered)
    assert order is parcels[NUMBER]
    assert parcels[P2].status is ORDERED


# ----- cancelling -----
def _cancel(title: str) -> MailUpdate:
    """A cancellation of items whose mail names no article number (no HTML part)."""
    return MailUpdate(NUMBER, "amazon", ParcelStatus.CANCELLED, NOW, title=title)


def _cancelled(*articles: tuple[str, int], when: int = 2, html_head: str = ""):
    """Amazon's mail "Artikel erfolgreich storniert": the subject names the first item and
    how many more there are, the HTML part lists each one with its article number and
    quantity."""
    first, count = articles[0]
    more = {1: "", 2: " und 1 weiterer Artikel"}.get(len(articles), f" und {len(articles) - 1}"
                                                     " weitere Artikel")
    msg = _msg((ORDER, _items(*articles)), when=DAY[when], html_head=html_head,
               subject=f"Artikel erfolgreich storniert: {count} „{TITLES[first][:20]}…“{more}")
    msg.replace_header("From", "Amazon.de <order-update@amazon.de>")
    return msg


def test_a_cancellation_lists_the_items_it_cancels():
    [update] = parse_mail(_cancelled((CABLE, 1), (LAMP, 2))).updates
    assert update.status is ParcelStatus.CANCELLED
    assert [(i.article_id, i.quantity) for i in update.items] == [(CABLE, 1), (LAMP, 2)]


def test_cancelling_one_item_of_the_rest_leaves_the_others():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)),
          _box((TAPE, 1), shipment="TAbCdE9fG"))
    [update] = parse_mail(_cancelled((CABLE, 1))).updates
    change = apply_update(parcels, update, NOW)
    # Still "Bestellt", named after what is left: no status, so no news.
    assert (change.parcel, change.old_status) == (parcels[P2], ORDERED)
    assert _state(parcels)[P2] == (ORDERED, [(LAMP, 1)])
    assert name_parts(parcels[P2]) == (TITLES[LAMP], 0)


@pytest.mark.parametrize("quoted", [True, False])
def test_the_subject_of_cancelled_items_takes_only_what_the_mail_lists(quoted):
    """Issue #124, "Stornierte Artikel: …": one item, then two, of an order of four."""
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 2)))
    for articles, when in (((CABLE, 1),), 1), (((TAPE, 1), (LAMP, 1)), 2):
        msg = _cancelled(*articles, when=when)
        named = str(msg["Subject"]).split(": ", 1)[1]
        if not quoted:
            named = named.split(" ", 1)[1].replace("„", "").replace("“", "")
        msg.replace_header("Subject", f"Stornierte Artikel: {named}")
        [update] = parse_mail(msg).updates
        apply_update(parcels, update, NOW)
    assert _state(parcels) == {
        NUMBER: (ORDERED, [(LAMP, 1)]),
        P2: (CANCELLED, [(CABLE, 1)]),
        P3: (CANCELLED, [(TAPE, 1), (LAMP, 1)]),
    }


def test_an_item_cancelled_before_the_first_box_is_in_no_rest():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)))
    [update] = parse_mail(_cancelled((CABLE, 1), when=1)).updates
    apply_update(parcels, update, NOW)
    assert name_parts(parcels[NUMBER]) == (TITLES[TAPE], 1)
    _read(parcels, _box((TAPE, 1), shipment="TAbCdE9fG"),
          _box((LAMP, 1), shipment="TBbCdE9fG", when=3))
    # (the cable is "…P2", cancelled: no entry waits for it, the lamp's box is "…P3")
    assert _state(parcels) == {
        NUMBER: (SHIPPED, [(TAPE, 1)]),
        P2: (CANCELLED, [(CABLE, 1)]),
        P3: (SHIPPED, [(LAMP, 1)]),
    }


def test_a_cancelled_quantity_is_taken_away_piece_by_piece():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 3)), _box((TAPE, 1), shipment="TAbCdE9fG"))
    [update] = parse_mail(_cancelled((CABLE, 2))).updates
    apply_update(parcels, update, NOW)
    assert _state(parcels)[P2] == (ORDERED, [(CABLE, 1)])


def test_cancelling_all_the_rest_holds_cancels_it():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)),
          _box((TAPE, 1), shipment="TAbCdE9fG"))
    [update] = parse_mail(_cancelled((CABLE, 1), (LAMP, 1))).updates
    change = apply_update(parcels, update, NOW)
    assert (change.parcel, change.old_status) == (parcels[P2], ORDERED)
    assert parcels[P2].status is ParcelStatus.CANCELLED
    assert parcels[NUMBER].status is SHIPPED


def test_a_cancellation_of_what_is_shipped_changes_nothing():
    # (what is on its way comes anyway)
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"))
    [update] = parse_mail(_cancelled((TAPE, 1))).updates
    assert apply_update(parcels, update, NOW) is None
    assert _state(parcels) == {NUMBER: (SHIPPED, [(TAPE, 1)]), P2: (ORDERED, [(CABLE, 1)])}


def test_the_same_cancellation_twice_changes_nothing_more():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 2), (LAMP, 1)),
          _box((TAPE, 1), shipment="TAbCdE9fG"))
    [update] = parse_mail(_cancelled((LAMP, 1))).updates
    apply_update(parcels, update, NOW)
    assert apply_update(parcels, update, NOW) is None
    assert _state(parcels)[P2] == (ORDERED, [(CABLE, 2)])


def test_without_article_numbers_the_title_names_the_item_cancelled():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)),
          _box((TAPE, 1), shipment="TAbCdE9fG"))
    change = apply_update(parcels, _cancel(TITLES[CABLE][:20] + "…"), NOW)
    assert change.parcel is parcels[P2]
    assert _state(parcels)[P2] == (ORDERED, [(LAMP, 1)])


def test_without_article_numbers_a_title_of_more_items_cancels_nothing():
    # Which further items are cancelled is not told.
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)),
          _box((TAPE, 1), shipment="TAbCdE9fG"))
    assert apply_update(parcels, _cancel(f"{TITLES[CABLE]} und 1 weiterer Artikel"), NOW) is None
    assert _state(parcels)[P2] == (ORDERED, [(CABLE, 1), (LAMP, 1)])


def test_without_article_numbers_a_title_two_items_begin_with_cancels_nothing():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)),
          _box((TAPE, 1), shipment="TAbCdE9fG"))
    assert apply_update(parcels, _cancel("Beispiel-…"), NOW) is None
    assert parcels[P2].status is ORDERED


def test_cancelling_the_one_item_of_the_rest_by_its_title_cancels_it():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"))
    change = apply_update(parcels, _cancel(TITLES[CABLE]), NOW)
    assert change.parcel is parcels[P2]
    assert parcels[P2].status is ParcelStatus.CANCELLED
    assert parcels[NUMBER].status is SHIPPED


def test_a_copy_of_a_cancellation_of_some_pieces_takes_nothing_more():
    # (a copy forwarded by hand: another message id, the same mail)
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 2)), _box((TAPE, 1), shipment="TAbCdE9fG"))
    [update] = parse_mail(_cancelled((CABLE, 1))).updates
    apply_update(parcels, update, NOW)
    assert apply_update(parcels, update, NOW) is None
    assert _state(parcels)[P2] == (ORDERED, [(CABLE, 1)])


def test_a_box_sent_before_a_cancellation_read_after_it_holds_its_own_items():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)), _cancelled((CABLE, 1), when=2),
          _box((TAPE, 1), shipment="TAbCdE9fG", when=1))
    assert _state(parcels) == {
        NUMBER: (SHIPPED, [(TAPE, 1)]),
        P2: (CANCELLED, [(CABLE, 1)]),
        P3: (ORDERED, [(LAMP, 1)]),
    }


def test_a_copy_of_the_orders_mail_read_late_brings_back_nothing_cancelled():
    parcels: dict = {}
    _read(
        parcels,
        _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)),
        _cancelled((CABLE, 1), when=1),
        _box((TAPE, 1), shipment="TAbCdE9fG", when=2),
        _box((LAMP, 1), shipment="TBbCdE9fG", when=3),
        _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)),
    )
    assert _state(parcels) == {
        NUMBER: (SHIPPED, [(TAPE, 1)]),
        P2: (CANCELLED, [(CABLE, 1)]),
        P3: (SHIPPED, [(LAMP, 1)]),
    }


def test_a_cancellation_naming_the_order_twice_lists_no_items():
    # The same items may be listed under each mention: the title tells the item.
    msg = _cancelled((CABLE, 1))
    twice = _msg((ORDER, _items((CABLE, 1))), (ORDER, _items((CABLE, 1))), when=DAY[2],
                 subject=msg["Subject"])
    twice.replace_header("From", msg["From"])
    [update] = parse_mail(twice).updates
    assert update.items == () and update.title


def test_a_cancellation_naming_the_order_in_its_head_lists_the_items_below():
    msg = _cancelled((CABLE, 1), html_head=f"<p>Bestellnr. {ORDER}</p>")
    [update] = parse_mail(msg).updates
    assert [(i.article_id, i.quantity) for i in update.items] == [(CABLE, 1)]


# ----- what a box holds -----
def test_a_box_with_an_article_the_order_does_not_list_leaves_nothing():
    # (the two mails do not tell the articles alike: what is left is not known for sure)
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)),
          _box((TAPE, 1), (LAMP, 1), shipment="TAbCdE9fG"))
    assert list(parcels) == [NUMBER]


def test_an_order_a_carriers_number_was_told_for_is_split_by_its_first_box():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)))
    day = parcels[NUMBER].result.eta_date
    apply_update(parcels, _carrier_mail(day, ParcelStatus.PRE_TRANSIT), NOW)
    assert parcels[NUMBER].tracking_ref == "00340434161234567890"
    _read(parcels, _box((TAPE, 1), shipment="TAbCdE9fG"))
    rest = parcels[P2]
    assert _state(parcels)[P2] == (ORDERED, [(CABLE, 1)])
    # (the carrier's number and what it told are the box's)
    assert rest.tracking_ref is None
    assert [e.text for e in rest.result.events] == ["Bestellt"]


def test_a_delivery_without_id_never_goes_to_the_rest():
    # Two boxes of one article and a rest of it: the delivery is one of the boxes', which
    # one is not told. What is not shipped yet is never delivered.
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 3)), _box((TAPE, 1), shipment="TAbCdE9fG"),
          _box((TAPE, 1), shipment="TBbCdE9fG", when=2))
    assert _state(parcels)[P3] == (ORDERED, [(TAPE, 1)])
    _read(parcels, _box((TAPE, 1), shipment=None, when=3, subject="Zugestellt: „Anderes…“"))
    assert parcels[P3].status is ORDERED


def test_a_box_is_named_after_its_first_item_with_a_name():
    parcels: dict = {}
    items = (OrderItem(TAPE, 1), OrderItem(CABLE, 1, "Kabel"))
    apply_update(parcels, MailUpdate(NUMBER, "amazon", SHIPPED, NOW, title="Beispiel…",
                                     items=items), NOW)
    assert parcels[NUMBER].name == "Kabel"
    # (the item without a name is one more all the same)
    assert name_parts(parcels[NUMBER]) == ("Kabel", 1)


# ----- a postponed delivery, a closed rest, an item without a name -----
def _postponed(*articles: OrderItem) -> MailUpdate:
    """Amazon's "Versuchte Zustellung" without its id: it is about a box on its way."""
    return MailUpdate(NUMBER, "amazon", SHIPPED, NOW, title="Anderer Artikel", postponed=True,
                      status_text="Zustellung versucht", items=articles)


def test_a_postponed_delivery_without_id_stays_with_the_box_not_the_rest():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"))
    apply_update(parcels, _postponed(), NOW)
    assert parcels[NUMBER].result.status_text == "Zustellung versucht"
    assert parcels[P2].status is ORDERED


def test_a_postponed_delivery_of_a_piece_goes_to_the_box_of_that_article():
    # "Menge: 2" as 1 + 1: the box and the rest both hold the article.
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 2),), _box((TAPE, 1), shipment="TAbCdE9fG"))
    apply_update(parcels, _postponed(OrderItem(TAPE, 1, TITLES[TAPE])), NOW)
    assert parcels[NUMBER].result.status_text == "Zustellung versucht"
    assert parcels[P2].status is ORDERED


def test_a_rest_closed_without_a_delivery_mail_is_split_by_its_next_box():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)),
          _box((TAPE, 1), shipment="TAbCdE9fG"))
    close_unconfirmed(parcels[P2], NOW)
    _read(parcels, _box((CABLE, 1), shipment="TBbCdE9fG", when=3))
    assert _state(parcels)[P2] == (SHIPPED, [(CABLE, 1)])
    # (what is left stays closed as it was: nothing tells it came, nor that it did not)
    assert _state(parcels)[P3] == (ParcelStatus.DELIVERED, [(LAMP, 1)])
    assert parcels[P3].assumed_delivered


def test_the_rest_is_named_after_its_first_item_with_a_name():
    parcels: dict = {}
    items = (OrderItem(TAPE, 1, TITLES[TAPE]), OrderItem(CABLE, 1), OrderItem(LAMP, 1, "Lampe"))
    ordered = MailUpdate(NUMBER, "amazon", ORDERED, NOW - timedelta(days=1), items=items)
    box = MailUpdate(NUMBER, "amazon", SHIPPED, NOW, title="Beispiel…", shipment_id="TAbCdE9fG",
                     items=items[:1])
    for update in (ordered, box):
        apply_update(parcels, update, NOW)
    assert parcels[P2].name == "Lampe"
    nameless = (OrderItem(TAPE, 1, TITLES[TAPE]), OrderItem(CABLE, 1))
    parcels = {}
    for update in (replace(ordered, items=nameless), replace(box, items=nameless[:1])):
        apply_update(parcels, update, NOW)
    assert parcels[P2].name == "Amazon-Sendung"


# ----- mails that are about a box on its way -----
def test_news_about_a_box_without_id_never_goes_to_the_rest():
    # "Lieferungsaktualisierung" stays "Versendet" with a new day: it is the box's news.
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"))
    news = _box((TAPE, 1), shipment=None, when=2, html=False,
                subject="Lieferungsaktualisierung: „Anderes…“")
    [update] = parse_mail(news).updates
    assert update.updates_box and update.status is SHIPPED
    apply_update(parcels, update, NOW)
    assert parcels[P2].status is ORDERED


def test_a_delivery_without_id_items_or_title_goes_to_a_box_also_once_it_is_closed():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"),
          _box((TAPE, 1), shipment="TAbCdE9fG", when=2, subject="Zugestellt: „Beispiel…“"))
    assert parcels[NUMBER].status is ParcelStatus.DELIVERED
    delivered = MailUpdate(NUMBER, "amazon", ParcelStatus.DELIVERED, NOW + timedelta(hours=1))
    apply_update(parcels, delivered, NOW)
    assert parcels[P2].status is ORDERED


def test_a_delivery_without_id_goes_to_the_box_with_its_articles_once_all_are_shipped():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"),
          _box((CABLE, 1), shipment="TBbCdE9fG", when=2),
          _box((CABLE, 1), shipment=None, when=3, subject="Zugestellt: „Anderes…“"))
    assert (parcels[NUMBER].status, parcels[P2].status) == (SHIPPED, ParcelStatus.DELIVERED)


def test_a_copy_of_the_orders_mail_gives_the_rest_not_all_of_the_order_again():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"))
    for update in parse_mail(_ordered((TAPE, 1), (CABLE, 1))).updates:
        apply_update(parcels, replace(update, title=TITLES[CABLE]), NOW)  # (names the rest)
    assert _state(parcels)[P2] == (ORDERED, [(CABLE, 1)])


def test_an_item_cancelled_from_an_order_a_carriers_number_was_told_for_is_in_no_rest():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)))
    day = parcels[NUMBER].result.eta_date
    apply_update(parcels, _carrier_mail(day, ParcelStatus.PRE_TRANSIT), NOW)
    _read(parcels, _cancelled((LAMP, 1), when=1), _box((TAPE, 1), shipment="TAbCdE9fG", when=2))
    assert _state(parcels)[P2] == (CANCELLED, [(LAMP, 1)])
    assert _state(parcels)[P3] == (ORDERED, [(CABLE, 1)])


def test_cancelling_all_items_of_an_order_a_carrier_has_a_label_for_cancels_nothing():
    # (the carrier's number may be a box on its way: as for a cancellation by title)
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1),))
    day = parcels[NUMBER].result.eta_date
    apply_update(parcels, _carrier_mail(day, ParcelStatus.PRE_TRANSIT), NOW)
    [update] = parse_mail(_cancelled((TAPE, 1), when=1)).updates
    assert apply_update(parcels, update, NOW) is None
    assert parcels[NUMBER].status is not ParcelStatus.CANCELLED


def test_a_delivery_without_id_of_only_the_rests_articles_is_the_rests_box():
    # Its "Versendet" was never read: the box holds what was left, not the first box's.
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"),
          _box((CABLE, 1), shipment=None, when=3, subject="Zugestellt: „Anderes…“"))
    assert _state(parcels) == {
        NUMBER: (SHIPPED, [(TAPE, 1)]),
        P2: (ParcelStatus.DELIVERED, [(CABLE, 1)]),
    }


def test_news_about_the_only_box_without_id_makes_no_further_box():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1),), _box((TAPE, 1), shipment="TAbCdE9fG"),
          _box((TAPE, 1), shipment=None, when=2, html=False,
               subject="Lieferungsaktualisierung: „Anderes…“"))
    assert list(parcels) == [NUMBER]


def test_shipped_again_without_id_by_the_cut_title_of_a_box_stays_with_that_box():
    # (the first box's "Versendet" once more, without HTML part: not the rest's box)
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"))
    parcels[NUMBER].mail_title = TITLES[TAPE]
    _read(parcels, _box((TAPE, 1), shipment=None, when=2, html=False,
                        subject="Versendet: „Beispiel-Maß…“"))
    assert parcels[P2].status is ORDERED


def test_a_delivery_with_an_id_of_a_box_shipped_without_one_goes_to_that_box():
    # (its "Versendet" came without the link: the id is new, the box is not)
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment=None),
          _box((TAPE, 1), shipment="TAbCdE9fG", when=2, subject="Zugestellt: „Anderes…“"))
    assert _state(parcels) == {
        NUMBER: (ParcelStatus.DELIVERED, [(TAPE, 1)]),
        P2: (ORDERED, [(CABLE, 1)]),
    }


def test_news_with_a_new_id_goes_by_its_articles_not_to_a_box_shipped_without_one():
    # The first box's "Versendet" came without the link, the second box's was never read:
    # its delivery names an id no entry has and a title no entry has.
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment=None),
          _box((CABLE, 1), shipment="TBbCdE9fG", when=2, subject="Zugestellt: „Anderes…“"))
    assert _state(parcels) == {
        NUMBER: (SHIPPED, [(TAPE, 1)]),
        P2: (ParcelStatus.DELIVERED, [(CABLE, 1)]),
    }


def test_a_late_mail_about_a_box_cleaned_up_leaves_the_rest_as_it_is():
    # The delivered box is gone (cleaned up), what is left of the order is still there: a
    # copy of the box's delivery read late, with or without its id, also one without HTML
    # part (no article numbers), is not about the rest.
    for shipment, html in ((None, True), ("TAbCdE9fG", True), (None, False)):
        parcels: dict = {}
        _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"))
        del parcels[NUMBER]
        late = _box((TAPE, 1), shipment=shipment, when=2, html=html,
                    subject="Zugestellt: „Anderes…“")
        [update] = parse_mail(late).updates
        assert apply_update(parcels, update, NOW) is None
        assert _state(parcels) == {P2: (ORDERED, [(CABLE, 1)])}
        # (its own box takes it over as before)
        _read(parcels, _box((CABLE, 1), shipment="TBbCdE9fG", when=3))
        assert _state(parcels) == {P2: (SHIPPED, [(CABLE, 1)])}


def test_once_its_boxes_are_cleaned_up_the_rest_is_still_no_order_of_its_own():
    # Not by the entries left: a carrier's mail for its day is no box of it, and the
    # order's mail read once more (the same time) gives it no items of the whole order.
    parcels: dict = {}
    _split_order(parcels)
    day = parcels[P2].result.eta_date
    del parcels[NUMBER]
    apply_update(parcels, _carrier_mail(day), NOW)
    assert parcels[P2].tracking_ref is None and "00340434161234567890" in parcels
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)))
    assert _state(parcels)[P2] == (ORDERED, [(CABLE, 1)])


def test_a_box_with_an_id_goes_by_its_articles_before_a_title_cut_short():
    # The first box's "Versendet" came without the link; the second box's names an id no
    # entry has, and its title "Beispiel…" fits both entries.
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment=None),
          _box((CABLE, 1), shipment="TBbCdE9fG", when=2))
    assert _state(parcels) == {
        NUMBER: (SHIPPED, [(TAPE, 1)]),
        P2: (SHIPPED, [(CABLE, 1)]),
    }
    assert parcels[P2].shipment_ids == ["TBbCdE9fG"] and parcels[NUMBER].shipment_ids == []


def _at(msg, seconds: int) -> MailUpdate:
    """The mail's update, sent ``seconds`` after its full minute."""
    [update] = parse_mail(msg).updates
    return replace(update, sent_at=update.sent_at + timedelta(seconds=seconds))


def test_the_second_box_shipped_in_the_minute_the_first_was_delivered_is_no_copy():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 2)), _box((TAPE, 1), shipment="TAbCdE9fG"))
    delivered = _box((TAPE, 1), shipment="TAbCdE9fG", when=2, subject="Zugestellt: „Beispiel…“")
    for update in (_at(delivered, 5), _at(_box((TAPE, 1), shipment=None, when=2), 40)):
        apply_update(parcels, update, NOW)
    assert _state(parcels) == {
        NUMBER: (ParcelStatus.DELIVERED, [(TAPE, 1)]),
        P2: (SHIPPED, [(TAPE, 1)]),
    }


def test_two_cancellations_of_the_same_minute_with_seconds_of_their_own_are_two():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 3), (CABLE, 1)), _box((CABLE, 1), shipment="TAbCdE9fG"))
    for seconds in (12, 48):
        apply_update(parcels, _at(_cancelled((TAPE, 1)), seconds), NOW)
    assert _state(parcels)[P2] == (ORDERED, [(TAPE, 1)])
    assert _state(parcels)[f"{NUMBER}P4"] == (CANCELLED, [(TAPE, 1)])


def test_with_the_gift_mode_on_the_rest_and_what_is_cancelled_are_gifts():
    # (like a further box of the same mail: every entry made then is a gift)
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)))
    for msg in (_box((TAPE, 1), shipment="TAbCdE9fG"), _cancelled((CABLE, 1))):
        for update in parse_mail(msg).updates:
            apply_update(parcels, update, NOW, gift=True)
    assert _state(parcels)[P3] == (CANCELLED, [(CABLE, 1)])
    assert parcels[P2].gift and parcels[P3].gift


def test_a_copy_of_an_older_cancellation_takes_nothing_more():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 3), (CABLE, 1), (LAMP, 1)),
          _box((LAMP, 1), shipment="TAbCdE9fG"), _cancelled((TAPE, 1), when=2),
          _cancelled((CABLE, 1), when=3), _cancelled((TAPE, 1), when=2))
    assert _state(parcels)[P2] == (ORDERED, [(TAPE, 2)])


def test_a_newer_mail_about_the_whole_order_leaves_the_rest_as_it_is():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"),
          _box((TAPE, 1), shipment="TAbCdE9fG", when=2, subject="Zugestellt: „Beispiel…“"))
    # (its title names no entry: it goes to the first open one, the rest)
    for update in parse_mail(_ordered((TAPE, 1), (CABLE, 1), when=3)).updates:
        apply_update(parcels, replace(update, title="Anderes…"), NOW)
    assert _state(parcels)[P2] == (ORDERED, [(CABLE, 1)])


def test_two_cancellations_read_in_the_other_order_each_take_their_items():
    # The newer one read first: the older one still takes its own item, so nothing waits
    # for an item that never comes (it would close on its own as if delivered).
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)),
          _box((TAPE, 1), shipment="TAbCdE9fG"), _cancelled((LAMP, 1), when=3),
          _cancelled((CABLE, 1), when=2))
    assert _state(parcels) == {
        NUMBER: (SHIPPED, [(TAPE, 1)]),
        P2: (CANCELLED, [(CABLE, 1)]),
        P3: (CANCELLED, [(LAMP, 1)]),
    }
    assert not parcels[P2].assumed_delivered


def test_what_is_cancelled_of_the_rest_is_an_entry_of_its_own():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1), (LAMP, 1)))
    order = parcels[NUMBER]
    order.owner, order.gift, order.gift_for = "person.anna", True, ["person.ben"]
    _read(parcels, _box((TAPE, 1), shipment="TAbCdE9fG"), _cancelled((CABLE, 1)))
    cancelled = parcels[P3]
    assert _state(parcels)[P3] == (CANCELLED, [(CABLE, 1)])
    assert name_parts(cancelled) == (TITLES[CABLE], 0)
    assert [e.text for e in cancelled.result.events] == ["Storniert", "Bestellt"]
    assert (cancelled.owner, cancelled.gift, cancelled.gift_for) == (
        "person.anna", True, ["person.ben"]
    )


def test_a_mail_no_box_takes_never_opens_a_cancelled_item_again():
    # (a cancelled order's own entry opens again with a later mail; an item cancelled
    # from it is history and takes no mail)
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _cancelled((CABLE, 1), when=1),
          _box((TAPE, 1), shipment="TAbCdE9fG", when=2),
          _box((TAPE, 1), shipment="TAbCdE9fG", when=3, subject="Zugestellt: „Beispiel…“"))
    later = NOW + timedelta(days=2)
    apply_update(parcels, MailUpdate(NUMBER, "amazon", ParcelStatus.DELIVERED, later), later)
    assert _state(parcels) == {
        NUMBER: (ParcelStatus.DELIVERED, [(TAPE, 1)]),
        P2: (CANCELLED, [(CABLE, 1)]),
    }


def test_a_copy_of_a_box_without_id_splits_nothing_more():
    # The same "Versendet" forwarded by hand (another message id, the time without its
    # seconds): it is the box, not the second piece's.
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 2), (CABLE, 1)))
    [update] = parse_mail(_box((TAPE, 1), shipment=None)).updates
    apply_update(parcels, replace(update, sent_at=update.sent_at + timedelta(seconds=37)), NOW)
    before = _state(parcels)
    assert before == {NUMBER: (SHIPPED, [(TAPE, 1)]), P2: (ORDERED, [(TAPE, 1), (CABLE, 1)])}
    assert apply_update(parcels, update, NOW) is None
    assert _state(parcels) == before


def test_the_second_piece_shipped_later_without_id_takes_the_rest():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 2), (CABLE, 1)), _box((TAPE, 1), shipment=None),
          _box((TAPE, 1), shipment=None, when=2))
    assert _state(parcels) == {
        NUMBER: (SHIPPED, [(TAPE, 1)]),
        P2: (SHIPPED, [(TAPE, 1)]),
        P3: (ORDERED, [(CABLE, 1)]),
    }


def test_a_cancellation_listing_more_items_than_its_subject_tells_lists_none():
    # Below the cancelled item, the mail lists what is still to come: not cancelled.
    msg = _msg((ORDER, _items((CABLE, 1), (LAMP, 1))), when=DAY[2],
               subject=f"Artikel erfolgreich storniert: 1 „{TITLES[CABLE][:20]}…“")
    msg.replace_header("From", "Amazon.de <order-update@amazon.de>")
    [update] = parse_mail(msg).updates
    assert update.items == () and update.title


# ----- a real sequence: two pieces of one article, shipped two days apart -----
# Fixtures 217-223, anonymised: the order's mail lists the article twice, each box holds
# one piece. The first one came in the box of another order, whose mails name that order
# in the text and link this order's box (see test_mail_amazon_shipment.py).
REAL_ORDER, REAL_OTHER = "AMZ06736756730780747", "AMZ38680595790617024"
REAL_TAPE, REAL_BATTERY = "ZZ22360492", "ZZ40321145"


def _replayed(last: int) -> list:
    """Number, status, items and box ids of each entry after the fixtures 217 to ``last``."""
    return [
        (p.number, p.status, [(i.article_id, i.quantity) for i in p.items], p.shipment_ids)
        for p in _replay(217, last)
    ]


def test_a_real_order_of_two_pieces_keeps_the_second_one_ordered():
    assert _replayed(218) == [
        (REAL_ORDER, SHIPPED, [(REAL_TAPE, 1)], ["TqYvFnv3C"]),
        (f"{REAL_ORDER}P2", ORDERED, [(REAL_TAPE, 1)], []),
    ]


def test_a_real_order_of_two_pieces_ends_with_each_box_delivered():
    # The second box takes the rest over (no "…P3").
    assert _replayed(223) == [
        (REAL_ORDER, ParcelStatus.DELIVERED, [(REAL_TAPE, 1)], ["TqYvFnv3C"]),
        (REAL_OTHER, ParcelStatus.DELIVERED, [(REAL_TAPE, 1), (REAL_BATTERY, 1)], []),
        (f"{REAL_ORDER}P2", ParcelStatus.DELIVERED, [(REAL_TAPE, 1)], ["TLexmOoAZ"]),
    ]


# ----- stored and told -----
def test_the_rest_is_stored_and_read_back():
    parcels: dict = {}
    _read(parcels, _ordered((TAPE, 1), (CABLE, 1)), _box((TAPE, 1), shipment="TAbCdE9fG"))
    rest = parcels[P2]
    again = Parcel.from_dict(rest.to_dict())
    assert again.items == [OrderItem(CABLE, 1, TITLES[CABLE])]
    assert again.status is ORDERED


async def test_the_rest_is_added_without_a_push(hass, hass_storage, freezer):
    freezer.move_to(datetime(2026, 10, 10, 9, 0, tzinfo=BERLIN))
    await hass.config.async_set_time_zone("Europe/Berlin")
    calls = async_mock_service(hass, "notify", "send_message")
    changed = async_capture_events(hass, EVENT_STATUS_CHANGED)
    added = async_capture_events(hass, EVENT_PARCEL_ADDED)
    coord = await _coordinator(hass, hass_storage, [])
    await _refresh(hass, coord)
    await _start(hass)
    # (the box's first mail is its delivery: a status that is pushed)
    delivered = _box((TAPE, 1), shipment="TAbCdE9fG", subject="Zugestellt: „Beispiel…“")
    for n, msg in enumerate((_ordered((TAPE, 1), (CABLE, 1)), delivered)):
        msg["Message-ID"] = f"<split{n}@example.org>"
        assert (await coord.async_import_raw_mail(msg.as_bytes()))["result"] == "recognized"
    await hass.async_block_till_done()
    await coord.async_shutdown()
    # One box, one push. The order's first mail told "Bestellt" (not pushed by default);
    # the rest is added, but it came out of the box's mail: no news of its own.
    assert [(e.data["number"], e.data["new_status"]) for e in changed] == [
        (NUMBER, "pre_transit"), (NUMBER, "delivered")
    ]
    assert len(calls) == 1
    assert [e.data["number"] for e in added] == [NUMBER, P2]


async def test_a_cancelled_item_is_neither_pushed_nor_announced(hass, hass_storage, freezer):
    freezer.move_to(datetime(2026, 10, 12, 9, 0, tzinfo=BERLIN))
    await hass.config.async_set_time_zone("Europe/Berlin")
    calls = async_mock_service(hass, "notify", "send_message")
    changed = async_capture_events(hass, EVENT_STATUS_CHANGED)
    added = async_capture_events(hass, EVENT_PARCEL_ADDED)
    coord = await _coordinator(hass, hass_storage, [])
    await _refresh(hass, coord)
    await _start(hass)
    for n, msg in enumerate((_ordered((TAPE, 1), (CABLE, 1)), _cancelled((CABLE, 1), when=1))):
        msg["Message-ID"] = f"<cancel{n}@example.org>"
        assert (await coord.async_import_raw_mail(msg.as_bytes()))["result"] == "recognized"
    await hass.async_block_till_done()
    await coord.async_shutdown()
    # (an automation on a new parcel, like the gift question, would ask about it)
    assert P2 in coord.store.parcels
    assert [e.data["number"] for e in added] == [NUMBER]
    # Only the order's own "Bestellt" from its first mail; nothing pushed by default.
    assert [(e.data["number"], e.data["event"]) for e in changed] == [(NUMBER, "ordered")]
    assert calls == []
