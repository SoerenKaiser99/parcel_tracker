import time
from datetime import date, datetime, timedelta
from email import policy
from email.message import EmailMessage

import pytest

from custom_components.parcel_tracker.carriers.base import BERLIN
from custom_components.parcel_tracker.mail import known_sender_domain, parse_mail
from custom_components.parcel_tracker.mail.apply import apply_update
from custom_components.parcel_tracker.mail.base import at, sent_at
from custom_components.parcel_tracker.mail.shipping import (
    AMAZON_DHL_NAME,
    LINK_NUMBERS_MAX,
    parse_dhl_mail,
    parse_generic,
    parse_ups_mail,
)
from custom_components.parcel_tracker.models import Parcel, ParcelStatus

from .conftest import load_mail

NOW = datetime(2026, 10, 1, 12, 0, tzinfo=BERLIN)


def _msg(subject: str, body: str, from_: str) -> EmailMessage:
    msg = EmailMessage(policy=policy.default)
    msg["From"] = from_
    msg["Subject"] = subject
    msg["Date"] = "Wed, 30 Sep 2026 08:00:00 +0000"
    msg.set_content(body)
    return msg


def test_dhl_amazon_shipment_with_day_and_month():
    [u] = parse_dhl_mail(load_mail("045_noreply_ihre_amazon_sendung_ist_unterweg.eml"))
    assert (u.number, u.carrier) == ("JJD000012978217606560", "dhl")
    assert u.status is ParcelStatus.IN_TRANSIT
    assert u.shop == "amazon"
    assert u.title == AMAZON_DHL_NAME == "Amazon-Sendung (DHL)"
    assert u.eta_date == date(2026, 7, 31)
    assert u.eta_from is None


def test_dhl_today_window():
    [u] = parse_dhl_mail(load_mail("049_noreply_ihre_amazon_sendung_kommt_heute_.eml"))
    assert u.status is ParcelStatus.OUT_FOR_DELIVERY
    assert u.shop == "amazon"
    assert u.eta_date == date(2026, 7, 31)
    assert u.eta_from == datetime(2026, 7, 31, 13, 10, tzinfo=BERLIN)
    assert u.eta_to == datetime(2026, 7, 31, 14, 40, tzinfo=BERLIN)


def test_dhl_day_without_month_and_not_amazon():
    msg = _msg(
        "Ihre Sendung ist unterwegs",
        "Ihre Sendung wird Ihnen voraussichtlich\nam Freitag, den 2.\nzugestellt.\n"
        "00340999999999999917",
        "DHL Paket <noreply@dhl.de>",
    )
    [u] = parse_dhl_mail(msg)
    assert u.number == "00340999999999999917"
    assert u.shop is None
    assert u.title is None
    assert u.eta_date == date(2026, 10, 2)


def test_dhl_without_number_gives_nothing():
    assert parse_dhl_mail(_msg("Hallo", "kein Paket", "DHL Paket <noreply@dhl.de>")) == []


def test_ups_announcement():
    [u] = parse_ups_mail(load_mail("070_pkginfo_ups_versandbenachrichtigung_kont.eml"))
    assert (u.number, u.carrier) == ("1Z999AA11026832876", "ups")
    assert u.status is ParcelStatus.PRE_TRANSIT
    assert u.eta_date == date(2019, 3, 6)
    assert u.title == "Beispiel Versand GmbH"


def test_ups_delivered_with_time():
    [u] = parse_ups_mail(load_mail("071_pkginfo_ups_zustellbenachrichtigung_kont.eml"))
    assert u.status is ParcelStatus.DELIVERED
    assert u.delivered_at == datetime(2019, 3, 5, 13, 43, tzinfo=BERLIN)
    assert u.title is None


def test_generic_takes_only_safe_numbers_and_no_unknown_sender_name():
    msg = _msg(
        "Deine Bestellung ist unterwegs",
        "Sendungsnummer 00340999999999999917, Kundennummer 09999999999901",
        "Kaffeerösterei Beispiel <shop@example.org>",
    )
    updates = parse_generic(msg)
    assert [(u.carrier, u.number, u.title, u.status) for u in updates] == [
        ("dhl", "00340999999999999917", None, None)
    ]


def test_generic_dpd_needs_dpd_in_text_and_a_label():
    msg = _msg("Versand mit DPD", "Paketnummer 09999999999901", "Shop <shop@example.org>")
    assert [(u.carrier, u.number) for u in parse_generic(msg)] == [("dpd", "09999999999901")]
    msg = _msg("Versand", "Paketnummer 09999999999901", "Shop <shop@example.org>")
    assert parse_generic(msg) == []


def test_generic_dpd_probe_yields_exactly_one_number():
    body = (
        "Vielen Dank für deine Bestellung.\n"
        "Bestellnummer 10105012345678\n"
        "Dein Paket ist mit DPD unterwegs.\n"
        "Paketnummer: 09999999999901\n"
        "Fragen? Hotline 08001234567890\n"
    )
    msg = _msg("Deine Bestellung ist unterwegs", body, "Shop <shop@example.org>")
    assert [(u.carrier, u.number) for u in parse_generic(msg)] == [("dpd", "09999999999901")]


def test_generic_mail_from_dpd_takes_unlabelled_numbers():
    msg = _msg(
        "Ihr Paket kommt heute",
        "Ihr Paket 09999999999901 kommt heute.",
        "DPD <noreply@service.dpd.de>",
    )
    # the carrier's display name is no parcel name
    assert [(u.carrier, u.number, u.title) for u in parse_generic(msg)] == [
        ("dpd", "09999999999901", None)
    ]


def test_forwarded_mail_never_takes_the_sender_name():
    msg = _msg(
        "WG: Ihr Paket kommt heute",
        "Ihr Paket 09999999999901 kommt heute.\nDHL: 00340999999999999917",
        "Max Mustermann <noreply@service.dpd.de>",
    )
    updates = parse_generic(msg)
    assert {u.number for u in updates} == {"09999999999901", "00340999999999999917"}
    assert all(u.title is None for u in updates)


def test_forwarded_shop_mail_has_no_name():
    msg = _msg(
        "Fwd: Versandbestätigung",
        "---------- Forwarded message ---------\nVon: Shop <shop@example.org>\n"
        "Ihre DHL-Sendungsnummer: JJD000012978217606560",
        "Max Mustermann <max@example.org>",
    )
    assert [(u.carrier, u.number, u.title) for u in parse_generic(msg)] == [
        ("dhl", "JJD000012978217606560", None)
    ]


def test_ups_shipper_names_the_shop():
    msg = load_mail("070_pkginfo_ups_versandbenachrichtigung_kont.eml")
    [u] = parse_ups_mail(msg)
    assert u.shop is None
    text = msg.get_body(preferencelist=("plain",)).get_content()
    msg.set_content(text.replace("Beispiel Versand GmbH", "Amazon EU S.a.r.L."))
    [u] = parse_ups_mail(msg)
    assert (u.shop, u.title) == ("amazon", "Amazon EU S.a.r.L.")


@pytest.mark.parametrize(
    ("shipper", "title"),
    [
        ("Erika Musterfrau", None),  # a person is never stored
        ("Musterfrau Erika c/o Max Mustermann", None),
        ("Beispiel Versand GmbH Erika Musterfrau", "Beispiel Versand GmbH"),
        ("Erika Musterfrau, Beispiel Versand GmbH", "Beispiel Versand GmbH"),
        ("Zalando", "Zalando"),
        ("UPS Customer Service", None),
    ],
)
@pytest.mark.parametrize("name", [
    "070_pkginfo_ups_versandbenachrichtigung_kont.eml",
])
def test_ups_shipper_goes_through_the_naming_gate(shipper, title, name):
    from dataclasses import asdict

    msg = load_mail(name)
    text = msg.get_body(preferencelist=("plain",)).get_content()
    assert "Beispiel Versand GmbH" in text
    msg.set_content(text.replace("Beispiel Versand GmbH", shipper))
    [u] = parse_ups_mail(msg)
    assert u.title == title
    if title is None:
        assert "Musterfrau" not in repr(asdict(u)) and "Mustermann" not in repr(asdict(u))


# ----- v0.3.15: every dhl.de sender, the shop in the subject, international numbers -----
NEW_LAYOUT = "113_dhl_paketankuendigung_amazon_unterwegs.eml"
INTERNATIONAL = "118_dhl_international_unterwegs.eml"
S10 = "CQ999999901DE"
DHL_NUMBER_S10 = "00340999999999999917"


def test_dhl_second_sender_is_routed_to_the_dhl_parser():
    """paketankuendigung@dhl.de; its text part carries HTML table markup."""
    msg = load_mail(NEW_LAYOUT)
    assert "paketankuendigung@dhl.de" in str(msg["From"])
    [u] = parse_mail(msg).updates
    assert (u.number, u.carrier, u.status) == (
        "00340999999999999901", "dhl", ParcelStatus.IN_TRANSIT,
    )
    assert (u.shop, u.title) == ("amazon", AMAZON_DHL_NAME)
    # "am Montag, den …" is the day the mail itself was sent.
    assert u.eta_date == sent_at(msg).date()
    assert (u.eta_from, u.eta_to, u.delivered_at) == (None, None, None)


def test_dhl_international_mail_names_the_shop_and_invents_no_day():
    msg = load_mail(INTERNATIONAL)
    [u] = parse_mail(msg).updates
    assert (u.number, u.carrier, u.status) == (S10, "dhl", ParcelStatus.IN_TRANSIT)
    assert (u.title, u.shop) == ("Beispiel GmbH", None)
    assert (u.eta_date, u.eta_latest, u.eta_from, u.eta_to, u.delivered_at) == (None,) * 5


