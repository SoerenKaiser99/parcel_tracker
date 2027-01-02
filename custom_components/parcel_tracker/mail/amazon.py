"""Amazon order mails (no Home Assistant imports)."""

from __future__ import annotations

import re
from dataclasses import replace
from datetime import date, datetime
from email.message import EmailMessage
from urllib.parse import SplitResult, parse_qsl, urlsplit

from ..const import MAX_ORDER_ITEMS
from ..models import MORE_ITEMS, OrderItem, ParcelStatus
from .base import (
    ATTEMPT_TEXT,
    DELAY_TEXT,
    LEGAL_FORM,
    MONTHS,
    RETURNED_TEXT,
    HtmlText,
    MailUpdate,
    body_text,
    carrier_for,
    company_name,
    html_body_text,
    names_more_items,
    part_links,
    relative_day,
    resolve_dates,
    sent_at,
    shorten,
    subject,
    title_key,
    upcoming_date,
    window_at,
)

SHIPPING_SENDER = "versandbestaetigung@amazon.de"
# "Paket zur Abholung bereit: …": the order waits at a pickup point (a Hermes PaketShop, an
# Amazon Locker or Counter, another partner shop). See ``parse_amazon_pickup``. "Abgeholt: …"
# from the same sender: the user took it out of there (#125).
PICKUP_SENDER = "pickup-point@amazon.de"
AMAZON_SENDERS = frozenset(
    {
        "bestellbestaetigung@amazon.de",
        SHIPPING_SENDER,
        "shipment-tracking@amazon.de",
        "order-update@amazon.de",
        PICKUP_SENDER,
    }
)
# Old "… wurde versandt!" subjects (before ~2021), in two wordings.
LEGACY_PREFIXES = ("Ihre Amazon.de Bestellung von", "Ihre Amazon.de-Bestellung mit")
# The same layout came back later ("Deine Amazon.de-Bestellung mit … wurde versandt!", up
# to 2025; "Versendet: Für diese Amazon Lieferung ist ein Einmalpasswort erforderlich"):
# a mail of SHIPPING_SENDER the current parser finds no order in is read this way.
# "Versuchte Zustellung: …": nobody was met. The order is on its way again and no longer
# comes today; a later mail tells the next attempt or where the parcel waits. ("Zustellversuch:
# …" is the same mail in the wording of 2026.)
_ATTEMPT = "versuchte zustellung"
_ATTEMPTS = (f"{_ATTEMPT}:", "zustellversuch:")
# "Lieferungsaktualisierung: …": on its way, with a new day ("Jetzt erwartet bis zum 26.
# April."). Only a mail that says so is a delay ("… verspätet sich aber. Bitte entschuldigen
# Sie die Verzögerung."): the subject and a new day alone would also fit an earlier arrival.
# ("… ist nicht verspätet" is none.) "Aktualisierung der Lieferung: …" is the same mail in the
# wording of 2026 ("Dein Paket verspätet sich", "Voraussichtliche Zustellung bis zum 5. November").
_DELAY = "lieferungsaktualisierung"
_DELAY_2026 = "aktualisierung der lieferung"
_DELAYS = (f"{_DELAY}:", f"{_DELAY_2026}:")
_DELAYED = re.compile(r"(?<!nicht )\b(?:verspät|verzöger)\w*", re.IGNORECASE)
_PICKUP = "paket zur abholung bereit"
_COLLECTED = "abgeholt"
# What its subject names, without quotes: an item ("Beispiel-Maßband 5..."), or only how many.
_COLLECTED_SUBJECT = re.compile(r"^\s*abgeholt:\s*(?P<title>\S.*?)\s*$", re.IGNORECASE)
_ONLY_A_COUNT = re.compile(r"(\d{1,4})\s+Artikel", re.IGNORECASE)
# Cancellations. "Ihre Bestellung wurde storniert.": the whole order. "Artikel erfolgreich
# storniert: …" (the item in the subject) and "Erfolgreiche Stornierung von Artikeln aus
# Ihrer …-Bestellung" (the item below "Aufgegeben am …"): items of it, maybe not all.
# "Stornierte Artikel: …" as well (#124: only its subject is known, so what it names is read
# with and without quotes, and as a mere count).
# The order number stands as "Bestellnr.", "Bestellung #…" or "Bestell-Nr.…", in the
# head of the mail and again above its items.
_CANCELLED = "artikel erfolgreich storniert"
_CANCELLED_ITEMS = "stornierte artikel"
_CANCELLED_SUBJECT = re.compile(r"^\s*stornierte artikel:\s*(?P<title>\S.*?)\s*$", re.IGNORECASE)
_ORDER_CANCELLED = "ihre bestellung wurde storniert"
_ITEMS_CANCELLED = "erfolgreiche stornierung von artikeln"
_CANCELLED_ORDER = re.compile(
    r"^(?:Bestellnr\.|Bestellung #|Bestell-Nr\.)\s*(\d{3}-\d{7}-\d{7})\s*$", re.MULTILINE
)
# "Artikel für deine Amazon.de Bestellung #… wurde storniert" (from no-reply@, #77): an item
# Amazon could not get; the body lists the items it cancels as "* <name>".
AMAZON_NO_REPLY = "no-reply@amazon.de"
_UNAVAILABLE_CANCELLED = re.compile(
    r"Artikel für (?:deine|Ihre) Amazon\.de[- ]Bestellung #?\s*\d{3}-\d{7}-\d{7} wurde storniert",
    re.IGNORECASE,
)
_LISTED_ITEM = re.compile(r"^\* *(?P<title>\S[^\n]*)", re.MULTILINE)
_CANCELLED_ITEM = re.compile(
    r"^Aufgegeben am [^\n]+\n(?:[ \t]*\n)*[ \t]*(?P<title>\S[^\n]*)", re.MULTILINE
)
# "Erstattung veranlasst für …" from rueckgabe@ (ignored otherwise: the mails about the
# user's own returns come from there): the carrier brings a box back to Amazon, which
# refunds its items ("… dass dein Paket vom Transportdienstleister an uns zurückgesandt
# wird und nicht zugestellt werden konnte"). The box will not come, also once it was
# shipped. The order stands as "Bestellnummer …", each item ends at "Anzahl: …".
RETURNS_SENDER = "rueckgabe@amazon.de"
_RETURNED = re.compile(
    r"\bPaket\s+vom\s+Transportdienstleister\s+an\s+uns\s+zurückgesandt\s+wird\s+und\s+nicht"
    r"\s+zugestellt\s+werden\s+konnte\b"
)
_RETURN_ORDER = re.compile(r"^Bestellnummer\s+(\d{3}-\d{7}-\d{7})\s*$", re.MULTILINE)
_RETURN_QUANTITY = re.compile(r"^Anzahl:\s*(?P<n>\d+)\s*$", re.MULTILINE)
_RETURN_SUBJECT = re.compile(r"^\s*Erstattung veranlasst für\s+(?P<title>\S.*)$", re.IGNORECASE)

