"""DPD Austria via the public parcel search of mydpd.at (tracking number only).

my.dpd.de only forwards an Austrian parcel to mydpd.at ("forwarding.aspx?…&alpha3=AUT"), so
the German page knows nothing about it. mydpd.at answers its own search without an account:
``POST jws.php/parcel/search`` with the number as the only positional argument returns the
parcel's ``lifecycle`` (status and scans).

One plain request: the integration's own User-Agent, no session, no cookies, no browser
headers. The site has a bot protection; if it refuses the request (403, a page instead of
JSON, an outage), ``fetch_dpd_at`` raises "unavailable", never "not found"; a 429 is
"rate limited" with the site's Retry-After (60 s to a day). What the DPD lookup makes of
that for each user (German page asked as well, pause, "not found" for German users) is
decided in ``dpd.DpdCarrier``. The mails of DPD Austria still tell the status.

Of the answer only the lifecycle is read. Sender and recipient fields are never touched.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime, time
from typing import Any
from zoneinfo import ZoneInfo

import aiohttp

from ..const import MAX_EVENTS
from ..models import NO_ETA_STATUSES, ParcelStatus, TrackingEvent, TrackingResult
from .base import CarrierUnavailable, NotFound, ParseError, RateLimited, has_markup, plain_text

VIENNA = ZoneInfo("Europe/Vienna")
DPD_AT_BASE = "https://www.mydpd.at"
DPD_AT_SEARCH_URL = f"{DPD_AT_BASE}/jws.php/parcel/search"
_TIMEOUT = aiohttp.ClientTimeout(total=25)
_HEADERS = {
    "User-Agent": "ParcelTracker (Home Assistant integration; "
    "+https://github.com/SoerenKaiser99/parcel_tracker)",
    "Content-Type": "application/json; charset=utf-8",
    "Accept": "application/json",
}

# lifecycle state names. Seen live (values 0, 2, 3, 4, 5): ORDER_DATA, ON_THE_WAY, IN_DEPOT,
# IN_DELIVERY, DELIVERED. PICKED_UP (value 1) is assumed from DPD's own wording.
_STATUS = {
    "ORDER_DATA": ParcelStatus.PRE_TRANSIT,
    "PICKED_UP": ParcelStatus.IN_TRANSIT,
    "ON_THE_WAY": ParcelStatus.IN_TRANSIT,
    "IN_DEPOT": ParcelStatus.AT_DELIVERY_DEPOT,
    "IN_DELIVERY": ParcelStatus.OUT_FOR_DELIVERY,
    "DELIVERED": ParcelStatus.DELIVERED,
}
# Only for an entry without a name. Never "delivered": a closed parcel is no longer asked,
# so that must come from a known name or text.
_BY_VALUE = {
    0: ParcelStatus.PRE_TRANSIT,
    1: ParcelStatus.IN_TRANSIT,
    2: ParcelStatus.IN_TRANSIT,
    3: ParcelStatus.AT_DELIVERY_DEPOT,
    4: ParcelStatus.OUT_FOR_DELIVERY,
}
# Names that mean trouble (failed delivery, return, refusal, damage, loss).
_PROBLEM_NAMES = (
    "UNCOLLECT",
    "NEVER_",
    "UNDELIVER",
    "RETURN",
    "FAILED",
    "REFUS",
    "DAMAGE",
    "LOST",
    "EXPIRED",
)
# NOT as a word of the name (NOT_DELIVERED, COLLECTION_NOT_POSSIBLE) - not NOTIFICATION.
_NOT_IN_NAME = re.compile(r"(?:^|_)NOT(?:_|$)")
_PROBLEM_TEXT = re.compile(
    r"Zustellung nicht möglich|nicht zustellbar|Annahme verweigert|"
    r"R(?:ü|ue)cksendung an|retourniert|zur(?:ü|ue)ck an (?:den )?(?:Absender|Versender)|"
    r"(?:Lager|Abhol)frist (?:ist )?abgelaufen",
    re.I,
)
# A Pickup parcel shop or station. Not PICKUP alone: that may be the courier's pickup at
# the sender ("PICKUP_BY_COURIER").
_AT_SHOP = re.compile(
    r"(?:^|_)(?:(?:PARCEL|PICKUP|PAKET)?SHOP|LOCKER)(?:_|$)|PICKUP_STATION|PICKUP_POINT|"
    r"PAKETSTATION"
)
# On the way to a shop or station, not there yet ("DELIVERED_TO_SHOP" is there).
_ON_THE_WAY = ("ON_THE_WAY", "WAY_TO", "ROUTE", "TRANSIT", "REDIRECT", "FORWARD", "IN_DELIVERY")
# The recipient picked it up from a Pickup shop or station - the only way besides the name
# DELIVERED to close a parcel. The whole text must be exactly this sentence (seen live:
# "Paket durch Empfänger abgeholt"), so no negation, future, condition, date, question or
# second actor can hide in it. Only "durch": "vom Empfänger abgeholt" may also be a pickup
# *from* the recipient. A longer wording is rather missed than misread; a state name alone
# never says "collected".
_COLLECTED = re.compile(
    r"(?:Paket\s+)?(?:(?:wurde|ist)\s+)?durch\s+(?:(?:den|die)\s+)?"
    r"Empf(?:ä|ae|a)nger(?:in)?\s+abgeholt(?:\s+worden)?\s*\.?",
    re.I,
)
# "Paket kann (im Paketshop) durch Empfänger abgeholt werden": it waits there. Only for the
# recipient or a shop/station, never a pickup at the sender, and never negated.
_READY = re.compile(r"\bkann\b[^;!?]*\babgeholt\s+werden\b", re.I)
# A text that names a Pickup shop or station (not the recipient: "an Empfänger zugestellt").
_AT_SHOP_TEXT = re.compile(r"Paketshop|Pickup|Paketstation|Packstation|Abholstation", re.I)
_READY_WHERE = re.compile(r"Empf(?:ä|ae|a)nger|Paketshop|Pickup|Paketstation|Station", re.I)
_READY_NOT = re.compile(
    r"\b(?:nicht|nie|niemals|kein|keine|ohne|Versender|Absender|Fahrer|Kurier|alternativ|"
    r"wenn|falls|gewünscht|ab(?!\s+sofort\b)|erst|morgen|voraussichtlich|am\s+\d|"
    r"montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag)\b",
    re.I,
)
# A shop name that is the sender's drop-off or the driver's collection, not "waits for you".
_SHOP_NOT_WAITING = ("COLLECTED", "PICKED", "DROP", "HANDED_IN", "ACCEPTED", "CLOSED", "FULL")
_STAGE = {
    ParcelStatus.PRE_TRANSIT: 0,
    ParcelStatus.IN_TRANSIT: 1,
    ParcelStatus.AT_DELIVERY_DEPOT: 2,
    ParcelStatus.OUT_FOR_DELIVERY: 3,
    ParcelStatus.EXCEPTION: 4,
    ParcelStatus.AWAITING_PICKUP: 4,
    ParcelStatus.DELIVERED: 5,
}


def _stamp(value: Any) -> datetime | None:
    """'20261102144700' (Austrian local time)."""
    try:
        return datetime.strptime(str(value), "%Y%m%d%H%M%S").replace(tzinfo=VIENNA)
    except (TypeError, ValueError):
        return None


def _collected_text(raw: str, text: str) -> bool:
    """The text is exactly the recipient's pickup, in the past (and had no markup that
    might have hidden a word)."""
    return not has_markup(raw) and bool(_COLLECTED.fullmatch(text.strip()))


def _ready_text(text: str) -> bool:
    """The text says the recipient can pick it up at a shop or station."""
    return bool(
        _READY.search(text) and _READY_WHERE.search(text) and not _READY_NOT.search(text)
    )


def _entry_status(state: dict[str, Any]) -> ParcelStatus | None:
    """Status of one scan; None if neither name nor text says (an older scan decides)."""
    name = str(state.get("name") or "").strip().upper()
    raw = str(state.get("text") or "")
    text = unicodedata.normalize("NFC", plain_text(raw))
    if (
        any(word in name for word in _PROBLEM_NAMES)
        or _NOT_IN_NAME.search(name)
        or _PROBLEM_TEXT.search(text)
    ):
        return ParcelStatus.EXCEPTION  # also against a known name ("in delivery", but failed)
    if name == "DELIVERED":
        # Known name, but a text that says otherwise wins: never close on a contradiction
        # (a problem text was already handled above). Any shop word keeps it open - rather
        # a parcel that stays "awaiting pickup" than one closed by mistake.
        if _AT_SHOP_TEXT.search(text) and not _collected_text(raw, text):
            return ParcelStatus.AWAITING_PICKUP  # "im Pickup Paketshop zugestellt"
        return ParcelStatus.DELIVERED
    if name in _STATUS:
        return _STATUS[name]
    if _collected_text(raw, text):
        return ParcelStatus.DELIVERED
    if _AT_SHOP.search(name):
        if any(word in name for word in _SHOP_NOT_WAITING):
            # Picked up by the recipient - or a drop-off by the sender, taken away by the
            # driver. Only the text may close the parcel; here an older scan decides.
            return None
        if any(word in name for word in _ON_THE_WAY):
            return (
                ParcelStatus.OUT_FOR_DELIVERY if "DELIVERY" in name else ParcelStatus.IN_TRANSIT
            )
        return ParcelStatus.AWAITING_PICKUP
    if _ready_text(text):
        return ParcelStatus.AWAITING_PICKUP
    if name:
        return None  # an unknown name: never guessed from its number
    value = state.get("value")
    return _BY_VALUE.get(value) if isinstance(value, int) and not isinstance(value, bool) else None


def _place(depot: Any) -> str | None:
    """The depot's place: a plain text, or the city / name of a depot object."""
    first = depot[0] if isinstance(depot, list) and depot else None
    if isinstance(first, str):
        return first.strip() or None
    if isinstance(first, dict):
        for key in ("city", "name"):
            value = first.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None


