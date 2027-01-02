"""Data model for Paket Tracker (no Home Assistant imports)."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from typing import Any

from .const import (
    CARRIER_NAMES,
    CARRIER_OTHER,
    CONF_PERSONS,
    CONF_SHARED_ADDRESSES,
    MAIL_CARRIERS,
    MAX_ORDER_ITEMS,
    SHOP_CARRIERS,
    TRACK17_CARRIER_NAMES,
)


class ParcelStatus(StrEnum):
    """Unified parcel status."""

    PRE_TRANSIT = "pre_transit"
    IN_TRANSIT = "in_transit"
    AT_DELIVERY_DEPOT = "at_delivery_depot"
    OUT_FOR_DELIVERY = "out_for_delivery"
    AWAITING_PICKUP = "awaiting_pickup"
    DELIVERED = "delivered"
    EXCEPTION = "exception"
    # A shop order the shop cancelled, or a box the carrier brings back to the shop (see
    # mail.apply._cancel_order).
    CANCELLED = "cancelled"
    UNKNOWN = "unknown"


# Progress bar step 1..5 (0 = not shown)
PROGRESS_STEP: dict[ParcelStatus, int] = {
    ParcelStatus.PRE_TRANSIT: 1,
    ParcelStatus.IN_TRANSIT: 2,
    ParcelStatus.AT_DELIVERY_DEPOT: 3,
    ParcelStatus.OUT_FOR_DELIVERY: 4,
    ParcelStatus.AWAITING_PICKUP: 4,
    ParcelStatus.DELIVERED: 5,
    ParcelStatus.EXCEPTION: 0,
    ParcelStatus.CANCELLED: 0,
    ParcelStatus.UNKNOWN: 0,
}

# A day named earlier (by a mail or a lookup) is not carried over into these statuses.
NO_ETA_STATUSES = frozenset(
    {
        ParcelStatus.DELIVERED,
        ParcelStatus.AWAITING_PICKUP,
        ParcelStatus.EXCEPTION,
        ParcelStatus.CANCELLED,
    }
)
# Nothing more comes: not on the way, in no list of today, tidied up after the days set.
CLOSED_STATUSES = frozenset({ParcelStatus.DELIVERED, ParcelStatus.CANCELLED})


def _dt(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _d(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _iso(value: date | datetime | None) -> str | None:
    return value.isoformat() if value else None


def _status(value: Any) -> ParcelStatus | None:
    """A stored status; anything unreadable counts as not set."""
    try:
        return ParcelStatus(value) if isinstance(value, str) else None
    except ValueError:
        return None


def _count(value: Any) -> int:
    """A stored counter; anything unreadable (or missing) counts as zero."""
    return value if type(value) is int and value > 0 else 0


def _amount(value: Any) -> float | None:
    """A stored amount of money; anything unreadable (or not above zero) is none."""
    if type(value) in (int, float) and value > 0:
        return round(float(value), 2)
    return None


def _texts(value: Any) -> list[str]:
    """A stored list of texts; anything else in it (or no list at all) is dropped."""
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def _persons(value: Any) -> list[str]:
    """A stored list of person entity ids, each once; anything else is dropped."""
    return list(dict.fromkeys(p for p in _texts(value) if p.startswith("person.")))


@dataclass(frozen=True)
class OrderItem:
    """One item of a shop's order or box, as the shop's mail lists it.

    - ``article_id``: the shop's own number of the article, as the mail names it; compared
      only with the items of the same shop. Amazon: the ASIN from the link to the item's
      page. None if the mail names none (an Amazon mail without HTML part).
    - ``quantity``: how many of it ("Menge: 2"); a pack ("5 Stück …") is one.
    - ``title``: its name in full, cut to TITLE_MAX like every title (the subject cuts it
      much shorter); None if the mail names none.

    Only Amazon's mails are read for items so far.
    """

    article_id: str | None
    quantity: int
    title: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"article_id": self.article_id, "quantity": self.quantity, "title": self.title}

    @classmethod
    def from_dict(cls, data: Any) -> OrderItem | None:
        """A stored item; None for anything unreadable (it is dropped)."""
        if not isinstance(data, dict):
            return None
        quantity = data.get("quantity")
        if type(quantity) is not int or quantity < 1:
            return None
        article_id, title = (
            value if isinstance(value := data.get(key), str) and value else None
            for key in ("article_id", "title")
        )
        return cls(article_id, quantity, title)


def _items(value: Any) -> list[OrderItem]:
    """A stored list of items; anything unreadable in it (or no list at all) is dropped."""
    if not isinstance(value, list):
        return []
    items = (OrderItem.from_dict(item) for item in value[:MAX_ORDER_ITEMS])
    return [item for item in items if item is not None]


@dataclass(frozen=True)
class TrackingEvent:
    """One scan event."""

    timestamp: datetime
    text: str
    location: str | None

    def to_dict(self) -> dict[str, Any]:
        return {"timestamp": _iso(self.timestamp), "text": self.text, "location": self.location}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TrackingEvent:
        return cls(_dt(data["timestamp"]), data["text"], data.get("location"))


@dataclass
class TrackingResult:
    """Normalised carrier answer."""

    status: ParcelStatus
    status_text: str | None
    eta_date: date | None
    eta_from: datetime | None
    eta_to: datetime | None
    location: str | None
    pickup_point: str | None
    pickup_until: date | None
    delivered_at: datetime | None
    events: list[TrackingEvent] = field(default_factory=list)
    eta_latest: date | None = None  # last day of a delivery window (eta_date = first day)
    # Field groups filled from 17track ("status", "location", "eta", "window", "events");
    # "status" marks a result that is 17track's as a whole (no carrier answer yet).
    enriched: tuple[str, ...] = ()
    # When the carrier gave up the tour of that day, a new one follows (Hermes). Only for
    # taking in the answer, not stored.
    tour_aborted_at: datetime | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "status_text": self.status_text,
            "eta_date": _iso(self.eta_date),
            "eta_latest": _iso(self.eta_latest),
            "eta_from": _iso(self.eta_from),
            "eta_to": _iso(self.eta_to),
            "location": self.location,
            "pickup_point": self.pickup_point,
            "pickup_until": _iso(self.pickup_until),
            "delivered_at": _iso(self.delivered_at),
            "events": [e.to_dict() for e in self.events],
            "enriched": list(self.enriched),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TrackingResult:
        return cls(
            status=ParcelStatus(data["status"]),
            status_text=data.get("status_text"),
            eta_date=_d(data.get("eta_date")),
            eta_from=_dt(data.get("eta_from")),
            eta_to=_dt(data.get("eta_to")),
            location=data.get("location"),
            pickup_point=data.get("pickup_point"),
            pickup_until=_d(data.get("pickup_until")),
            delivered_at=_dt(data.get("delivered_at")),
            events=[TrackingEvent.from_dict(e) for e in data.get("events", [])],
            eta_latest=_d(data.get("eta_latest")),
            enriched=tuple(data.get("enriched") or ()),
        )


@dataclass
class Parcel:
    """A tracked parcel as stored."""

    number: str
    carrier: str | None
    carrier_mode: str  # "auto" | "manual" | "mail"
    name: str | None
    added_at: datetime
    last_change_at: datetime
    last_poll_at: datetime | None = None
    next_poll_at: datetime | None = None
    result: TrackingResult | None = None
    last_error: str | None = None
    error_streak: int = 0
    first_error_at: datetime | None = None
    tracking_ref: str | None = None
    tracking_carrier: str | None = None
    mail_title: str | None = None
    shipping_carrier_hint: str | None = None  # carrier a shop mail named, e.g. "hermes"
    # Delivery one-time code: kept in memory only, never written by to_dict().
    delivery_code: str | None = None
    delivery_code_day: date | None = None
    # 17track (registered only on explicit request; persisted).
    track17: bool = False
    track17_carrier: int | None = None  # 17track carrier code
    track17_next_at: datetime | None = None  # None while registered = polling ended
    track17_result: TrackingResult | None = None  # last 17track answer, re-applied after polls
    # A status change that is not announced yet (event and notification): the status the
    # parcel had before the first such change. Persisted, so it survives a reload and a
    # restart; None once announced or when the parcel is back at that status.
    unannounced_from: ParcelStatus | None = None
    # A shop order closed on its own because no delivery mail came (see
    # ORDER_OVERDUE_DAYS): shown as delivered, but nobody confirmed it. Persisted.
    assumed_delivered: bool = False
    # Looked at once when it was delivered: does it close an open shop order (see
    # mail.apply.fold_delivered)? Persisted, so that question is asked exactly once, as
    # things stood then, and never again after a restart or when other orders change.
    order_checked: bool = False
    # How often GLS was asked the one-time question of "Automatisch" about 12 digits (see
    # GLS_PROBE_TRIES); an answer sets it to that limit at once. Persisted, so GLS is
    # never asked again for this parcel, also not after a restart.
    gls_probes: int = 0
    # The user typed the name in ("Umbenennen", or the name given when adding the
    # parcel); a name a mail gave is never marked. Only such a name is shown while
    # "Namen ausblenden" is on (see ``display_name``). Persisted; a parcel stored by an
    # older version has no mark, as nobody knows who set its name.
    name_manual: bool = False
    # The user marked the parcel as received ("Erhalten", see ``mail.apply.mark_received``):
    # it is delivered and stays exactly as marked, whatever a carrier, 17track or a mail
    # says afterwards. Persisted; a parcel stored by an older version has no mark.
    manual_delivered: bool = False
    # The user marked the parcel as a gift ("Geschenkmodus"): it is shown as
    # "Geschenk · <neutral name>" everywhere (see ``display_name``), also against a typed
    # name. Persisted; a parcel stored by an older version is no gift.
    gift: bool = False
    # The persons (entity ids, "person.ben") a gift is for: they are shown the gift like
    # somebody who may not see gifts, also when they are gift viewers, may not change it
    # and get no push about it. Only stored and told to the card per user, never in a
    # state, an event, the diagnostics or the log. Persisted; an older store has none.
    gift_for: list[str] = field(default_factory=list)
    # The person (entity id, "person.anna") the parcel belongs to, None while unknown, and
    # whether the user set that by hand (a mail never overwrites it). Persisted; a parcel
    # stored by an older version has no owner.
    owner: str | None = None
    owner_manual: bool = False
    # The keys of the mailboxes whose mails told of the parcel (see ``mail.mailboxes``),
    # the first one first. Only read for the default person of a mailbox, who applies
    # while the parcel has no owner. Persisted; an older store has none.
    mailboxes: list[str] = field(default_factory=list)
    # When the newest mail that told a shop order's status was sent, also one that only
    # repeated the status and left no line in the history (see ``mail.apply._forward``).
    # What a mail read late is measured against once the order was closed on its own.
    # Persisted; an order stored by an older version has none.
    last_mail_at: datetime | None = None
    # Was the delivery of this parcel announced (status event, and with it the
    # notification)? True once it was; False for a parcel whose very first status was
    # "delivered", which is no news, so nobody was told; None while it is not delivered,
    # and for a parcel stored by an older version (nobody knows: its history decides,
    # see ``mail.apply._delivery_told``). Persisted: an order that takes the parcel in
    # later must not push a delivery again, and must push one nobody heard of.
    delivery_announced: bool | None = None
    # The status the carrier told in its last answer; None while it never answered.
    # Persisted: what an answer about an order closed on its own is compared with (see
    # the coordinator's ``_keeps_closing``), also after a restart.
    carrier_status: ParcelStatus | None = None
    # Amazon's ids of the shipments of an order its mails named (``MailUpdate.shipment_id``),
    # oldest first, each once. Persisted; an order stored by an older version has none.
    shipment_ids: list[str] = field(default_factory=list)
    # The marketplace sellers an Amazon order's mails named (``MailUpdate.seller``), oldest
    # first, each once: what a carrier's mail naming the seller is matched by, as long as
    # it is one. Persisted; an order stored by an older version has none.
    sellers: list[str] = field(default_factory=list)
    # The items of a shop's order or box (``MailUpdate.items``): those of the newest mail
    # that listed items for this entry, at most MAX_ORDER_ITEMS, and the time that mail was
    # sent (``items_at``: a mail sent before it never replaces them). Persisted, never shown
    # and in no attribute; an entry stored by an older version has none.
    items: list[OrderItem] = field(default_factory=list)
    items_at: datetime | None = None
    # Import duty a DHL mail named (``MailUpdate.customs_amount``): the amount, its currency
    # and whether the carrier asks for cash. Persisted; see ``customs_due`` for when it is
    # shown.
    customs_amount: float | None = None
    customs_currency: str | None = None
    customs_cash: bool = False
    # The user sent this parcel (a mail with the receipt of the handover, ``add_parcel``
    # with ``outgoing``, or ``set_outgoing``): it does not come to them. Persisted; a parcel
    # stored by an older version is no outgoing one. A mail only ever sets it; the user
    # turns it both ways (``set_outgoing``), and then ``outgoing_manual`` is True: no mail
    # changes the direction any more. False in older stores.
    outgoing: bool = False
    outgoing_manual: bool = False
    # A sent parcel's arrival (delivered or ready for pickup) was told: it is pushed at
    # most once, also after a step back of the carrier. Persisted; False in older stores.
    arrival_told: bool = False
    # The end of the window of the newest "wird gleich zugestellt" this parcel took (see
    # ``mail.apply._forward``): while it runs, a lookup or a mail read late does not
    # replace it, and a second such mail of the same day is not told again. Persisted;
    # None in older stores.
    soon_until: datetime | None = None
    # When the carrier's number of a shop order was typed in ("Sendungsnummer eintragen",
    # see ``mail.apply.link_tracking``), while no mail named it since (``tracking_manual``):
    # it may be changed or taken away again (``mail.apply.unlink_tracking``), and the order
    # goes back to its result without the number (``result_before_tracking``, None if it
    # had none). The shop's mails after the typing go on into that result too
    # (``mail.apply._forward``), so nothing they told is lost then. A mail naming the
    # number confirms it (``mail.apply.confirm_tracking``). Persisted; None in older stores.
    tracking_typed_at: datetime | None = None
    result_before_tracking: TrackingResult | None = None

    @property
    def tracking_manual(self) -> bool:
        """The carrier's number was typed in, and no mail named it yet."""
        return self.tracking_typed_at is not None

    @property
    def status(self) -> ParcelStatus | None:
        return self.result.status if self.result else None

    @property
    def customs_due(self) -> tuple[float, str, bool] | None:
        """(amount, currency, cash asked for) of the import duty still to pay, else None.

        It is due at delivery, so it is told until the parcel is delivered (by a carrier, a
        mail or by hand) and never after. Never for a parcel the user sent: the recipient pays.
        """
        if (
            self.customs_amount is None
            or self.outgoing
            or self.status is ParcelStatus.DELIVERED
        ):
            return None
        return self.customs_amount, self.customs_currency or "EUR", self.customs_cash

    def clear_customs(self) -> bool:
        """Forget the import duty (the parcel is delivered); True if there was one."""
        had = self.customs_amount is not None
        self.customs_amount = self.customs_currency = None
        self.customs_cash = False
        return had

    @property
    def poll_target(self) -> tuple[str | None, str] | None:
        """(carrier key or None for auto, number) to poll, or None if mail-only."""
        if self.tracking_ref:
            return self.tracking_carrier, self.tracking_ref
        if self.carrier in MAIL_CARRIERS or self.carrier == CARRIER_OTHER:
            return None
        return self.carrier, self.number

    @property
    def track17_target(self) -> tuple[str | None, str] | None:
        """(carrier key, number) to register at and ask 17track; None for a shop order
        that has no carrier number yet."""
        if self.tracking_ref:
            return self.tracking_carrier, self.tracking_ref
        if self.carrier in MAIL_CARRIERS:
            return None
        return self.carrier, self.number

    def active_code(self, today: date) -> str | None:
        """The delivery code while it is valid (until the end of its day)."""
        if self.delivery_code and self.delivery_code_day and today <= self.delivery_code_day:
            return self.delivery_code
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "number": self.number,
            "carrier": self.carrier,
            "carrier_mode": self.carrier_mode,
            "name": self.name,
            "added_at": _iso(self.added_at),
            "last_change_at": _iso(self.last_change_at),
            "last_poll_at": _iso(self.last_poll_at),
            "next_poll_at": _iso(self.next_poll_at),
            "result": self.result.to_dict() if self.result else None,
            "last_error": self.last_error,
            "error_streak": self.error_streak,
            "first_error_at": _iso(self.first_error_at),
            "tracking_ref": self.tracking_ref,
            "tracking_carrier": self.tracking_carrier,
            "mail_title": self.mail_title,
            "shipping_carrier_hint": self.shipping_carrier_hint,
            "track17": self.track17,
            "track17_carrier": self.track17_carrier,
            "track17_next_at": _iso(self.track17_next_at),
            "track17_result": self.track17_result.to_dict() if self.track17_result else None,
            "unannounced_from": self.unannounced_from.value if self.unannounced_from else None,
            "assumed_delivered": self.assumed_delivered,
            "order_checked": self.order_checked,
            "gls_probes": self.gls_probes,
            "name_manual": self.name_manual,
            "manual_delivered": self.manual_delivered,
            "gift": self.gift,
            "gift_for": list(self.gift_for),
            "owner": self.owner,
            "owner_manual": self.owner_manual,
            "mailboxes": list(self.mailboxes),
            "last_mail_at": _iso(self.last_mail_at),
            "delivery_announced": self.delivery_announced,
            "carrier_status": self.carrier_status.value if self.carrier_status else None,
            "shipment_ids": list(self.shipment_ids),
            "sellers": list(self.sellers),
            "items": [item.to_dict() for item in self.items],
            "items_at": _iso(self.items_at),
            "customs_amount": self.customs_amount,
            "customs_currency": self.customs_currency,
            "customs_cash": self.customs_cash,
            "outgoing": self.outgoing,
            "outgoing_manual": self.outgoing_manual,
            "arrival_told": self.arrival_told,
            "soon_until": _iso(self.soon_until),
            "tracking_typed_at": _iso(self.tracking_typed_at),
            "result_before_tracking": (
                self.result_before_tracking.to_dict() if self.result_before_tracking else None
            ),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Parcel:
        return cls(
            number=data["number"],
            carrier=data.get("carrier"),
            carrier_mode=data.get("carrier_mode", "auto"),
            name=data.get("name"),
            added_at=_dt(data["added_at"]),
            last_change_at=_dt(data["last_change_at"]),
            last_poll_at=_dt(data.get("last_poll_at")),
            next_poll_at=_dt(data.get("next_poll_at")),
            result=TrackingResult.from_dict(data["result"]) if data.get("result") else None,
            last_error=data.get("last_error"),
            error_streak=data.get("error_streak", 0),
            first_error_at=_dt(data.get("first_error_at")),
            tracking_ref=data.get("tracking_ref"),
            tracking_carrier=data.get("tracking_carrier"),
            mail_title=data.get("mail_title"),
            shipping_carrier_hint=data.get("shipping_carrier_hint"),
            track17=bool(data.get("track17", False)),
            track17_carrier=data.get("track17_carrier"),
            track17_next_at=_dt(data.get("track17_next_at")),
            track17_result=(
                TrackingResult.from_dict(data["track17_result"])
                if data.get("track17_result")
                else None
            ),
            unannounced_from=_status(data.get("unannounced_from")),
            assumed_delivered=data.get("assumed_delivered") is True,
            order_checked=data.get("order_checked") is True,
            gls_probes=_count(data.get("gls_probes")),
            name_manual=data.get("name_manual") is True,
            manual_delivered=data.get("manual_delivered") is True,
            gift=data.get("gift") is True,
            gift_for=_persons(data.get("gift_for")),
            owner=(
                owner
                if isinstance(owner := data.get("owner"), str) and owner.startswith("person.")
                else None
            ),
            owner_manual=data.get("owner_manual") is True,
            mailboxes=list(dict.fromkeys(_texts(data.get("mailboxes")))),
            last_mail_at=_dt(data.get("last_mail_at")),
            delivery_announced=(
                mark if isinstance(mark := data.get("delivery_announced"), bool) else None
            ),
            carrier_status=_status(data.get("carrier_status")),
            shipment_ids=_texts(data.get("shipment_ids")),
            sellers=_texts(data.get("sellers")),
            items=_items(data.get("items")),
            items_at=_dt(data.get("items_at")),
            customs_amount=_amount(data.get("customs_amount")),
            customs_currency=(
                cur if isinstance(cur := data.get("customs_currency"), str) and cur else None
            ),
            customs_cash=data.get("customs_cash") is True,
            outgoing=data.get("outgoing") is True,
            outgoing_manual=data.get("outgoing_manual") is True,
            arrival_told=data.get("arrival_told") is True,
            soon_until=_dt(data.get("soon_until")),
            tracking_typed_at=_dt(data.get("tracking_typed_at")),
            result_before_tracking=(
                TrackingResult.from_dict(data["result_before_tracking"])
                if data.get("result_before_tracking")
                else None
            ),
        )