_PREFIXES = {
    "bestellt": ParcelStatus.PRE_TRANSIT,
    "versendet": ParcelStatus.IN_TRANSIT,
    "versandt": ParcelStatus.IN_TRANSIT,
    _ATTEMPT: ParcelStatus.IN_TRANSIT,
    "zustellversuch": ParcelStatus.IN_TRANSIT,
    _DELAY: ParcelStatus.IN_TRANSIT,
    _DELAY_2026: ParcelStatus.IN_TRANSIT,
    _CANCELLED: ParcelStatus.CANCELLED,
    _CANCELLED_ITEMS: ParcelStatus.CANCELLED,
    "in zustellung": ParcelStatus.OUT_FOR_DELIVERY,
    "unterwegs zur zustellung": ParcelStatus.OUT_FOR_DELIVERY,
    "zur auslieferung": ParcelStatus.OUT_FOR_DELIVERY,
    "zustellung heute": ParcelStatus.OUT_FOR_DELIVERY,
    _PICKUP: ParcelStatus.AWAITING_PICKUP,
    _COLLECTED: ParcelStatus.DELIVERED,
    "geliefert": ParcelStatus.DELIVERED,
    "zugestellt": ParcelStatus.DELIVERED,
}
_STAGES = {
    1: ParcelStatus.PRE_TRANSIT,
    2: ParcelStatus.IN_TRANSIT,
    3: ParcelStatus.OUT_FOR_DELIVERY,
    4: ParcelStatus.DELIVERED,
}
# An ASCII '"' inside the title (27" monitor) is kept as long as a typographic
# closing quote still follows; otherwise it closes the title.
_QUOTED = re.compile(
    r"^[^:]+:\s*(?:\d+\s*)?[„\"“](?P<title>(?:[^“\"”]|\"(?=[^“”]*[“”]))+)[“\"”]"
    r"(?:\s*und\s+(?P<more>\d+)\s+(?:weitere[r]?|mehr)\s+Artikel)?"
)
# ("Bestellung #…" in the plain layout of the delivery, delay and password mails)
_ORDER = re.compile(
    r"^(?:Bestellnr\.\s*|(?P<plain>Bestellung #))(\d{3}-\d{7}-\d{7})\s*$", re.MULTILINE
)
# The plain layout: "Ihr Paket mit <item> wird zugestellt." / "Ihr Amazon Paket wird
# zugestellt." tells the status (the subject is the item's name, or "Zustellung heute: …").
_ON_THE_ROUTE = re.compile(
    r"^Ihr (?:Amazon )?Paket(?: mit \S.*)? wird zugestellt\.?$", re.MULTILINE
)
_LATER = re.compile(
    r"(?:Jetzt erwartet|Voraussichtliche Zustellung) bis zum (\d{1,2}\.\s*[A-Za-zä]+)"
)
# The plain layout names an item with its quantity before it ("2 x …", "2-mal …"), below
# the number and, without quotes, in the subject ("2 x Beispiel... und 2 weiteren
# Artikeln"). The other mails of the order name it without the quantity.
_QUANTITY = re.compile(r"^\d+\s*(?:x|-mal)\s+", re.IGNORECASE)
_PLAIN_MORE = re.compile(r"\s+und\s+\d+\s+weiteren?\s+Artikeln?\s*$")
# An item below its order number: "[title]<link>" in a mail whose text was made from the
# HTML, "* title" in the text part Amazon writes itself.
_ITEM = re.compile(r"^(?:\[(?P<title>[^\]]+)\]<https?://|\* (?P<listed>\S.*)$)", re.MULTILINE)
_ETA = re.compile(
    r"^(?:Ankunft|Zustellung)\s+(?P<day>heute|morgen)"
    r"(?:\s+(?P<h1>\d{1,2})(?:[:.](?P<m1>\d{2}))?\s*h?\s*[–-]\s*"
    r"(?P<h2>\d{1,2})(?:[:.](?P<m2>\d{2}))?\s*h?(?:\s*Uhr)?)?$",
    re.MULTILINE,
)
_ETA_DATES = re.compile(r"^(?:Zustellung:|Ankunft:?)\s+(?P<rest>\S.*)$", re.MULTILINE)
_OTP = re.compile(r"Einmalpasswort lautet\s*(\d{4,8})\b")
_LEGACY_ORDER = re.compile(r"Bestellnummer:\s*#?(\d{3}-\d{7}-\d{7})")
_LEGACY_NUMBER = re.compile(r"Paketverfolgungsnummern?:\s*([0-9A-Z]{10,30})")
_LEGACY_ETA = re.compile(r"^Zustellung:\s*\n\w+,\s*(\d{1,2})\.?\s*([A-Za-zä]+)", re.MULTILINE)
_LEGACY_MORE = re.compile(r"\"\s*und\s+(\d+)\s+weiteren\s+Artikel")
_LEGACY_HERMES = re.compile(r"mit Hermes versandt")
# The sentence of the old layout: "… dass wir deine Bestellung versandt haben." / "… dass
# <seller> deine Bestellung verschickt hat." / "… einen Teil deiner Bestellung verschicken
# konnten." / "… die letzte Lieferung aus deiner Bestellung nun versandt haben."
_LEGACY_SHIPPED = re.compile(
    r"\b(?:deiner?|Ihrer?) Bestellung\b[^.\n]{0,20}?"
    r"\b(?:versandt haben|verschickt hat|verschicken konnten)\b"
)
_HERMES_14 = re.compile(r"\d{14}")
# The pickup mail: "Abholung am 24. Oktober", on the next line the pickup point ("Hermes
# PaketShop - Beispielkiosk Musterweg 1 HPS#909090 , 99999"). The subject names the same
# place behind "Paket zur Abholung bereit:", with the town and the day at its end.
_PICKUP_DAY = re.compile(
    r"^Abholung am\s+(?P<day>\d{1,2}\.\s*[A-Za-zä]+)\.?[ \t]*\n(?P<place>.*)$", re.MULTILINE
)
_DAY_TEXT = r"\d{1,2}\.\s*[A-Za-zä]+\.?"
# (a subject without a place is nothing but the day)
_SUBJECT_DAY = re.compile(rf"(?:^|\s+)(?P<day>{_DAY_TEXT})\s*$")
# What follows the place's own name and street, and everything after it: the shop's
# internal id ("HPS#909090"), the postcode (behind a comma, or before the town or at the
# end of the line), or a day ("24. Oktober").
_PLACE_END = re.compile(
    r"(?:\s+[A-Za-z]{2,6}#|\s*,\s*\d{4,5}\b|\s+\d{4,5}(?:\s+[^\W\d_]|\s*$)"
    rf"|\s+{_DAY_TEXT}\s*$).*$"
)
# An item's quantity, on a line below it ("Menge: 2"), in both parts.
_QUANTITY_LINE = re.compile(r"^Menge:\s*(?P<n>\d+)\s*$", re.MULTILINE)
# The link to a shipment's tracking page, in every mail from "Versendet" on (since autumn
# 2025): https://www.amazon.de/progress-tracker/package?orderId=…&shipmentId=…, behind
# Amazon's own redirect (https://www.amazon.de/gp/r.html?…&U=<the page>).
_LINK_HOSTS = frozenset({"www.amazon.de", "amazon.de"})
_REDIRECT_PATH = "/gp/r.html"
_TRACKER_PATH = "/progress-tracker/package"
# The seller of an item, on a line below it, in the current layout in the HTML part only
# (its text part does not name it): "Verkauf durch Beispielhandel e.K., Händler & Versand aus
# Deutschland". What follows a comma is Amazon's own note about the seller. "Verkauf durch
# Amazon.de" names no seller of its own. Who sends the box, the line does not tell: a
# seller's box that Amazon sends ("Versand durch Amazon", FBA) has the very same line, and
# "Versand durch Amazon" stands in the mail's legal footer only, never at an item (the
# footer's "… mit Verkauf durch einen Drittanbieter und Versand durch Amazon." begins no
# line). Only the shipment's id tells (``apply._seller_shipped``).
_SELLER = re.compile(r"^Verkauf durch[ \t]+(?P<name>\S[^\n]*)$", re.MULTILINE)
# A seller's name is short; a longer line is no seller's (and ``company_name`` is slow on
# very long words).
_SELLER_MAX = 100
_NOT_A_NAME = re.compile(r"^[\W_]+")  # (stars and the like in front of a seller's name)
_AMAZON = re.compile(r"(?<![^\W_])amazon(?![^\W_])", re.IGNORECASE)  # (not "Amazonas")
# The HTML part links each item to its page, behind Amazon's redirect: /dp/<article
# number>, ten letters and digits; also behind up to three other parts of the path ("/<the
# item's name>/dp/…", "/-/en/dp/…") and as "/gp/product/…", with anything after it.
_PRODUCT_PATH = re.compile(
    r"(?:/[^/]+){0,3}?/(?:dp|gp/product)/(?P<asin>[A-Z0-9]{10})(?:/.*)?"
)
# The start of a line ``_ItemText`` adds for a link to an item's page: a private-use
# character, which no mail shows and ``clean`` keeps (it strips whitespace, "\x1f" as well).
_MARK = "\ue000"
_ASIN = re.compile(r"[A-Z0-9]{10}")  # (an item's article number, as ``_PRODUCT_PATH`` reads it)
_TITLE_MARK = "\ue001"  # (the start of a line with an item's full name, like ``_MARK``)
_LINK_MARK = "\ue002"  # (the start of a line with the text of the link to an item's page)
# Texts of buttons that link an item's page as well: never an item's name (compared in any
# case).
_NOT_A_TITLE = frozenset(
    text.casefold()
    for text in (
        "Erneut kaufen",
        "Erneut bestellen",
        "Artikel ansehen",
        "Produkt ansehen",
        "Details ansehen",
        "Jetzt kaufen",
        "In den Einkaufswagen",
        "Artikel bewerten",
        "Produkt bewerten",
        "Bewerten",
        "Rezension schreiben",
    )
)
_ORDER_ID = re.compile(r"\d{3}-\d{7}-\d{7}")
_SHIPMENT_ID = re.compile(r"[A-Za-z0-9]{5,20}")