@pytest.mark.parametrize(
    "address", ["noreply@dhl.de", "paketankuendigung@dhl.de", "service@dhl.de", "x@mail.dhl.de"]
)
def test_every_dhl_sender_reads_status_and_s10_number(address):
    body = "Ihre Sendung wird Ihnen voraussichtlich\nam Freitag, den 2.\nzugestellt.\n" + S10
    [u] = parse_mail(_msg("Ihre Sendung ist unterwegs", body, f"DHL <{address}>")).updates
    assert (u.number, u.carrier, u.status) == (S10, "dhl", ParcelStatus.IN_TRANSIT)
    assert u.eta_date == date(2026, 10, 2)


def test_s10_number_counts_only_in_mails_from_dhl():
    body = f"Ihre Sendung {S10} ist unterwegs."
    assert parse_mail(_msg("Versand", body, "Shop <shop@example.org>")).updates == []
    assert parse_mail(_msg("Versand", body, "DHL <noreply@notdhl.de>")).updates == []
    # a national number wins over an international one named in the same mail
    both = f"{S10}\n00340999999999999917"
    [u] = parse_dhl_mail(_msg("Ihre Sendung ist unterwegs", both, "DHL <noreply@dhl.de>"))
    assert u.number == "00340999999999999917"


@pytest.mark.parametrize(
    ("subject", "title", "shop", "status"),
    [
        ("Ihre Beispiel GmbH Sendung ist unterwegs", "Beispiel GmbH", None,
         ParcelStatus.IN_TRANSIT),
        ("Ihre Zalando Sendung kommt heute", "Zalando", None, ParcelStatus.OUT_FOR_DELIVERY),
        ("Ihre eBay Sendung ist unterwegs", "eBay", "ebay", ParcelStatus.IN_TRANSIT),
        ("Ihre Amazon Sendung kommt heute", AMAZON_DHL_NAME, "amazon",
         ParcelStatus.OUT_FOR_DELIVERY),
        ("Ihre Beispiel GmbH Sendung kommt morgen", "Beispiel GmbH", None,
         ParcelStatus.IN_TRANSIT),
        ("Ihre Beispiel GmbH Sendung wird heute zugestellt", "Beispiel GmbH", None,
         ParcelStatus.OUT_FOR_DELIVERY),
        ("Ihre Beispiel GmbH Sendung liegt zur Abholung bereit", "Beispiel GmbH", None,
         ParcelStatus.AWAITING_PICKUP),
        ("Ihre Erika Beispiel Sendung liegt zur Abholung bereit", None, None,
         ParcelStatus.AWAITING_PICKUP),
        # a person, a word that is no shop, no shop at all: no name
        ("Ihre Erika Beispiel Sendung ist unterwegs", None, None, ParcelStatus.IN_TRANSIT),
        ("Ihre DHL Sendung ist unterwegs", None, None, ParcelStatus.IN_TRANSIT),
        ("Ihre Sendung ist unterwegs", None, None, ParcelStatus.IN_TRANSIT),
        # nothing behind the legal form is taken
        ("Ihre Beispiel Handels OHG (AT-B2C) Erika Musterfrau Sendung ist unterwegs",
         "Beispiel Handels OHG", None, ParcelStatus.IN_TRANSIT),
        ("Ihre Beispiel GmbH Max Mustermann Sendung kommt heute", "Beispiel GmbH", None,
         ParcelStatus.OUT_FOR_DELIVERY),
    ],
)
def test_dhl_subject_names_the_shop_only_through_the_naming_gate(subject, title, shop, status):
    [u] = parse_dhl_mail(_msg(subject, "00340999999999999917", "DHL <noreply@dhl.de>"))
    assert (u.title, u.shop, u.status) == (title, shop, status)


def test_dhl_shop_name_is_cut_and_never_taken_from_a_forwarded_mail():
    long_name = "Beispiel Versandhandel für Haus und Garten und Werkstatt und Hobby GmbH"
    [u] = parse_dhl_mail(
        _msg(f"Ihre {long_name} Sendung ist unterwegs", S10, "DHL <noreply@dhl.de>")
    )
    assert len(u.title) == 60 and u.title.endswith("…") and long_name.startswith(u.title[:-1])
    [u] = parse_dhl_mail(
        _msg("WG: Ihre Beispiel GmbH Sendung ist unterwegs", S10, "Max Mustermann <noreply@dhl.de>")
    )
    assert u.title is None


# ----- issue #35: the option "Absendernamen aus DHL-Mails übernehmen" -----
@pytest.mark.parametrize(
    ("subject", "plain"),
    [
        # a small shop with DHL's cut-off mark, a private sender, a name with a legal form
        ("Ihre Beispielshop .. Sendung ist unterwegs", "Beispielshop"),
        ("Ihre Beispielshop… Sendung kommt heute", "Beispielshop"),
        ("Ihre Erika Beispiel Sendung ist unterwegs", "Erika Beispiel"),
        ("Ihre Erika Beispiel Sendung liegt zur Abholung bereit", "Erika Beispiel"),
        # no name at all: a carrier, nothing, no letter
        ("Ihre DHL Sendung ist unterwegs", None),
        ("Ihre DHL Paket Sendung ist unterwegs", None),
        ("Ihre Sendung ist unterwegs", None),
        ("Ihre .. Sendung ist unterwegs", None),
        ("Ihre 12345 Sendung ist unterwegs", None),
    ],
)
def test_plain_names_option_names_small_shops_and_persons(subject, plain):
    msg = _msg(subject, DHL_NUMBER_S10, "DHL <noreply@dhl.de>")
    [off] = parse_dhl_mail(msg)
    [on] = parse_dhl_mail(msg, plain_names=True)
    assert off.title is None  # default: unchanged, nobody is named without the gate
    assert on.title == plain
    assert (on.number, on.status) == (off.number, off.status)


def test_plain_names_option_leaves_what_the_gate_names_alone():
    for subject, title in (
        ("Ihre Beispiel GmbH Sendung ist unterwegs", "Beispiel GmbH"),
        ("Ihre Zalando Sendung kommt heute", "Zalando"),
        ("Ihre Amazon Sendung kommt heute", AMAZON_DHL_NAME),
        ("Ihre Beispiel GmbH Max Mustermann Sendung kommt heute", "Beispiel GmbH"),
    ):
        msg = _msg(subject, DHL_NUMBER_S10, "DHL <noreply@dhl.de>")
        assert parse_dhl_mail(msg)[0].title == title
        assert parse_dhl_mail(msg, plain_names=True)[0].title == title


def test_plain_names_option_is_cut_and_never_taken_from_a_forwarded_mail():
    long_name = "Erika Beispiel Versandhandel für Haus und Garten und Werkstatt und Hobby"
    [u] = parse_dhl_mail(
        _msg(f"Ihre {long_name} Sendung ist unterwegs", S10, "DHL <noreply@dhl.de>"),
        plain_names=True,
    )
    assert len(u.title) == 60 and u.title.endswith("…") and long_name.startswith(u.title[:-1])
    [u] = parse_dhl_mail(
        _msg(
            "WG: Ihre Erika Beispiel Sendung ist unterwegs",
            S10,
            "Max Mustermann <noreply@dhl.de>",
        ),
        plain_names=True,
    )
    assert u.title is None


def test_plain_names_option_reads_the_subject_only():
    body = "Hallo Erika Beispiel,\nIhre Sendung ist unterwegs.\nSendungsnummer " + DHL_NUMBER_S10
    msg = _msg("Ihre Sendung ist unterwegs", body, "DHL <noreply@dhl.de>")
    assert parse_dhl_mail(msg, plain_names=True)[0].title is None


def test_plain_names_option_goes_through_parse_mail():
    msg = _msg("Ihre Erika Beispiel Sendung ist unterwegs", DHL_NUMBER_S10, "DHL <noreply@dhl.de>")
    assert parse_mail(msg).updates[0].title is None
    assert parse_mail(msg, plain_names=True).updates[0].title == "Erika Beispiel"
    assert parse_mail(msg, False, True).updates[0].title == "Erika Beispiel"


# ----- v0.3.15 review: the subject decides the status of a DHL mail -----
DHL_NUMBER = "00340999999999999917"
WINDOW_BODY = f"Ihre Sendung kommt heute zwischen 13:10 - 14:40 Uhr.\n{DHL_NUMBER}\n"
DAY_BODY = (
    f"Ihre Sendung wird Ihnen voraussichtlich\nam Freitag, den 2.\nzugestellt.\n{DHL_NUMBER}\n"
)


