"""DPD Austria via the public search of mydpd.at.

The answers follow two live lookups of 2026-11-24 (lifecycle only; numbers invented).
"""

from datetime import datetime
from unittest.mock import AsyncMock

import aiohttp
import pytest
from aioresponses import aioresponses

from custom_components.parcel_tracker.carriers import build_carriers
from custom_components.parcel_tracker.carriers.base import (
    CarrierUnavailable,
    NotFound,
    ParseError,
    RateLimited,
)
from custom_components.parcel_tracker.carriers.dpd import (
    DPD_ENTRY_URL,
    DpdCarrier,
    _ForwardedToAustria,
    forwarded_to_austria,
)
from custom_components.parcel_tracker.carriers.dpd_at import (
    DPD_AT_BASE,
    DPD_AT_SEARCH_URL,
    VIENNA,
    parse_dpd_at,
)
from custom_components.parcel_tracker.models import ParcelStatus

NUMBER = "09999999999911"
DE_URL = f"{DPD_ENTRY_URL}?action=12&parcelno={NUMBER}"
# (query sorted: aioresponses compares a redirect target unnormalised)
FORWARD_URL = f"https://my.dpd.de/myparcels/forwarding.aspx?alpha3=AUT&parcelno={NUMBER}"


def _entry(stamp, value, name, text, depot=None, kind=None):
    return {
        "depot": "0621",
        "depotData": depot,
        "datetime": stamp,
        "type": kind,
        "state": {"value": value, "name": name, "text": text, "datetime": stamp},
        "extendedOnly": False,
    }


def _parcel(*entries, info="Paket unterwegs", predict=None):
    return {
        "parcelno": NUMBER,
        "sender_name1": "never read",
        "consignee_name1": "never read",
        "lifecycle": {
            "state_info": info,
            "predict": predict,
            "entries": list(entries),
        },
    }


DELIVERED = _parcel(
    _entry("20261030093500", 0, "ORDER_DATA", "Auftragsdaten übermittelt"),
    _entry("20261030182500", 2, "ON_THE_WAY", "Paket unterwegs", ["Leopoldsdorf", "AT"], "05"),
    _entry("20261102054600", 3, "IN_DEPOT", "Im Paketzustellzentrum", ["Leopoldsdorf", "AT"]),
    _entry("20261102080700", 4, "IN_DELIVERY", "In Zustellung"),
    _entry("20261102144700", 5, "DELIVERED", "Erfolgreich zugestellt"),
    info="Erfolgreich zugestellt",
)
ANNOUNCED = _parcel(
    _entry("20261123190200", 0, "ORDER_DATA", "Auftragsdaten übermittelt"),
    info="Auftragsdaten übermittelt",
)


def test_delivered():
    r = parse_dpd_at(DELIVERED)
    assert r.status is ParcelStatus.DELIVERED
    assert r.status_text == "Erfolgreich zugestellt"
    assert r.delivered_at == datetime(2026, 11, 2, 14, 47, tzinfo=VIENNA)
    assert [e.text for e in r.events][:2] == ["Erfolgreich zugestellt", "In Zustellung"]
    assert r.location == "Leopoldsdorf"
    assert "never read" not in repr(r)


def test_announced_and_in_delivery_with_forecast():
    assert parse_dpd_at(ANNOUNCED).status is ParcelStatus.PRE_TRANSIT
    r = parse_dpd_at(
        _parcel(
            _entry("20261124080700", 4, "IN_DELIVERY", "In Zustellung"),
            predict={"date": "2026-11-24", "from": "10:30", "to": "14:30"},
        )
    )
    assert r.status is ParcelStatus.OUT_FOR_DELIVERY
    assert r.eta_from == datetime(2026, 11, 24, 10, 30, tzinfo=VIENNA)
    assert r.eta_to == datetime(2026, 11, 24, 14, 30, tzinfo=VIENNA)


def test_shop_and_unknown_names():
    shop = parse_dpd_at(_parcel(_entry("20261124120000", 6, "IN_PICKUP_SHOP", "Im Paketshop")))
    assert shop.status is ParcelStatus.AWAITING_PICKUP
    odd = parse_dpd_at(_parcel(_entry("20261124120000", 3, "SOMETHING_NEW", "Neu")))
    assert odd.status is ParcelStatus.UNKNOWN  # an unknown name is never guessed from its value
    nameless = parse_dpd_at(_parcel(_entry("20261124120000", 3, None, "Neu")))
    assert nameless.status is ParcelStatus.AT_DELIVERY_DEPOT  # no name: by its value