def order_number(order: str) -> str:
    """Parcel number for an Amazon order: 'AMZ' + digits."""
    return "AMZ" + order.replace("-", "")


def subject_title(subj: str) -> str | None:
    """Item title from the subject, incl. 'und N weitere Artikel'."""
    match = _QUOTED.match(subj)
    if not match:
        return None
    raw = match.group("title").strip()
    core = raw.rstrip(".…").strip()
    title = f"{core}…" if core != raw else core
    if more := match.group("more"):
        title += f" und {more} {'weiterer' if more == '1' else 'weitere'} Artikel"
    return shorten(title)


def _subject_items(pattern: re.Pattern[str], subj: str) -> tuple[int, str | None]:
    """(how many items, the item named) of "Abgeholt: <item>" and "Abgeholt: 2 Artikel",
    which names none; (0, None) for a subject ``pattern`` does not match."""
    match = pattern.match(subj)
    if not match:
        return 0, None
    raw = match.group("title")
    if count := _ONLY_A_COUNT.fullmatch(raw):
        return int(count.group(1)), None
    more = MORE_ITEMS.search(raw)
    core = raw.rstrip(".…").strip()
    title = subject_title(subj) or (f"{core}…" if core != raw else core)
    return 1 + (int(more.group(1)) if more else 0), shorten(title) or None