@pytest.mark.parametrize(
    ("subject", "status"),
    [
        ("Ihre Sendung ist unterwegs", ParcelStatus.IN_TRANSIT),
        ("Ihre Beispiel GmbH Sendung ist unterwegs", ParcelStatus.IN_TRANSIT),
        ("Ihre Sendung kommt heute", ParcelStatus.OUT_FOR_DELIVERY),
        ("Ihre Sendung kommt heute zwischen 13:10 - 14:40 Uhr", ParcelStatus.OUT_FOR_DELIVERY),
        ("Ihr DHL Paket kommt früher als geplant - Jetzt live verfolgen",
         ParcelStatus.OUT_FOR_DELIVERY),
        ("Ihre Sendung wurde zugestellt", ParcelStatus.DELIVERED),
        ("Ihre Beispiel GmbH Sendung wurde erfolgreich zugestellt", ParcelStatus.DELIVERED),
        # no delivery
        ("Ihre Sendung wurde an den gewünschten Ablageort zugestellt", ParcelStatus.DELIVERED),
        ("Ihre Beispiel GmbH Sendung wurde heute an einen Nachbarn im Haus zugestellt",
         ParcelStatus.DELIVERED),
        # v0.3.22: left at the agreed place, told without "zugestellt"
        ("Ihre Beispiel GmbH Sendung liegt am gewünschten Ablageort", ParcelStatus.DELIVERED),
        ("Ihre Sendung liegt am vereinbarten Ablageort", ParcelStatus.DELIVERED),
        ("Ihre Sendung liegt am Ablageort", ParcelStatus.DELIVERED),
        ("Ihre Sendung wurde am gewünschten Ablageort hinterlegt", ParcelStatus.DELIVERED),
        ("Ihre Sendung liegt nicht am gewünschten Ablageort", ParcelStatus.IN_TRANSIT),
        # in the letter box or with a neighbour: delivered as well
        ("Ihre Beispiel GmbH Sendung liegt im Briefkasten", ParcelStatus.DELIVERED),
        ("Ihre Beispiel GmbH Sendung liegt nebenan", ParcelStatus.DELIVERED),
        ("Ihre Sendung liegt nicht im Briefkasten", ParcelStatus.IN_TRANSIT),
        # waits for the recipient
        ("Ihre Sendung wurde an Packstation 123 zugestellt", ParcelStatus.AWAITING_PICKUP),
        ("Ihre Beispiel GmbH Sendung liegt seit 2 Tagen in der Filiale",
         ParcelStatus.AWAITING_PICKUP),
        ("Nur noch 3 Tage: Ihre Sendung liegt in Ihrer Filiale", ParcelStatus.AWAITING_PICKUP),
        ("Ihre Sendung ist auf dem Weg in eine Filiale", ParcelStatus.IN_TRANSIT),
        ("Ihre Sendung liegt nicht in der Filiale", ParcelStatus.IN_TRANSIT),
        ("Ihre Sendung wurde in die Filiale Beispielweg 1 zugestellt",
         ParcelStatus.AWAITING_PICKUP),
        ("Ihre Sendung liegt in der Packstation 123 zur Abholung bereit",
         ParcelStatus.AWAITING_PICKUP),
        ("Ihre Sendung liegt zur Abholung bereit", ParcelStatus.AWAITING_PICKUP),
        ("Ihre Sendung wird heute zugestellt", ParcelStatus.OUT_FOR_DELIVERY),
        ("Ihre Beispiel GmbH Sendung wird heute zwischen 13:10 - 14:40 Uhr zugestellt",
         ParcelStatus.OUT_FOR_DELIVERY),
        ("Ihre Sendung wird gleich zugestellt", ParcelStatus.OUT_FOR_DELIVERY),
        ("Ihre  Beispiel GmbH Sendung wird gleich zugestellt", ParcelStatus.OUT_FOR_DELIVERY),
        ("Ihre Sendung kommt morgen", ParcelStatus.IN_TRANSIT),
        ("Ihre Sendung wird morgen zugestellt", ParcelStatus.IN_TRANSIT),
        # no delivery, but a mail about a parcel: it is on its way (as before v0.3.15)
        ("Ihre Sendung wurde nicht zugestellt", ParcelStatus.IN_TRANSIT),
        ("Ihre Sendung konnte nicht zugestellt werden", ParcelStatus.IN_TRANSIT),
        ("Ihre Sendung wurde leider noch nicht zugestellt", ParcelStatus.IN_TRANSIT),
        ("Ihre Sendung liegt nicht zur Abholung bereit", ParcelStatus.IN_TRANSIT),
        ("Das Zustellfoto zu Ihrer Sendung", ParcelStatus.IN_TRANSIT),
        ("Neuigkeiten zu Ihrer Sendung", ParcelStatus.IN_TRANSIT),
        ("Ihre Sendung wurde mit sehr vielen weiteren Wörtern dazwischen irgendwann zugestellt",
         ParcelStatus.IN_TRANSIT),
        # a question (survey) and a subject that names no "Sendung" tell no status
        ("Wurde Ihre Sendung zugestellt? Ihre Meinung zählt", None),
        ("Wie zufrieden waren Sie mit der Zustellung Ihrer Sendung?", None),
        ("Ihr Abholcode für die Packstation", None),
        ("Ihr Paket wartet", None),
    ],
)
@pytest.mark.parametrize("body", [WINDOW_BODY, DAY_BODY])
def test_dhl_status_comes_only_from_the_subject(subject, status, body):
    msg = _msg(subject, body, "DHL Paket <noreply@dhl.de>")
    [u] = parse_mail(msg).updates
    assert (u.number, u.carrier, u.status) == (DHL_NUMBER, "dhl", status)
    if status is ParcelStatus.DELIVERED:
        assert u.delivered_at == sent_at(msg)
        assert (u.eta_date, u.eta_from, u.eta_to) == (None, None, None)
    else:
        assert u.delivered_at is None
    lower = subject.lower()
    if status is ParcelStatus.OUT_FOR_DELIVERY:
        assert u.eta_date == sent_at(msg).date()
        # ("wird gleich zugestellt" without minutes takes a "zwischen" window like the rest)
        assert (u.eta_from is not None) is (body is WINDOW_BODY)
    elif "morgen" in lower:
        assert u.eta_date == sent_at(msg).date() + timedelta(days=1)
        assert (u.eta_from, u.eta_to) == (None, None)
    elif "ist unterwegs" in lower:
        assert u.eta_date == (date(2026, 10, 2) if body is DAY_BODY else None)
    else:
        # only "ist unterwegs" reads the day the body names
        assert (u.eta_date, u.eta_from, u.eta_to) == (None, None, None)


@pytest.mark.parametrize(
    "sentence",
    [
        "Ihre Sendung wird Ihnen heute zwischen 13:10 - 14:40 Uhr durch Ihren Paketzusteller",
        # the layouts up to 2024-08
        "Ihr DHL Paket wird Ihnen heute zwischen 13:10 und 14:40 Uhr durch Ihren Paketzusteller",
        "Ihr Paket kommt zwischen 13:10 bis 14:40\nOnlineversion",
        "Ihr Paket kommt zwischen 13:10 und\n14:40\nWenn diese Nachricht nicht richtig angezeigt",
        "im Zustellfahrzeug und\nwird heute zwischen 13:10\nund14:40 Uhr bei Ihnen",
        # service hours in front do not win
        "Service Mo-Fr zwischen 08:00 und 18:00\nIhr Paket kommt heute zwischen 13:10 - 14:40",
    ],
)
def test_dhl_window_in_every_layout(sentence):
    msg = _dhl_today(sentence)
    [u] = parse_mail(msg).updates
    day = sent_at(msg).date()
    assert u.eta_from == at(day, 13, 10)
    assert u.eta_to == at(day, 14, 40)


def test_dhl_no_window_from_service_hours():
    [u] = parse_mail(_dhl_today("Kundenservice Mo-Fr zwischen 08:00 und 18:00 Uhr")).updates
    assert u.status is ParcelStatus.OUT_FOR_DELIVERY
    assert (u.eta_from, u.eta_to) == (None, None)


def _dhl_today(sentence: str) -> EmailMessage:
    body = f"{sentence}\n{DHL_NUMBER}\n"
    return _msg("Ihr DHL Paket kommt heute", body, "DHL Paket <noreply@dhl.de>")


@pytest.mark.parametrize(
    "subject",
    [
        "Ihre Sendung liegt in der Packstation 123 zur Abholung bereit",
        "Ihr Abholcode für die Packstation",
    ],
)
def test_dhl_packstation_mail_creates_the_parcel_and_never_reads_the_code(subject):
    from dataclasses import asdict

    from custom_components.parcel_tracker.mail.apply import apply_update

    body = (
        f"Ihre Sendung {DHL_NUMBER} liegt in der Packstation 123 bereit.\n"
        "Abholcode: 4711\nmTAN 9182\nPostNummer 99999901\n"
    )
    msg = _msg(subject, body, "DHL Paket <noreply@dhl.de>")
    status = ParcelStatus.AWAITING_PICKUP if "bereit" in subject else None
    for read_otp in (False, True):
        [u] = parse_mail(msg, read_otp).updates
        assert (u.number, u.status, u.delivery_code, u.title) == (DHL_NUMBER, status, None, None)
        for secret in ("4711", "9182", "99999901", "Packstation"):
            assert secret not in repr(asdict(u)), secret
    parcels: dict = {}
    change = apply_update(parcels, u, sent_at(msg))
    assert change.created
    parcel = parcels[DHL_NUMBER]
    assert (parcel.status, parcel.delivery_code, parcel.name) == (status, None, None)
    assert "4711" not in repr(parcel.to_dict()) and "Packstation" not in repr(parcel.to_dict())


def test_dhl_status_less_mail_never_moves_a_parcel():
    from custom_components.parcel_tracker.mail.apply import apply_update

    parcels: dict = {}
    first = _msg("Ihre Sendung kommt heute", WINDOW_BODY, "DHL Paket <noreply@dhl.de>")
    [u] = parse_mail(first).updates
    apply_update(parcels, u, sent_at(first))
    survey = _msg(
        "Wie zufrieden waren Sie mit der Zustellung Ihrer Sendung?", DAY_BODY,
        "DHL Paket <noreply@dhl.de>",
    )
    [u] = parse_mail(survey).updates
    assert apply_update(parcels, u, sent_at(survey)) is None
    assert parcels[DHL_NUMBER].status is ParcelStatus.OUT_FOR_DELIVERY