def test_no_scans_and_bad_shapes():
    with pytest.raises(NotFound):
        parse_dpd_at(_parcel())
    with pytest.raises(ParseError):
        parse_dpd_at({"lifecycle": None})


def _mock_at(m, status=200, payload=None, **kwargs):
    m.post(DPD_AT_SEARCH_URL, status=status, payload=payload, **kwargs)


async def test_austria_first_with_country_at():
    with aioresponses() as m:
        _mock_at(m, payload={"state": "success", "data": [DELIVERED]})
        r = await DpdCarrier("at").fetch(NUMBER, "1230")
        [call] = m.requests[("POST", aiohttp.client.URL(DPD_AT_SEARCH_URL))]
    assert r.status is ParcelStatus.DELIVERED
    assert call.kwargs["json"] == [NUMBER]  # only the number


async def test_german_parcel_falls_back_to_the_german_page():
    with aioresponses() as m:
        _mock_at(m, payload={"state": "success", "data": []})
        m.get(DE_URL, status=200, body="<html>kein Paket</html>")
        with pytest.raises(NotFound):
            await DpdCarrier("at").fetch(NUMBER, None)


def _mock_forwarding(m):
    """my.dpd.de redirects to its "go to DPD Austria" page, as it does live."""
    m.get(DE_URL, status=302, headers={"Location": FORWARD_URL})
    m.get(FORWARD_URL, status=200, body="<html>DPD Austria</html>")


async def test_german_page_forwarding_to_austria_asks_mydpd_at():
    assert forwarded_to_austria(FORWARD_URL)
    assert not forwarded_to_austria(DE_URL)
    with aioresponses() as m:
        _mock_forwarding(m)
        _mock_at(m, payload={"state": "success", "data": [ANNOUNCED]})
        r = await DpdCarrier().fetch(NUMBER, None)
    assert r.status is ParcelStatus.PRE_TRANSIT


async def test_forwarded_parcel_refused_by_mydpd_at_stays_not_found_for_german_users():
    # As before mydpd.at was asked: quiet "not found", no growing backoff, no repair.
    with aioresponses() as m:
        _mock_forwarding(m)
        _mock_at(m, status=403)
        with pytest.raises(NotFound):
            await DpdCarrier().fetch(NUMBER, None)


async def test_rate_limit_from_mydpd_at_is_kept_for_german_users():
    with aioresponses() as m:
        _mock_forwarding(m)
        m.post(DPD_AT_SEARCH_URL, status=429, headers={"Retry-After": "60"})
        with pytest.raises(RateLimited):
            await DpdCarrier().fetch(NUMBER, None)


async def test_austrian_rate_limit_allows_german_fallback_and_delays_austrian_requests(monkeypatch):
    from custom_components.parcel_tracker.carriers import dpd

    now = 100.0
    monkeypatch.setattr(dpd, "monotonic", lambda: now)
    carrier = DpdCarrier("at")
    german_result = parse_dpd_at(ANNOUNCED)
    fetch_de = AsyncMock(side_effect=[german_result, _ForwardedToAustria(NUMBER)])
    monkeypatch.setattr(carrier, "_fetch_de", fetch_de)

    with aioresponses() as m:
        m.post(DPD_AT_SEARCH_URL, status=429, headers={"Retry-After": "60"})
        assert await carrier.fetch(NUMBER, None) is german_result

        now += 20
        with pytest.raises(RateLimited) as err:
            await carrier.fetch(NUMBER, None)
        assert err.value.retry_after == 40
        assert len(m.requests[("POST", aiohttp.client.URL(DPD_AT_SEARCH_URL))]) == 1

        now += 40
        _mock_at(m, payload={"state": "success", "data": [DELIVERED]})
        assert (await carrier.fetch(NUMBER, None)).status is ParcelStatus.DELIVERED


async def test_blocked_mydpd_at_still_asks_the_german_page():
    # Austrian users: a block at mydpd.at must not hide what my.dpd.de knows.
    with aioresponses() as m:
        _mock_at(m, status=403)
        m.get(DE_URL, status=200, body="<html>kein Paket</html>")
        with pytest.raises(NotFound):
            await DpdCarrier("at").fetch(NUMBER, None)
        assert ("GET", aiohttp.client.URL(DE_URL)) in m.requests