def _with_more(first: str, more: int) -> str:
    """An order's title: its first item and how many more it holds ("… und 2 weitere Artikel")."""
    if not more:
        return shorten(first)
    suffix = f" und {more} {'weiterer' if more == 1 else 'weitere'} Artikel"
    return shorten(first, 60 - len(suffix)) + suffix


def subject_status(subj: str) -> ParcelStatus | None:
    """Status from the subject prefix before ':', or from a subject that tells a cancellation."""
    if subj.strip().lower().startswith((_ORDER_CANCELLED, _ITEMS_CANCELLED)):
        return ParcelStatus.CANCELLED
    if is_unavailable_cancellation(subj):
        return ParcelStatus.CANCELLED
    if ":" not in subj:
        return None
    return _PREFIXES.get(subj.split(":", 1)[0].strip().lower())


def is_unavailable_cancellation(subj: str) -> bool:
    """Is this the mail about an item Amazon could not get and cancelled (#77)?"""
    return _UNAVAILABLE_CANCELLED.match(subj.strip()) is not None


def stage_status(text: str) -> ParcelStatus | None:
    """Status from the '[Abgeschlossen]' stage lines."""
    done = len(re.findall(r"^\[Abgeschlossen\]$", text, re.MULTILINE))
    if done:
        return _STAGES.get(done)
    if "Dein Paket wurde zugestellt" in text:
        return ParcelStatus.DELIVERED
    if _ON_THE_ROUTE.search(text):
        return ParcelStatus.OUT_FOR_DELIVERY
    return None


def _eta(text: str, sent: datetime) -> dict[str, date | datetime | None]:
    """The delivery day ``text`` names, as the eta fields of a MailUpdate ({} without one)."""
    if eta := _ETA.search(text):
        day = relative_day(eta.group("day"), sent)
        if not eta.group("h1") or not (
            times := window_at(day, eta.group("h1", "m1", "h2", "m2"))
        ):
            return {"eta_date": day}
        return {"eta_date": day, "eta_from": times[0], "eta_to": times[1]}
    for line in _ETA_DATES.finditer(text):
        if resolved := resolve_dates(line.group("rest"), sent.date()):
            return {"eta_date": resolved[0], "eta_latest": resolved[1]}
    return {}


def _plain_title(subj: str, below: str) -> str | None:
    """Name of an order in the plain layout: the line below its number the subject names.

    The subject names the item (often cut: "Beispiel-Maßband 5..."), the other mails of the
    order name the same one; it is taken without its quantity, so the name fits theirs
    (``title_key``). Only a line that begins like the subject is taken: a person's name or
    an address never names a parcel. None if the subject names no item of the list
    ("Zustellung heute: Ihr Amazon Paket wird zugestellt").
    """
    named = subj.split(":", 1)[1] if subject_status(subj) is not None else subj
    wanted = title_key(_QUANTITY.sub("", _PLAIN_MORE.sub("", named.strip())))
    if not wanted:
        return None
    for line in below.strip().splitlines()[:20]:
        line = _QUANTITY.sub("", line.strip())
        if line.startswith("---"):
            break
        # (the subject's start may be shorter than the key: "WAGO 2773...")
        if line and title_key(line).startswith(wanted):
            return line
    return None


def _amazon_url(link: str) -> SplitResult | None:
    """A link as an https link to amazon.de, None for any other link."""
    try:
        url = urlsplit(link.strip())
    except ValueError:
        return None
    if url.scheme != "https" or (url.hostname or "").lower() not in _LINK_HOSTS:
        return None
    return url


def _amazon_page(link: str) -> tuple[str, dict[str, str]] | None:
    """(path, parameters) of the page at amazon.de a link leads to, None for any other link.

    Only https links to amazon.de count; Amazon's redirect counts for the page it names,
    which must be such a link itself (no redirect inside a redirect).
    """
    url = _amazon_url(link)
    if url is None:
        return None
    params = dict(parse_qsl(url.query))
    if url.path == _REDIRECT_PATH:
        url = _amazon_url(params.get("U", ""))
        if url is None or url.path == _REDIRECT_PATH:
            return None
        params = dict(parse_qsl(url.query))
    return url.path, params


def _tracker_params(link: str) -> dict[str, str] | None:
    """The parameters of a link to Amazon's tracking page, None for any other link."""
    page = _amazon_page(link)
    if page is None:
        return None
    path, params = page
    return params if path == _TRACKER_PATH or path.startswith(f"{_TRACKER_PATH}/") else None


def _shipments(msg: EmailMessage) -> dict[str, str]:
    """Amazon's shipment id per order number, as the mail's links name them.

    Read from the links to the tracking page only (never followed); an order and an id
    count only as a whole. The first id of an order counts.
    """
    found: dict[str, str] = {}
    for part in msg.walk():
        if part.get_content_type() not in ("text/plain", "text/html"):
            continue
        for link in part_links(part):
            params = _tracker_params(link)
            if params is None:
                continue
            order, shipment = params.get("orderId", ""), params.get("shipmentId", "")
            if _ORDER_ID.fullmatch(order) and _SHIPMENT_ID.fullmatch(shipment):
                found.setdefault(order, shipment)
    return found


def _seller_name(line: str) -> str | None:
    """The name a "Verkauf durch …" line gives, None for Amazon itself or a line too long
    to be a seller's name (``_SELLER_MAX``).

    Without Amazon's note behind a comma and the stars some sellers put in front.
    """
    name = _NOT_A_NAME.sub("", line.split(",", 1)[0]).strip()
    return None if not name or len(name) > _SELLER_MAX or _AMAZON.search(name) else name