# ----- v0.3.15 review: a carrier's display name never names a parcel -----
@pytest.mark.parametrize(
    ("from_", "title"),
    [
        ("📦 DHL Paketankündigung <paketankuendigung@dhl.de>", None),
        ("DHL Zustell-Update <noreply@dhl.de>", None),
        ("DHL Paket <noreply@dhl.de>", None),
        ("UPS Quantum View <pkginfo@ups.com>", None),
        ("DPD <noreply@service.dpd.de>", None),
        ("Paketankündigung <info@amazon.de>", None),
        ("Amazon Logistics <versand@amazon.de>", None),
        ("Erika Musterfrau <erika@amazon.de>", None),
        ("Amazon.de <versandbestaetigung@amazon.de>", "Amazon"),
    ],
)
def test_generic_never_takes_a_carrier_display_name(from_, title):
    body = "Sendungsnummer 00340999999999999917, 1Z999AA11026832876, Paket 09999999999901"
    updates = parse_generic(_msg("Neuigkeiten zu Ihrer Sendung", body, from_))
    assert updates and all(u.title == title for u in updates)


@pytest.mark.parametrize(
    "from_",
    ["📦 DHL Paketankündigung <paketankuendigung@dhl.de>", "DHL Zustell-Update <noreply@dhl.de>"],
)
def test_dhl_mail_without_a_status_is_not_named_after_its_sender(from_):
    for subject, status in (
        ("Ihr Abholcode für die Packstation", None),
        ("Neuigkeiten zu Ihrer Sendung", ParcelStatus.IN_TRANSIT),
    ):
        [u] = parse_mail(_msg(subject, DAY_BODY, from_)).updates
        assert (u.number, u.status, u.title, u.eta_date) == (DHL_NUMBER, status, None, None)


# ----- v0.3.15: zustellung@dhl.de, 12-digit numbers behind their label -----
DELIVERY_UPDATE = "120_dhl_zustellung_kommt_heute.eml"
FORWARDED = "121_dhl_weitergeleitet_kommt_heute.eml"
SHORT = "999999999901"


def test_delivery_update_mail_with_a_12_digit_number_in_table_markup():
    """zustellung@dhl.de: label and number in separate cells of a text part with markup."""
    msg = load_mail(DELIVERY_UPDATE)
    assert "zustellung@dhl.de" in str(msg["From"])
    assert "<td" in msg.get_body(("plain",)).get_content()
    [u] = parse_mail(msg).updates
    assert (u.number, u.carrier, u.status) == (SHORT, "dhl", ParcelStatus.OUT_FOR_DELIVERY)
    assert u.eta_date == sent_at(msg).date()
    assert (u.eta_from, u.eta_to, u.delivered_at) == (None, None, None)
    # the subject names a carrier's subsidiary, a warehouse and a shop: no name
    assert (u.title, u.shop) == (None, None)


def test_forwarded_dhl_mail_is_read_like_the_original():
    """v0.3.16: forwarded from a private address, the quoted header names DHL as the sender:
    the DHL parser reads it, with the day of the original mail and the shop of its subject."""
    msg = load_mail(FORWARDED)
    assert str(msg["Subject"]).startswith("Fw: ") and "dhl.de" not in str(msg["From"])
    original = datetime.fromisoformat("2026-09-28T11:51:00").replace(tzinfo=BERLIN)
    assert "Gesendet: Montag, September 28, 2026 11:51 AM" in msg.get_body(("plain",)).get_content()
    [u] = parse_mail(msg).updates
    assert (u.number, u.carrier, u.status, u.title) == (
        "00340999999999999902", "dhl", ParcelStatus.OUT_FOR_DELIVERY, "Beispielmarke GmbH",
    )
    assert u.sent_at == original and original < sent_at(msg)
    assert u.eta_date == original.date()
    assert (u.eta_from, u.eta_to, u.delivered_at, u.shop) == (None, None, None, None)


@pytest.mark.parametrize(
    "body",
    [
        f"Ihre Sendungsnummer\n{SHORT}\n",
        f"Ihre Sendungsnummer: {SHORT}\n",
        f"Sendungsnummer {SHORT}.\n",
        f"Ihre Sendungsnummer\n\n   {SHORT}   \n",
        f"<table><tr><td style='x'>\n Ihre Sendungsnummer\n</td></tr>\n<tr><td>\n {SHORT}\n</td>"
        "</tr></table>",
        f"<p><b>Sendungsnummer</b>:&nbsp;<span>{SHORT}</span></p>",
    ],
)
def test_12_digit_dhl_number_is_read_behind_its_label(body):
    msg = _msg("Ihre Sendung kommt heute", body, "DHL Zustell-Update <zustellung@dhl.de>")
    [u] = parse_mail(msg).updates
    assert (u.number, u.carrier, u.status) == (SHORT, "dhl", ParcelStatus.OUT_FOR_DELIVERY)
    assert u.eta_date == sent_at(msg).date()


@pytest.mark.parametrize(
    "body",
    [
        f"Ihre Sendung {SHORT} kommt heute.",  # no label
        f"Artikelnummer {SHORT}",
        f"Bestellnummer: {SHORT}\nIhre Sendungsnummer finden Sie in der App.",
        f"Ihre Sendungsnummer\nfinden Sie hier.\n{SHORT}",  # not directly behind the label
        f"Sendungsnummer {SHORT}9",  # 13 digits
        f"Sendungsnummer 9{SHORT}99",  # 15 digits
        f"Kundennummer\n{SHORT}",
    ],
)
def test_12_digits_without_the_label_are_no_dhl_number(body):
    msg = _msg("Ihre Sendung kommt heute", body, "DHL Zustell-Update <zustellung@dhl.de>")
    assert parse_mail(msg).updates == []


def test_12_digit_number_counts_only_in_mails_from_dhl():
    body = f"DHL bringt Ihr Paket.\nIhre Sendungsnummer\n{SHORT}\n"
    for from_ in ("Shop <shop@example.org>", "DHL <noreply@notdhl.de>", "eBay <ebay@ebay.com>"):
        assert parse_mail(_msg("Ihre Sendung kommt heute", body, from_)).updates == []
    # the long national number wins over a 12-digit one in the same mail
    both = f"Ihre Sendungsnummer\n{SHORT}\n{DHL_NUMBER}\n"
    [u] = parse_mail(_msg("Ihre Sendung kommt heute", both, "DHL <zustellung@dhl.de>")).updates
    assert u.number == DHL_NUMBER


def test_12_digit_dhl_parcel_is_polled_at_dhl_and_can_be_added_by_hand():
    from custom_components.parcel_tracker.carriers.base import Match
    from custom_components.parcel_tracker.carriers.dhl import DhlCarrier
    from custom_components.parcel_tracker.carriers.dpd import DpdCarrier
    from custom_components.parcel_tracker.carriers.gls import GlsCarrier
    from custom_components.parcel_tracker.carriers.hermes import HermesCarrier
    from custom_components.parcel_tracker.carriers.ups import UpsCarrier
    from custom_components.parcel_tracker.detect import candidates
    from custom_components.parcel_tracker.mail.apply import apply_update

    msg = load_mail(DELIVERY_UPDATE)
    parcels: dict = {}
    [u] = parse_mail(msg).updates
    apply_update(parcels, u, sent_at(msg))
    parcel = parcels[SHORT]
    assert parcel.poll_target == ("dhl", SHORT) and parcel.name is None
    real = {"dhl": DhlCarrier, "dpd": DpdCarrier, "gls": GlsCarrier, "hermes": HermesCarrier,
            "ups": UpsCarrier}
    assert DhlCarrier.matches(SHORT) is Match.POSSIBLE
    assert candidates(SHORT, real) == ["dhl"]  # "Automatisch" and the choice "DHL"


@pytest.mark.parametrize(
    ("subject", "title"),
    [
        # a carrier's subsidiary in front of the warehouse and the shop: no name at all
        ("Ihre GLS Logistik (Austria) GmbH c/o Musterlager Beispielquell Sendung kommt heute",
         None),
        ("Ihre DHL Paket (Austria) GmbH c/o Beispiellager Musterquell Sendung kommt heute",
         None),
        ("Ihre Hermes Fulfilment GmbH Sendung kommt heute", None),
        ("Ihre Deutsche Post AG Sendung kommt heute", None),
        # the carrier only behind the company: the company is the name
        ("Ihre Beispielmarke GmbH c/o DHL Lager Musterstadt Sendung kommt heute",
         "Beispielmarke GmbH"),
    ],
)
def test_a_subject_naming_a_carrier_company_gives_no_name(subject, title):
    msg = _msg(subject, f"Ihre Sendungsnummer\n{SHORT}\n", "DHL <zustellung@dhl.de>")
    [u] = parse_mail(msg).updates
    assert (u.title, u.status, u.eta_date) == (
        title, ParcelStatus.OUT_FOR_DELIVERY, sent_at(msg).date(),
    )


# ----- v0.3.23 (issue 11): "DHL Sendungs-Update", the delivery was postponed -----
_UPDATE_BODY = (
    "Hallo Max Mustermann,\n"
    "leider kam es auf dem Transportweg Ihrer Beispiel GmbH Sendung zu Verzögerungen.\xa0\n"
    "Ihr neuer voraussichtlicher Zustelltag ist\n\n"
    "**— \xa0Donnerstag, der 08.10.\xa0 —**\n\n"
    "Wir bitten um Entschuldigung.\n"
    "Ihre Sendungsnummer\n999999999912\n"
)


def test_dhl_update_mail_tells_the_new_delivery_day():
    msg = _msg("❗ DHL Sendungs-Update", _UPDATE_BODY, "DHL <sendungsupdate@dhl.de>")
    [u] = parse_dhl_mail(msg)
    assert (u.number, u.carrier) == ("999999999912", "dhl")
    assert u.status is ParcelStatus.IN_TRANSIT
    assert u.eta_date == date(2026, 10, 8)
    assert u.postponed is True
    assert u.title is None  # the body's shop is not read, the greeting never


