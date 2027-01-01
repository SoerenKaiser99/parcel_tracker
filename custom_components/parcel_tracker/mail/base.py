"""Mail parsing primitives (no Home Assistant imports)."""

from __future__ import annotations

import html
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from email.message import EmailMessage
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from typing import Literal

from ..carriers.base import BERLIN
from ..models import MORE_ITEMS, OrderItem, ParcelStatus

TITLE_MAX = 60

MONTHS = {
    "januar": 1, "februar": 2, "märz": 3, "april": 4, "mai": 5, "juni": 6,
    "juli": 7, "august": 8, "september": 9, "oktober": 10, "november": 11, "dezember": 12,
}

# Invisible marks Amazon/DHL put into mails: combining grapheme joiner, zero-width
# chars, direction marks/embeddings (U+202B before the order number) and isolates
# (around the count in "und 3 weitere Artikel"), soft hyphen.
_INVISIBLE = re.compile("[͏​-‏‪-‮⁠﻿­\u2066-\u2069]")
_SPACES = re.compile("[ \t   ]+")
_FORWARD = re.compile(r"^(?:(?:wg|fwd?|aw|re)\s*:\s*)+", re.IGNORECASE)
# A forward (WG:/Fwd:/FW:), not a reply (AW:/Re:): only the first prefix counts.
_HAND_FORWARD = re.compile(r"^(?:wg|fwd?)\s*:", re.IGNORECASE)
_MORE = MORE_ITEMS  # ("… und 2 weitere Artikel", shown as "(+2)": ``models.name_parts``)
# Words a shop's mail about a postponed delivery brings (``MailUpdate.status_text``): nobody
# was met, it takes longer, or it could not be delivered for a reason not told (AliExpress
# "Lieferprobleme für Packstück …"). They tell one moment, see ``apply._POSTPONED_TEXTS``.
ATTEMPT_TEXT = "Zustellung versucht"
DELAY_TEXT = "Lieferung verspätet"
PROBLEM_TEXT = "Lieferprobleme"
# AliExpress's word for an order the seller is about to ship: still "Bestellt", nothing has
# left yet (see ``apply._never_shipped``).
READY_TEXT = "Versandbereit"
# Amazon's word for a box the carrier brings back (``MailUpdate.returned``): "Storniert"
# for good, no mail changes it any more (see ``apply._brought_back``).
RETURNED_TEXT = "Zurück an Amazon"


@dataclass
class MailUpdate:
    """One parcel fact taken from a mail."""

    # "AMZ"/"EBAY"/"ALI"/"EVT" + order digits for shop orders, else the tracking number; ""
    # for a shop's status mail that names no order (see ``apply._apply_orderless``)
    number: str
    # "amazon" | "ebay" | "aliexpress" | "eventim" | "dhl" | "dpd" | "gls" | "hermes" | "hes"
    # | "ups" | "post_at"
    carrier: str
    status: ParcelStatus | None
    sent_at: datetime  # Date header in Europe/Berlin
    title: str | None = None
    eta_date: date | None = None
    eta_latest: date | None = None
    eta_from: datetime | None = None
    eta_to: datetime | None = None
    delivered_at: datetime | None = None
    delivery_code: str | None = None
    # "amazon" | "ebay" | "aliexpress": carrier mail names the shop (for merging)
    shop: str | None = None
    shipping_carrier_hint: str | None = None  # shop mail names the carrier (display, merging)
    tracking_ref: str | None = None  # shop mail carries the carrier's number
    tracking_carrier: str | None = None
    # The carrier postponed the delivery: this mail may take the parcel back from "in
    # Zustellung" (never from delivered or ready for pickup).
    postponed: bool = False
    # The mail is news about a box on its way already (Amazon's "Lieferungsaktualisierung",
    # a new day): it never tells a further box of an order (``apply._new_box``).
    updates_box: bool = False
    # How many items the user took out of a pickup point (Amazon "Abgeholt: …"), 0 for any
    # other mail. The mail lists no items, so without a sure hint which box of the order it
    # was, none is closed (``apply._collected_box``, ``apply._collected_elsewhere``).
    collected: int = 0
    # The mail's own words for the status, shown and written to the history instead of
    # the usual text of the status ("Zustellung versucht").
    status_text: str | None = None
    # The shop confirms the delivery days afterwards (AliExpress "Lieferung bestätigt"). An
    # order that is delivered for real keeps its time of delivery and its history. Any
    # other order is closed on the shop's word alone, like one without a delivery mail
    # (``Parcel.assumed_delivered``): nobody saw it arrive, so nothing is pushed and it
    # never counts as delivered today. See ``apply._confirm``.
    confirmation: bool = False
    # Where a parcel that is ready for pickup waits and the last day it may be picked up,
    # as a shop's mail names them (Amazon "Paket zur Abholung bereit"): the place's own
    # name and street, never a person, a postcode or the shop's internal id.
    pickup_point: str | None = None
    pickup_until: date | None = None
    # Amazon's own id of a shipment, from the link to its tracking page ("shipmentId"): each
    # mail from "Versendet" on names it, the same in every mail about that box.
    shipment_id: str | None = None
    # The order came along in a box the mail is about another order of (Amazon names one
    # order in the text and links the tracking page of another): it takes the news, but
    # makes no entry of its own (``apply._apply_order``). The box is told by the order the
    # mail names, if that one's change is news; else by this one (the coordinator's
    # ``_handle_mail``).
    along: bool = False
    # The marketplace seller an Amazon mail names for the items of this order or box
    # ("Verkauf durch …"), only if it sells every one of them (never Amazon itself), and only
    # as a company with its legal form (``company_name``: never a person's name). A seller
    # that sends the box itself is the company its carrier's mail names (see
    # ``apply._brand_candidate``).
    seller: str | None = None
    # The items a shop's mail lists for this order or box, each with its article number and
    # quantity (see ``models.OrderItem``); the order's mail names all of the order's. Empty
    # if the mail lists none (so far only Amazon's mails are read).
    items: tuple[OrderItem, ...] = ()
    # Import duty the recipient pays at delivery, as DHL's mail of the day names it ("Die
    # Einfuhrabgaben i.H.v. 12,34€ … sind bei Zustellung … in bar zu bezahlen"). Only the
    # amount, its currency and whether cash is asked for, never the rest of the sentence.
    customs_amount: float | None = None
    customs_currency: str | None = None
    customs_cash: bool = False
    # The mail is the receipt of a handover: the parcel was sent by the user, it does not
    # come to them. One-way: no update takes the flag back (see ``apply._forward``).
    outgoing: bool = False
    # The carrier brings the box back to the shop, which refunds it (Amazon "Erstattung
    # veranlasst für …"): with ``status`` CANCELLED, the box that was shipped will not come
    # (``apply._bring_back``). Any other cancellation closes only what has not left yet.
    returned: bool = False