def _mention_seller(text: str, start: int, end: int) -> tuple[int, str | None]:
    """(items, seller) of one mention of an order: how many items are listed below its
    number (one "Menge: …" each) and the one seller of every one of them.

    The seller is None unless every item has a "Verkauf durch …" line and all of them name
    the same seller: an order or a box with items of two sellers, of a seller and Amazon,
    or with an item whose seller is not named, has none. Which of them sends which box is
    not told, and a carrier's mail must never go to a box with another seller's item. It is
    kept only as a company with its legal form (``company_name``): the name a seller gives
    itself at Amazon may be a person's, or a shop we know.
    """
    items = len(_QUANTITY_LINE.findall(text, start, end))
    lines = [m.group("name") for m in _SELLER.finditer(text, start, end)]
    names = {_seller_name(line) for line in lines}
    if not items or len(lines) != items or len(names) != 1:
        return items, None
    name = names.pop()
    company = company_name(name) if name else None
    return items, company if company and LEGAL_FORM.search(company) else None


def _sellers(text: str, numbers: list[str], whole_order: bool) -> list[str | None]:
    """The seller of each mention of an order in ``numbers`` (``_mention_seller`` of what
    the HTML part, else the text part, lists below its number: ``text``, see ``_ItemText``).

    Each mention takes the seller of its own items if both parts name the same orders in
    the same order. Otherwise, and in a mail about the whole order (``whole_order``: the
    order's mail, which names an order once per day, all of it one entry), a mention takes a
    seller only if every mention of its order that lists items names that same one.
    """
    mentions = list(_ORDER.finditer(text))
    found: list[tuple[str, int, str | None]] = []
    for index, match in enumerate(mentions):
        end = mentions[index + 1].start() if index + 1 < len(mentions) else len(text)
        found.append((match.group(2), *_mention_seller(text, match.end(), end)))
    if not whole_order and [number for number, _, _ in found] == numbers:
        return [seller for _, _, seller in found]
    by_order: dict[str, set[str | None]] = {}
    for number, items, seller in found:
        if items:  # (a mention without items, as in the head of the plain layout, tells nothing)
            by_order.setdefault(number, set()).add(seller)
    return [
        next(iter(sellers)) if len(sellers := by_order.get(number, {None})) == 1 else None
        for number in numbers
    ]


def _product_asin(link: str) -> str | None:
    """The article number a link to an item's page names, None for any other link
    (``_amazon_page``)."""
    page = _amazon_page(link)
    found = _PRODUCT_PATH.fullmatch(page[0]) if page else None
    return found.group("asin") if found else None


class _ItemText(HtmlText):
    """The visible text of Amazon's HTML part, with a line of its own for each link to an
    item's page (``_MARK`` and the item's article number), for the alt text of the picture
    in it (``_TITLE_MARK`` and the item's full name) and, behind it, for the link's own text
    (``_LINK_MARK``: the name as Amazon cuts it). Read once per mail, for the sellers and
    the items (no other line begins with "Verkauf durch", "Menge:" or an order's number)."""

    def __init__(self) -> None:
        super().__init__()
        self._link: list[str] | None = None  # (the text of the item's link read so far)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        super().handle_starttag(tag, attrs)
        values = dict(attrs)
        if tag == "a":
            asin = _product_asin(values.get("href") or "")
            self._link = [] if asin else None
            if asin:
                self.parts.append(f"\n{_MARK}{asin}\n")
        elif tag == "img" and self._link is not None:
            if alt := " ".join((values.get("alt") or "").split()):
                self.parts.append(f"\n{_TITLE_MARK}{alt}\n")

    def handle_endtag(self, tag: str) -> None:
        super().handle_endtag(tag)
        if tag == "a" and self._link is not None:
            if text := " ".join("".join(self._link).split()):
                self.parts.append(f"\n{_LINK_MARK}{text}\n")
            self._link = None

    def handle_data(self, data: str) -> None:
        super().handle_data(data)
        if self._link is not None:
            self._link.append(data)


def _listed(lines: list[str], quantity_line: re.Pattern[str] = _QUANTITY_LINE) -> list[OrderItem]:
    """The items listed on these lines (below an order's number), none of quantity 0.

    An item ends at its quantity (``quantity_line``: "Menge: 2", in a refund "Anzahl: 2");
    one of more than four digits is none (and
    ``int`` refuses very long ones). Its article number is the one of the link to its page
    above (its picture and its name both link there), only as an ASIN. Its title is
    ``_title``'s; in a mail without HTML part it has neither.
    """
    found: list[OrderItem] = []
    asin = full = cut = None
    for line in lines:
        if line.startswith(_MARK):
            linked = line[len(_MARK) :] if _ASIN.fullmatch(line, len(_MARK)) else None
            if linked != asin:  # (not the same item's second link)
                asin, full, cut = linked, None, None
        elif line.startswith(_TITLE_MARK):
            full = full or line[len(_TITLE_MARK) :]
        elif line.startswith(_LINK_MARK):
            if (text := line[len(_LINK_MARK) :]).casefold() not in _NOT_A_TITLE:
                cut = cut or text
        elif quantity := quantity_line.fullmatch(line):
            if len(digits := quantity.group("n")) <= 4 and (count := int(digits)):
                found.append(OrderItem(asin, count, _title(full, cut)))
            asin = full = cut = None
    return found


def _title(full: str | None, cut: str | None) -> str | None:
    """An item's title from the alt text of its picture (``full``) and the text of its
    name's link (``cut``, which Amazon cuts short: "Beispiel-Maßband 5 m mi...").

    The link's text names the item; the alt text is its name in full only if it begins the
    same (``title_key``), as in every mail seen: an alt text of another kind ("Produktbild",
    an offer, a logo) never names an item. Without the link's text there is none, whatever
    the picture says. A button's text is no item's name (``_NOT_A_TITLE``).
    """
    if cut is None:
        return None
    if full is not None and (key := title_key(cut)) and title_key(full).startswith(key):
        return shorten(full)
    return shorten(cut)