def test_dhl_mail_without_a_new_day_is_not_postponed():
    body = "Ihre Sendungsnummer\n999999999912\n"
    msg = _msg("❗ DHL Sendungs-Update", body, "DHL <sendungsupdate@dhl.de>")
    [u] = parse_dhl_mail(msg)
    assert u.postponed is False and u.eta_date is None


# ----- "liegt im Briefkasten": delivered, the number stands only in a link -----
def test_dhl_letter_box_mail_is_a_delivery():
    mail = load_mail("158_dhl_zustellung_liegt_im_briefkasten.eml")
    [u] = parse_mail(mail).updates
    assert (u.number, u.carrier, u.title) == ("00340999999999990158", "dhl", "Beispiel GmbH")
    assert (u.status, u.delivered_at) == (ParcelStatus.DELIVERED, sent_at(mail))


# ----- the number stands only in the HTML part -----
def _html_only_number(page: str) -> EmailMessage:
    msg = _msg("Ihre Beispiel GmbH Sendung ist unterwegs", "[{PACKAGE_IDENTIFIER}]\n",
               "DHL Paket <noreply@dhl.de>")
    msg.add_alternative(f"<html><body>{page}</body></html>", subtype="html")
    return msg


def test_dhl_number_only_in_the_html_part_is_read():
    # The text part names the number only in a link: 12 digits, without their label.
    [u] = parse_mail(load_mail("159_dhl_sendung_ist_unterwegs_nummer_im_html.eml")).updates
    assert (u.number, u.carrier, u.title) == ("999999990159", "dhl", "Beispiel GmbH")
    assert (u.status, u.eta_date) == (ParcelStatus.IN_TRANSIT, date(2026, 4, 16))


def test_dhl_mail_with_an_empty_text_part_is_read_from_its_html_part():
    [u] = parse_mail(load_mail("160_dhl_sendung_ist_unterwegs_leerer_textteil.eml")).updates
    assert (u.number, u.carrier) == ("00340999999999990160", "dhl")
    assert (u.status, u.eta_date) == (ParcelStatus.IN_TRANSIT, date(2024, 10, 16))


def test_dhl_html_part_shows_a_number_from_abroad_below_the_button():
    page = "<p>Sendungsstatus einsehen</p><p>LR999999159NL</p>"
    [u] = parse_mail(_html_only_number(page)).updates
    assert u.number == "LR999999159NL"
    page = "<p>Sendungsverlauf einsehen</p><p>999999990159</p>"
    assert parse_mail(_html_only_number(page)).updates[0].number == "999999990159"
    page = "<p>Sendungsstatus einsehen</p><p>JJATA9999999999990159</p>"  # from Austria
    assert parse_mail(_html_only_number(page)).updates[0].number == "JJATA9999999999990159"
    # ... but the next button is no number
    page = "<p>Sendungsstatus einsehen</p><p>E-Mail-Einstellungen verwalten</p>"
    assert parse_mail(_html_only_number(page)).updates == []


# issue #103: from Austria, handed over by Österreichische Post
_AT_NUMBER = "JJATA9999999999990103"


@pytest.mark.parametrize(
    "page",
    [
        f"<p>Ihre Sendungsnummer</p><p>{_AT_NUMBER}</p>",
        f"<table><tr><td>Ihre Sendungsnummer</td></tr><tr><td>\n {_AT_NUMBER}\n</td></tr></table>",
        f"<p><b>Sendungsnummer</b>:&nbsp;<span>{_AT_NUMBER}</span></p>",
    ],
)
def test_dhl_number_from_austria_is_read_behind_its_label(page):
    [u] = parse_mail(_html_only_number(page)).updates
    assert (u.number, u.carrier) == (_AT_NUMBER, "dhl")


@pytest.mark.parametrize(
    "page",
    [
        "<p>Ihre Sendungsnummer</p><p>JJATA999999999999010</p>",  # 15 digits
        "<p>Ihre Sendungsnummer</p><p>JJATA99999999999901039</p>",  # 17 digits
        "<p>Ihre Sendungsnummer</p><p>jjata9999999999990103</p>",  # lower case
        f"<p>Bestellnummer</p><p>{_AT_NUMBER}</p>",
        f"<p>Ihre Sendungsnummer</p><p>{_AT_NUMBER}X</p>",
    ],
)
def test_five_letters_and_16_digits_need_the_label(page):
    assert parse_mail(_html_only_number(page)).updates == []


def test_dhl_number_from_austria_counts_only_in_mails_from_dhl():
    body = f"Ihre Sendungsnummer\n{_AT_NUMBER}\n"
    msg = _msg("Ihre Sendung ist unterwegs", body, "Shop <shop@example.org>")
    assert parse_mail(msg).updates == []


def test_dhl_number_from_austria_can_be_added_by_hand():
    from custom_components.parcel_tracker.carriers.base import Match
    from custom_components.parcel_tracker.carriers.dhl import DhlCarrier

    assert DhlCarrier.matches(_AT_NUMBER) is Match.POSSIBLE
    for other in ("JJATA999999999999010", "jjata9999999999990103", "JJAT99999999999990103"):
        assert DhlCarrier.matches(other) is Match.NO


def test_dhl_html_part_twelve_digits_elsewhere_are_no_number():
    page = "<p>Sendungsstatus einsehen</p><p>Artikelnummer</p><p>999999990159</p>"
    assert parse_mail(_html_only_number(page)).updates == []


# ----- "auf dem Transportweg beschädigt": still on its way, told in its own words -----
def test_dhl_damaged_packaging_stays_on_its_way_with_a_line_of_its_own():
    subject = "Ihre Beispiel GmbH Sendung wurde leider auf dem Transportweg beschädigt"
    [u] = parse_mail(_msg(subject, f"{DHL_NUMBER}\n", "DHL Paket <noreply@dhl.de>")).updates
    assert (u.status, u.status_text) == (ParcelStatus.IN_TRANSIT, "Verpackung beschädigt")
    assert (u.eta_date, u.delivered_at, u.postponed) == (None, None, False)
    plain = _msg("Ihre Sendung ist unterwegs", f"{DHL_NUMBER}\n", "DHL Paket <noreply@dhl.de>")
    assert parse_mail(plain).updates[0].status_text is None


# ----- "wird gleich zugestellt": in delivery, told in the mail's own words -----
def test_dhl_soon_mail_stays_in_delivery_and_brings_its_own_words():
    soon = load_mail("145_dhl_zustellung_wird_gleich_zugestellt.eml")
    [u] = parse_mail(soon).updates
    assert (u.number, u.carrier, u.title) == (
        "00340584515630525112", "dhl", "Beispiel GmbH & Co. KG"
    )
    assert (u.status, u.status_text) == (ParcelStatus.OUT_FOR_DELIVERY, "Wird gleich zugestellt")
    # "innerhalb der nächsten 15 Minuten": today, from the minute of the mail on.
    sent = sent_at(soon)
    start = sent.replace(second=0)
    assert (u.eta_date, u.eta_from, u.eta_to) == (
        sent.date(), start, start + timedelta(minutes=15)
    )
    today = _msg("Ihre Sendung wird heute zugestellt", WINDOW_BODY, "DHL Paket <noreply@dhl.de>")
    assert parse_mail(today).updates[0].status_text is None


@pytest.mark.parametrize(
    ("body", "minutes"),
    [
        ("— innerhalb der nächsten 15 Minuten —", 15),
        ("In den nächsten 30 Minuten wird Ihre Sendung zugestellt.", 30),
        ("innerhalb der nächsten 120 Minuten", 120),
        # no number, or none that is "gleich": no window is guessed
        ("Ihre Sendung wird in Kürze zugestellt.", None),
        ("innerhalb der nächsten 0 Minuten", None),
        ("innerhalb der nächsten 600 Minuten", None),
        ("innerhalb der nächsten 15 Stunden", None),
    ],
)
def test_dhl_soon_window_comes_from_the_minutes_the_mail_names(body, minutes):
    msg = _msg(
        "Ihre Sendung wird gleich zugestellt",
        f"{body}\n{DHL_NUMBER}\n",
        "DHL Paket <noreply@dhl.de>",
    )
    [u] = parse_mail(msg).updates
    assert u.status_text == "Wird gleich zugestellt"
    if minutes is None:
        assert (u.eta_from, u.eta_to) == (None, None)
    else:
        start = sent_at(msg).replace(second=0)
        assert (u.eta_from, u.eta_to) == (start, start + timedelta(minutes=minutes))


def test_dhl_soon_window_is_read_fast_from_a_huge_text():
    """No quadratic search: 300 KB of line breaks and 20,000 digits around the number."""
    body = "\n" * 300_000 + "nächsten " + "9" * 20_000 + f"\n{DHL_NUMBER}\n"
    msg = _msg("Ihre Sendung wird gleich zugestellt", body, "DHL Paket <noreply@dhl.de>")
    started = time.perf_counter()
    [u] = parse_mail(msg).updates
    assert time.perf_counter() - started < 2
    assert (u.eta_from, u.eta_to) == (None, None)


# ----- "kommt früher als geplant" (layouts up to 2024-08): in delivery today, with window -----
def test_dhl_earlier_than_planned_is_in_delivery_today_with_its_window():
    mail = load_mail("208_dhl_kommt_frueher_als_geplant.eml")
    [u] = parse_mail(mail).updates
    assert (u.number, u.carrier) == (DHL_NUMBER, "dhl")
    assert u.status is ParcelStatus.OUT_FOR_DELIVERY
    day = date(2024, 7, 11)
    assert (u.eta_date, u.eta_from, u.eta_to) == (day, at(day, 13, 10), at(day, 14, 40))