@dataclass
class MailResult:
    """Outcome of parsing one mail."""

    updates: list[MailUpdate] = field(default_factory=list)
    ignored: bool = False  # sender on the ignore list: no folder move, no counting
    amazon: bool = False  # came from an Amazon shipping sender (for the unrecognised counter)


_NUMBERS = (
    ("dhl", re.compile(r"\b(00340\d{15})\b")),
    ("dhl", re.compile(r"\b(JJD\d{12,24})\b")),
    ("ups", re.compile(r"\b(1Z[0-9A-Z]{16})\b")),
    ("hermes", re.compile(r"\b(H\d{19})\b")),
)
_DPD = re.compile(r"\b(\d{14})\b")
# 14 digits are ambiguous (order numbers, phone numbers): outside DPD's own mails
# only a number right after a parcel-number label counts.
_DPD_LABELLED = re.compile(
    r"(?:Paketnummer|Sendungsnummer|Paket-Nr\.?|Paketscheinnummer|Sendungs-Nr\.?)"
    r"\s*:?\s*(\d{14})\b",
    re.IGNORECASE,
)
# Shopify's shipping mail (issue #92): "dpd Trackingnummer: <14 digits>". The label starts
# a word, and a return's label ("Retouren-Trackingnummer") does not count (``_SSCC_RETURN``).
_DPD_TRACKING_LABELLED = re.compile(
    r"(?<!\w)(?:Tracking-?nummer|Trackingnr\.?|Tracking\s+number)\s*:?\s*(\d{14})(?!\d)",
    re.IGNORECASE,
)
DPD_DOMAINS = ("dpd.de", "service.dpd.de")
# DHL eCommerce (shipments from the Netherlands) and other DHL shipments carry a GS1 SSCC: "00"
# and 18 digits whose last one is a check digit. 20 digits say nothing on their own (DHL's own
# "00340…" is found anywhere, see ``_NUMBERS``): only right behind a label for a tracking
# number, and only with a check digit that fits.
# The label starts a word ("DHL-Trackingnummer" is one, "Rücksendungsnummer" is not), and a
# return's label ("Retouren-Trackingnummer", "Retoure Sendungsnummer", "Rück-Sendungsnr.")
# names a parcel that goes back, not one that comes (``_SSCC_RETURN``).
_SSCC_LABELLED = re.compile(
    r"(?<!\w)"
    r"(?:Sendungsnummer|Sendungsnr\.|Tracking-?nummer|Shipment\s+number|Tracking\s+number)"
    r"\s*:?\s*(00\d{18})(?!\d)",
    re.IGNORECASE,
)
_SSCC_RETURN = re.compile(
    r"(?:rück\w*|retoure\w*|return\w*)(?:\s+label)?[\s:–-]*$", re.IGNORECASE
)

DpdMode = Literal["labelled", "any"] | None