async def test_blocked_mydpd_at_and_forwarding_keeps_the_block_error():
    with aioresponses() as m:
        _mock_at(m, status=403)
        _mock_forwarding(m)
        with pytest.raises(CarrierUnavailable, match="403"):
            await DpdCarrier("at").fetch(NUMBER, None)
        [_] = m.requests[("POST", aiohttp.client.URL(DPD_AT_SEARCH_URL))]  # asked only once


async def test_forwarding_after_mydpd_at_said_not_found_is_not_found():
    with aioresponses() as m:
        _mock_at(m, payload={"state": "success", "data": []})
        _mock_forwarding(m)
        with pytest.raises(NotFound):
            await DpdCarrier("at").fetch(NUMBER, None)
        [_] = m.requests[("POST", aiohttp.client.URL(DPD_AT_SEARCH_URL))]


async def test_bot_protection_is_unavailable_not_unknown():
    from custom_components.parcel_tracker.carriers.dpd_at import fetch_dpd_at

    for kwargs in (
        {"status": 403},
        {"status": 200, "body": "<html>challenge</html>"},
        {"payload": {"state": "error"}},
    ):
        with aioresponses() as m:
            _mock_at(m, **kwargs)
            with pytest.raises(CarrierUnavailable):
                await fetch_dpd_at(NUMBER)


async def test_failure_without_data_is_not_found_at_dpd_austria():
    # mydpd.at answers {"state": "failure"} for a number it does not know (a Post parcel)
    from custom_components.parcel_tracker.carriers.dpd_at import fetch_dpd_at

    with aioresponses() as m:
        _mock_at(m, payload={"state": "failure"})
        with pytest.raises(NotFound):
            await fetch_dpd_at(NUMBER)


async def test_country_reaches_the_carrier():
    # Built with country "at", the DPD lookup asks mydpd.at first (and only there).
    async with aiohttp.ClientSession() as session:
        carrier = build_carriers(session, None, "at")["dpd"]
    with aioresponses() as m:
        _mock_at(m, payload={"state": "success", "data": [DELIVERED]})
        result = await carrier.fetch(NUMBER, None)
        assert ("GET", aiohttp.client.URL(DE_URL)) not in m.requests
    assert result.status is ParcelStatus.DELIVERED


async def test_one_plain_request_without_start_page_or_browser_headers():
    from custom_components.parcel_tracker.carriers import dpd_at

    with aioresponses() as m:
        m.post(DPD_AT_SEARCH_URL, payload={"state": "success", "data": [DELIVERED]})
        r = await dpd_at.fetch_dpd_at(NUMBER)
        assert ("GET", aiohttp.client.URL(f"{DPD_AT_BASE}/")) not in m.requests
        [call] = m.requests[("POST", aiohttp.client.URL(DPD_AT_SEARCH_URL))]
    assert r.status is ParcelStatus.DELIVERED
    headers = call.kwargs["headers"]
    assert headers["User-Agent"].startswith("ParcelTracker (Home Assistant integration")
    assert "Origin" not in headers and "X-Requested-With" not in headers
    assert "Referer" not in headers


async def test_rate_limit_keeps_retry_after():
    from custom_components.parcel_tracker.carriers import dpd_at

    with aioresponses() as m:
        m.post(DPD_AT_SEARCH_URL, status=429, headers={"Retry-After": "300"})
        with pytest.raises(RateLimited) as err:
            await dpd_at.fetch_dpd_at(NUMBER)
    assert err.value.retry_after == 300


def test_collected_from_the_pickup_station_is_delivered():
    result = parse_dpd_at(
        _parcel(
            _entry("20261125121300", 6, "IN_PICKUP_STATION", "In der Pickup Paketstation"),
            _entry("20261125145400", 7, "PICKUP_STATION_PICKED", "Paket durch Empfänger abgeholt"),
        )
    )
    assert result.status is ParcelStatus.DELIVERED


def _status(*entries):
    return parse_dpd_at(_parcel(*entries)).status


def test_collected_only_in_the_past_tense():
    waiting = _entry(
        "20261125121300", 6, "IN_PICKUP_SHOP", "Paket kann durch Empfänger abgeholt werden"
    )
    assert _status(waiting) is ParcelStatus.AWAITING_PICKUP
    assert _status(_entry("20261125121300", 7, None, "Paket durch Empfänger abgeholt")) is (
        ParcelStatus.DELIVERED
    )