# ----- DHL Express ("On Demand Delivery"): the sentence in the text tells the status -----
def _express(sentence: str) -> EmailMessage:
    return _msg("DHL On Demand Delivery", f"Hallo Max Mustermann,\n{sentence}\n",
                "DHL EXPRESS <noreply.odd@dhl.com>")


def test_dhl_express_delivery_names_the_time_of_the_mail_text():
    [u] = parse_mail(load_mail("166_dhl_express_on_demand_zugestellt.eml")).updates
    assert (u.number, u.carrier, u.title) == ("9999990166", "dhl", "Amazon-Sendung (DHL)")
    assert u.shop == "amazon"
    assert u.status is ParcelStatus.DELIVERED
    assert u.delivered_at == datetime(2025, 6, 11, 15, 45, tzinfo=BERLIN)


def test_dhl_express_on_its_way_and_in_delivery():
    way = _express(
        "Ihre DHL Express Sendung mit Sendungsnr. 9999990166 von AMAZON ist unterwegs.\n"
        "Zur Zeit ist das voraussichtliche Zustelldatum 01 Oct 2026 bis Tagesende."
    )
    [u] = parse_mail(way).updates
    assert (u.number, u.status, u.shop) == ("9999990166", ParcelStatus.IN_TRANSIT, "amazon")
    assert (u.title, u.eta_date) == ("Amazon-Sendung (DHL)", date(2026, 10, 1))
    today = _express(
        "Ihre DHL Express Sendung mit Sendungsnr. 9999990166 von AMAZON wird voraussichtlich "
        "HEUTE bis Tagesende ausgeliefert."
    )
    [u] = parse_mail(today).updates
    assert (u.status, u.eta_date) == (ParcelStatus.OUT_FOR_DELIVERY, sent_at(today).date())
    assert (u.eta_from, u.eta_to, u.delivered_at) == (None, None, None)


def test_dhl_express_shipper_who_is_a_person_never_names_the_parcel():
    msg = _express("Ihre DHL Express Sendung mit Sendungsnr. 9999990166 von ERIKA MUSTERFRAU "
                   "ist unterwegs.")
    [u] = parse_mail(msg).updates
    assert (u.number, u.title, u.shop) == ("9999990166", None, None)


def test_other_mails_from_dhl_com_are_not_read_as_express():
    msg = _express("Ihre Anfrage zur Sendung 9999990166 haben wir erhalten.")
    assert parse_mail(msg).updates == []


def test_dhl_express_delivery_on_another_day_is_not_in_delivery_today():
    msg = _express("Ihre DHL Express Sendung mit Sendungsnr. 9999990166 von AMAZON wird "
                   "voraussichtlich MORGEN bis Tagesende ausgeliefert.")
    [u] = parse_mail(msg).updates
    tomorrow = sent_at(msg).date() + timedelta(days=1)
    assert (u.status, u.eta_date, u.postponed) == (ParcelStatus.IN_TRANSIT, tomorrow, True)
    msg = _express("Ihre DHL Express Sendung mit Sendungsnr. 9999990166 von AMAZON wird "
                   "voraussichtlich MONTAG bis Tagesende ausgeliefert.")
    [u] = parse_mail(msg).updates
    assert (u.status, u.eta_date, u.postponed) == (ParcelStatus.IN_TRANSIT, None, False)


def test_dhl_express_a_later_day_takes_back_an_earlier_heute():
    parcels: dict[str, Parcel] = {}
    today = _express("Ihre DHL Express Sendung mit Sendungsnr. 9999990166 von AMAZON wird "
                     "voraussichtlich HEUTE bis Tagesende ausgeliefert.")
    apply_update(parcels, parse_mail(today).updates[0], NOW)
    later = _express("Ihre DHL Express Sendung mit Sendungsnr. 9999990166 von AMAZON ist "
                     "unterwegs.\nZur Zeit ist das voraussichtliche Zustelldatum 02 Oct 2026.")
    later.replace_header("Date", "Thu, 01 Oct 2026 08:00:00 +0000")
    apply_update(parcels, parse_mail(later).updates[0], NOW)
    p = parcels["9999990166"]
    assert (p.status, p.result.eta_date) == (ParcelStatus.IN_TRANSIT, date(2026, 10, 2))


@pytest.mark.parametrize("sentence", [
    "Ihre DHL Express Sendung mit Sendungsnr. 9999990166 von AMAZON ist\nunterwegs.",
    "Ihre DHL Express Sendung mit der\nSendungsnummer 9999990166 von AMAZON wurde wie\n"
    "gewünscht am 11 Jun 2025 um 15:45 zugestellt.",
])
def test_dhl_express_sentence_wrapped_over_lines(sentence):
    [u] = parse_mail(_express(sentence)).updates
    assert (u.number, u.shop) == ("9999990166", "amazon")


def test_dhl_express_html_part_when_the_text_part_is_empty():
    msg = _express("")
    msg.add_alternative(
        "<html><body><p>Ihre DHL Express Sendung mit Sendungsnr. 9999990166 von AMAZON\n"
        "ist unterwegs.</p></body></html>", subtype="html")
    [u] = parse_mail(msg).updates
    assert (u.number, u.status) == ("9999990166", ParcelStatus.IN_TRANSIT)


def test_dhl_express_long_shipper_name():
    shipper = "MUSTERFIRMA HANDELSGESELLSCHAFT FUER ELEKTRONIK UND ZUBEHOER MBH & CO. KG"
    msg = _express(f"Ihre DHL Express Sendung mit Sendungsnr. 9999990166 von {shipper} "
                   "ist unterwegs.")
    [u] = parse_mail(msg).updates
    assert (u.number, u.status) == ("9999990166", ParcelStatus.IN_TRANSIT)


@pytest.mark.parametrize("day", ["11 Jun 2025", "11. Jun 2025", "11 JUNI 2025", "11 MÄR 2025"])
def test_dhl_express_delivery_day_in_other_spellings(day):
    msg = _express(f"Ihre DHL Express Sendung mit der Sendungsnummer 9999990166 von AMAZON "
                   f"wurde wie gewünscht am {day} um 15:45 zugestellt.")
    [u] = parse_mail(msg).updates
    month = 3 if "MÄR" in day else 6
    assert u.delivered_at == datetime(2025, month, 11, 15, 45, tzinfo=BERLIN)


@pytest.mark.parametrize("told", [
    "wurde heute leider nicht zugestellt.",
    "wurde am 11 Jun 2025 um 15:45 nicht zugestellt.",
    "wird heute leider nicht mehr ausgeliefert.",
    "wird voraussichtlich HEUTE nicht mehr ausgeliefert.",
    "wurde an den DHL Service Point Musterstadt zugestellt und liegt zur Abholung bereit.",
    "wurde am 11 Jun 2025 um 15:45 an den DHL Service Point zugestellt.",
    "ist nicht unterwegs.",
    # (a negation in front of a sentence that would fit is no shipper's name)
    "ist nicht unterwegs, sie wird voraussichtlich HEUTE bis Tagesende ausgeliefert.",
    "wurde heute nicht zugestellt. Sie ist unterwegs.",
])
def test_dhl_express_reads_only_its_three_sentences(told):
    msg = _express(f"Ihre DHL Express Sendung mit Sendungsnr. 9999990166 von AMAZON {told}")
    assert parse_mail(msg).updates == [], told


def test_dhl_express_long_line_is_read_in_linear_time():
    start = "Ihre DHL Express Sendung mit Sendungsnr. 9999990166 von AMAZON "
    # (blank lines and white space of any kind: the text part keeps them, they are no gap)
    for gap in ("wurde " + "x " * 150_000, "wird " + "x" * 300_000, start * 5_000,
                "\n" * 300_000, " \n\t\xa0" * 75_000):
        begin = time.perf_counter()
        assert parse_mail(_express(start + gap)).updates == []
        assert time.perf_counter() - begin < 5


def test_dhl_express_sender_is_known():
    assert known_sender_domain("noreply.odd@dhl.com") == "dhl.com"


# ----- the receipt of a Packstation is about a parcel somebody sent -----
def test_dhl_packstation_receipt_is_outgoing():
    msg = _msg("Einlieferungsbeleg: Ihr Versand an der Packstation", "[{PARCEL}]\n",
               "DHL Paket <noreply@dhl.de>")
    msg.add_alternative(
        "<html><body><p>Sendungsnummer:</p><p>999999990901</p></body></html>", subtype="html")
    [u] = parse_mail(msg).updates
    assert (u.number, u.carrier, u.outgoing) == ("999999990901", "dhl", True)
    assert u.status is ParcelStatus.IN_TRANSIT
    assert u.title is None


def test_dhl_receipt_fixture_is_outgoing_with_the_time_of_handover():
    [u] = parse_mail(load_mail("198_dhl_einlieferungsbeleg_zustellkraft.eml")).updates
    assert (u.number, u.carrier) == ("999999990902", "dhl")
    assert u.status is ParcelStatus.IN_TRANSIT
    assert u.outgoing is True
    assert u.sent_at == datetime(2026, 11, 3, 14, 14, tzinfo=BERLIN)
    assert (u.title, u.delivery_code, u.customs_amount, u.eta_date) == (None, None, None, None)


def test_dhl_receipt_without_handover_time_takes_the_mail_time():
    msg = _msg("Digitaler Einlieferungsbeleg für Ihre Sendung",
               "Ihre Versandinformationen\nSendungsnummer\n999999990902\n", "noreply@dhl.de")
    [u] = parse_mail(msg).updates
    assert u.outgoing is True
    assert u.sent_at == sent_at(msg)