def carrier_for(number: str) -> str | None:
    """Carrier of a number that is unambiguous on its own (DPD needs context)."""
    for carrier, pattern in _NUMBERS:
        if pattern.fullmatch(number):
            return carrier
    return None


def sscc_valid(number: str) -> bool:
    """A GS1 SSCC as carriers print it: "00", 18 digits, the last a fitting check digit (mod 10,
    the digits weighted 3, 1, 3, … from the right)."""
    if len(number) != 20 or not number.isascii() or not number.isdigit():
        return False
    if not number.startswith("00"):
        return False
    total = sum(
        int(digit) * (3 if index % 2 == 0 else 1)
        for index, digit in enumerate(reversed(number[:-1]))
    )
    return (10 - total % 10) % 10 == int(number[-1])


def find_numbers(text: str, dpd: DpdMode = None) -> list[tuple[str, str]]:
    """Safe tracking numbers in ``text`` as (carrier, number), first occurrence first.

    ``dpd``: None = no DPD numbers, "labelled" = only 14 digits after a parcel-number
    label, "any" = every 14-digit number (mails from DPD itself). An SSCC ("00" and 18
    digits) counts for DHL only behind its label and with a valid check digit.
    """
    found: list[tuple[int, str, str]] = []
    for carrier, pattern in _NUMBERS:
        found += [(m.start(), carrier, m.group(1)) for m in pattern.finditer(text)]
    found += [
        (m.start(1), "dhl", m.group(1))
        for m in _SSCC_LABELLED.finditer(text)
        if sscc_valid(m.group(1))
        and not _SSCC_RETURN.search(text, max(m.start() - 30, 0), m.start())
    ]
    if dpd is not None:
        pattern = _DPD if dpd == "any" else _DPD_LABELLED
        found += [(m.start(1), "dpd", m.group(1)) for m in pattern.finditer(text)]
        if dpd == "labelled":
            found += [
                (m.start(1), "dpd", m.group(1))
                for m in _DPD_TRACKING_LABELLED.finditer(text)
                if not _SSCC_RETURN.search(text, max(m.start() - 30, 0), m.start())
            ]
    result: list[tuple[str, str]] = []
    for _, carrier, number in sorted(found):
        if all(number != known for _, known in result):
            result.append((carrier, number))
    return result


def clean(text: str) -> str:
    """Drop invisible marks, fold exotic spaces, strip every line."""
    text = _INVISIBLE.sub("", text)
    return "\n".join(_SPACES.sub(" ", line).strip() for line in text.splitlines())


_BLOCK_TAGS = frozenset({"br", "p", "div", "tr", "li", "h1", "h2", "h3", "h4", "table", "td", "th"})
_SKIP_TAGS = frozenset({"style", "script", "head", "title"})


class HtmlText(HTMLParser):
    """Collects visible text; block elements become line breaks.

    A parser may add lines of its own to ``parts`` (see ``amazon._ItemText``).
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in _SKIP_TAGS:
            self._skip += 1
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS:
            self._skip = max(self._skip - 1, 0)
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


def html_text(markup: str, parser: HtmlText | None = None) -> str:
    """Visible text of an HTML body: one line per block, cleaned, no empty lines.

    ``parser``: a fresh ``HtmlText`` of one's own that adds lines (default: the plain one).
    """
    parser = parser or HtmlText()
    parser.feed(markup)
    parser.close()
    return "\n".join(line for line in clean("".join(parser.parts)).splitlines() if line)


def _content(part: EmailMessage) -> str:
    try:
        return part.get_content()
    except (LookupError, ValueError):
        return (part.get_payload(decode=True) or b"").decode("utf-8", "replace")


_PLAIN_LINK = re.compile(r"https?://[^\s<>\"'\[\]()]+")


class _Hrefs(HTMLParser):
    """The targets of the links (``<a href>``) of an HTML text."""

    def __init__(self) -> None:
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.found += [value for name, value in attrs if name == "href" and value]


def part_links(part: EmailMessage) -> list[str]:
    """The links of one text part: ``href`` of an HTML part, the addresses in a text."""
    content = _content(part)
    if part.get_content_type() == "text/plain":
        return _PLAIN_LINK.findall(content)
    parser = _Hrefs()
    try:
        parser.feed(content)
        parser.close()
    except (AssertionError, ValueError):  # broken markup: what was read so far
        pass
    return parser.found


# How much of a link's own text is kept: enough for "Rücksendung verfolgen", and a link that
# is never closed (or a page of nested ones) cannot drag the rest of the text along.
LINK_TEXT_MAX = 200


_COMMENT_HREF = re.compile(r"""\bhref\s*=\s*["']([^"']+)["']""", re.IGNORECASE)


class _LinkPositions(HTMLParser):
    """The visible text of an HTML part and its links (``<a href>``), each as (link, where it
    starts in the text, where it ends)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, int, int]] = []
        self._chunks: list[str] = []
        self._length = 0
        self._open: list[tuple[str | None, int]] = []
        self._skip = 0

    @property
    def text(self) -> str:
        return "".join(self._chunks)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIP_TAGS:
            self._skip += 1
        elif tag == "a":
            href = next((value for name, value in attrs if name == "href" and value), None)
            self._open.append((href, self._length))

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS:
            self._skip = max(self._skip - 1, 0)
        elif tag == "a" and self._open:
            self._add(*self._open.pop())

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self._chunks.append(f" {data}")
            self._length += len(data) + 1

    def handle_comment(self, data: str) -> None:
        # Outlook's own button (``<!--[if mso]><v:roundrect href="…">``): some shops (Thalia)
        # write the tracking link only there and send the visible button through a redirect.
        if data.lstrip().lower().startswith("[if"):
            for href in _COMMENT_HREF.findall(data):
                self._add(html.unescape(href), self._length)

    def _add(self, href: str | None, start: int) -> None:
        if href:
            self.links.append((href.strip(), start, min(self._length, start + LINK_TEXT_MAX)))

    def close(self) -> None:
        super().close()
        while self._open:  # a link left open ends with the text
            self._add(*self._open.pop())


