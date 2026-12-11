"""DPD Austria via the public parcel search of mydpd.at (tracking number only).

my.dpd.de only forwards an Austrian parcel to mydpd.at ("forwarding.aspx?…&alpha3=AUT"), so
the German page knows nothing about it. mydpd.at answers its own search without an account:
``POST jws.php/parcel/search`` with the number as the only positional argument returns the
parcel's ``lifecycle`` (status and scans).

One plain request: the integration's own User-Agent, no session, no cookies, no browser
headers. The site has a bot protection; if it refuses the request (403, a page instead of
JSON), the lookup is "unavailable", never "not found"; a 429 is "rate limited" with the
site's Retry-After. The mails of DPD Austria still tell the status.

Of the answer only the lifecycle is read. Sender and recipient fields are never touched.
"""

from __future__ import annotations

import re
from datetime import date, datetime, time
from typing import Any
from zoneinfo import ZoneInfo

import aiohttp

from ..const import MAX_EVENTS
from ..models import ParcelStatus, TrackingEvent, TrackingResult
from .base import CarrierUnavailable, NotFound, ParseError, RateLimited, plain_text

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

# lifecycle state names (value 0..5 seen live: ORDER_DATA, ON_THE_WAY, IN_DEPOT, IN_DELIVERY,
# DELIVERED).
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
    "NOT_DELIVERED",
    "NOT_COLLECTED",
    "NOT_PICKED",
    "UNDELIVER",
    "RETURN",
    "FAILED",
    "REFUS",
    "DAMAGE",
    "LOST",
)
_PROBLEM_TEXT = re.compile(
    r"Zustellung nicht möglich|nicht zustellbar|Annahme verweigert|Rücksendung|"
    r"zurück an (?:den )?(?:Absender|Versender)",
    re.I,
)
# On the way to a shop or station, not there yet ("DELIVERED_TO_SHOP" is there).
_ON_THE_WAY = ("ON_THE_WAY", "WAY_TO", "ROUTE", "TRANSIT", "REDIRECT", "FORWARD", "IN_DELIVERY")
# "Paket durch Empfänger abgeholt" (past): collected from a Pickup shop or station. Not
# "Paket kann durch Empfänger abgeholt werden" (future: it waits there), and never with a
# "nicht" anywhere in the text ("Paket wurde nicht vom Empfänger abgeholt").
_COLLECTED = re.compile(
    r"(?:durch|vom|von)\s+(?:dem\s+|den\s+)?Empf[aä]nger\s+abgeholt(?!\s+werden)", re.I
)
_NEGATION = re.compile(r"\b(?:nicht|nie|niemals|kein|keine)\b", re.I)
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


_NOT_YET = re.compile(r"abgeholt\s+werden", re.I)


def _collected_text(text: str) -> bool:
    """The text says the recipient picked it up: past tense, never negated."""
    return bool(_COLLECTED.search(text)) and not _NEGATION.search(text)


def _entry_status(state: dict[str, Any]) -> ParcelStatus | None:
    """Status of one scan; None if neither name nor text says (an older scan decides)."""
    name = str(state.get("name") or "").upper()
    text = str(state.get("text") or "")
    if name in _STATUS:
        return _STATUS[name]
    if any(word in name for word in _PROBLEM_NAMES) or _PROBLEM_TEXT.search(text):
        return ParcelStatus.EXCEPTION
    if "SHOP" in name or "PICKUP" in name:
        # Only here a name may say "picked up": elsewhere PICKED_UP / COLLECTED mean the
        # courier took it from the sender.
        named = "NOT_" not in name and ("COLLECTED" in name or "PICKED" in name)
        if named and (_NEGATION.search(text) or _NOT_YET.search(text)):
            named = False  # the text says otherwise: never close on a contradiction
        if named or _collected_text(text):
            return ParcelStatus.DELIVERED
        if any(word in name for word in _ON_THE_WAY):
            return (
                ParcelStatus.OUT_FOR_DELIVERY if "DELIVERY" in name else ParcelStatus.IN_TRANSIT
            )
        return ParcelStatus.AWAITING_PICKUP
    if _collected_text(text):
        return ParcelStatus.DELIVERED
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
        value = first.get("city") or first.get("name")
        if isinstance(value, str):
            return value.strip() or None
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
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict) or not isinstance(entry.get("state"), dict):
            continue
        state = entry["state"]
        stamp = _stamp(state.get("datetime") or entry.get("datetime"))
        if stamp is None:
            continue
        place = _place(entry.get("depotData"))
        text = plain_text(str(state.get("text") or state.get("name") or "")).strip()
        scans.append((stamp, _entry_status(state), text, place, index))
    if not scans:
        raise NotFound("DPD AT knows no scans of this parcel")
    # Newest first; scans of the same second by stage ("delivered" after "in delivery"), then
    # by their place in the list.
    scans.sort(key=lambda scan: (scan[0], _STAGE.get(scan[1], -1), scan[4]), reverse=True)
    status = next((s for _, s, _, _, _ in scans if s is not None), ParcelStatus.UNKNOWN)
    day, start, end = _predict(lifecycle.get("predict"))
    open_parcel = status not in (ParcelStatus.DELIVERED, ParcelStatus.AWAITING_PICKUP)
    events = [TrackingEvent(timestamp=t, text=x, location=p) for t, _, x, p, _ in scans][
        :MAX_EVENTS
    ]
    info = lifecycle.get("state_info")
    return TrackingResult(
        status=status,
        status_text=plain_text(info).strip() or None if isinstance(info, str) else None,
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


def _same(parcelno: Any, number: str) -> bool:
    """The answer's number, ignoring spaces, dashes and case."""
    return re.sub(r"[\s-]", "", str(parcelno or "")).upper() == re.sub(r"[\s-]", "", number).upper()


async def fetch_dpd_at(number: str) -> TrackingResult:
    """One lookup at mydpd.at."""
    try:
        async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
            async with session.post(DPD_AT_SEARCH_URL, json=[number], headers=_HEADERS) as resp:
                if resp.status == 429:
                    retry = resp.headers.get("Retry-After")
                    raise RateLimited(int(retry) if retry and retry.isdigit() else None)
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
        # (seen live 2026-11-24 for a parcel of Österreichische Post with 14 digits).
        raise NotFound(number)
    if not isinstance(body, dict) or body.get("state") != "success":
        raise CarrierUnavailable("DPD AT refused the search")
    data = body.get("data")
    parcel = next(
        (p for p in data or [] if isinstance(p, dict) and _same(p.get("parcelno"), number)),
        None,
    ) if isinstance(data, list) else None
    if parcel is None:
        raise NotFound(number)
    return parse_dpd_at(parcel)