def _items(text: str, numbers: list[str], whole_order: bool) -> list[tuple[OrderItem, ...]]:
    """The items of each mention of an order in ``numbers`` (``_listed``): what the HTML
    part, else the text part, lists below its number (``text``, see ``_ItemText``), at most
    MAX_ORDER_ITEMS.

    Each mention takes its own items if both parts name the same orders in the same order.
    Otherwise, and in a mail about the whole order (``whole_order``: the order's mail, which
    names an order once per day, all of it one entry), a mention takes the items of every
    mention of its order. But never in a mail about boxes that names the order more than
    once: which box is which is not told, so none of them takes items.
    """
    mentions = list(_ORDER.finditer(text))
    found: list[tuple[str, list[OrderItem]]] = []
    for index, match in enumerate(mentions):
        end = mentions[index + 1].start() if index + 1 < len(mentions) else len(text)
        found.append((match.group(2), _listed(text[match.end() : end].splitlines())))
    if not whole_order and [number for number, _ in found] == numbers:
        return [tuple(items[:MAX_ORDER_ITEMS]) for _, items in found]
    by_order: dict[str, list[OrderItem]] = {}
    for number, items in found:
        by_order.setdefault(number, []).extend(items)
    return [
        tuple(by_order.get(number, [])[:MAX_ORDER_ITEMS])
        if whole_order or numbers.count(number) == 1
        else ()
        for number in numbers
    ]


def _place(text: str) -> str | None:
    """A pickup point's name and street: without the shop's id, postcode and town."""
    place = _PLACE_END.sub("", text.strip()).strip(" ,;-")
    if re.fullmatch(_DAY_TEXT, place):
        return None  # only a day: no place
    if not place or "@" in place or not re.search(r"[^\W\d_]{2}", place):
        return None
    return shorten(place)


def _pickup_item(text: str, start: int, end: int) -> str | None:
    """The first item of the order: a listed one ("* …"), else the line above its quantity
    ("Menge: 1"). Never the price, which stands below the quantity."""
    if item := _ITEM.search(text, start, end):
        return item.group("title") or item.group("listed")
    if quantity := _QUANTITY_LINE.search(text, start, end):
        above = text[start : quantity.start()].strip().splitlines()
        line = above[-1].strip() if above else ""
        if line and not line.startswith(("Paket nachverfolgen", "http")):
            return line
    return None


def parse_amazon_pickup(msg: EmailMessage) -> list[MailUpdate]:
    """"Paket zur Abholung bereit: <place> <day>": the order waits at a pickup point.

    The place is taken from the line below "Abholung am …" (else from the subject): its
    name and street, without the shop's id, the postcode and the town. Nothing else of
    the mail's text becomes the place, so a greeting with a name never does. The day is
    the last day for the pickup; a day that is not after the mail's own only tells when
    the parcel got there and is no last day. Its year is found like every Amazon day.
    """
    subj = subject(msg)
    text = body_text(msg)
    sent = sent_at(msg)
    orders = list(_ORDER.finditer(text))
    if not orders:
        return []
    named = subj.split(":", 1)[1].strip() if ":" in subj else ""
    subject_day = _SUBJECT_DAY.search(named)
    if subject_day:
        named = named[: subject_day.start()]
    line = _PICKUP_DAY.search(text)
    in_subject = _place(named)
    below = line.group("place") if line else ""
    in_body = None if below.startswith(("Bestellnr", "Bestellung")) else _place(below)
    # (the line below the day counts if the subject names no place, or the same one)
    place = in_subject
    if in_body and (
        in_subject is None
        or in_body.startswith(in_subject.rstrip("…"))
        or in_subject.startswith(in_body)
    ):
        place = in_body
    day = line.group("day") if line else subject_day.group("day") if subject_day else None
    until = None
    if day and (resolved := resolve_dates(day, sent.date())):
        until = resolved[0] if resolved[0] > sent.date() else None
    updates = []
    for index, match in enumerate(orders):
        end = orders[index + 1].start() if index + 1 < len(orders) else len(text)
        item = _pickup_item(text, match.end(), end)
        updates.append(
            MailUpdate(
                number=order_number(match.group(2)),
                carrier="amazon",
                status=ParcelStatus.AWAITING_PICKUP,
                sent_at=sent,
                title=shorten(item) if item else None,
                pickup_point=place,
                pickup_until=until,
            )
        )
    return updates


def _listed_cancelled(listing: str, title: str) -> dict[str, tuple[OrderItem, ...]]:
    """The items a cancellation lists, per order (``_listed``): below the one mention of its
    number that lists any. The mail names the order in its head as well, with no item
    below it; if more than one mention lists items, the same ones may be listed twice, and
    the order would lose more than was cancelled: then none. None either unless they are
    as many as the title tells (its item, and "… und 2 weitere Artikel"): more would be
    another list below them (what is still to come), which is not cancelled."""
    more = MORE_ITEMS.search(title)
    count = 1 + (int(more.group(1)) if more else 0)
    mentions = list(_ORDER.finditer(listing))
    listed: dict[str, list[list[OrderItem]]] = {}
    for index, match in enumerate(mentions):
        end = mentions[index + 1].start() if index + 1 < len(mentions) else len(listing)
        if items := _listed(listing[match.end() : end].splitlines()):
            listed.setdefault(match.group(2), []).append(items)
    return {
        number: tuple(lists[0][:MAX_ORDER_ITEMS])
        for number, lists in listed.items()
        if len(lists) == 1 and len(lists[0]) == count
    }