def carrier_name(parcel: Parcel) -> str | None:
    """Display name; for 'other' the carrier 17track recognised (e.g. GLS)."""
    if parcel.carrier == CARRIER_OTHER:
        return TRACK17_CARRIER_NAMES.get(parcel.track17_carrier, CARRIER_NAMES[CARRIER_OTHER])
    if parcel.carrier:
        return CARRIER_NAMES.get(parcel.carrier, parcel.carrier)
    return None


def short_number(number: str) -> str:
    """'…2557': how a parcel is told apart where its whole number is not named."""
    return f"…{number[-4:]}"


def neutral_name(parcel: Parcel) -> str:
    """A name that tells neither what a parcel is nor who sent it.

    'DHL-Paket …2557' for a carrier's parcel, 'Amazon-Bestellung …4321' for a shop
    order, 'Paket …2557' while no carrier is known (also 17track without one it knows).
    """
    if parcel.carrier in SHOP_CARRIERS:
        kind = f"{CARRIER_NAMES[parcel.carrier]}-Bestellung"
    else:
        if parcel.carrier == CARRIER_OTHER:
            carrier = TRACK17_CARRIER_NAMES.get(parcel.track17_carrier)
        else:
            carrier = carrier_name(parcel)
        kind = f"{carrier}-Paket" if carrier else "Paket"
    return f"{kind} {short_number(parcel.number)}"