def link_positions(msg: EmailMessage) -> list[tuple[str, list[tuple[str, int, str]]]]:
    """Per text part: its visible text and its links as (link, position, own text), in order.

    The own text is cut to ``LINK_TEXT_MAX``. A link in a text/plain part has no own text
    and loses a sentence mark it ends with ("…?piececode=1234.").
    """
    found: list[tuple[str, list[tuple[str, int, str]]]] = []
    for part in msg.walk():
        kind = part.get_content_type()
        if kind == "text/plain":
            content = _content(part)
            links = [
                (m.group(0).rstrip(".,;:!?"), m.start(), "")
                for m in _PLAIN_LINK.finditer(content)
            ]
            found.append((content, links))
        elif kind == "text/html":
            parser = _LinkPositions()
            try:
                parser.feed(_content(part))
                parser.close()
            except (AssertionError, ValueError):  # broken markup: what was read so far
                pass
            text = parser.text
            found.append((text, [(href, a, text[a:b]) for href, a, b in parser.links]))
    return found


def body_text(msg: EmailMessage) -> str:
    """Cleaned text/plain body, else the text of the HTML body ('' if there is neither)."""
    part = msg.get_body(preferencelist=("plain",))
    if part is not None:
        return clean(_content(part))
    return html_body_text(msg)


def html_body_text(msg: EmailMessage, parser: HtmlText | None = None) -> str:
    """The text of the HTML body ('' if there is none); ``parser`` as for ``html_text``."""
    part = msg.get_body(preferencelist=("html",))
    return html_text(_content(part), parser) if part is not None else ""


_CARRIER_WORDS = (
    ("hermes", "hermes"),
    ("dhl", "dhl"),
    ("deutsche post", "dhl"),
    ("österreichische post", "post_at"),
    ("dpd", "dpd"),
    ("gls", "gls"),
    ("ups", "ups"),
)


def carrier_key(text: str) -> str | None:
    """Our carrier key for a carrier name in a mail ('Hermes Germany' -> 'hermes')."""
    lower = text.lower()
    for word, key in _CARRIER_WORDS:
        if re.search(rf"\b{word}\b", lower):
            return key
    return None


def shop_of(text: str) -> str | None:
    """'amazon' / 'ebay' / 'aliexpress' when a shop we track orders for is named in ``text``."""
    lower = text.lower()
    if "amazon" in lower:
        return "amazon"
    if "ebay" in lower:
        return "ebay"
    if "aliexpress" in lower:
        return "aliexpress"
    return None


# Well-known shops besides Amazon/eBay, only as the whole name (optionally with a legal
# form or domain): "Otto" alone is a shop, "Otto Beispiel" is a person.
_KNOWN_SHOP = re.compile(
    r"(?:otto|zalando|about you|media ?markt|saturn|ikea|lidl|tchibo|bonprix|thomann"
    r"|notebooksbilliger|alternate|cyberport|(?:digitec\s+)?galaxus|decathlon|conrad|kaufland|shein|temu"
    r"|aliexpress)(?:\.(?:de|com))?(?:\s+(?:gmbh|ag|se|kg|sarl|&|co\b|versand|online|shop"
    r"|deutschland|germany|electronic)\b.*)?",
    re.IGNORECASE,
)


def known_shop(text: str) -> bool:
    """True if ``text`` names a shop or company we know (never a private person)."""
    text = text.strip()
    return shop_of(text) is not None or _KNOWN_SHOP.fullmatch(text) is not None