def test_failed_delivery_is_a_problem_never_delivered():
    failed = _entry("20261125121300", 5, "NOT_DELIVERED", "Zustellung nicht möglich")
    assert _status(failed) is ParcelStatus.EXCEPTION
    returned = _entry("20261125121300", 5, "RETURN_TO_SENDER", "Rücksendung an Versender")
    assert _status(returned) is ParcelStatus.EXCEPTION
    odd_text = _entry("20261125121300", 5, "SOMETHING_NEW", "Annahme verweigert")
    assert _status(odd_text) is ParcelStatus.EXCEPTION


def test_value_fallback_never_closes_a_parcel():
    depot = _entry("20261124080000", 3, "IN_DEPOT", "Im Depot")
    unknown = _entry("20261124120000", 5, "SOMETHING_NEW", "Neu")
    assert _status(depot, unknown) is ParcelStatus.AT_DELIVERY_DEPOT  # the older scan decides
    assert _status(_entry("20261124120000", 5, None, "Neu")) is ParcelStatus.UNKNOWN


def test_on_the_way_to_the_shop_is_not_awaiting_pickup():
    assert _status(_entry("20261124120000", 2, "ON_THE_WAY_TO_SHOP", "Unterwegs")) is (
        ParcelStatus.IN_TRANSIT
    )
    assert _status(_entry("20261124120000", 6, "PICKUP_SHOP_REDIRECTED", "Umgeleitet")) is (
        ParcelStatus.IN_TRANSIT
    )


def test_same_second_scans_take_the_later_stage():
    for order in ((4, 5), (5, 4)):
        entries = {
            4: _entry("20261124120000", 4, "IN_DELIVERY", "In Zustellung"),
            5: _entry("20261124120000", 5, "DELIVERED", "Zugestellt"),
        }
        assert _status(*(entries[i] for i in order)) is ParcelStatus.DELIVERED


def test_depot_object_gives_its_city_not_its_repr():
    depot = [{"city": "Leopoldsdorf", "country": "AT"}]
    result = parse_dpd_at(_parcel(_entry("20261124120000", 3, "IN_DEPOT", "Im Depot", depot)))
    assert result.location == "Leopoldsdorf"
    assert (
        parse_dpd_at(_parcel(_entry("20261124120000", 3, "IN_DEPOT", "x", [{}]))).location is None
    )


async def test_parcel_number_formatting_is_ignored():
    from custom_components.parcel_tracker.carriers.dpd_at import fetch_dpd_at

    spaced = dict(DELIVERED, parcelno="0999 9999 9999 11")
    with aioresponses() as m:
        _mock_at(m, payload={"state": "success", "data": [spaced]})
        r = await fetch_dpd_at(NUMBER)
    assert r.status is ParcelStatus.DELIVERED


def test_a_name_alone_never_closes_the_parcel():
    # Only the text "durch Empfänger abgeholt" (or the name DELIVERED) closes a parcel:
    # at Hermes, PARCELSHOP_COLLECTED_BY_DRIVER is the driver taking a drop-off away.
    station = _entry("20261125121300", 6, "IN_PICKUP_STATION", "In der Pickup Paketstation")
    for name in ("PICKUP_STATION_PICKED", "PARCELSHOP_COLLECTED_BY_DRIVER", "SHOP_COLLECTED"):
        picked = _entry("20261125145400", 7, name, "")
        assert _status(station, picked) is ParcelStatus.AWAITING_PICKUP, name
    courier = _entry("20261124120000", 1, "PICKUP_BY_COURIER", "Paket beim Versender abgeholt")
    assert _status(courier) is ParcelStatus.UNKNOWN  # not "awaiting pickup" either


def test_negated_pickup_in_a_shop_and_not_collected_names():
    text = "Paket wurde nicht vom Empfänger abgeholt"
    in_shop = _entry("20261125121300", 6, "IN_PICKUP_SHOP", text)
    assert _status(in_shop) is ParcelStatus.AWAITING_PICKUP
    named = _entry("20261125121300", 7, "PICKUP_NOT_COLLECTED", "Frist abgelaufen")
    assert _status(named) is ParcelStatus.EXCEPTION


def test_delivered_to_shop_is_awaiting_pickup():
    shop = _entry("20261125121300", 6, "DELIVERED_TO_SHOP", "Im Paketshop")
    assert _status(shop) is ParcelStatus.AWAITING_PICKUP
    way = _entry("20261125121300", 6, "IN_DELIVERY_TO_SHOP", "Unterwegs zum Paketshop")
    assert _status(way) is ParcelStatus.OUT_FOR_DELIVERY