def _cancellation(msg: EmailMessage, subj: str, text: str, sent: datetime) -> list[MailUpdate]:
    """A cancellation: one update per order, however often the mail names it.

    The mail about the whole order names no item (``title`` None). The mails about items
    name the first one they cancel, so only an order of that one item is closed (see
    ``apply._cancel_order``); without an item they tell nothing. They list the items they
    cancel as well, with article number and quantity where the HTML part names them below
    "Bestellnr." (``_listed_cancelled``): an order loses just those. A mail that
    names the order otherwise ("Bestell-Nr.") gives none: then the title tells the item.
    """
    numbers = dict.fromkeys(_CANCELLED_ORDER.findall(text))
    title = None
    if not subj.strip().lower().startswith(_ORDER_CANCELLED):
        count, named = _subject_items(_CANCELLED_SUBJECT, subj)
        title = named or subject_title(subj)
        if title is None and is_unavailable_cancellation(subj):
            listed = [shorten(m.group("title")) for m in _LISTED_ITEM.finditer(text)]
            title = _with_more(listed[0], len(listed) - 1) if listed else None
        if title is None and (item := _CANCELLED_ITEM.search(text)):
            title = _with_more(item.group("title"), max(count - 1, 0))
        if title is None:
            return []
    cancelled = {}
    if title:  # (only the mails about items need the HTML part)
        cancelled = _listed_cancelled(html_body_text(msg, _ItemText()) or text, title)
    return [
        MailUpdate(
            order_number(n),
            "amazon",
            ParcelStatus.CANCELLED,
            sent,
            title=title,
            items=cancelled.get(n, ()),
        )
        for n in numbers
    ]


def is_carrier_return(msg: EmailMessage) -> bool:
    """Does this mail (of ``RETURNS_SENDER``) tell that a carrier brings a box back to
    Amazon: the refund's subject and its sentence that the box could not be delivered.
    Any other mail of that sender (a return the user sent) is none."""
    return _RETURN_SUBJECT.match(subject(msg)) is not None and any(
        _RETURNED.search(text) for text in (body_text(msg), html_body_text(msg) or "")
    )


def parse_amazon_return(msg: EmailMessage) -> list[MailUpdate]:
    """"Erstattung veranlasst für …": the carrier brings a box back, Amazon refunds it. One
    update per order, a cancellation of what was refunded (``MailUpdate.returned``: the box
    that was shipped will not come, see ``apply._bring_back``).

    The items (article number and quantity, ``_listed``) are those below the one mention of
    the order that lists any, in the HTML part, else in the text part; the title is the
    first one's name, else the subject's (cut short as the subject cuts it: "…"). Nothing
    for an order that has neither a title nor an article number: what was refunded is not
    known, and the whole order must not go.
    """
    sent = sent_at(msg)
    for listing in (html_body_text(msg, _ItemText()), body_text(msg)):
        if mentions := list(_RETURN_ORDER.finditer(listing or "")):
            break
    else:
        return []
    listed: dict[str, list[list[OrderItem]]] = {}
    for index, match in enumerate(mentions):
        end = mentions[index + 1].start() if index + 1 < len(mentions) else len(listing)
        items = _listed(listing[match.end() : end].splitlines(), _RETURN_QUANTITY)
        listed.setdefault(match.group(1), []).append(items)
    named = _RETURN_SUBJECT.match(subject(msg))
    updates = []
    for number, lists in listed.items():
        found = [items for items in lists if items]
        items = tuple(found[0][:MAX_ORDER_ITEMS]) if len(found) == 1 else ()
        title = next((item.title for item in items if item.title), None)
        if title is None and named:
            raw = named.group("title").strip()
            cut = raw.endswith(("...", "…"))
            title = shorten(raw.rstrip(".… ") + ("…" if cut else ""))
        if title is None and not any(item.article_id for item in items):
            continue
        updates.append(
            MailUpdate(
                order_number(number),
                "amazon",
                ParcelStatus.CANCELLED,
                sent,
                title=title,
                status_text=RETURNED_TEXT,
                items=items,
                returned=True,
            )
        )
    return updates