# A company, never a private sender: only such a name may become the parcel's name.
LEGAL_FORM = re.compile(
    r"(?<![\w.])(?:GmbH|GMBH|AG|AB(?=\s*$)|KG|UG|SE|OHG|GbR|Ltd\.?|e\.\s?K\.|B\.\s?V\.|SARL"
    r"|S\.\s?[aà]\.?\s?r\.\s?[lL]\.)(?!\w)"
)
# "GmbH & Co KG", "AG & Co. KGaA": still the legal form.
_FORM_TAIL = re.compile(r"\s*(?:&|\+|und|u\.)\s*Co\.?(?:\s*(?:KGaA|KG|OHG))?(?!\w)")
_KNOWN_SHOP_NAME = re.compile(
    r"(?:otto|zalando|about you|media ?markt|saturn|ikea|lidl|tchibo|bonprix|thomann"
    r"|notebooksbilliger|alternate|cyberport|(?:digitec\s+)?galaxus|decathlon|conrad|kaufland|shein|temu"
    r"|aliexpress)(?:\.(?:de|com))?(?:\s+(?:versand|online|shop|deutschland|germany"
    r"|electronic)\b)*",
    re.IGNORECASE,
)
_SHOP_WORD = re.compile(r"[^\s,;:()]*(?:amazon|ebay)[^\s,;:()]*", re.IGNORECASE)

# Carriers as they sign their mails ("DHL Paket", "myDPD", "UPS Quantum View") ...
_CARRIER_NAME = re.compile(
    r"(?<![^\W\d_])(?:(?:my)?(?:dhl|dpd|gls|hermes|ups)|fedex|tnt|deutsche\s+post"
    r"|österreichische\s+post|amazon\s+logistics)(?![^\W\d_])",
    re.IGNORECASE,
)
# ... and the words such a display name is made of besides the carrier.
_NOTICE_WORDS = frozenset(
    {
        "paket", "pakete", "paketankündigung", "paketankuendigung", "paketinfo",
        "paketbenachrichtigung", "sendung", "sendungen", "sendungsverfolgung",
        "sendungsinfo", "sendungsinformation", "sendungsbenachrichtigung", "versandinfo",
        "versandinformation", "versandbenachrichtigung", "zustellung", "zustell", "zustellupdate",
        "zustellbenachrichtigung", "zustellinformation", "update", "info", "information",
        "benachrichtigung", "service", "kundenservice", "team", "tracking", "real", "time",
        "quantum", "view", "express", "germany", "deutschland", "austria", "österreich",
        "de", "at", "noreply",
    }
)


def _display_words(text: str) -> tuple[bool, list[str]]:
    """(a carrier is named, the other words) of a display name; emoji and marks dropped."""
    rest, carriers = _CARRIER_NAME.subn(" ", text)
    return carriers > 0, re.findall(r"[^\W_]+", rest.lower())


def names_carrier(text: str) -> bool:
    """True if ``text`` names a carrier or is the title of a notification ("📦 DHL
    Paketankündigung", "Zustell-Update"): such a text is never taken as a parcel name."""
    carrier, words = _display_words(text)
    return carrier or (bool(words) and all(word in _NOTICE_WORDS for word in words))


def is_carrier_title(text: str) -> bool:
    """True if ``text`` is nothing but a carrier's display name or a notification title:
    no name a mail may give a parcel. A text with any other word ("DHL Schuhe",
    "Amazon-Sendung (DHL)") is a name.
    """
    carrier, words = _display_words(text)
    return (carrier or bool(words)) and all(word in _NOTICE_WORDS for word in words)


# What older versions stored as the name of a parcel: a carrier ...
_LEGACY_CARRIER = re.compile(
    r"(?<![^\W\d_])(?:(?:my)?(?:dhl|dpd|gls|hermes|ups)|deutsche\s+post)(?![^\W\d_])",
    re.IGNORECASE,
)
# ... together with the words of a notification, and nothing else.
_LEGACY_NOTICE = frozenset(
    {
        "paket", "pakete", "paketankündigung", "paketankuendigung", "paketinfo",
        "paketbenachrichtigung", "sendungsinfo", "sendungsinformation",
        "sendungsbenachrichtigung", "sendungsverfolgung", "versandinfo", "versandinformation",
        "versandbenachrichtigung", "zustellung", "zustell", "update", "zustellupdate",
        "zustellbenachrichtigung", "zustellinformation", "benachrichtigung", "tracking",
        "real", "time", "quantum", "view",
    }
)


def is_carrier_display(text: str) -> bool:
    """True if a stored name is a carrier's display name of an older version and may be
    replaced: a carrier and at least one notification word, nothing else but emoji and
    punctuation ("📦 DHL Paketankündigung", "DHL Zustell-Update", "DPD Versandinfo").

    Anything else may be a name somebody gave ("Hermes", "DHL Express", "Paket",
    "Österreich") and stays.
    """
    rest, carriers = _LEGACY_CARRIER.subn(" ", text)
    words = re.findall(r"[^\W_]+", rest.lower())
    return carriers > 0 and bool(words) and all(word in _LEGACY_NOTICE for word in words)