async def test_unknown_answer_shape_still_asks_the_german_page(monkeypatch):
    from custom_components.parcel_tracker.carriers import dpd

    async def broken(number):
        raise ParseError("new format")

    monkeypatch.setattr(dpd, "fetch_dpd_at", broken)
    with aioresponses() as m:
        m.get(DE_URL, status=200, body="<html>kein Paket</html>")
        with pytest.raises(NotFound):
            await DpdCarrier("at").fetch(NUMBER, None)
        assert ("GET", aiohttp.client.URL(DE_URL)) in m.requests
    with aioresponses() as m:
        _mock_forwarding(m)
        with pytest.raises(NotFound):  # German users: quiet, as before
            await DpdCarrier().fetch(NUMBER, None)


async def test_refusal_pauses_mydpd_at_but_not_the_german_page(monkeypatch):
    from custom_components.parcel_tracker.carriers import dpd

    now = 100.0
    monkeypatch.setattr(dpd, "monotonic", lambda: now)
    carrier = DpdCarrier("at")
    url = ("POST", aiohttp.client.URL(DPD_AT_SEARCH_URL))
    de = ("GET", aiohttp.client.URL(DE_URL))
    with aioresponses() as m:
        _mock_at(m, status=403)
        m.get(DE_URL, status=200, body="<html>kein Paket</html>", repeat=True)
        with pytest.raises(NotFound):  # the refusal itself: the German page decides
            await carrier.fetch(NUMBER, None)
        now += 60
        with pytest.raises(RateLimited) as err:  # paused: asked again after the pause
            await carrier.fetch(NUMBER, None)
        assert err.value.retry_after == dpd._AT_PAUSE - 60
        assert len(m.requests[url]) == 1  # mydpd.at not asked during the pause
        assert len(m.requests[de]) == 2  # the German page still is
        now += dpd._AT_PAUSE
        _mock_at(m, payload={"state": "success", "data": [DELIVERED]})
        assert (await carrier.fetch(NUMBER, None)).status is ParcelStatus.DELIVERED
        assert len(m.requests[url]) == 2


def test_pickup_at_the_sender_never_closes_the_parcel():
    order = _entry("20261124080000", 0, "ORDER_DATA", "Auftragsdaten übermittelt")
    for name in ("PARCEL_PICKED_UP", "PICKED_UP_BY_COURIER", "COLLECTED_FROM_SENDER"):
        picked = _entry("20261124120000", 1, name, "Paket beim Versender abgeholt")
        assert _status(order, picked) is not ParcelStatus.DELIVERED, name


def test_text_vetoes_a_collected_name():
    for text in ("Paket wurde nicht vom Empfänger abgeholt", "Paket kann abgeholt werden"):
        entry = _entry("20261125121300", 7, "PICKUP_STATION_PICKED", text)
        assert _status(entry) is not ParcelStatus.DELIVERED, text


@pytest.mark.parametrize(
    "text",
    [
        "Paket wartet darauf, vom Empfänger abgeholt zu werden",
        "Paket muss bis 12.12. vom Empfänger abgeholt sein",
        "Sie erhalten eine Nachricht, sobald das Paket vom Empfänger abgeholt wird",
        "Paket wird morgen durch den Empfänger abgeholt",
        "Paket soll vom Empfänger abgeholt und retourniert werden",
        "Paket kann durch Empfänger abgeholt&nbsp;werden",
        "Paket kann durch Empfänger abgeholt<br>werden",
        "Lagerfrist abgelaufen, ohne vom Empfänger abgeholt",
        "Retoure: Paket wurde durch DPD vom Empfänger abgeholt",
        "Ruecksendung, da vom Empfänger abgeholt?",
        "Paket wurde nie vom Empfänger abgeholt",
        "Paket wurde niemals vom Empfänger abgeholt",
        "Paket nicht bis 12.12. vom Empfänger abgeholt",
        "Paket wird am 12.12. durch Empfänger abgeholt",
        "Bitte bis 14.12. vom Empfänger abgeholt",
        "Paket durch Empfänger abgeholt. Keine weiteren Schritte nötig.",  # rather missed
        "Abholung im Pickup Paketshop. Paket durch Empfänger abgeholt.",  # rather missed
        "Paket wird am 12.12. vom Empfänger abgeholt",
        "Paket wird voraussichtlich am 12.12. durch den Empfänger abgeholt",
        "Paket wurde nicht bis 12.12. vom Empfänger abgeholt",
        "Paket muss bis spätestens 12.12. vom Empfänger abgeholt",
        "Paket wird in ca. 2 Tagen vom Empfänger abgeholt",
        "Paket noch nicht abgeholt. Erinnerung: bitte vom Empfänger abgeholt",
        "Paket nicht zugestellt; vom Empfänger abgeholt",
        "Info folgt, falls vom Empfänger abgeholt",
        "Info, wenn vom Empfänger abgeholt",
        "Paket voraussichtlich vom Empfänger abgeholt",
        "Es wird erwartet, dass das Paket ab dem 12.12. vom Empfänger abgeholt",
        "Paket wurde von DPD vom Empfänger abgeholt",
        "Paket wurde vom Fahrer vom Empfänger abgeholt",
        "Paket vom Empfänger abgeholt?",
        "Paket wurde vom Empfänger abgeholt",  # may be a pickup *from* the recipient
        "Paket <nicht> durch Empfänger abgeholt",
        "Paket &lt;nicht&gt; durch Empfänger abgeholt",
        "Paket <!-- nicht --> durch Empfänger abgeholt",
    ],
)
@pytest.mark.parametrize("name", [None, "SOMETHING_NEW", "IN_PICKUP_SHOP"])
def test_only_a_plain_past_pickup_closes(text, name):
    assert _status(_entry("20261125121300", 7, name, text)) is not ParcelStatus.DELIVERED