def _predict(predict: Any) -> tuple[date | None, datetime | None, datetime | None]:
    """A delivery forecast, if the answer carries one ({"date", "from", "to"} assumed)."""
    if not isinstance(predict, dict):
        return None, None, None
    try:
        day = date.fromisoformat(str(predict.get("date"))[:10])
    except (TypeError, ValueError):
        return None, None, None

    def clock(key: str) -> datetime | None:
        try:
            return datetime.combine(day, time.fromisoformat(str(predict.get(key))[:5]), VIENNA)
        except (TypeError, ValueError):
            return None

    start, end = clock("from"), clock("to")
    if start and end and start >= end:
        start = end = None
    return day, start, end


def parse_dpd_at(parcel: dict[str, Any]) -> TrackingResult:
    """Normalise one parcel of the search answer."""
    lifecycle = parcel.get("lifecycle")
    if not isinstance(lifecycle, dict):
        raise ParseError("DPD AT: no lifecycle")
    entries = lifecycle.get("entries") or []
    if not isinstance(entries, list):
        raise ParseError("DPD AT: entries is no list")
    scans: list[tuple[datetime, ParcelStatus | None, str, str | None, int]] = []
    seen = 0
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict) or not isinstance(entry.get("state"), dict):
            continue
        seen += 1
        state = entry["state"]
        stamp = _stamp(state.get("datetime") or entry.get("datetime"))
        if stamp is None:
            continue
        place = _place(entry.get("depotData"))
        text = plain_text(str(state.get("text") or state.get("name") or "")).strip()
        scans.append((stamp, _entry_status(state), text, place, index))
    if not scans:
        if seen:
            # Scans without a readable time: DPD changed its format - not "unknown parcel".
            raise ParseError("DPD AT: no scan with a readable time")
        raise NotFound("DPD AT knows no scans of this parcel")
    # Newest first; scans of the same second by stage ("delivered" after "in delivery"), then
    # by their place in the list.
    scans.sort(key=lambda scan: (scan[0], _STAGE.get(scan[1], -1), scan[4]), reverse=True)
    status = next((s for _, s, _, _, _ in scans if s is not None), ParcelStatus.UNKNOWN)
    day, start, end = _predict(lifecycle.get("predict"))
    open_parcel = status not in NO_ETA_STATUSES
    events = [TrackingEvent(timestamp=t, text=x, location=p) for t, _, x, p, _ in scans][
        :MAX_EVENTS
    ]
    info = lifecycle.get("state_info")
    return TrackingResult(
        status=status,
        status_text=(plain_text(info).strip() or None) if isinstance(info, str) else None,
        eta_date=day if open_parcel else None,
        eta_from=start if open_parcel else None,
        eta_to=end if open_parcel else None,
        location=next((p for _, _, _, p, _ in scans if p), None),
        pickup_point=None,
        pickup_until=None,
        delivered_at=next(
            (t for t, s, _, _, _ in scans if s is ParcelStatus.DELIVERED), None
        ) if status is ParcelStatus.DELIVERED else None,
        events=events,
    )