def is_company(text: str) -> bool:
    """The naming gate: a known shop or a name with a legal form (never a person)."""
    return known_shop(text) or LEGAL_FORM.search(text) is not None


def company_name(text: str) -> str | None:
    """The parcel name a sender line of a mail gives, None if it passes no naming gate.

    A name with a legal form ends at that form ("Beispiel Handels OHG (AT-B2C) Erika
    Musterfrau" -> "Beispiel Handels OHG"): what follows may be a contact person, and so may
    what stands in front of a comma ("Erika Musterfrau, Beispiel GmbH" -> "Beispiel GmbH"). A
    shop we know is taken alone ("Zalando Versand"); a word with "amazon" or "ebay" in it is
    just "Amazon" or "eBay", never a seller's handle. A name that names a carrier ("DHL Paket
    (Austria) GmbH") is no shop. Every name a parser takes from a mail goes through here.
    """
    text = " ".join(text.split())
    name = None
    if form := LEGAL_FORM.search(text):
        head = text[: form.start()]
        start = max(head.rfind(","), head.rfind(";")) + 1
        if not head[start:].strip(" ,;:-"):
            return None  # nothing in front of the form: where the name ends is unknown
        tail = _FORM_TAIL.match(text, form.end())
        name = text[start : (tail or form).end()].strip()
    elif (shop := _KNOWN_SHOP_NAME.match(text)) and _KNOWN_SHOP.fullmatch(text):
        name = shop.group(0)
    elif word := _SHOP_WORD.search(text):
        name = "Amazon" if "amazon" in word.group(0).lower() else "eBay"
    # "DHL Paket (Austria) GmbH c/o …" is the carrier's own company, not a shop.
    # (what stands behind a legal form is cut anyway: "… GmbH c/o DHL Lager" is fine)
    if not name or names_carrier(name if form else text):
        return None
    return shorten(name)


# Words too many companies carry in their name: a brand made only of them tells no order.
_NO_BRAND = frozenset(
    {
        "der", "die", "das", "the", "und", "and", "für", "von", "dein", "deine", "mein",
        "meine", "ihr", "ihre", "shop", "store", "online", "versand", "handel", "handels",
        "markt", "deutschland", "germany", "europe", "europa", "international", "global",
        "group", "gruppe", "service", "services", "logistik", "logistics", "express", "post",
        "paket", "pakete", "home", "haus", "best", "new", "neu", "top", "mini", "maxi", "auto",
        "bio", "baby", "sport", "sports", "black", "smart", "premium", "plus", "pro", "max",
        "super", "direkt", "direct", "original", "set", "trade", "trading", "vertrieb",
        "vertriebs", "company", "solutions",
        # (four letters make a brand too: the common ones of that length)
        "euro", "tech", "mode", "bike", "kids", "life", "nord", "west", "star", "team",
        "gold", "easy", "food", "tool", "mega", "info", "care", "line", "work", "farm",
    }
)


def _name_words(name: str) -> list[str]:
    """The words of a company's name in front of its legal form (all of them without one)."""
    form = LEGAL_FORM.search(name)
    return (name[: form.start()] if form else name).strip(" ,;:&+-").split()


def brand_of(title: str | None) -> str | None:
    """The brand in a company name a carrier mail gives: the name without its legal form
    ("Beispielmarke GmbH" -> "Beispielmarke"), its words joined by single spaces.

    None for anything that says too little to tell a shop order by: no company name, a shop
    we know (it sells other makers' articles), a single word of fewer than four letters, and
    a name without a word of its own ("Neu GmbH", "Smart Home GmbH"). A common word next to
    a word of its own stays part of the brand ("Beispielmarke Premium").
    """
    name = company_name(title) if title else None
    if not name or name.endswith("…") or known_shop(name):
        return None
    words = _name_words(name)
    brand = " ".join(words)
    if not brand or known_shop(brand):
        return None
    letters = [re.sub(r"[\W\d_]", "", word) for word in words]
    own = [word for word in letters if len(word) >= 3 and word.lower() not in _NO_BRAND]
    if not own or (len(words) == 1 and len(letters[0]) < 4):
        return None
    return brand


def is_seller(brand: str, seller: str) -> bool:
    """Is ``brand`` (``brand_of`` a carrier mail's company) the name of this seller?

    The seller's name as Amazon gives it, without its legal form (cut as ``brand_of`` cuts
    it), must be the brand word for word, in any case: "Beispielhandel e.K." and
    "BEISPIELHANDEL UG" are the seller of the brand "Beispielhandel", "Beispielhandel Nord
    GmbH" is another one.
    """
    words = _name_words(seller)
    return [w.casefold() for w in words] == [w.casefold() for w in brand.split()]


