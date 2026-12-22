"""DHL, UPS and generic shipping mails (no Home Assistant imports)."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from urllib.parse import SplitResult, parse_qs, urlsplit

from ..carriers.base import BERLIN
from ..models import ParcelStatus
from .base import (
    DPD_DOMAINS,
    DpdMode,
    MailUpdate,
    at,
    body_text,
    company_name,
    domain_of,
    find_numbers,
    html_body_text,
    html_text,
    is_forwarded,
    link_positions,
    names_carrier,
    sender,
    sent_at,
    shop_of,
    shorten,
    subject,
    upcoming_date,
    window_at,
)
from .forward import MONTHS_ABBR

DHL_SENDER = "noreply@dhl.de"
DHL_DOMAIN = "dhl.de"  # every sender there (also paketankuendigung@dhl.de) is DHL
DHL_COM_DOMAIN = "dhl.com"  # DHL Express
DHL_EXPRESS_SENDER = "noreply.odd@dhl.com"
# DHL eCommerce: shipments from the Netherlands (shops there, also German brands' warehouses)
DHL_ECOMMERCE_DOMAIN = "dhlecommerce.nl"
DHL_ECOMMERCE_SENDER = "noreply@dhlecommerce.nl"
UPS_DOMAIN = "ups.com"
UPS_SENDER = "pkginfo@ups.com"
UPS_MC_SENDER = "mcinfo@ups.com"  # UPS My Choice (#37)
AMAZON_DHL_NAME = "Amazon-Sendung (DHL)"
# Shops and carriers we know: only the display name of such a sender is looked at as a
# parcel name, and only a shop's passes (``company_name``), never a carrier's.
KNOWN_SENDER_DOMAINS = frozenset(
    {"amazon.de", DHL_DOMAIN, DHL_ECOMMERCE_DOMAIN, UPS_DOMAIN, *DPD_DOMAINS}
)

# Read only in a mail for today. The layouts up to 2024-08 write "und" or "bis" and leave out
# "heute" ("Ihr Paket kommt zwischen 14:45 bis 16:15"), or break the line inside the window.
# "heute" or "kommt" in front keeps service hours ("Mo-Fr zwischen 08:00 und 18:00") out.
_DHL_WINDOW = re.compile(
    r"(?:heute|kommt)\s+zwischen\s+(\d{1,2}):(\d{2})\s*(?:[–-]|und|bis)\s*(\d{1,2}):(\d{2})"
)
# (the newer layout puts "**—" between "voraussichtlich" and "am" in its text part)
_DHL_DAY = re.compile(
    r"voraussichtlich[\s*_–—-]*am\s+\w+,\s+den\s+(\d{1,2})\.(?:(\d{1,2})\.)?"
)
# "Ihr neuer voraussichtlicher Zustelltag ist — Donnerstag, der 08.10. —" (the mail
# "DHL Sendungs-Update" after a delay)
_DHL_NEW_DAY = re.compile(
    r"neuer\s+voraussichtlicher\s+Zustelltag\s+ist[\s*_–—-]*\w+,\s+de[rn]\s+"
    r"(\d{1,2})\.(?:(\d{1,2})\.)?"
)
# International shipments carry a UPU S10 number: issued in Germany ("CQ…DE") or, for an
# import, in the sending country ("LE…BE", "LW…NL"; issue #34). DHL tracks them all. Read
# only in DHL's own mails: two letters, nine digits and a country say too little anywhere
# else (and "Automatisch" leaves the other countries' numbers to their posts). The check
# digit is not checked: DHL decides whether it knows the number.
_DHL_S10 = re.compile(r"(?<![A-Za-z0-9])([A-Z]{2}\d{9}[A-Z]{2})(?![A-Za-z0-9])")
# Some shipments carry a 12-digit number. 12 digits alone say nothing (eBay item numbers
# look like that): read only in DHL's own mails and only right behind its label, which may
# stand in the table cell or on the line before the number.
_DHL_SHORT = re.compile(r"\bSendungsnummer\s*:?\s*(\d{12})(?!\d)")
# An SSCC ("00" and 18 digits, DHL eCommerce): anywhere else only with a valid check digit
# (``find_numbers``), in DHL's own mails right behind its label whatever the check digit says,
# like the UPU S10 numbers: DHL decides whether it knows the number.
_DHL_SSCC = re.compile(r"\bSendungsnummer\s*:?\s*(00\d{18})(?!\d)")
# Parcels from Austria handed over by Österreichische Post: five letters and 16 digits
# ("JJATA…", issue #103). Some DHL mails show them only below "Ihre Sendungsnummer".
_DHL_AT = re.compile(r"\bSendungsnummer\s*:?\s*([A-Z]{5}\d{16})(?![A-Za-z0-9])")
# The text part of some mails is empty, or names the number only in a link (the text of the
# link is a placeholder nobody filled in). The HTML part shows the number on a line of its
# own below the button. Read there are only the forms seen there that the patterns above do
# not find: 12 digits, a UPU S10 number (found above already), five letters and 16
# digits ("JJATA…" from Austria), "JJD" with up to 24 digits, an SSCC ("00" and 18 digits).
# Anything else on that line (an invoice number, 15 digits) is no number of DHL's.
_DHL_SHOWN = re.compile(
    r"^(?:Sendungs(?:status|verlauf) einsehen|Ihre Sendung)\n"
    r"(\d{12}|[A-Z]{2}\d{9}[A-Z]{2}|[A-Z]{5}\d{16}|JJD\d{18,24}|00\d{18})$",
    re.MULTILINE,
)
# Import duty (issue #36): the mail of the day of delivery for a parcel from abroad has a box
# "Die Einfuhrabgaben i.H.v. 12,34€ (inkl. 7,50€ Auslagepauschale und darin enthaltener MWSt.)
# sind bei Zustellung, möglichst passend, in bar zu bezahlen." Only the first amount counts
# (what is due, the part in brackets is made up of fees); "in bar" is looked for in the
# 300 characters behind it. Every part is bounded, so a long line is read in linear time.
_DHL_CUSTOMS = re.compile(
    r"Einfuhrabgaben\s{1,5}i\.\s?H\.\s?v\.\s{0,5}"
    r"(?P<euro>\d{1,3}(?:\.\d{3}){0,2}|\d{1,7})(?:,(?P<cent>\d{1,2}))?\s{0,3}(?:€|EUR)",
    re.IGNORECASE,
)
_DHL_CASH = re.compile(r"\bin\s{1,3}bar\b", re.IGNORECASE)
# The receipt of a handover ("Digitaler Einlieferungsbeleg", "Einlieferungsbeleg: Ihr
# Versand an der Packstation") is about a parcel somebody sent, not one that comes: it
# always takes its own path (``_dhl_receipt``) and gives an outgoing parcel.
_DHL_RECEIPT = re.compile(r"\bEinlieferungsbeleg\b", re.IGNORECASE)
# "Sendungsnummer" or "Ihre Sendungsnummer": the number is looked for in the 80 characters
# from the label on (a colon, a line break or blanks may stand between).
_DHL_LABEL = re.compile(r"Sendungsnummer", re.IGNORECASE)
# "Abgabezeitpunkt\n03.11.2026 14:14 Uhr"
_DHL_HANDOVER = re.compile(
    r"Abgabezeitpunkt\s{0,40}:?\s{0,40}"
    r"(\d{1,2})\.(\d{1,2})\.(\d{4})\s{1,5}(\d{1,2}):(\d{2})\s{0,3}Uhr",
    re.IGNORECASE,
)
# DHL's newer layout leaves HTML table markup in its text/plain part.
_MARKUP = re.compile(r"<(?:table|tr|td|p|div|br|span)\b", re.IGNORECASE)
# "Ihre <Shop> Sendung ist unterwegs" / "… kommt heute …" / "… wurde zugestellt" / "… wird
# heute zugestellt" / "… liegt zur Abholung bereit"
_DHL_SHOP = re.compile(
    r"^Ihre\s+(?P<shop>\S.*?)\s+Sendung\s+"
    r"(?:ist\s+unterwegs|kommt\s+(?:heute|morgen)|wurde\b|wird\b|liegt\b)"
)
# The subject alone tells the status: the body of a delivery photo, Packstation or survey
# mail speaks of days and deliveries too.
# "wurde zugestellt", "wurde an den gewünschten Ablageort zugestellt"
_DHL_DELIVERED = re.compile(r"\bwurde\b(?:\s+\S+){0,6}?\s+zugestellt\b")
# "liegt am gewünschten Ablageort", "wurde am vereinbarten Ablageort hinterlegt", "liegt im
# Briefkasten", "liegt nebenan" (handed to a neighbour): delivered too, told without the word.
_DHL_DROPPED = re.compile(
    r"\bliegt\b(?:\s+\S+){0,3}?\s+ablageort\b|\bablageort\s+hinterlegt\b"
    r"|\bliegt\s+im\s+briefkasten\b|\bliegt\s+nebenan\b"
)
# ... but "an Packstation 123 zugestellt" waits for the recipient.
_DHL_PICKUP_PLACE = re.compile(r"packstation|filiale|paketshop|poststation|postfiliale")
# (also the reminder "liegt seit 2 Tagen in der Filiale")
_DHL_READY = re.compile(
    r"\bzur\s+abholung\s+bereit\b|\babholbereit\b|\bliegt\b(?:\s+\S+){0,4}?\s+in\s+"
    r"(?:der|ihrer|einer)\s+(?:packstation|filiale|paketshop|poststation|postfiliale)\b"
)
# Where a parcel ready for pickup waits: the block below "Adresse der Filiale:" (newer layout
# "Adresse" or "Adresse:") names the branch, its street and the postcode with the town, each
# on a line of its own. Taken are the branch and the street, only if the first line names a
# place of DHL's ("Postfiliale 999", "Filiale 999 (Postbank Filiale)", "Packstation 123"):
# so no recipient's address ever becomes the place. Postcode and town are left out.
_DHL_PICKUP_BLOCK = re.compile(
    r"^Adresse(?: der Filiale)?:?\n(?P<name>[^\n]{1,60})\n(?P<street>[^\n]{1,60})\n"
    r"(?:DE-)?\d{5}\s",
    re.MULTILINE,
)
_DHL_PICKUP_NAME = re.compile(
    r"(?:Post)?[Ff]iliale\s+\d+\b|Packstation\s+\d+\b|Poststation\b|Paketshop\b"
)
_DHL_STREET = re.compile(r"(?=.*[^\W\d_]{2}).*\d")
# "… wurde leider auf dem Transportweg beschädigt": the packaging; DHL packs it anew and
# delivers it. Still on its way, with a line of its own in the history.
_DHL_DAMAGED = re.compile(r"\btransportweg\s+beschädigt\b")
DAMAGED_TEXT = "Verpackung beschädigt"
# ("kommt früher als geplant": today, in the layouts up to 2024-08)
_DHL_TODAY = re.compile(
    r"\bkommt\s+(?:heute|früher\s+als\s+geplant)\b|\bwird\s+(?:heute|gleich)\b.*\bzugestellt\b"
)
# "wird gleich zugestellt": the courier is close. Still "in Zustellung", with a line of
# its own in the history.
_DHL_SOON = re.compile(r"\bwird\s+gleich\b.*\bzugestellt\b")
SOON_TEXT = "Wird gleich zugestellt"
# "— innerhalb der nächsten 15 Minuten —" (text part), "In den nächsten 15 Minuten" (HTML):
# the window from the mail on. Every such mail seen so far says 15; a number past two hours
# is no "gleich".
_DHL_SOON_MINUTES = re.compile(r"\bnächsten\s+(\d{1,3})\s+Minuten\b", re.IGNORECASE)
_SOON_MAX_MINUTES = 120
_DHL_TOMORROW = re.compile(r"\bkommt\s+morgen\b|\bwird\s+morgen\b.*\bzugestellt\b")
_DHL_NOT = re.compile(r"\bnicht\b|\bkonnte\b|zustellversuch")
_UPS_DELIVERED = re.compile(
    r"Lieferdatum:\s*(?:\w+,\s*)?(\d{2})/(\d{2})/(\d{4})\s*Zustellzeit:\s*(\d{1,2}):(\d{2})"
)
_UPS_PLANNED = re.compile(r"Geplantes Zustelldatum:\s*(?:\w+,\s*)?(\d{2})/(\d{2})/(\d{4})")
_UPS_SHIPPER = re.compile(r"^Von:\s*(.+)$", re.MULTILINE)
# mcinfo@ups.com: "Von YUBICO AB" (no colon), "Geschätzte Zustellung / Mittwoch 18/11/2026 /
# zwischen 09:45 - 13:45" (day first, like pkginfo).
_UPS_MC_SHIPPER = re.compile(r"^Von:?[ \t]+(\S.*)$", re.MULTILINE)
_UPS_MC_DAY = re.compile(
    r"Geschätzte Zustellung\s*(?:[A-Za-zÄÖÜäöüß]+,?\s*)?(\d{2})/(\d{2})/(\d{4})"
    r"(?:\s*zwischen\s*(\d{1,2}):(\d{2})\s*[–-]\s*(\d{1,2}):(\d{2}))?"
)
# The sentences we know: "Ihr Paket ist unterwegs!" (Versandbenachrichtigung) and "Ihr Paket
# kommt morgen an." (Update: … morgen für die Zustellung terminiert).
_UPS_MC_ON_ITS_WAY = re.compile(r"Ihr Paket (?:ist unterwegs|kommt morgen an)\b")
# "Ihr Paket kommt heute an." (Update: … heute für die Zustellung terminiert): the day, but
# "Geschäftsschluss" instead of a window (#37). "Ihr Paket wurde zugestellt." with
# "Zugestellt / Mittwoch 18/11/2026 / 14:14".
_UPS_MC_TODAY = re.compile(r"Ihr Paket kommt heute an\b")
_UPS_MC_DONE = re.compile(r"Ihr Paket wurde zugestellt\b")
_UPS_MC_DELIVERED_AT = re.compile(
    r"^Zugestellt\s*(?:[A-Za-zÄÖÜäöüß]+,?\s*)?(\d{2})/(\d{2})/(\d{4})(?:\s*(\d{1,2}):(\d{2}))?",
    re.MULTILINE,
)


def _dhl_status(subj: str) -> tuple[ParcelStatus | None, int | None]:
    """(status, days from the mail's day to the delivery day) a DHL subject tells."""
    lower = subj.lower()
    if "?" in lower:
        return None, None  # a survey asks, it tells nothing
    if not _DHL_NOT.search(lower):
        if _DHL_READY.search(lower):
            return ParcelStatus.AWAITING_PICKUP, None
        if done := _DHL_DELIVERED.search(lower):
            if _DHL_PICKUP_PLACE.search(done.group(0)):
                return ParcelStatus.AWAITING_PICKUP, None
            return ParcelStatus.DELIVERED, None
        if _DHL_DROPPED.search(lower):
            return ParcelStatus.DELIVERED, None
        if _DHL_TODAY.search(lower):
            return ParcelStatus.OUT_FOR_DELIVERY, 0
        if _DHL_TOMORROW.search(lower):
            return ParcelStatus.IN_TRANSIT, 1
    # Any other mail about a "Sendung" (also a failed delivery): it is on its way.
    return (ParcelStatus.IN_TRANSIT if "sendung" in lower else None), None


def _dhl_words(subj: str, status: ParcelStatus | None) -> str | None:
    """The mail's own words for the history, None if the status says it all."""
    lower = subj.lower()
    if status is ParcelStatus.OUT_FOR_DELIVERY and _DHL_SOON.search(lower):
        return SOON_TEXT
    if status is ParcelStatus.IN_TRANSIT and _DHL_DAMAGED.search(lower):
        return DAMAGED_TEXT
    return None


def _dhl_soon_window(
    msg: EmailMessage, text: str, sent: datetime
) -> tuple[datetime, datetime] | None:
    """(from, to) of a "wird gleich zugestellt" mail: from the minute it was sent until the
    minutes it names have passed; None if it names none (no window is guessed)."""
    for source in (text, html_body_text(msg)):
        if found := _DHL_SOON_MINUTES.search(source):
            minutes = int(found.group(1))
            if not 0 < minutes <= _SOON_MAX_MINUTES:
                return None
            start = sent.replace(second=0, microsecond=0)
            return start, start + timedelta(minutes=minutes)
    return None


def _dhl_pickup_point(msg: EmailMessage, text: str) -> str | None:
    """Branch and street of the place a parcel waits at (``_DHL_PICKUP_BLOCK``), from the
    text read for the number, else from the HTML part (the older layout names the place
    there only); None if neither names a place of DHL's."""
    for source in (text, html_body_text(msg)):
        lines = "\n".join(filter(None, (line.strip(" *\t") for line in source.splitlines())))
        block = _DHL_PICKUP_BLOCK.search(lines)
        if (
            block
            and _DHL_PICKUP_NAME.match(block.group("name"))
            and _DHL_STREET.match(block.group("street"))
        ):
            return shorten(f"{block.group('name')}, {block.group('street')}")
    return None


def _dhl_numbers(text: str) -> list[str]:
    numbers = [n for carrier, n in find_numbers(text) if carrier == "dhl"]
    return (
        numbers
        or _DHL_S10.findall(text)
        or _DHL_SHORT.findall(text)
        or _DHL_SSCC.findall(text)
        or _DHL_AT.findall(text)
    )


def _dhl_customs(text: str) -> tuple[float, bool] | None:
    """(amount in euro, cash asked for) of the import duty a DHL mail names, else None."""
    found = _DHL_CUSTOMS.search(text)
    if found is None:
        return None
    euro = found.group("euro").replace(".", "")
    cent = (found.group("cent") or "").ljust(2, "0")
    amount = float(f"{euro}.{cent or '00'}")
    if amount <= 0:
        return None
    return amount, _DHL_CASH.search(text[found.end() : found.end() + 300]) is not None


def _plain_name(text: str) -> str | None:
    """The name DHL puts into "Ihre <Name> Sendung", without the naming gate.

    Only for the option "Absendernamen aus DHL-Mails übernehmen" (issue #35): small shops
    and private senders pass here although ``company_name`` turns them down. DHL cuts a long
    name off with "..": that mark is dropped. A name that is none (a carrier, no letter at
    all) gives None.
    """
    name = " ".join(text.split()).rstrip(" .\u2026")
    if len(name) < 2 or not re.search(r"[^\W\d_]", name) or names_carrier(name):
        return None
    return shorten(name)


def is_dhl_receipt(msg: EmailMessage) -> bool:
    """A receipt of a handover: only ``parse_dhl_mail`` reads it, never the generic parser."""
    return bool(_DHL_RECEIPT.search(subject(msg)))


def _dhl_receipt(msg: EmailMessage, text: str, sent: datetime) -> list[MailUpdate]:
    """The digital receipt of a handover: one outgoing parcel "unterwegs", dated by the
    "Abgabezeitpunkt" (Europe/Berlin) or else by the mail. Nothing without a DHL number
    behind "Sendungsnummer" (text part first, then the HTML part). No code, no duty, no name.
    """
    number = None
    bodies = (text, html_body_text(msg))
    for body in bodies:
        for label in _DHL_LABEL.finditer(body):
            if found := _dhl_numbers(body[label.start() : label.start() + 80]):
                number = found[0]
                break
        if number:
            break
    if number is None:
        return []
    when = sent
    for body in bodies:
        if (m := _DHL_HANDOVER.search(body)) is not None:
            day, month, year, hour, minute = (int(g) for g in m.groups())
            try:
                when = datetime(year, month, day, hour, minute, tzinfo=BERLIN)
            except ValueError:
                pass
            break
    return [
        MailUpdate(
            number=number,
            carrier="dhl",
            status=ParcelStatus.IN_TRANSIT,
            sent_at=when,
            title=None,
            outgoing=True,
        )
    ]


def parse_dhl_mail(msg: EmailMessage, plain_names: bool = False) -> list[MailUpdate]:
    """DHL notification: number, status, day or today's window, the shop the subject names.

    Every sender at dhl.de comes here, so the status is read from the subject only: "ist
    unterwegs", "kommt morgen" (the day after the mail), "kommt heute" / "wird heute
    zugestellt" / "wird gleich zugestellt" (told in its own words, with the window of the
    minutes the text names, ``_dhl_soon_window``) / "kommt früher als geplant", "wurde …
    zugestellt",
    "liegt am gewünschten Ablageort" / "liegt im Briefkasten" / "liegt nebenan" and, for a
    Packstation or branch, "liegt zur Abholung
    bereit" / "wurde an Packstation … zugestellt" (with the branch and its street as the
    pickup point, ``_dhl_pickup_point``). Any other subject that speaks of a
    "Sendung" means "on its way" without a day; a question (survey) and
    a subject without "Sendung" tell no status. A pick-up code is never read. An Amazon shipment
    keeps its fixed name (and is merged into the open Amazon order when unambiguous); any other
    shop only names the parcel if it passes the naming gate and the mail was not forwarded
    (with ``plain_names`` the name in the subject needs no gate, see ``_plain_name``). The
    international variant ("in den nächsten 2 Werktagen von der Österreichischen Post
    zugestellt") names no day, so none is set.
    """
    subj = subject(msg)
    text = body_text(msg)
    if _MARKUP.search(text):
        text = html_text(text)
    sent = sent_at(msg)
    if _DHL_RECEIPT.search(subj):
        return _dhl_receipt(msg, text, sent)
    numbers = _dhl_numbers(text)
    if not numbers:
        # Nothing in the text part: the HTML part is read instead, for the day as well.
        text = html_body_text(msg)
        numbers = _dhl_numbers(text) or _DHL_SHOWN.findall(text)
    if not numbers:
        return []
    amazon = "amazon sendung" in f"{subj}\n{text}".lower()
    named = _DHL_SHOP.match(subj)
    shop = named.group("shop") if named else None
    title = shop_name = None
    if amazon:
        title, shop_name = AMAZON_DHL_NAME, "amazon"
    elif shop:
        shop_name = shop_of(shop)
        if not is_forwarded(msg):
            title = company_name(shop)
            if title is None and plain_names:
                title = _plain_name(shop)
    status, ahead = _dhl_status(subj)
    # (like the pickup point: the text read for the number, else the HTML part)
    customs = _dhl_customs(text) or _dhl_customs(html_body_text(msg))
    eta_date = eta_from = eta_to = delivered_at = None
    postponed = False
    words = _dhl_words(subj, status)
    if status is ParcelStatus.OUT_FOR_DELIVERY:
        eta_date = sent.date()
        # ("wird gleich zugestellt" counts its minutes; should it name a "zwischen" window
        # instead, that one holds as for any other mail of the day)
        if words == SOON_TEXT and (soon := _dhl_soon_window(msg, text, sent)):
            eta_from, eta_to = soon
        elif window := _DHL_WINDOW.search(text):
            eta_from, eta_to = window_at(eta_date, window.groups()) or (None, None)
    elif ahead:
        eta_date = sent.date() + timedelta(days=ahead)
    elif "ist unterwegs" in subj.lower() and (day := _DHL_DAY.search(text)):
        month = int(day.group(2)) if day.group(2) else None
        eta_date = upcoming_date(int(day.group(1)), month, sent.date())
    elif status is ParcelStatus.IN_TRANSIT and (day := _DHL_NEW_DAY.search(text)):
        month = int(day.group(2)) if day.group(2) else None
        eta_date = upcoming_date(int(day.group(1)), month, sent.date())
        postponed = eta_date is not None
    elif status is ParcelStatus.DELIVERED:
        delivered_at = sent
    pickup_point = _dhl_pickup_point(msg, text) if status is ParcelStatus.AWAITING_PICKUP else None
    return [
        MailUpdate(
            number=numbers[0],
            carrier="dhl",
            status=status,
            sent_at=sent,
            title=title,
            eta_date=eta_date,
            eta_from=eta_from,
            eta_to=eta_to,
            delivered_at=delivered_at,
            shop=shop_name,
            postponed=postponed,
            status_text=words,
            customs_amount=customs[0] if customs else None,
            customs_currency="EUR" if customs else None,
            customs_cash=customs[1] if customs else False,
            pickup_point=pickup_point,
        )
    ]


# ----- dhlecommerce.nl: DHL eCommerce -----
# "Soon our courier will deliver shipment 00…<link> from <Shop> to you." (below "WE WILL
# DELIVER SOON", subject "Shipment on its way"). The text is folded into one line first: the
# HTML part puts "from" and the shop on lines of their own.
_ECOMMERCE_NUMBER = re.compile(r"\bdeliver\s+shipment\s+(00\d{18})(?!\d)", re.IGNORECASE)
_ECOMMERCE_SHOP = re.compile(
    r"\bdeliver\s+shipment\s+00\d{18}(?:\s*<[^<>\s]{1,300}>)?\s+from\s+"
    r"(?P<shop>[^<>\n]{1,100}?)\s+to\s+you\b",
    re.IGNORECASE,
)
_ECOMMERCE_ON_ITS_WAY = re.compile(
    r"\bshipment\s+on\s+its\s+way\b|\bwe\s+will\s+deliver\s+soon\b", re.IGNORECASE
)


def _ecommerce_numbers(text: str) -> list[str]:
    """The SSCC the shipment sentence names (DHL's own: whatever its check digit), else the
    DHL numbers ``find_numbers`` takes (an SSCC behind "Shipment number" with its check digit)."""
    return _ECOMMERCE_NUMBER.findall(text) or [
        number for carrier, number in find_numbers(text) if carrier == "dhl"
    ]


def parse_dhl_ecommerce_mail(
    msg: EmailMessage, plain_names: bool = False
) -> list[MailUpdate]:
    """DHL eCommerce (dhlecommerce.nl): the number, "on its way" and the shop.

    "Shipment on its way" (subject) or "WE WILL DELIVER SOON" (text) means on its way, without
    a day; any other mail of DHL eCommerce only names the number. The shop of "… from <Shop>
    to you" names the parcel through the naming gate (with ``plain_names`` without it, like
    DHL's own mails), never in a mail forwarded as it is.
    """
    subj = subject(msg)
    text = " ".join(body_text(msg).split())
    numbers = _ecommerce_numbers(text)
    if not numbers:
        text = " ".join(html_body_text(msg).split())
        numbers = _ecommerce_numbers(text)
    if not numbers:
        return []
    status = (
        ParcelStatus.IN_TRANSIT if _ECOMMERCE_ON_ITS_WAY.search(f"{subj}\n{text}") else None
    )
    title = shop_name = None
    if found := _ECOMMERCE_SHOP.search(text):
        shop = found.group("shop")
        shop_name = shop_of(shop)
        if not is_forwarded(msg):
            title = company_name(shop)
            if title is None and plain_names:
                title = _plain_name(shop)
    return [
        MailUpdate(
            number=numbers[0],
            carrier="dhl",
            status=status,
            sent_at=sent_at(msg),
            title=title,
            shop=shop_name,
        )
    ]


# ----- dhl.com: DHL Express -----
# "Ihre DHL Express Sendung mit Sendungsnr. 9999990166 von AMAZON ist unterwegs." / "… wird
# voraussichtlich HEUTE bis Tagesende ausgeliefert." / "Ihre DHL Express Sendung mit der
# Sendungsnummer 9999990166 von AMAZON wurde wie gewünscht am 11 Jun 2025 um 15:45
# zugestellt." The subject is always "DHL On Demand Delivery".
# Only these three sentences, word for word up to the full stop: "wurde … nicht zugestellt",
# "wird heute nicht mehr ausgeliefert" or a Service Point never fit, and with no open gap a
# long line is read in linear time. The text is folded into one line first (a wrapped
# line, blank lines): between the words is exactly one space, so no run of white space can
# be split between a gap and the shipper. The shipper ends before the sentence goes on: no
# negation fits in between.
_EXPRESS_DATE = r"\d{1,2}\.? [A-Za-zÄä]{3}\w{0,10}\.? \d{4}"
_EXPRESS = re.compile(
    r"Ihre DHL Express Sendung mit (?:der )?Sendungsn(?:r\.|ummer) "
    r"(?P<number>\d{10})(?!\d)"
    r"(?: von (?P<shipper>(?:(?! (?:ist|wird|wurde) ).){1,150}?))? "
    r"(?:ist unterwegs"
    r"|wird voraussichtlich (?P<soon>\w{1,20})(?: bis Tagesende)? ausgeliefert"
    rf"|wurde (?:wie gewünscht )?am (?P<day>{_EXPRESS_DATE})"
    r" um (?P<hour>\d{1,2}):(?P<minute>\d{2}) zugestellt)\."
)
_EXPRESS_DAY = re.compile(rf"voraussichtliche Zustelldatum ({_EXPRESS_DATE})")
_EXPRESS_DATE_PARTS = re.compile(r"(\d{1,2})\.? ([A-Za-zÄä]{3})\w*\.? (\d{4})")


def _express_day(told: str) -> date | None:
    """The day of ``_EXPRESS_DATE`` (the month in English or German, three letters)."""
    day, month, year = _EXPRESS_DATE_PARTS.match(told).groups()
    try:
        return date(int(year), MONTHS_ABBR[month.lower()], int(day))
    except (KeyError, ValueError):
        return None


def parse_dhl_express_mail(msg: EmailMessage) -> list[MailUpdate]:
    """DHL Express ("On Demand Delivery", from dhl.com).

    The sentence about the shipment tells the status ("ist unterwegs", "wird voraussichtlich
    HEUTE … ausgeliefert", "wurde … am <day> um <time> zugestellt"), the shipper names the
    parcel through the naming gate. Any other sentence is no Express mail we know. A later
    day than the mail's own takes back an earlier "HEUTE" (``MailUpdate.postponed``).
    """
    text = " ".join(body_text(msg).split())
    if not (told := _EXPRESS.search(text)):
        # (like DHL's own mails: a text part may be empty while the HTML part tells it)
        text = " ".join(html_body_text(msg).split())
        if not (told := _EXPRESS.search(text)):
            return []
    sent = sent_at(msg)
    shipper = told.group("shipper") or ""
    shop_name = shop_of(shipper)
    update = MailUpdate(
        told.group("number"), "dhl", ParcelStatus.IN_TRANSIT, sent,
        title=AMAZON_DHL_NAME if shop_name == "amazon" else company_name(shipper),
        shop=shop_name,
    )
    if told.group("day"):
        update.status, update.delivered_at = ParcelStatus.DELIVERED, sent
        day = _express_day(told.group("day"))
        hour, minute = int(told.group("hour")), int(told.group("minute"))
        if day and hour < 24 and minute < 60:
            update.delivered_at = at(day, hour, minute)
        return [update]
    soon = (told.group("soon") or "").lower()
    if soon == "heute":
        update.status, update.eta_date = ParcelStatus.OUT_FOR_DELIVERY, sent.date()
    elif soon == "morgen":
        update.eta_date = sent.date() + timedelta(days=1)
    elif not soon and (day := _EXPRESS_DAY.search(text)):
        update.eta_date = _express_day(day.group(1))
    # (any other word for the day leaves it open)
    update.postponed = update.eta_date is not None and update.eta_date > sent.date()
    return [update]


def parse_ups_mail(msg: EmailMessage) -> list[MailUpdate]:
    """UPS Quantum View: announcement (planned day) or delivery (day + time).

    The shipper line ("Von: …") names the parcel only through the naming gate: a company
    or a shop we know, never a person.
    """
    subj = subject(msg)
    text = body_text(msg)
    sent = sent_at(msg)
    numbers = [n for carrier, n in find_numbers(f"{subj}\n{text}") if carrier == "ups"]
    if not numbers:
        return []
    shipper = _UPS_SHIPPER.search(text)
    update = MailUpdate(
        number=numbers[0],
        carrier="ups",
        status=ParcelStatus.PRE_TRANSIT,
        sent_at=sent,
        title=company_name(shipper.group(1)) if shipper else None,
        shop=shop_of(shipper.group(1)) if shipper else None,
    )
    if "zustellbenachrichtigung" in subj.lower():
        update.status = ParcelStatus.DELIVERED
        update.delivered_at = sent
        if done := _UPS_DELIVERED.search(text):
            day = date(int(done.group(3)), int(done.group(2)), int(done.group(1)))
            update.delivered_at = at(day, int(done.group(4)), int(done.group(5)))
    elif planned := _UPS_PLANNED.search(text):
        update.eta_date = date(int(planned.group(3)), int(planned.group(2)), int(planned.group(1)))
    return [update]


def parse_ups_mc_mail(msg: EmailMessage) -> list[MailUpdate]:
    """UPS My Choice (mcinfo@ups.com): on its way or for today, with the estimated day and
    window, or delivered with day and time.

    Only the sentences we know set a status; any other mail of this sender goes to the
    generic parser (the number alone). The shipper line names the parcel only through the
    naming gate, never a person.
    """
    text = body_text(msg)
    if _UPS_MC_DONE.search(text):
        status = ParcelStatus.DELIVERED
    elif _UPS_MC_TODAY.search(text):
        status = ParcelStatus.OUT_FOR_DELIVERY
    elif _UPS_MC_ON_ITS_WAY.search(text):
        status = ParcelStatus.IN_TRANSIT
    else:
        return []
    numbers = [
        n for carrier, n in find_numbers(f"{subject(msg)}\n{text}") if carrier == "ups"
    ]
    if not numbers:
        return []
    shipper = _UPS_MC_SHIPPER.search(text)
    update = MailUpdate(
        number=numbers[0],
        carrier="ups",
        status=status,
        sent_at=sent_at(msg),
        title=company_name(shipper.group(1)) if shipper else None,
        shop=shop_of(shipper.group(1)) if shipper else None,
    )
    if status is ParcelStatus.DELIVERED:
        update.delivered_at = update.sent_at
        done = _UPS_MC_DELIVERED_AT.search(text)
        if done and done.group(4):
            try:
                day_ = date(int(done.group(3)), int(done.group(2)), int(done.group(1)))
                update.delivered_at = at(day_, int(done.group(4)), int(done.group(5)))
            except ValueError:
                pass  # (an impossible day or time: when the mail was sent)
        return [update]
    if day := _UPS_MC_DAY.search(text):
        try:
            update.eta_date = date(int(day.group(3)), int(day.group(2)), int(day.group(1)))
        except ValueError:
            return [update]
        if day.group(4) and (times := window_at(update.eta_date, day.groups()[3:])):
            update.eta_from, update.eta_to = times
    return [update]


# Galaxus (issue #83) sends its own mail when a parcel leaves the warehouse, with the
# carrier's number and "folgendes Produkt verschickt: 2× <Artikel>". Such a parcel is named
# after its one item, one with several items after the shop. Only the shop's own domains
# (and their sub-domains, "notifications.galaxus.de") count.
GALAXUS_DOMAINS = ("galaxus.de", "galaxus.at", "galaxus.ch")
GALAXUS_NAME = "Galaxus"
_GALAXUS_ITEM = re.compile(r"folgendes\s+Produkt\s+verschickt:[\s\-–]*\d+\s*×[\s\-–]*([^\n]+)")


def _is_galaxus(domain: str) -> bool:
    return any(domain == d or domain.endswith(f".{d}") for d in GALAXUS_DOMAINS)


# Longer than any item title: the text ran on past the item (a layout without line breaks).
_GALAXUS_ITEM_MAX = 120


def _galaxus_title(text: str) -> str:
    item = _GALAXUS_ITEM.search(text)
    title = item.group(1).strip() if item else ""
    return title if title and len(title) <= _GALAXUS_ITEM_MAX else GALAXUS_NAME


# Some shops write the tracking number only into a link to their own (or the carrier's)
# tracking page, as a query value: "thalia.de/sendungsverfolgung?sendungsnummer=00340…".
# Only a value under a key that names a tracking number counts (whole key, any case); keys
# that newsletters and click tracking use for their own ids ("tracking", "trackingId",
# "parcel") do not.
_LINK_NUMBER_KEY = re.compile(
    r"sendungs-?(?:nummer|nr)|paket-?(?:nummer|nr)|tracking-?(?:number|nummer|nr|no)"
    r"|track(?:num|no)|piececode|idc|parcel-?(?:number|no)|shipment-?(?:number|no)",
    re.IGNORECASE,
)
# DPD's tracking page carries the number in the path: my.dpd.de/status/…/parcel/<14 digits>
_DPD_LINK_PATH = re.compile(r"/parcel/([0-9]{14})(?![0-9A-Za-z_])")
HERMES_DOMAINS = ("myhermes.de", "hermesworld.com")
# A link to a carrier's own tracking page names the carrier: there a number counts in the
# forms that carrier's ``matches`` accepts, also the ones that are ambiguous on their own
# (12 digits at DHL, 14 at DPD). GLS is left out: its links add a check digit (``gls.py``).
_LINK_CARRIERS = (
    ("dhl", (DHL_DOMAIN, DHL_COM_DOMAIN), re.compile(r"[0-9]{12}|00340[0-9]{15}|JJD[0-9]{12,24}")),
    ("dpd", (*DPD_DOMAINS, "dpd.com", "dpdgroup.com"), re.compile(r"[0-9]{14}")),
    ("hermes", HERMES_DOMAINS, re.compile(r"[0-9]{14}|H[0-9]{19}")),
    ("ups", (UPS_DOMAIN,), re.compile(r"1Z[0-9A-Z]{16}")),
)
# A parcel that goes back, not one that comes: a return, a refund, a label of one's own.
_LINK_RETURN = re.compile(
    r"retour|rücksend|rückversand|rückgabe|zurückgeschickt|zurücksend|\breturn|refund"
    r"|erstattung|gutschrift|label|etikett|paketschein|paketmarke|frankier"
    r"|haben\s+(?:ihr|dein)e?\s+(?:paket|sendung)\s+erhalten",
    re.IGNORECASE,
)
# A parcel that goes out: an item sold on a marketplace, a label to send it with.
_LINK_SOLD = re.compile(
    r"verkauft|wurde\s+gekauft|\bkäufer(?:in)?\b|\bsold\b|\bverschicke\b|\bversende\b",
    re.IGNORECASE,
)
# Text right before a link that still speaks about it ("Ihre Rücksendung: <link>").
LINK_CONTEXT = 80
# More numbers than any shipping mail names (a page of links is no list of parcels), and
# more links than any shipping mail has: the rest is not read.
LINK_NUMBERS_MAX = 5
LINKS_READ_MAX = 200


def _link_carrier(host: str) -> tuple[str, re.Pattern[str]] | None:
    for carrier, domains, form in _LINK_CARRIERS:
        if any(host == domain or host.endswith(f".{domain}") for domain in domains):
            return carrier, form
    return None


def _link_values(url: SplitResult) -> list[str]:
    values = [
        value.strip()
        for key, values in parse_qs(url.query).items()
        if _LINK_NUMBER_KEY.fullmatch(key.strip())
        for value in values
    ]
    if match := _DPD_LINK_PATH.search(url.path):
        values.append(match.group(1))
    return [value for value in values if value.isascii()]


def _goes_back_or_out(text: str, end: int | None = None) -> bool:
    end = len(text) if end is None else end
    return bool(_LINK_RETURN.search(text, 0, end) or _LINK_SOLD.search(text, 0, end))


def link_numbers(msg: EmailMessage, dpd: DpdMode = None) -> list[tuple[str, str]]:
    """Tracking numbers in the links of ``msg`` as (carrier, number), first link first.

    A value under a tracking-number key (and the number in the path of a DPD link) counts:
    - in a link to a carrier's tracking page, in any form that carrier uses;
    - in any other link (a shop's own page) only as ``find_numbers`` takes it, so an SSCC
      still needs its check digit and 14 digits a DPD hint (``dpd``).
    None at all for a parcel that goes back or out (``_LINK_RETURN``, ``_LINK_SOLD``) named
    in the subject or in a part's text above its first tracking link (a return note in the
    footer, below the link, does no harm); no single link whose path, own text or the
    ``LINK_CONTEXT`` before it names one. Each number once, under its first carrier; at most
    ``LINK_NUMBERS_MAX``, from the first ``LINKS_READ_MAX`` links. Links are not followed.
    """
    if _goes_back_or_out(subject(msg)):
        return []
    found: dict[str, str] = {}
    read = 0
    for text, links in link_positions(msg):
        first = True
        for link, position, own in links:
            read += 1
            if read > LINKS_READ_MAX:
                return [(c, n) for n, c in found.items()]
            try:
                url = urlsplit(link)
                host = (url.hostname or "").lower()
            except ValueError:
                continue
            values = _link_values(url)
            if not values:
                continue
            if first:
                first = False
                if _goes_back_or_out(text, position):
                    break
            context = text[max(position - LINK_CONTEXT, 0) : position]
            if _LINK_RETURN.search(f"{url.path} {context} {own}"):
                continue
            known = _link_carrier(host)
            for value in values:
                if known and known[1].fullmatch(value):
                    hits = [(known[0], value)]
                else:
                    hits = find_numbers(f"Sendungsnummer: {value}", dpd)
                for carrier, number in hits:
                    found.setdefault(number, carrier)
                    if len(found) >= LINK_NUMBERS_MAX:
                        return [(c, n) for n, c in found.items()]
    return [(c, n) for n, c in found.items()]


def parse_generic(msg: EmailMessage) -> list[MailUpdate]:
    """Any other mail: only numbers that are safe on their own.

    The sender's display name becomes the parcel name only for a known shop sender, cut
    like every company name. A carrier's display name ("DHL Paketankündigung") is never a
    name, nor is the one of a forwarded mail (it would be the forwarding person's name).
    Galaxus' own mail names its parcel after the item (``_galaxus_title``).
    Unnamed parcels show as "<Carrier> <number>".

    Some shops write the number only into the HTML part and leave it out of (or turn it
    into a link in) the plain one (Shopify, issue #92): when the plain text names no
    number, the text of the HTML part is read as well. When the text names none at all, the
    links are read (``link_numbers``): Thalia writes the number only into the link to its
    tracking page.
    """
    text = f"{subject(msg)}\n{body_text(msg)}"
    if not find_numbers(text, "labelled") and (html := html_body_text(msg)):
        text = f"{text}\n{html}"
    address, display = sender(msg)
    sent = sent_at(msg)
    domain = domain_of(address)
    if domain in DPD_DOMAINS:
        dpd = "any"
    elif "dpd" in text.lower():
        dpd = "labelled"
    else:
        dpd = None
    numbers = find_numbers(text, dpd)
    if not numbers:
        # nothing in the text: the number may sit only in a tracking link (Thalia, rebuy)
        numbers = link_numbers(msg, dpd)
    forwarded = is_forwarded(msg)
    named = domain in KNOWN_SENDER_DOMAINS and not forwarded
    title = company_name(display) if named and display else None
    if _is_galaxus(domain) and not forwarded:
        title = _galaxus_title(text)
    return [
        MailUpdate(number=number, carrier=carrier, status=None, sent_at=sent, title=title)
        for carrier, number in numbers
    ]