def test_dhl_receipt_without_number_is_nothing():
    msg = _msg("Digitaler Einlieferungsbeleg für Ihre Sendung",
               "Ihre Versandinformationen\nAbgabezeitpunkt\n03.11.2026 14:14 Uhr\n",
               "noreply@dhl.de")
    assert parse_mail(msg).updates == []


RECEIPT_SUBJECT = "Digitaler Einlieferungsbeleg für Ihre Sendung"
RECEIPT_ODD_BODY = "Ihre Versandinformationen\nSendungs-Nr. 00340434161234567890\n"


def test_dhl_receipt_the_dhl_parser_cannot_read_never_goes_to_the_generic_parser():
    # (a number the generic parser would take, but under a label the receipt path ignores)
    msg = _msg(RECEIPT_SUBJECT, RECEIPT_ODD_BODY, "noreply@dhl.de")
    assert parse_mail(msg).updates == []


def test_forwarded_dhl_receipt_the_dhl_parser_cannot_read_is_nothing_either():
    msg = _msg(
        "WG: " + RECEIPT_SUBJECT,
        "---------- Weitergeleitete Nachricht ---------\n"
        "Von: DHL Paket <noreply@dhl.de>\n"
        "Date: Di., 3. Nov. 2026 um 14:20 Uhr\n"
        f"Subject: {RECEIPT_SUBJECT}\n"
        "To: <postfach@example.org>\n\n" + RECEIPT_ODD_BODY,
        "Max Mustermann <max@example.org>",
    )
    assert parse_mail(msg).updates == []


def test_outgoing_flag_is_set_for_new_and_known_parcels_and_never_reset():
    receipt = parse_mail(load_mail("198_dhl_einlieferungsbeleg_zustellkraft.eml")).updates[0]
    parcels: dict[str, Parcel] = {}
    change = apply_update(parcels, receipt, NOW, gift=True)
    assert change is not None and change.created
    assert parcels["999999990902"].outgoing is True
    assert parcels["999999990902"].gift is False
    # a known incoming parcel becomes outgoing
    parcels = {"999999990902": Parcel("999999990902", "dhl", "mail", None, NOW, NOW)}
    assert parcels["999999990902"].outgoing is False
    apply_update(parcels, receipt, NOW)
    assert parcels["999999990902"].outgoing is True
    # a later normal status mail keeps it, and takes no code and no duty
    later = parse_mail(
        _msg("Ihre Sendung kommt heute", "Sendungsnummer 999999990902\n", "noreply@dhl.de"))
    update = later.updates[0]
    assert update.outgoing is False
    update.delivery_code = "1234"
    update.customs_amount, update.customs_currency = 12.5, "EUR"
    apply_update(parcels, update, NOW + timedelta(hours=1))
    parcel = parcels["999999990902"]
    assert parcel.outgoing is True
    assert parcel.delivery_code is None and parcel.customs_amount is None


def test_dhl_html_part_reads_only_the_forms_dhl_shows_below_the_button():
    # (an invoice number, 15 digits: no number of DHL's, whatever stands above them)
    for shown in ("RE2026000012345", "999999999990159", "ABCDEFGH99990159", "LR999999159"):
        page = f"<p>Ihre Sendung</p><p>{shown}</p>"
        assert parse_mail(_html_only_number(page)).updates == [], shown
        page = f"<p>Sendungsstatus einsehen</p><p>{shown}</p>"
        assert parse_mail(_html_only_number(page)).updates == [], shown


def test_dhl_subject_with_digitec_galaxus_names_the_parcel():
    """Issue #82: "Ihre digitec Galaxus Deutschland Sendung ist unterwegs" names the shop."""
    msg = load_mail(NEW_LAYOUT)
    subj = str(msg["Subject"])
    assert "Amazon" in subj
    msg.replace_header("Subject", subj.replace("Amazon", "digitec Galaxus Deutschland"))
    [u] = parse_mail(msg).updates
    assert u.title == "digitec Galaxus Deutschland"
    assert u.number == "00340999999999999901"


# --- Galaxus (issue #83) ---------------------------------------------------------------

GALAXUS_ITEM = "Third Reality THIRDREALITY Vibration Sensor"


def _galaxus(subject: str, body: str, from_: str = '"Galaxus" <noreply@notifications.galaxus.de>'):
    return _msg(subject, body, from_)


def test_galaxus_shipping_mail_names_the_parcel_after_its_item():
    [u] = parse_mail(load_mail("216_galaxus_paket_auf_dem_weg.eml")).updates
    assert (u.carrier, u.number) == ("dhl", "00340999999999999901")
    assert u.title == GALAXUS_ITEM
    assert u.status is None


def test_galaxus_item_on_the_same_line_as_its_quantity():
    body = (
        "Paketversand\n00340999999999999901\n"
        "Aus deiner Bestellung 999999999 vom 13.11.2026 wurde folgendes Produkt verschickt:\n"
        "1× Nedis Batterie CR1632\nBestellung ansehen"
    )
    [u] = parse_generic(_galaxus("Dein Paket ist auf dem Weg zu dir", body))
    assert u.title == "Nedis Batterie CR1632"


def test_galaxus_mail_with_several_products_is_named_after_the_shop():
    body = (
        "Paketversand\n00340999999999999901\n"
        "Aus deiner Bestellung 999999999 vom 13.11.2026 wurden folgende Produkte verschickt:\n"
        "1× Nedis Batterie CR1632\n2× Vibration Sensor"
    )
    [u] = parse_generic(_galaxus("Dein Paket ist auf dem Weg zu dir", body))
    assert u.title == "Galaxus"


def test_galaxus_text_running_on_past_the_item_falls_back_to_the_shop():
    body = (
        "Paketversand\n00340999999999999901\nwurde folgendes Produkt verschickt: 1× Kabel "
        + "Bestellung ansehen Noch Fragen? Antworten zu den häufigsten Fragen " * 3
    )
    [u] = parse_generic(_galaxus("Dein Paket ist auf dem Weg zu dir", body))
    assert u.title == "Galaxus"


def test_galaxus_main_domain_counts_as_well():
    body = "Paketversand\n00340999999999999901\n"
    [u] = parse_generic(_galaxus("Dein Paket", body, '"Galaxus" <noreply@galaxus.de>'))
    assert u.title == "Galaxus"


def test_galaxus_forwarded_by_hand_gets_no_name():
    body = "Paketversand\n00340999999999999901\nwurde folgendes Produkt verschickt:\n1× Kabel"
    [u] = parse_generic(_galaxus("WG: Dein Paket ist auf dem Weg zu dir", body))
    assert u.title is None


def test_lookalike_domain_is_no_galaxus():
    body = "Paketversand\n00340999999999999901\nwurde folgendes Produkt verschickt:\n1× Kabel"
    [u] = parse_generic(_galaxus("Dein Paket", body, '"Galaxus" <info@notgalaxus.de>'))
    assert u.title is None


@pytest.mark.parametrize("first", ["galaxus", "dhl"])
def test_galaxus_and_dhl_mail_make_one_named_parcel(first):
    galaxus = parse_mail(load_mail("216_galaxus_paket_auf_dem_weg.eml")).updates
    msg = load_mail(NEW_LAYOUT)
    subj = str(msg["Subject"]).replace("Amazon", "digitec Galaxus Deutschland")
    msg.replace_header("Subject", subj)
    dhl = parse_mail(msg).updates
    parcels: dict[str, Parcel] = {}
    order = (galaxus, dhl) if first == "galaxus" else (dhl, galaxus)
    for updates in order:
        for u in updates:
            apply_update(parcels, u, NOW)
    [p] = parcels.values()
    assert p.number == "00340999999999999901"
    # The first mail that names the parcel wins; both names say what it is.
    assert p.name == (GALAXUS_ITEM if first == "galaxus" else "digitec Galaxus Deutschland")


def _html_msg(subject: str, html: str, from_: str) -> EmailMessage:
    msg = _msg(subject, "Ihre Bestellung ist unterwegs.", from_)
    msg.add_alternative(html, subtype="html")
    return msg


def test_generic_reads_the_number_from_a_shop_tracking_link():
    # Thalia: the number is nowhere in the text, only in the link to the shop's tracking page
    html = (
        '<p>Geplanter Liefertermin</p><a href="https://www.thalia.de/sendungsverfolgung'
        '?sendungsnummer=00340999999999999917&amp;plz=99999">Sendungsverfolgung</a>'
    )
    msg = _html_msg("Geplanter Liefertermin | Auftrag 9999999999", html, "Shop <info@example.org>")
    assert [(u.carrier, u.number) for u in parse_generic(msg)] == [
        ("dhl", "00340999999999999917")
    ]


def test_generic_reads_the_number_from_a_dpd_link_path():
    html = (
        '<a href="https://my.dpd.de/status/de_DE/parcel/09999999999901?utm_source=x">'
        "Sendung verfolgen</a>"
    )
    msg = _html_msg("Dein Paket ist bald da", html, "Shop <info@example.org>")
    assert [(u.carrier, u.number) for u in parse_generic(msg)] == [("dpd", "09999999999901")]


def test_generic_takes_any_form_of_the_carrier_from_a_carrier_link():
    # a link to the carrier's own page names the carrier: 14 digits at dpdgroup.com (Secrid),
    # 12 digits at dhl.de, without any carrier name in the text
    html = (
        "<p>Sendungsnummer: siehe Link</p>"
        '<a href="https://www.dpdgroup.com/nl/mydpd/my-parcels/search?parcelNumber=09999999999901">'
        "Verfolgen</a>"
        '<a href="https://go2app.dhl.de/app/verfolgen?piececode=999999999901">Verfolgen</a>'
    )
    msg = _html_msg("Ihre Bestellung ist auf dem Weg", html, "Shop <info@example.org>")
    assert [(u.carrier, u.number) for u in parse_generic(msg)] == [
        ("dpd", "09999999999901"),
        ("dhl", "999999999901"),
    ]