def _raw_subject(msg: EmailMessage) -> str:
    return clean(str(msg.get("Subject", ""))).replace("\n", " ").strip()


def subject(msg: EmailMessage) -> str:
    """Cleaned one-line subject without forward/reply prefixes."""
    return _FORWARD.sub("", _raw_subject(msg))


def is_forwarded(msg: EmailMessage) -> bool:
    """Subject starts with WG:/Fwd:/FW:/AW:/Re: (someone passed the mail on by hand)."""
    return _FORWARD.match(_raw_subject(msg)) is not None


def domain_of(address: str) -> str:
    """Domain part of an e-mail address ('' if there is none)."""
    return address.rpartition("@")[2] if "@" in address else ""


# Apple "Hide My Email" ("E-Mail-Adresse verbergen") passes a sender's mails on from
# "<local>_at_<domain, dots as underscores>_<id>_<id>@privaterelay.appleid.com"; behind
# iCloud+ "E-Mail-Adresse verbergen" the same shape comes from "@icloud.com" (#116).
RELAY_DOMAIN = "privaterelay.appleid.com"
ICLOUD_RELAY_DOMAIN = "icloud.com"
RELAY_DOMAINS = frozenset({RELAY_DOMAIN, ICLOUD_RELAY_DOMAIN})
_RELAY_AT = "_at_"
_RELAY_LABEL = re.compile(r"[a-z0-9-]+")
_RELAY_ID = re.compile(r"[a-z0-9]+")
# The senders ``unrelay`` gives back: only the package knows every parser's addresses and
# domains and names them here (see ``register_relay_senders``).
_relay_addresses: set[str] = set()
_relay_domains: set[str] = set()


def register_relay_senders(addresses: Iterable[str], domains: Iterable[str]) -> None:
    """Name the sender addresses and domains a relayed address may be mapped back to."""
    _relay_addresses.update(address.lower() for address in addresses)
    _relay_domains.update(domain.lower() for domain in domains)
    _relay_domains.update(domain_of(address) for address in _relay_addresses)


def _relay_domain(domain: str) -> bool:
    """A domain a relayed address may name: a registered one or a sub-domain of it."""
    while domain:
        if domain in _relay_domains:
            return True
        domain = domain.partition(".")[2]
    return False


def unrelay(address: str) -> str:
    """The original sender of an address of Apple's mail relay, else the address as it is.

    "noreply_at_dhl_de_<id>_<id>@privaterelay.appleid.com" -> "noreply@dhl.de", the same from
    "@icloud.com" (iCloud+). Strict: only those relay domains (no sub-domains), only the
    "_at_" shape with two id tokens behind the domain, and the
    domain must be one of the senders the parsers know (or a sub-domain of one). An
    underscore may be a dot of the original or part of its local part, so nothing is
    replaced blindly: the domain is checked against the known ones, and a local part is
    spelled the way the known address of that domain spells it ("no_reply" -> "no.reply").
    """
    local, _, domain = address.strip().lower().rpartition("@")
    if domain not in RELAY_DOMAINS:
        return address
    # ("_at_" may stand in the local part too: the last one that fits is the "@")
    for cut in reversed([found.start() for found in re.finditer(_RELAY_AT, local)]):
        name, tokens = local[:cut], local[cut + len(_RELAY_AT) :].split("_")
        if not name or len(tokens) < 4:
            continue
        *labels, first_id, second_id = tokens
        if not (_RELAY_ID.fullmatch(first_id) and _RELAY_ID.fullmatch(second_id)):
            continue
        if not all(_RELAY_LABEL.fullmatch(label) for label in labels):
            continue
        original = ".".join(labels)
        if not _relay_domain(original):
            continue
        for known in _relay_addresses:
            known_name, _, known_domain = known.rpartition("@")
            if known_domain == original and known_name.replace(".", "_") == name:
                return known
        return f"{name}@{original}"
    return address


def sender(msg: EmailMessage) -> tuple[str, str]:
    """(lower-case address, display name) of the From header.

    A mail Apple's relay passed on ("E-Mail-Adresse verbergen") counts as its original
    sender's (see ``unrelay``).
    """
    header = msg.get("From")
    addresses = getattr(header, "addresses", None)
    if not addresses:
        return "", ""
    return unrelay(addresses[0].addr_spec.lower()), addresses[0].display_name


def sent_at(msg: EmailMessage) -> datetime:
    """Date header as an aware datetime in Europe/Berlin; ValueError if missing."""
    raw = msg.get("Date")
    if raw is None:
        raise ValueError("mail has no Date header")
    value = getattr(raw, "datetime", None) or parsedate_to_datetime(str(raw))
    if value.tzinfo is None:
        value = value.replace(tzinfo=BERLIN)
    return value.astimezone(BERLIN)


def relative_day(word: str, ref: datetime) -> date:
    """'heute'/'morgen' relative to the mail's local date."""
    return ref.date() + timedelta(days=1 if word.lower() == "morgen" else 0)