@pytest.mark.parametrize(
    "text",
    [
        "Paket durch Empfaenger abgeholt.",
        "Paket durch die Empfängerin abgeholt",
        "Paket durch Empfa\u0308nger abgeholt",  # decomposed umlaut
        "Paket ist durch den Empfänger abgeholt worden",
        "Paket durch Empfanger abgeholt",
        "Paket wurde durch den Empfänger abgeholt.",
    ],
)
def test_plain_past_pickup_variants_close(text):
    assert _status(_entry("20261125121300", 7, None, text)) is ParcelStatus.DELIVERED


def test_ready_text_without_a_shop_name_is_awaiting_pickup():
    text = "Paket kann durch Empfänger abgeholt werden"
    ready = _entry("20261125121300", 6, "SOMETHING_NEW", text)
    assert _status(ready) is ParcelStatus.AWAITING_PICKUP
    not_yet = _entry("20261125121300", 6, "SOMETHING_NEW", "Paket kann noch nicht abgeholt werden")
    assert _status(not_yet) is ParcelStatus.UNKNOWN


def test_shop_names_of_the_sender_and_expired_pickups():
    for name in ("SHOP_DROP_OFF", "DROPPED_AT_SHOP", "PICKUP_POINT_PARCEL_HANDED_IN"):
        assert _status(_entry("20261124120000", 6, name, "")) is ParcelStatus.UNKNOWN, name
    for name in ("SHOP_COLLECTION_EXPIRED", "SHOP_UNCOLLECTED", "SHOP_NEVER_COLLECTED"):
        assert _status(_entry("20261124120000", 6, name, "")) is ParcelStatus.EXCEPTION, name
    expired = _entry("20261124120000", 6, "IN_PICKUP_SHOP", "Lagerfrist abgelaufen")
    assert _status(expired) is ParcelStatus.EXCEPTION


def test_name_with_spaces_is_still_known():
    assert _status(_entry("20261124120000", 5, " delivered ", "Zugestellt")) is (
        ParcelStatus.DELIVERED
    )


def test_unreadable_times_are_a_format_change_not_an_unknown_parcel():
    entry = _entry("2026-11-02T14:47:00", 3, "IN_DEPOT", "Im Depot")
    with pytest.raises(ParseError):
        parse_dpd_at(_parcel(entry))
    with pytest.raises(NotFound):
        parse_dpd_at(_parcel())


async def test_data_of_an_unknown_shape_is_a_parse_error():
    from custom_components.parcel_tracker.carriers.dpd_at import fetch_dpd_at

    with aioresponses() as m:
        _mock_at(m, payload={"state": "success", "data": {"parcelno": NUMBER}})
        with pytest.raises(ParseError):
            await fetch_dpd_at(NUMBER)


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("60", 60),
        ("0", 60),
        ("5", 60),
        ("31536000", 86400),
        ("1" * 30, 86400),
        ("²", None),
        ("x", None),
    ],
)
async def test_retry_after_is_capped_at_a_day(header, expected):
    from custom_components.parcel_tracker.carriers.dpd_at import fetch_dpd_at

    with aioresponses() as m:
        m.post(DPD_AT_SEARCH_URL, status=429, headers={"Retry-After": header})
        with pytest.raises(RateLimited) as err:
            await fetch_dpd_at(NUMBER)
    assert err.value.retry_after == expected