def test_generic_link_numbers_keep_the_safety_rules():
    html = (
        # an order number under a key that names no tracking number
        '<a href="https://shop.example.org/order?ordernumber=00340999999999999917">Bestellung</a>'
        # 14 digits under a tracking key, but no DPD hint anywhere
        '<a href="https://shop.example.org/track?trackingnumber=09999999999901">Verfolgen</a>'
        # an SSCC whose check digit does not fit
        '<a href="https://shop.example.org/track?sendungsnummer=00999999999999999990">x</a>'
        # 12 digits under a tracking key, but not on a DHL page
        '<a href="https://shop.example.org/track?piececode=999999999901">x</a>'
        # a redirect of a mail service: not followed
        '<a href="https://cdn.example.com/e/abc/09999999999901">Sendung verfolgen</a>'
    )
    msg = _html_msg("Versand", html, "Shop <info@example.org>")
    assert parse_generic(msg) == []


def test_generic_prefers_the_number_in_the_text_over_links():
    msg = _html_msg(
        "Versand",
        'Sendungsnummer 00340999999999999917 <a href="https://shop.example.org/t'
        '?sendungsnummer=00340999999999999924">x</a>',
        "Shop <info@example.org>",
    )
    assert [u.number for u in parse_generic(msg)] == ["00340999999999999917"]


# A valid GS1 SSCC that is no DHL "00340…" number (check digit 5 fits).
_SSCC = "00999999999999999995"


def _generic_numbers(msg: EmailMessage) -> list[tuple[str, str]]:
    return [(u.carrier, u.number) for u in parse_mail(msg).updates]


def test_link_numbers_never_take_a_return_named_in_the_text():
    # the text names the number as a return's: the link to it must not bring it back
    html = (
        f"<p>Retouren-Trackingnummer: {_SSCC}</p>"
        f'<a href="https://www.dhl.de/de/privatkunden.html?piececode={_SSCC}">Verfolgen</a>'
    )
    msg = _html_msg("Deine Bestellung", html, "Shop <info@example.org>")
    assert _generic_numbers(msg) == []


@pytest.mark.parametrize(
    "subject",
    ["Ihr Retourenetikett", "Ihre Rücksendung ist angekommen", "Dein Versandlabel", "Return label"],
)
def test_link_numbers_never_for_a_return_or_label_subject(subject):
    html = (
        '<a href="https://www.dhl.de/de/privatkunden.html?piececode=999999999901">x</a>'
        '<a href="https://www.myhermes.de/empfangen/sendungsverfolgung/?trackingNumber='
        '09999999999901">Sendung verfolgen</a>'
    )
    msg = _html_msg(subject, html, "Marktplatz <noreply@example.org>")
    assert _generic_numbers(msg) == []


def test_link_numbers_skip_a_return_link_on_the_shop_page():
    html = (
        f'<a href="https://shop.example.org/retoure?sendungsnummer={_SSCC}">Status</a>'
        "<p>Ihre Rücksendung:</p>"
        '<a href="https://www.dhl.de/x?piececode=999999999901">Sendung verfolgen</a>'
    )
    msg = _html_msg("Neuigkeiten zu Ihrer Bestellung", html, "Shop <info@example.org>")
    assert _generic_numbers(msg) == []


def test_link_numbers_ignore_click_ids_of_newsletters():
    # "trackingId", "tracking", "parcel" name ids of newsletters, not parcels
    html = (
        "<p>Versand mit DHL oder DPD</p>"
        '<a href="https://shop.example.org/angebot?trackingId=20261210123456">Zum Angebot</a>'
        '<a href="https://shop.example.org/angebot?parcel=20261210123456">x</a>'
    )
    assert _generic_numbers(_html_msg("Unsere Angebote", html, "Shop <news@example.org>")) == []
    html = '<a href="https://www.dhl.de/de/aktion.html?tracking=999999999901">Mehr</a>'
    msg = _html_msg("Neu bei DHL", html, "DHL <news@newsletter.dhl.de>")
    assert _generic_numbers(msg) == []


def test_link_numbers_take_each_number_once_and_at_most_five():
    html = (
        "<p>Versand mit DPD</p>"
        '<a href="https://www.myhermes.de/s?trackingNumber=09999999999901">Verfolgen</a>'
        '<a href="https://shop.example.org/t?sendungsnummer=09999999999901">Verfolgen</a>'
    )
    msg = _html_msg("Versand", html, "Shop <info@example.org>")
    assert [(u.carrier, u.number) for u in parse_generic(msg)] == [("hermes", "09999999999901")]
    html = "".join(
        f'<a href="https://www.dhl.de/x?piececode={999999999900 + i}">Verfolgen</a>'
        for i in range(20)
    )
    msg = _html_msg("Versand", html, "Shop <info@example.org>")
    assert len(parse_generic(msg)) == LINK_NUMBERS_MAX


def test_link_numbers_drop_a_sentence_mark_after_a_plain_link():
    msg = _msg(
        "Versand",
        "Ihr Paket: https://www.dhl.de/de/privatkunden.html?piececode=999999999901.",
        "Shop <info@example.org>",
    )
    assert [(u.carrier, u.number) for u in parse_generic(msg)] == [("dhl", "999999999901")]


def test_link_numbers_read_the_outlook_button_of_a_mail():
    # Thalia: the tracking link sits only in Outlook's own button (a conditional comment),
    # the visible button goes through a redirect
    html = (
        "<p>Ihre Bestellung ist auf dem Weg.</p>"
        "<!--[if mso]><v:roundrect href=\"https://www.thalia.de/sendungsverfolgung"
        "?sendungsnummer=00340999999999999917&amp;plz=99999\"><center>Sendungsverfolgung"
        "</center></v:roundrect><![endif]-->"
        '<!--[if !mso]><!--><a href="https://click.example.org/abc123">Sendungsverfolgung</a>'
        "<!--<![endif]-->"
        "<!-- a plain comment href=\"https://www.dhl.de/x?piececode=999999999901\" -->"
    )
    msg = _html_msg("Geplanter Liefertermin | Auftrag 9999999999", html, "Shop <info@example.org>")
    assert [(u.carrier, u.number) for u in parse_generic(msg)] == [
        ("dhl", "00340999999999999917")
    ]


_PAD = "Vielen Dank für Ihren Einkauf bei uns, wir freuen uns sehr über Ihre Bestellung. " * 2


@pytest.mark.parametrize(
    ("subject", "above"),
    [
        ("Bestätigung Ihrer Anfrage", "Wir haben Ihre Rücksendung angemeldet."),
        ("Your return is on its way", ""),
        ("Ihre Erstattung wurde veranlasst", ""),
        ("Eine Gutschrift für Sie", ""),
        ("Info", f"Retouren-Trackingnummer: siehe unten. {_PAD}"),
        ("Zeit für den Versand!", "Dein Artikel wurde gekauft. Bitte verschicke ihn bald."),
        ("Neuigkeiten", "Druck dein Versandlabel aus und gib das Paket ab."),
        ("You sold an item!", ""),
        ("Dein Paket ist unterwegs zum Käufer", ""),
    ],
)
def test_link_numbers_never_for_a_parcel_that_goes_back_or_out(subject, above):
    # the hint stands anywhere above the first tracking link, far more than LINK_CONTEXT away
    html = (
        f"<p>{above}</p><p>{_PAD}</p>"
        '<a href="https://www.dhl.de/de/privatkunden.html?piececode=999999999901">Verfolgen</a>'
        f'<a href="https://shop.example.org/t?sendungsnummer={_SSCC}">Verfolgen</a>'
        '<a href="https://www.myhermes.de/s?trackingNumber=09999999999901">Verfolgen</a>'
    )
    msg = _html_msg(subject, html, "Shop <info@example.org>")
    assert _generic_numbers(msg) == []
    plain = _msg(
        subject,
        f"{above}\n{_PAD}\nhttps://www.dhl.de/de/privatkunden.html?piececode=999999999901",
        "Shop <info@example.org>",
    )
    assert _generic_numbers(plain) == []


def test_link_numbers_a_return_note_below_the_link_does_no_harm():
    html = (
        "<p>Ihre Bestellung wurde verschickt.</p>"
        '<a href="https://www.dhl.de/de/privatkunden.html?piececode=999999999901">Verfolgen</a>'
        f"<p>{_PAD}</p><p>Rücksendung möglich innerhalb von 30 Tagen.</p>"
    )
    msg = _html_msg("Wir verschicken Ihre Bestellung", html, "Shop <info@example.org>")
    assert _generic_numbers(msg) == [("dhl", "999999999901")]


def test_link_numbers_stay_fast_on_a_mail_full_of_links():
    # unclosed and nested links used to drag the rest of the text into every link's context
    unclosed = '<a href="https://shop.example.org/x?sendungsnummer=1">x ' * 20000
    nested = "".join(f'<a href="https://shop.example.org/{i}">y' for i in range(1000))
    for html in (unclosed, nested, unclosed + nested):
        msg = _html_msg("Versand", html, "Shop <info@example.org>")
        started = time.perf_counter()
        parse_generic(msg)
        assert time.perf_counter() - started < 2


def test_link_numbers_take_no_digits_of_other_scripts():
    html = '<a href="https://www.dhl.de/x?piececode=٩٩٩٩٩٩٩٩٩٩٠١">Verfolgen</a>'
    assert parse_generic(_html_msg("Versand", html, "Shop <info@example.org>")) == []