def gift_name(parcel: Parcel) -> str:
    """'Geschenk · DHL-Paket …2557': how a gift is shown, whatever its name is."""
    return f"Geschenk · {neutral_name(parcel)}"


# What a mail's title says about further items: "… und 2 weitere Artikel" (Amazon's subject).
MORE_ITEMS = re.compile(r"\s*und\s+(\d+)\s+weitere[r]?\s+Artikel\s*$")
# The number of a further entry of an order that older versions put behind its name: "… (2)"
# for "…P2". A name tells the item, the number of the entry tells nothing a user needs.
_ENTRY_NUMBER = re.compile(r"\s+\((\d+)\)$")


def name_parts(parcel: Parcel) -> tuple[str | None, int]:
    """(name, more): the name a mail gave the parcel, without the further items it holds,
    and how many further items there are (shown as "(+2)", see ``with_more``).

    A name from the items of its newest mail (the title of the first one that has one) is
    taken as it is, and they tell how many more (``Parcel.items``). Any other name from a
    mail is one from a subject: it tells them in words ("… und 2 weitere Artikel"), and one
    stored by an older version may end in the entry's own number ("… (2)" for "…P2"),
    which goes. A name the user typed in is taken as it is.
    """
    name = parcel.name
    if not name or parcel.name_manual:
        return name, 0
    if parcel.items and name == next((i.title for i in parcel.items if i.title), None):
        return name, len(parcel.items) - 1
    if (entry := _ENTRY_NUMBER.search(name)) and parcel.number.endswith(f"P{entry.group(1)}"):
        name = name[: entry.start()]
    if found := MORE_ITEMS.search(name):
        return name[: found.start()], int(found.group(1))
    return name, 0