async def test_rate_limit_without_retry_after_waits_an_hour(monkeypatch):
    from custom_components.parcel_tracker.carriers import dpd

    monkeypatch.setattr(dpd, "monotonic", lambda: 100.0)
    carrier = DpdCarrier("at")
    with aioresponses() as m:
        m.post(DPD_AT_SEARCH_URL, status=429)
        m.get(DE_URL, status=200, body="<html>kein Paket</html>")
        with pytest.raises(RateLimited):
            await carrier.fetch(NUMBER, None)
    assert carrier._at_retry_at == 100.0 + 3600


async def test_timeout_at_mydpd_at_pauses_it(monkeypatch):
    from custom_components.parcel_tracker.carriers import dpd

    now = 100.0
    monkeypatch.setattr(dpd, "monotonic", lambda: now)
    carrier = DpdCarrier("at")
    with aioresponses() as m:
        m.post(DPD_AT_SEARCH_URL, exception=TimeoutError())
        _mock_forwarding(m)
        with pytest.raises(CarrierUnavailable):
            await carrier.fetch(NUMBER, None)
    assert carrier._at_paused_until == now + dpd._AT_PAUSE


async def test_german_user_during_pause_or_cooldown_sends_no_request_to_mydpd_at(monkeypatch):
    from custom_components.parcel_tracker.carriers import dpd

    monkeypatch.setattr(dpd, "monotonic", lambda: 100.0)
    for attr in ("_at_paused_until", "_at_retry_at"):
        carrier = DpdCarrier()
        setattr(carrier, attr, 1000.0)
        with aioresponses() as m:
            _mock_forwarding(m)
            with pytest.raises(RateLimited):
                await carrier.fetch(NUMBER, None)
            assert ("POST", aiohttp.client.URL(DPD_AT_SEARCH_URL)) not in m.requests


async def test_german_outage_during_a_rate_limit_stays_an_outage():
    # A my.dpd.de outage is not hidden behind mydpd.at's wait (backoff and repair stay right).
    with aioresponses() as m:
        m.post(DPD_AT_SEARCH_URL, status=429, headers={"Retry-After": "3600"})
        m.get(DE_URL, exception=TimeoutError())
        with pytest.raises(CarrierUnavailable):
            await DpdCarrier("at").fetch(NUMBER, None)


async def test_unknown_german_parcel_is_asked_again_after_an_hour_at_most():
    from custom_components.parcel_tracker.carriers import dpd

    with aioresponses() as m:
        m.post(DPD_AT_SEARCH_URL, status=429, headers={"Retry-After": "86400"})
        m.get(DE_URL, status=200, body="<html>kein Paket</html>")
        with pytest.raises(RateLimited) as err:
            await DpdCarrier("at").fetch(NUMBER, None)
    assert err.value.retry_after == dpd._NOT_FOUND_AGAIN


def test_ready_from_a_later_date_is_not_awaiting_pickup_yet():
    text = "Paket kann ab 12.12. durch Empfänger abgeholt werden"
    assert _status(_entry("20261125121300", 6, "SOMETHING_NEW", text)) is ParcelStatus.UNKNOWN


def test_pickup_at_the_sender_is_not_awaiting_pickup():
    for text in (
        "Paket kann beim Versender abgeholt werden",
        "Paket kann vom Fahrer beim Absender abgeholt werden",
    ):
        assert _status(_entry("20261124120000", 1, "SOMETHING_NEW", text)) is (
            ParcelStatus.UNKNOWN
        ), text


def test_shop_only_as_a_word_of_the_name():
    assert _status(_entry("20261124120000", 3, "WORKSHOP_IN_DEPOT", "")) is ParcelStatus.UNKNOWN


def test_an_outgoing_return_is_no_problem_by_its_text():
    for text in ("Retoure angemeldet", "Retourenlabel erstellt"):
        assert _status(_entry("20261124120000", 1, "SOMETHING_NEW", text)) is (
            ParcelStatus.UNKNOWN
        ), text


def test_offers_and_closed_shops_are_not_awaiting_pickup():
    for text in (
        "Alternativ kann das Paket auch im Pickup Paketshop abgeholt werden",
        "Wenn gewünscht, kann das Paket in einer Pickup Station abgeholt werden",
        "Paket kann ab morgen im Paketshop abgeholt werden",
        "Paket kann erst nach Zahlung im Paketshop abgeholt werden",
    ):
        assert _status(_entry("20261124120000", 6, "SOMETHING_NEW", text)) is (
            ParcelStatus.UNKNOWN
        ), text
    for name in ("SHOP_CLOSED", "PICKUP_POINT_CLOSED", "LOCKER_FULL", "ADDRESS_BLOCKER"):
        assert _status(_entry("20261124120000", 6, name, "")) is ParcelStatus.UNKNOWN, name