def parse_amazon(msg: EmailMessage, read_otp: bool) -> list[MailUpdate]:
    """Parse a current-format Amazon mail; one update per order number."""
    subj = subject(msg)
    if subj.lower().startswith(f"{_PICKUP}:"):
        return parse_amazon_pickup(msg)
    text = body_text(msg)
    sent = sent_at(msg)
    status = subject_status(subj) or stage_status(text)
    if status is ParcelStatus.CANCELLED:
        return _cancellation(msg, subj, text, sent)
    # In the plain layout an order named again is the same one (in the head and again above
    # the items): its last mention counts. In the usual layout a number that comes again is
    # a further shipment with its own day and items.
    mentions = list(_ORDER.finditer(text))
    last = {match.group(2): match for match in mentions if match.group("plain")}
    orders = [m for m in mentions if not m.group("plain") or last[m.group(2)] is m]
    if status is None or not orders:
        return []

    attempt = subj.strip().lower().startswith(_ATTEMPTS)
    news = subj.strip().lower().startswith(_DELAYS)
    delay = news and bool(_DELAYED.search(text))
    eta = _eta(text, sent)
    if not eta and status is ParcelStatus.OUT_FOR_DELIVERY and _ON_THE_ROUTE.search(text):
        eta = {"eta_date": sent.date()}  # (the plain mail names no day: it is today)
    if news and (later := _LATER.search(text)):
        if resolved := resolve_dates(later.group(1), sent.date()):
            eta = {"eta_date": resolved[0]}
    code = None
    if read_otp:
        # Since 11/2026 some mails name the code only in the HTML part (issue #81).
        otp = _OTP.search(text) or _OTP.search(html_body_text(msg))
        code = otp.group(1) if otp else None

    collected, item_collected = _subject_items(_COLLECTED_SUBJECT, subj)
    from_subject = (item_collected or subject_title(subj)) if len(orders) == 1 else None
    # An order the mail names as several shipments has several ids, and which link is
    # whose is not told: none of them gets one (the item tells them apart, as without).
    numbers = [match.group(2) for match in orders]
    # The order's mail names the items of each day under the number again: still one
    # order, named as the subject names it ("… und 3 weitere Artikel"), so that cancelling
    # one item does not close all of it (``apply._cancels_all``).
    if status is ParcelStatus.PRE_TRANSIT and len(set(numbers)) == 1 and len(numbers) > 1:
        whole = subject_title(subj)
        from_subject = whole if whole and names_more_items(whole) else None
    links = _shipments(msg)
    shipments = {o: s for o, s in links.items() if numbers.count(o) == 1}
    listing = html_body_text(msg, _ItemText()) or body_text(msg)
    sellers = _sellers(listing, numbers, whole_order=status is ParcelStatus.PRE_TRANSIT)
    contents = _items(listing, numbers, whole_order=status is ParcelStatus.PRE_TRANSIT)
    ends = [m.start() for m in orders[1:]] + [len(text)]
    # An order the body names is named like one the subject names: its first item and how
    # many more there are ("… und 2 weitere Artikel"), so that cancelling one item does not
    # close all of it (``apply._cancels_all``). In the order's mail an order named again
    # (one day each) is still the one order; in the others each mention is a box of its own.
    items: dict[str | int, int] = {}
    for index, match in enumerate(orders):
        key = match.group(2) if status is ParcelStatus.PRE_TRANSIT else index
        items[key] = items.get(key, 0) + len(_ITEM.findall(text, match.end(), ends[index]))
    updates = []
    above = 0
    for index, match in enumerate(orders):
        if len(orders) > 1:
            # Each order's day stands above its number; an order without one keeps the day
            # of the order before it (the first one: the first day of the mail).
            eta = _eta(text[above : match.start()], sent) or eta
            above = match.end()
        end = ends[index]
        item = _ITEM.search(text, match.end(), end)
        listed = item.group("title") or item.group("listed") if item else None
        if listed is None and match.group("plain"):
            # (the plain layout names the items on the lines below the number)
            listed = _plain_title(subj, text[match.end() : end])
        key = match.group(2) if status is ParcelStatus.PRE_TRANSIT else index
        more = max(items[key] - 1, 0)
        title = from_subject or (_with_more(listed, more) if listed else None)
        updates.append(
            MailUpdate(
                number=order_number(match.group(2)),
                carrier="amazon",
                status=status,
                sent_at=sent,
                title=title,
                delivered_at=sent if status is ParcelStatus.DELIVERED else None,
                delivery_code=code,
                postponed=attempt or delay,
                updates_box=news,
                collected=collected,
                status_text=ATTEMPT_TEXT if attempt else DELAY_TEXT if delay else None,
                shipment_id=shipments.get(match.group(2)),
                seller=sellers[index],
                items=contents[index],
                **eta,
            )
        )
    # Amazon packs the boxes of several orders into one: the mail about that box names one
    # order under "Bestellnr." and links the tracking page of another, with its id, and
    # lists the items of both. The order only the link names gets the same news with that
    # id, which finds its box (``apply._by_shipment``). No title: the subject names an item
    # of either order (the order of the text keeps it, as before: read before its own mails,
    # its entry is found by it). It came along (``MailUpdate.along``): one box, one push,
    # told by the order of the text. Only for a mail about one box, else it is not told
    # whose box it is.
    if len(orders) == 1:
        updates += [
            replace(
                updates[0],
                number=order_number(order),
                title=None,
                shipment_id=shipment,
                seller=None,  # (read from the items of the text's order, not from this one's)
                along=True,
                items=(),  # (the items listed are the box's, not this order's own)
            )
            for order, shipment in links.items()
            if order not in numbers
        ]
    return updates


def old_shipping_layout(msg: EmailMessage) -> bool:
    """Tell whether a mail is a shipping mail in the old layout (see SHIPPING_SENDER)."""
    text = body_text(msg)
    return bool(_LEGACY_ORDER.search(text) and _LEGACY_SHIPPED.search(text))


def _legacy_title(subj: str) -> str | None:
    quoted = re.search(r"\"(.+)\"", subj)  # greedy: keeps a 27" inside the title
    if not quoted:
        return None
    raw = quoted.group(1).strip()
    core = raw.rstrip(".…").strip()
    title = f"{core}…" if core != raw else core
    more = _LEGACY_MORE.search(subj)
    return _with_more(title, int(more.group(1)) if more else 0)


def parse_amazon_legacy(msg: EmailMessage, with_order: bool = False) -> list[MailUpdate]:
    """Old '… wurde versandt!' mails (carrier number inside).

    UPS/DHL numbers become their own parcel (as before); a Hermes number stays with the
    Amazon order as ``tracking_ref`` so the order is followed via Hermes. ``with_order``
    (the later mails in this layout: their order has its own "Bestellt" mail) keeps every
    carrier's number with the order, so no second parcel appears.
    """
    subj = subject(msg)
    text = body_text(msg)
    sent = sent_at(msg)
    title = _legacy_title(subj)
    eta_date = None
    if eta := _LEGACY_ETA.search(text):
        month = MONTHS.get(eta.group(2).lower())
        if month:
            eta_date = upcoming_date(int(eta.group(1)), month, sent.date())
    number_match = _LEGACY_NUMBER.search(text)
    raw_number = number_match.group(1) if number_match else None
    carrier = carrier_for(raw_number) if raw_number else None
    if raw_number and carrier is None and _LEGACY_HERMES.search(text):
        if _HERMES_14.fullmatch(raw_number):
            carrier = "hermes"
    order = _LEGACY_ORDER.search(text)
    tracking_ref = tracking_carrier = None
    if raw_number and carrier and order and (carrier == "hermes" or with_order):
        number, tracking_ref, tracking_carrier = order_number(order.group(1)), raw_number, carrier
        carrier = "amazon"
    elif raw_number and carrier:
        number = raw_number
    elif order:
        number, carrier = order_number(order.group(1)), "amazon"
    else:
        return []
    return [
        MailUpdate(
            number=number,
            carrier=carrier,
            status=ParcelStatus.IN_TRANSIT,
            sent_at=sent,
            title=title,
            eta_date=eta_date,
            tracking_ref=tracking_ref,
            tracking_carrier=tracking_carrier,
        )
    ]