_MAX_RETRY_AFTER = 24 * 60 * 60  # seconds: a longer (or absurd) Retry-After waits a day
_MIN_RETRY_AFTER = 60


def _retry_after(value: str | None) -> int | None:
    """Seconds of a ``Retry-After`` header, at most a day; None for anything else."""
    text = (value or "").strip()
    if not (text.isascii() and text.isdigit()):
        return None  # missing, a date, negative, not a number
    text = text.lstrip("0")
    if len(text) > 6:
        return _MAX_RETRY_AFTER  # a huge number is never converted
    # At least a minute: "0" must not read as "no wait" here and "an hour" elsewhere.
    return max(_MIN_RETRY_AFTER, min(int(text or 0), _MAX_RETRY_AFTER))


def _same(parcelno: Any, number: str) -> bool:
    """The answer's number, ignoring spaces, dashes and case."""
    return re.sub(r"[\s-]", "", str(parcelno or "")).upper() == re.sub(r"[\s-]", "", number).upper()


async def fetch_dpd_at(number: str) -> TrackingResult:
    """One lookup at mydpd.at."""
    try:
        async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
            async with session.post(DPD_AT_SEARCH_URL, json=[number], headers=_HEADERS) as resp:
                if resp.status == 429:
                    raise RateLimited(_retry_after(resp.headers.get("Retry-After")))
                if resp.status != 200:
                    raise CarrierUnavailable(f"DPD AT HTTP {resp.status}")
                try:
                    body = await resp.json(content_type=None)
                except ValueError as err:
                    raise CarrierUnavailable("DPD AT answered no JSON (bot protection?)") from err
    except (TimeoutError, aiohttp.ClientError) as err:
        raise CarrierUnavailable(str(err)) from err
    if isinstance(body, dict) and body.get("state") == "failure" and not body.get("data"):
        # A well-formed answer without the parcel: DPD Austria does not know the number
        # (seen live 2026-11-24 for a parcel of Österreichische Post with 14 digits). One
        # observation; should the bot protection ever answer in this shape, it would read
        # as "not found" - an accepted risk.
        raise NotFound(number)
    if not isinstance(body, dict) or body.get("state") != "success":
        raise CarrierUnavailable("DPD AT refused the search")
    data = body.get("data")
    if data is None:
        data = []
    if not isinstance(data, list):
        raise ParseError("DPD AT: data is no list")
    parcel = next(
        (p for p in data if isinstance(p, dict) and _same(p.get("parcelno"), number)), None
    )
    if parcel is None:
        raise NotFound(number)
    return parse_dpd_at(parcel)