def add_workdays(day: date, count: int) -> date:
    """The day ``count`` working days after ``day``.

    Working days are the days parcels are delivered on: Monday to Saturday. Public holidays
    are not known here and count like any other day.
    """
    while count > 0:
        day += timedelta(days=1)
        if day.weekday() != 6:
            count -= 1
    return day


def at(day: date, hour: int, minute: int) -> datetime:
    """Local Europe/Berlin time on a day."""
    return datetime.combine(day, time(hour, minute), tzinfo=BERLIN)


def window_at(day: date, parts: Iterable[str | None]) -> tuple[datetime, datetime] | None:
    """A delivery window on a day from the hour, minute, hour and minute a pattern read (a
    missing minute is 0), or None for an impossible time or a reversed window."""
    h1, m1, h2, m2 = (int(part or 0) for part in parts)
    if max(h1, h2) > 23 or max(m1, m2) > 59 or (h1, m1) >= (h2, m2):
        return None
    return at(day, h1, m1), at(day, h2, m2)


def upcoming_date(day: int, month: int | None, ref: date) -> date | None:
    """First date with this day (and month) not more than a week before ``ref``."""
    for offset in range(13):
        year, month0 = divmod(ref.month - 1 + offset, 12)
        year += ref.year
        if month is not None and month0 + 1 != month:
            continue
        try:
            candidate = date(year, month0 + 1, day)
        except ValueError:
            continue
        if candidate >= ref - timedelta(days=7):
            return candidate
    return None


def shorten(text: str, limit: int = TITLE_MAX) -> str:
    """Trim to ``limit`` characters, marking a cut with '…'."""
    text = text.strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def title_key(title: str) -> str:
    """Comparable start of an item title (subject and body titles differ in length)."""
    core = _MORE.sub("", title.replace("…", "").replace("...", ""))
    core = re.sub(r"\s+", " ", core.replace("‑", "-")).strip().lower()
    return core[:15]


def names_more_items(title: str) -> bool:
    """Does an order's title name further items ("… und 2 weitere Artikel")?"""
    return bool(_MORE.search(title))


_WEEKDAYS = {"mo": 0, "di": 1, "mi": 2, "do": 3, "fr": 4, "sa": 5, "so": 6}
_MONTHS_SHORT = {
    "jan": 1, "feb": 2, "mär": 3, "apr": 4, "mai": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "okt": 10, "nov": 11, "dez": 12,
}
_WEEKDAY = (
    r"(?:Montag|Dienstag|Mittwoch|Donnerstag|Freitag|Samstag|Sonntag|Mo|Di|Mi|Do|Fr|Sa|So)"
)
_MONTH = (
    r"(?:Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember"
    r"|Jan|Feb|Mär|Apr|Jun|Jul|Aug|Sep|Okt|Nov|Dez)"
)
_DAY_MONTH = re.compile(
    rf"(?:{_WEEKDAY}\.?,?\s*)?(?P<day>\d{{1,2}})\.\s*(?P<month>{_MONTH})\.?", re.IGNORECASE
)
_DAY_NAME = re.compile(rf"(?P<wd>{_WEEKDAY})\.?", re.IGNORECASE)
_RANGE_SPLIT = re.compile(r"\s*[–-]\s*")


def _on(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _dated(day: int, month: int, ref: date) -> date | None:
    """Day/month in the mail's year; more than 60 days before ``ref`` means next year."""
    try:
        found = date(ref.year, month, day)
        if found < ref - timedelta(days=60):
            found = date(ref.year + 1, month, day)
    except ValueError:
        return None
    return found


def resolve_dates(text: str, ref: date) -> tuple[date, date | None] | None:
    """(first, last) of a German date or range ('2. Oktober - 5. Oktober', 'Freitag').

    ``last`` is None for a single day. Weekday-only forms mean the next such day after ``ref``.
    """
    parts = _RANGE_SPLIT.split(text.strip())
    if len(parts) > 2:
        return None
    days: list[date] = []
    for part in parts:
        base = days[0] if days else ref
        if m := _DAY_MONTH.fullmatch(part):
            day, month = int(m.group("day")), _MONTHS_SHORT[m.group("month").lower()[:3]]
            if days:  # end of a range: same year as the start, or the one after
                found = _on(days[0].year, month, day)
                if found is not None and found < days[0]:
                    found = _on(days[0].year + 1, month, day)
            else:
                found = _dated(day, month, ref)
        elif m := _DAY_NAME.fullmatch(part):
            weekday = _WEEKDAYS[m.group("wd").lower()[:2]]
            shift = (weekday - base.weekday()) % 7
            found = base + timedelta(days=shift or (0 if days else 7))
        else:
            return None
        if found is None:
            return None
        days.append(found)
    if len(days) == 2 and days[1] != days[0]:
        return days[0], days[1]
    return days[0], None