def with_more(name: str, more: int) -> str:
    """A name with its further items: "Beispiel-Maßband 5 m (+2)"."""
    return f"{name} (+{more})" if more else name


def display_parts(parcel: Parcel, hide_names: bool) -> tuple[str | None, int]:
    """(name, more): the name a parcel is shown by, None if it has none, and how many
    further items it holds (``name_parts``; 0 for any name not from a mail).

    With "Namen ausblenden" (``hide_names``) only a name the user typed in is shown;
    every other parcel gets its neutral name, whatever a mail called it. The stored
    name and mail title are never changed by this. A gift (``Parcel.gift``) is always shown
    by its gift name, also against a name the user typed in.
    """
    if parcel.gift:
        return gift_name(parcel), 0
    if not hide_names:
        return name_parts(parcel)
    if parcel.name and parcel.name_manual:
        return parcel.name, 0
    return neutral_name(parcel), 0


def display_name(parcel: Parcel, hide_names: bool) -> str | None:
    """The name a parcel is shown by as one text, with its further items behind it
    ("… (+2)", see ``display_parts``); None if it has none."""
    name, more = display_parts(parcel, hide_names)
    return with_more(name, more) if name else name


@dataclass(frozen=True)
class PersonConfig:
    """A person set up in the options: her mail addresses and her notify targets."""

    person: str
    addresses: tuple[str, ...]
    notify_targets: tuple[str, ...]

    @classmethod
    def from_option(cls, value: Any) -> PersonConfig | None:
        """One stored entry of the option ``persons``; None if it is no person.

        Addresses are compared in lower case; anything that is no text is dropped.
        """
        if not isinstance(value, dict):
            return None
        person = value.get("person")
        if not isinstance(person, str) or not person.startswith("person."):
            return None
        addresses = (address.strip().lower() for address in _texts(value.get("addresses")))
        return cls(
            person,
            tuple(dict.fromkeys(address for address in addresses if address)),
            tuple(dict.fromkeys(_texts(value.get("notify_targets")))),
        )


def person_configs(options: Mapping[str, Any]) -> list[PersonConfig]:
    """The persons set up in the options (``persons``), each once in stored order;
    anything that is no person is skipped. Needs no person state."""
    stored = options.get(CONF_PERSONS)
    configs: dict[str, PersonConfig] = {}
    for value in stored if isinstance(stored, list) else ():
        config = PersonConfig.from_option(value)
        if config is not None and config.person not in configs:
            configs[config.person] = config
    return list(configs.values())


def shared_addresses(options: Mapping[str, Any]) -> tuple[str, ...]:
    """The addresses set up as shared by several persons (``shared_addresses``), trimmed
    and in lower case, each once; anything that is no text is dropped."""
    stored = _texts(options.get(CONF_SHARED_ADDRESSES))
    addresses = (address.strip().lower() for address in stored)
    return tuple(dict.fromkeys(address for address in addresses if address))