def test_delivered_name_with_a_contradicting_text():
    failed = _entry("20261125121300", 5, "DELIVERED", "Zustellung nicht möglich")
    assert _status(failed) is ParcelStatus.EXCEPTION
    at_shop = _entry("20261125121300", 5, "DELIVERED", "Paket im Pickup Paketshop zugestellt")
    assert _status(at_shop) is ParcelStatus.AWAITING_PICKUP
    collected = _entry("20261125121300", 5, "DELIVERED", "Paket durch Empfänger abgeholt")
    assert _status(collected) is ParcelStatus.DELIVERED
    to_recipient = _entry("20261125121300", 5, "DELIVERED", "Paket an Empfänger zugestellt")
    assert _status(to_recipient) is ParcelStatus.DELIVERED


def test_ready_from_now_on_is_awaiting_pickup():
    text = "Ihr Paket kann ab sofort im Pickup Paketshop abgeholt werden"
    assert _status(_entry("20261125121300", 6, "SOMETHING_NEW", text)) is (
        ParcelStatus.AWAITING_PICKUP
    )


def test_a_problem_carries_no_forecast():
    parcel = _parcel(
        _entry("20261124120000", 5, "NOT_DELIVERED", "Zustellung nicht möglich"),
        predict={"date": "2026-11-25", "from": "10:00", "to": "12:00"},
    )
    result = parse_dpd_at(parcel)
    assert result.status is ParcelStatus.EXCEPTION
    assert result.eta_date is None and result.eta_from is None


def test_a_problem_text_wins_over_a_known_name():
    failed = _entry("20261125121300", 4, "IN_DELIVERY", "Zustellung nicht möglich")
    assert _status(failed) is ParcelStatus.EXCEPTION
    refused = _entry("20261125121300", 5, "DELIVERED", "Annahme verweigert")
    assert _status(refused) is ParcelStatus.EXCEPTION


def test_a_negative_name_wins_over_the_pickup_sentence():
    odd = _entry("20261125121300", 7, "COLLECTION_NOT_POSSIBLE", "Paket durch Empfänger abgeholt")
    assert _status(odd) is ParcelStatus.EXCEPTION


def test_ready_on_a_later_day_is_not_awaiting_pickup_yet():
    text = "Paket kann voraussichtlich am Montag im Paketshop abgeholt werden"
    assert _status(_entry("20261125121300", 6, "SOMETHING_NEW", text)) is ParcelStatus.UNKNOWN


def test_forwarding_only_to_austria_exactly():
    base = "https://my.dpd.de/myparcels/forwarding.aspx?parcelno=1"
    assert forwarded_to_austria(f"{base}&alpha3=AUT")
    assert not forwarded_to_austria(f"{base}&alpha3=AUTO")
    assert not forwarded_to_austria(f"{base}&alpha3=CHE")


def test_notification_names_are_no_problem():
    for name in ("DELIVERY_NOTIFICATION_SENT", "SHOP_NOTE", "PICKUP_NOTICE"):
        assert _status(_entry("20261124120000", 2, name, "")) is not ParcelStatus.EXCEPTION, name


def test_a_place_after_am_is_still_ready():
    text = "Paket kann am Standort im Paketshop abgeholt werden"
    assert _status(_entry("20261124120000", 6, "SOMETHING_NEW", text)) is (
        ParcelStatus.AWAITING_PICKUP
    )


async def test_waits_never_exceed_their_cap(monkeypatch):
    from custom_components.parcel_tracker.carriers import dpd

    start = 98221.99278430278  # (start + 86400) - start rounds to 86400.00000000001
    monkeypatch.setattr(dpd, "monotonic", lambda: start)
    carrier = DpdCarrier("at")
    carrier._at_retry_at = start + 86400
    with pytest.raises(RateLimited) as err:
        await carrier._fetch_at(NUMBER)
    assert err.value.retry_after == 86400
    carrier._at_retry_at = 0.0
    carrier._at_paused_until = start + dpd._AT_PAUSE
    with pytest.raises(RateLimited) as err:
        await carrier._fetch_at(NUMBER)
    assert err.value.retry_after == dpd._AT_PAUSE
