"""Polling coordinator for Paket Tracker."""

from __future__ import annotations

import asyncio
import email
import logging
from collections import deque
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from email import policy
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .carriers.base import (
    AuthError,
    Carrier,
    CarrierError,
    CarrierUnavailable,
    Match,
    MissingCredentials,
    NotFound,
    ParseError,
    RateLimited,
)
from .carriers.gls import gls_number, has_check_digit
from .carriers.post_at import PostAtCarrier
from .carriers.track17 import (
    NotRegistered,
    Quota,
    QuotaExhausted,
    Track17Client,
    Track17Disabled,
    Track17Info,
    strip_enrichment,
    with_track17,
)
from .carriers.ups import BudgetExhausted, UpsCarrier, next_month_start
from .const import (
    AHEAD_OF_CARRIER_SHOPS,
    AMAZON_UNRECOGNIZED_LIMIT,
    ANNOUNCE_MAX_WAIT,
    CARRIER_AUTO,
    CARRIER_BROKEN_AFTER,
    CARRIER_OTHER,
    CONF_DEFAULT_OWNER,
    CONF_DELETE_PROCESSED_DAYS,
    CONF_GIFT_VIEWERS,
    CONF_HIDE_NAMES,
    CONF_KEEP_DELIVERED_DAYS,
    CONF_MAIL_INTERVAL,
    CONF_MOVE_PROCESSED,
    CONF_NOTIFY_EVENTS,
    CONF_NOTIFY_TARGETS,
    CONF_PLAIN_NAMES,
    CONF_POSTCODE,
    CONF_READ_OTP,
    DEFAULT_DELETE_PROCESSED_DAYS,
    DEFAULT_GIFT_VIEWERS,
    DEFAULT_HIDE_NAMES,
    DEFAULT_KEEP_DELIVERED_DAYS,
    DEFAULT_MAIL_INTERVAL,
    DEFAULT_MOVE_PROCESSED,
    DEFAULT_NOTIFY_EVENTS,
    DEFAULT_OWNER,
    DEFAULT_PLAIN_NAMES,
    DEFAULT_READ_OTP,
    DHL_DAILY_SOFT_LIMIT,
    DHL_FALLBACK_TRIES,
    DOMAIN,
    EVENT_ARRIVING_SOON,
    EVENT_PARCEL_ADDED,
    EVENT_STATUS_CHANGED,
    FOLDER_PROCESSED,
    FOLDER_UNRECOGNIZED,
    GLS_PROBE_TRIES,
    IMAP_SECURITIES,
    KEEP_ETA_UNTIL_DAY_CARRIERS,
    KEEP_STATUS_CARRIERS,
    MAIL_DEDUP_KEEP,
    MAIL_ETA_CARRIERS,
    MAIL_INTERVAL,
    MAIL_MAX_AGE,
    MAIL_MAX_BACKOFF,
    MAX_DELETE_PROCESSED_DAYS,
    MIN_DELETE_PROCESSED_DAYS,
    NOTIFY_APP_SERVICE_PREFIX,
    NOTIFY_SERVICE_PREFIX,
    OPTIONAL_API_CARRIERS,
    PRIMARY_MAILBOX,
    SHOP_CARRIERS,
    TICK,
    TRACK17_CARRIER_CODES,
    TRACK17_FIRST_POLL,
    TRACK17_INTERVAL,
    TRACK17_QUOTA_INTERVAL,
    TRACK17_QUOTA_LOW,
    TRACK17_QUOTA_RETRY,
)
from .detect import candidates, normalize
from .mail import OTHER_DOMAIN, forwarded_original, known_sender_domain, parse_mail
from .mail.apply import (
    Change,
    along_by_items,
    apply_update,
    cancelled_part,
    close_unconfirmed,
    fold_delivered,
    kept_on_way,
    link_tracking,
    mark_received,
    order_of,
    own_number,
    parcels_named,
    tells_newer,
    unlink_tracking,
)
from .mail.base import MailResult, MailUpdate, is_forwarded, sender, sent_at
from .mail.imap import (
    ImapAuthError,
    ImapCertificateError,
    ImapExpungeRefused,
    ImapFolderNotFound,
    ImapLoginDisabled,
    ImapUnavailable,
    MailboxClient,
    unavailable_kind,
)
from .mail.mailboxes import mailbox_entries, mailbox_owners
from .mail.owner import owner_from_message
from .models import (
    CLOSED_STATUSES,
    NO_ETA_STATUSES,
    PROGRESS_STEP,
    Parcel,
    ParcelStatus,
    PersonConfig,
    TrackingResult,
    carrier_name,
    display_name,
    display_parts,
    name_parts,
    person_configs,
    shared_addresses,
)
from .notification import (
    build_notification,
    build_soon_notification,
    notification_tag,
    notify_event,
    service_name,
)
from .schedule import GLS_MIN_INTERVAL, backoff, order_overdue, poll_interval, should_remove
from .store import DuplicateParcel, ParcelStore

_LOGGER = logging.getLogger(__name__)

# Unrecognised mails remembered for the diagnostics (memory only, gone after a reload).
UNRECOGNIZED_KEEP = 10
# Seconds one notify target may take; after that it counts as failed.
NOTIFY_TIMEOUT = 30
# What an "Automatisch" parcel shows when no carrier asked knows its number (or DHL has
# no key): only then GLS gets its one-time question about 12 digits (see _gls_probe).
_NO_CARRIER_ERRORS = frozenset({"missing_key", "not_found", "carrier_not_found"})


@dataclass
class _ParsedMail:
    """Outcome of parsing one raw mail in the executor."""

    message_id: str = ""
    stale: bool = False
    result: MailResult | None = None
    error: Exception | None = None
    # For the diagnostics: a known shop/carrier domain or "other", never the address.
    domain: str = OTHER_DOMAIN
    forwarded: bool = False
    # The person the mail's headers name (see ``mail.owner``); None: unclear or no persons.
    owner: str | None = None


def login_issue_id(key: str) -> str:
    """The repair issue of a mailbox whose login was refused; the first one's as always."""
    return "imap_auth" if key == PRIMARY_MAILBOX else f"imap_auth_{key}"


@dataclass
class _Mailbox:
    """A mailbox that is read, and how that went: each has its own waiting time."""

    key: str
    client: MailboxClient | None
    position: int  # in the list of the options, from 1; how the log tells them apart
    next: datetime | None = None
    last: datetime | None = None  # start of the last import run
    streak: int = 0
    # "auth" | "folder" | "certificate" | "login_disabled" | "unavailable" | "error"
    error: str | None = None
    # The kind behind "unavailable" or "error" (an exception type or a fixed code from
    # mail/imap.py, as in the warning): never a server's message, host or user.
    error_kind: str | None = None
    # Kinds of trouble ("certificate", "login_disabled", "unavailable") that were logged in
    # this outage: each once, until an import works again.
    told: set[str] = field(default_factory=set)
    # Failed calls in a row with "mailbox not reachable" (any success or other kind of
    # trouble starts the count again).
    unavailable_streak: int = 0
    # Deleting old recognised mails: the local day it last ran (once a day), the number
    # deleted then (None: not yet, or it failed) and whether its failure was logged.
    purge_day: date | None = None
    purge_last: int | None = None
    purge_warned: bool = False

    @property
    def label(self) -> str:
        """The end of a log line: which mailbox, never its host or user."""
        return "" if self.position == 1 else f" (mailbox {self.position})"

    def due(self, now: datetime) -> bool:
        return self.client is not None and (self.next is None or now >= self.next)

    def works(self) -> None:
        self.streak = self.unavailable_streak = 0
        self.error = self.error_kind = None
        self.told.clear()

    def failed(self, now: datetime, code: str, kind: str | None = None) -> None:
        if code != "unavailable":
            self.unavailable_streak = 0
        self.error = code
        self.error_kind = kind
        self.streak += 1
        delay = min(MAIL_INTERVAL * 2 ** (self.streak - 1), MAIL_MAX_BACKOFF)
        self.next = now + delay


def _parse_one(
    raw: bytes,
    read_otp: bool,
    now: datetime,
    plain_names: bool = False,
    persons: Sequence[PersonConfig] = (),
    shared: Collection[str] = (),
) -> _ParsedMail:
    item = _ParsedMail()
    try:
        msg = email.message_from_bytes(raw, policy=policy.default)
        item.message_id = str(msg.get("Message-ID") or "").strip()
        try:
            # A forward of a known sender's mail is booked under that original sender.
            original = forwarded_original(msg)
            item.domain = known_sender_domain(sender(original or msg)[0])
            item.forwarded = original is not None or is_forwarded(msg)
        except Exception:  # noqa: BLE001 - odd headers: the parser below reports them
            pass
        try:
            item.owner = owner_from_message(msg, persons, shared)
        except Exception:  # noqa: BLE001 - headers that name nobody readable: unclear
            item.owner = None
        try:
            item.stale = now - sent_at(msg) > MAIL_MAX_AGE
        except (TypeError, ValueError):
            item.stale = False  # no usable Date: let the parser decide
        if not item.stale:
            item.result = parse_mail(msg, read_otp, plain_names)
    except Exception as err:  # noqa: BLE001 - reported per mail by the coordinator
        item.error = err
    return item


def _parse_mails(
    raws: list[bytes],
    read_otp: bool,
    now: datetime,
    plain_names: bool = False,
    persons: Sequence[PersonConfig] = (),
    shared: Collection[str] = (),
) -> list[_ParsedMail]:
    """Parse mails (blocking, runs in the executor)."""
    return [_parse_one(raw, read_otp, now, plain_names, persons, shared) for raw in raws]


def _first_news(parcel: Parcel) -> bool:
    """Is the parcel's very first status news? For a parcel a mail created (also one whose
    mail told no status, and the next mail or the carrier's lookup tells the first one),
    not for one the user added: they know. "delivered" has rules of its own (``_news``,
    ``_untold``)."""
    return parcel.carrier_mode == "mail" and parcel.status not in (
        None,
        ParcelStatus.UNKNOWN,
        ParcelStatus.DELIVERED,
    )


def _soon_holds(parcel: Parcel) -> bool:
    """Does a "Kommt gleich" still hold: in delivery, within the window of the mail?"""
    return (
        parcel.status is ParcelStatus.OUT_FOR_DELIVERY
        and parcel.soon_until is not None
        and parcel.soon_until > dt_util.utcnow()
    )


def _news(change: Change) -> bool:
    """Does the change tell a status (``_mail_changed`` fires it)?

    A parcel a mail created tells its first status ("Bestellt", "Angekündigt",
    "Unterwegs", …), as a change from "unknown": ``_first_news``. A first "delivered"
    only when it is news all the same (``Change.announce``): a mail about a delivery long
    ago makes no news.
    """
    status = change.parcel.status
    if change.old_status is None:
        if status is ParcelStatus.DELIVERED:
            return change.announce
        return _first_news(change.parcel)
    return status is not None and status is not change.old_status


class ParcelCoordinator(DataUpdateCoordinator[dict[str, Parcel]]):
    """Ticks every minute and polls parcels that are due."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        store: ParcelStore,
        carriers: dict[str, Carrier],
        mailbox: MailboxClient | None = None,
        track17: Track17Client | None = None,
        further: Mapping[str, MailboxClient] | None = None,
    ) -> None:
        super().__init__(
            hass, _LOGGER, name=DOMAIN, update_interval=TICK, config_entry=entry
        )
        self.entry = entry
        self.store = store
        self.carriers = carriers
        self._first_refresh_done = False
        # Status changes are announced (event and notification) once the first refresh
        # is done and Home Assistant has started, at the latest ANNOUNCE_MAX_WAIT after
        # that refresh. Found earlier, they wait in the parcel itself
        # (Parcel.unannounced_from, stored), so a reload or a restart loses nothing.
        self._announcing = False
        self._unsub_started: CALLBACK_TYPE | None = None
        self._unsub_wait: CALLBACK_TYPE | None = None
        # Markers cleared by announcing that are not written to disk yet.
        self._unsaved_announced = False
        self._stopped = False
        self._first_fail: dict[str, datetime] = {}
        # (carrier key, answer) of the lookup that just succeeded, for ``_share_poll``.
        self._answer: tuple[str, TrackingResult] | None = None
        self._dhl_day: date | None = None
        self._dhl_calls = 0
        self._lock = asyncio.Lock()
        # The first mailbox (its client is None without one), then the further ones (#106).
        # Their positions are those in the options "Postfächer", so the log names the same.
        listed = list(mailbox_entries(entry.options))
        self._mailboxes = [_Mailbox(PRIMARY_MAILBOX, mailbox, 1)] + [
            _Mailbox(key, client, listed.index(key) + 1 if key in listed else position)
            for position, (key, client) in enumerate((further or {}).items(), start=2)
        ]
        self._mail_lock = asyncio.Lock()  # one import at a time (tick vs. refresh service)
        self._mail_recognized = 0
        self._mail_unrecognized = 0
        # Sender domain (known shop/carrier or "other") and forwarded flag of the last
        # unrecognised mails; nothing else of a mail is kept.
        self.unrecognized_mails: deque[dict[str, Any]] = deque(maxlen=UNRECOGNIZED_KEEP)
        # Message-IDs of the mails since the start that changed nothing: one that is read
        # again (see ``_handle_mail``) is counted and logged once. Memory only, so a new
        # version reads it afresh.
        self._mail_missed: deque[str] = deque(maxlen=MAIL_DEDUP_KEEP)
        self._amazon_misses = 0
        self.track17 = track17
        self.track17_quota: Quota | None = None
        self.track17_blocked = False  # key rejected: no 17track calls until a reload
        self._t17_quota_next: datetime | None = None
        self._t17_streak = 0
        # Status 17track announced before the carrier's own, older answer took over.
        self._announced: dict[str, ParcelStatus] = {}
        # Parcels whose very first status was "delivered": a first status is no news, so
        # nobody was told. Looked at by the next ``_settle_orders`` (same refresh or
        # import, so memory is enough): the order such a parcel closes tells it instead.
        self._untold_delivery: set[str] = set()
        # The status a notification went out for last, per carrier number (see
        # ``_announce``): several orders of one box fire an event each, the notification
        # goes out once. Memory only: after a restart the first order that tells a
        # status pushes it.
        # (carrier, number of the box, owner told) -> the status pushed for it.
        self._box_told: dict[tuple[str | None, str, tuple[str, ...]], ParcelStatus] = {}
        # The status the event of a box told last, whether a push went out or not (see
        # ``_announce``): a further order in it marks its event as ``repeat``, so the
        # blueprint and the device triggers, which know no owners, tell the box once.
        # (carrier, number of the box) -> the status. Memory only, like ``_box_told``.
        self._box_fired: dict[tuple[str | None, str], ParcelStatus] = {}
        # Shop orders without a carrier number whose change is told by their box already
        # (``Change.told``: an Amazon order that came along in another order's box): the
        # status not to push for it, until its change is announced. Memory only, like
        # ``_box_told``.
        self._told_along: dict[str, ParcelStatus] = {}
        # Parcels whose "Kommt gleich" came before announcing started (see
        # ``_arriving_soon``): told then, if their window still runs. Memory only: the
        # window is minutes long, after a restart it is over.
        self._soon_waiting: set[str] = set()
        # Parcels whose "Kommt gleich" is told right after their change to "in delivery"
        # (the same mail, or both waited for the start): one push, the closer one (see
        # ``_notify``). Only set while those are announced.
        self._soon_now: set[str] = set()

    # ----- settings -----
    @property
    def _postcode(self) -> str | None:
        return self.entry.options.get(CONF_POSTCODE, self.entry.data.get(CONF_POSTCODE))

    @property
    def hide_names(self) -> bool:
        """The option "Namen ausblenden": parcels are shown by their carrier only."""
        return self.entry.options.get(CONF_HIDE_NAMES, DEFAULT_HIDE_NAMES) is True

    @property
    def gift_mode(self) -> bool:
        """The Geschenkmodus is on: every parcel that is added now is a gift."""
        return self.store.gift_mode

    async def async_set_gift_mode(self, on: bool, user_id: str | None) -> None:
        """Turn the Geschenkmodus on or off.

        On is open to everybody. Off needs a gift viewer; a call without a user (an
        automation, the system) may do it as well.
        """
        if not on and user_id is not None and not self.is_gift_viewer(user_id):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="gift_mode_not_allowed"
            )
        if self.store.gift_mode != on:
            self.store.gift_mode = on
            await self.store.async_save()
        self.async_update_listeners()

    async def async_set_gift(
        self,
        number: str | None,
        open_parcels: bool,
        gift: bool,
        user_id: str | None,
        gift_for: list[str] | None = None,
    ) -> None:
        """Mark a parcel (or every parcel not delivered yet) as a gift, or take it back.

        Marking is open to everybody; un-marking needs a gift viewer (a call without a
        user may do it). ``gift_for``: the persons the gift is for (None: left as it is,
        empty: nobody any more); it needs a gift viewer as well. Taking a gift back
        empties it. A gift viewer the gift is for may change neither (refused for the
        number asked for, skipped without a word with ``open_parcels``). KeyError for a
        number that is not tracked, ValueError when neither or both of number and
        open_parcels are given.
        """
        if (number is None) == (not open_parcels):
            raise ValueError("number_or_open")
        persons = list(dict.fromkeys(gift_for)) if gift_for is not None else None
        if persons and not gift:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="gift_for_no_gift"
            )
        if persons:
            self._check_gift_for(persons)
        if (
            (not gift or persons is not None)
            and user_id is not None
            and not self.is_gift_viewer(user_id)
        ):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="gift_not_allowed"
            )
        # Who it is for is changed (also by taking the gift back): not by a person it is for.
        guarded = not gift or persons is not None
        async with self._lock:
            if number is not None:
                parcel = self.store.parcels[normalize(number)]
                if gift and parcel.outgoing:
                    raise ServiceValidationError(
                        translation_domain=DOMAIN, translation_key="gift_outgoing"
                    )
                if guarded and self.is_gift_recipient(parcel, user_id):
                    raise HomeAssistantError(
                        translation_domain=DOMAIN, translation_key="gift_not_allowed"
                    )
                targets = [parcel]
            else:
                targets = [
                    p
                    for p in self.store.parcels.values()
                    if p.status not in CLOSED_STATUSES
                    and not p.outgoing  # a sent parcel is never a gift
                    and not (guarded and self.is_gift_recipient(p, user_id))
                ]
            changed = False
            for parcel in targets:
                wanted = [] if not gift else (persons if persons is not None else parcel.gift_for)
                if parcel.gift != gift or parcel.gift_for != wanted:
                    parcel.gift = gift
                    parcel.gift_for = list(wanted)
                    changed = True
            if changed:
                await self.store.async_save()
                self.async_set_updated_data(dict(self.store.parcels))

    def _check_gift_for(self, persons: list[str]) -> None:
        """Every person a gift is for must be a person entity that exists."""
        if any(
            not person.startswith("person.") or self.hass.states.get(person) is None
            for person in persons
        ):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="gift_for_unknown"
            )

    def _user_persons(self, user_id: str | None) -> set[str]:
        """The person entities whose state names this user (``user_id``)."""
        if user_id is None:
            return set()
        return {
            state.entity_id
            for state in self.hass.states.async_all("person")
            if state.attributes.get("user_id") == user_id
        }

    def is_gift_recipient(self, parcel: Parcel, user_id: str | None) -> bool:
        """The parcel is a gift for this user's person (``Parcel.gift_for``); never for a
        call without a user."""
        if not parcel.gift or not parcel.gift_for or user_id is None:
            return False
        return not self._user_persons(user_id).isdisjoint(parcel.gift_for)

    def hidden_gifts(self, user_id: str | None) -> list[str]:
        """The numbers of the gifts for this user's person, for a gift viewer only (to
        anybody else no gift is shown anyway, and the list would tell whom it is for)."""
        if not self.is_gift_viewer(user_id):
            return []
        mine = self._user_persons(user_id)
        return sorted(
            p.number
            for p in self.store.parcels.values()
            if p.gift and not mine.isdisjoint(p.gift_for)
        )

    def gift_viewer_user_ids(self) -> set[str]:
        """User IDs of the persons chosen as gift viewers (Geschenkmodus).

        Read from the ``user_id`` of each person's state; a person that was removed,
        has no state or no user is skipped.
        """
        chosen = self.entry.options.get(CONF_GIFT_VIEWERS, DEFAULT_GIFT_VIEWERS)
        if not isinstance(chosen, (list, tuple)):
            return set()
        ids: set[str] = set()
        for entity_id in chosen:
            state = self.hass.states.get(entity_id) if isinstance(entity_id, str) else None
            user_id = state.attributes.get("user_id") if state else None
            if isinstance(user_id, str) and user_id:
                ids.add(user_id)
        return ids

    def is_gift_viewer(self, user_id: str | None) -> bool:
        """Whether this user may see gifts (never for a call without a user)."""
        return user_id is not None and user_id in self.gift_viewer_user_ids()

    def display_name(self, parcel: Parcel) -> str | None:
        """The name a parcel is shown by (sensors, calendar, event, notification)."""
        return display_name(parcel, self.hide_names)

    def display_parts(self, parcel: Parcel) -> tuple[str | None, int]:
        """The name a parcel is shown by and how many further items it holds, apart (the
        sensor's ``name`` and ``more_items``, see ``models.display_parts``)."""
        return display_parts(parcel, self.hide_names)

    @property
    def _keep_days(self) -> int:
        return self.entry.options.get(
            CONF_KEEP_DELIVERED_DAYS,
            self.entry.data.get(CONF_KEEP_DELIVERED_DAYS, DEFAULT_KEEP_DELIVERED_DAYS),
        )

    @property
    def _move_processed(self) -> bool:
        return self.entry.options.get(CONF_MOVE_PROCESSED, DEFAULT_MOVE_PROCESSED)

    @property
    def _delete_processed_days(self) -> int:
        """Days after which recognised mails are deleted; 0 (off) for anything odd."""
        value = self.entry.options.get(CONF_DELETE_PROCESSED_DAYS, DEFAULT_DELETE_PROCESSED_DAYS)
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        if (
            isinstance(value, int)
            and not isinstance(value, bool)
            and MIN_DELETE_PROCESSED_DAYS <= value <= MAX_DELETE_PROCESSED_DAYS
        ):
            return value
        return DEFAULT_DELETE_PROCESSED_DAYS

    @property
    def _purge_enabled(self) -> bool:
        """Deleting only ever happens in the folder mails are moved into."""
        return self._move_processed and self._delete_processed_days > 0

    @property
    def _mail_interval(self) -> timedelta:
        minutes = self.entry.options.get(CONF_MAIL_INTERVAL, DEFAULT_MAIL_INTERVAL)
        return timedelta(minutes=minutes)

    @property
    def _read_otp(self) -> bool:
        return self.entry.options.get(CONF_READ_OTP, DEFAULT_READ_OTP)

    def delivery_code(self, parcel: Parcel, today: date) -> str | None:
        """The parcel's valid delivery code, only while "Zustell-Codes mitlesen" is on.

        Never put into an attribute: the card asks for it (WebSocket delivery_code).
        Never for a parcel the user sent: a code there is the recipient's.
        """
        if parcel.outgoing:
            return None
        return parcel.active_code(today) if self._read_otp else None

    @property
    def _plain_names(self) -> bool:
        return self.entry.options.get(CONF_PLAIN_NAMES, DEFAULT_PLAIN_NAMES) is True

    @property
    def _notify_targets(self) -> list[str]:
        """Notify entities and classic services to push to; none = notifications off."""
        return list(self.entry.options.get(CONF_NOTIFY_TARGETS) or ())

    def persons(self) -> list[PersonConfig]:
        """The persons set up in the options (each person once); none = no persons."""
        return person_configs(self.entry.options)

    @property
    def default_owner(self) -> str | None:
        """The person unclear parcels belong to; None for everybody ("all").

        A stored person that is no longer set up counts as everybody.
        """
        return self._set_up(self.entry.options.get(CONF_DEFAULT_OWNER, DEFAULT_OWNER))

    def _set_up(self, person: object) -> str | None:
        """The person if she is set up in the options, else None ("all" is no person)."""
        if person == DEFAULT_OWNER or not isinstance(person, str):
            return None
        return person if any(p.person == person for p in self.persons()) else None

    def _mailbox_owner(self, keys: Sequence[str]) -> str | None:
        """The default person of the first of these mailboxes that has one, while she is
        set up and exists in Home Assistant; None: the general default person applies."""
        if not keys:
            return None
        owners = mailbox_owners(self.entry.options)
        for key in keys:
            owner = self._set_up(owners.get(key))
            if owner is not None and self.hass.states.get(owner) is not None:
                return owner
        return None

    def effective_default_owner(self) -> str | None:
        """The person unclear parcels go to right now: ``default_owner`` while that
        person exists in Home Assistant, otherwise None (everybody). Read it each time it
        is needed, not at startup (person entities may load later); never stored with a
        parcel (see ``effective_owner``)."""
        owner = self.default_owner
        return owner if owner is not None and self.hass.states.get(owner) is not None else None

    def shared_addresses(self) -> tuple[str, ...]:
        """The addresses several persons share: mails to them belong to everybody."""
        return shared_addresses(self.entry.options)

    def effective_owner(self, parcel: Parcel) -> str | None:
        """Whom the parcel belongs to now: its stored owner (detected from a mail or set
        by hand), else the default person of the mailbox its mail came from, else the
        general one, each while she exists; None: everybody. A parcel
        set to everybody by hand (``owner_manual`` without an owner) stays everybody's.

        The default person is never stored with a parcel, so changing it applies to the
        open parcels at once, and a later mail that names a person still claims one.

        A stored owner that is no person set up here (any more: removed or renamed in the
        options) counts as unassigned, also one set by hand: the default person applies.
        Nothing stored changes, so setting the person up again gives the parcels back."""
        if self.has_own_owner(parcel):
            return parcel.owner
        if parcel.owner is None and parcel.owner_manual:
            return None
        return self._mailbox_owner(parcel.mailboxes) or self.effective_default_owner()

    def has_own_owner(self, parcel: Parcel) -> bool:
        """The parcel has a person of its own (from a mail or set by hand) that is set up
        here; not the default person, not "everybody"."""
        return parcel.owner is not None and any(p.person == parcel.owner for p in self.persons())

    def owner_targets(self, owner: str | None) -> list[str]:
        """Where a notification about a parcel of this owner goes: the owner's own
        targets if she has any, otherwise the general ones (as before persons)."""
        if owner is not None:
            for person in self.persons():
                if person.person == owner and person.notify_targets:
                    return list(person.notify_targets)
        return self._notify_targets

    @property
    def _notify_events(self) -> frozenset[str]:
        return frozenset(self.entry.options.get(CONF_NOTIFY_EVENTS, DEFAULT_NOTIFY_EVENTS) or ())

    # ----- mailboxes -----
    @property
    def mailbox(self) -> MailboxClient | None:
        """The first mailbox; None without one (further ones may be read all the same)."""
        return self._mailboxes[0].client

    @mailbox.setter
    def mailbox(self, client: MailboxClient | None) -> None:
        self._mailboxes[0].client = client

    @property
    def has_mailbox(self) -> bool:
        """Is any mailbox read, the first one or a further one?"""
        return any(box.client is not None for box in self._mailboxes)

    # The state of the first mailbox, as before there were further ones.
    @property
    def _mail_next(self) -> datetime | None:
        return self._mailboxes[0].next

    @_mail_next.setter
    def _mail_next(self, when: datetime | None) -> None:
        self._mailboxes[0].next = when

    @property
    def _mail_streak(self) -> int:
        return self._mailboxes[0].streak

    @property
    def _mail_error(self) -> str | None:
        return self._mailboxes[0].error

    # ----- main loop -----
    async def _async_update_data(self) -> dict[str, Parcel]:
        async with self._lock:
            now = dt_util.utcnow()
            self._check_ups_budget(now)
            changed = self._cleanup(now)
            for parcel in list(self.store.parcels.values()):
                if not self._pollable(parcel):
                    continue  # mail-only: status comes from mails
                if parcel.next_poll_at is None or parcel.next_poll_at <= now:
                    # A delivered parcel is never asked again. An order that was only
                    # closed on its own is: nobody saw it arrive, and a live answer
                    # replaces the assumption (see ``_success``).
                    done = parcel.status is not None and poll_interval(parcel.status, now) is None
                    if done and not parcel.assumed_delivered:
                        continue
                    self._answer = None
                    await self._poll_safely(parcel, now)
                    self._share_poll(parcel, now)
                    changed = True
            # Not during the first refresh: setup must not wait for 17track.
            if self._first_refresh_done and await self._poll_track17(now):
                changed = True
            # Mails first, where this cycle reads them: a mail that waits in the mailbox
            # may tell the news an order is about to be closed for want of (the import
            # settles afterwards, whatever becomes of it).
            if not (self._first_refresh_done and self._mail_due(now)):
                if self._settle_orders(now):
                    changed = True
            if changed:
                await self.store.async_save()
        # Not during the first refresh: setup must not wait for the mailbox or 17track.
        if self._first_refresh_done:
            await self._quota_if_due()
            await self.async_import_mail()
        elif not self._stopped:
            self._first_refresh_done = True
            # Right away while Home Assistant is running (a reload); during its start
            # once it has started, so automations and notify targets are loaded - but
            # not later than ANNOUNCE_MAX_WAIT from now: the start can hang for minutes.
            unsub = async_at_started(self.hass, self._on_started)
            if not self._announcing:
                self._unsub_started = unsub
                self._unsub_wait = async_call_later(
                    self.hass, ANNOUNCE_MAX_WAIT, self._on_waited
                )
        return dict(self.store.parcels)

    @callback
    def _on_started(self, _hass: HomeAssistant) -> None:
        self._unsub_started = None  # a one-time listener: already gone
        self._start_announcing()

    @callback
    def _on_waited(self, _now: datetime) -> None:
        self._unsub_wait = None  # the timer has fired
        self._start_announcing()

    @callback
    def _stop_waiting(self) -> None:
        """Drop the start listener and the timer, whichever is still there."""
        if self._unsub_started is not None:
            self._unsub_started()
            self._unsub_started = None
        if self._unsub_wait is not None:
            self._unsub_wait()
            self._unsub_wait = None

    @callback
    def _start_announcing(self) -> None:
        """Announce what was found so far, each parcel once, and everything later at once.

        Also picks up what an earlier run of the integration (before a reload or a
        restart) found and could not announce any more. Order: announce, clear the
        marker, write the store. An unload in between waits for that write (see
        async_shutdown), so only a crash in exactly that moment announces a change a
        second time after the restart - rather twice than never.
        """
        self._stop_waiting()
        if self._stopped or self._announcing:
            return
        self._announcing = True
        cleared = False
        self._soon_now = {
            number
            for number in self._soon_waiting
            if (parcel := self.store.parcels.get(number)) is not None and _soon_holds(parcel)
        }
        for parcel in list(self.store.parcels.values()):
            old = parcel.unannounced_from
            if old is None:
                continue
            parcel.unannounced_from = None
            cleared = True
            # Back at the status it had: nothing to tell.
            if parcel.result is None or parcel.status is old:
                self._told_along.pop(parcel.number, None)
                continue
            self._announce(parcel, old)
        self._soon_now = set()
        for number in sorted(self._soon_waiting):
            if (parcel := self.store.parcels.get(number)) is not None:
                self._announce_soon(parcel)
        self._soon_waiting.clear()
        if cleared:
            self._unsaved_announced = True
            self.hass.async_create_task(
                self._save_announced(), f"{DOMAIN} save announced", eager_start=True
            )

    async def _save_announced(self) -> None:
        await self.store.async_save()
        self._unsaved_announced = False

    async def async_shutdown(self) -> None:
        """Unload: stop waiting for the start. What was not announced yet stays stored
        with its parcel and is announced by the next coordinator."""
        self._stopped = True
        self._stop_waiting()
        if self._unsaved_announced:
            # Announced a moment ago: the next coordinator must read that from disk.
            # Writes of one store run one after the other, so this ends after the
            # write that announcing started.
            await self._save_announced()
        await super().async_shutdown()

    def _cleanup(self, now: datetime) -> bool:
        # A parcel whose push still waits (``unannounced_from``, e.g. for the start of
        # Home Assistant) stays until it was told, also past its time.
        removed = [
            n
            for n, p in self.store.parcels.items()
            if p.unannounced_from is None
            and should_remove(p, now, self._keep_days, dt_util.get_default_time_zone())
        ]
        self.store.forget_removed(now)
        for number in removed:
            self.store.mark_removed(self.store.remove(number), now)
            self._announced.pop(number, None)
            self._told_along.pop(number, None)
        if removed:
            self._forget_idle_carriers()
            parcels = self.store.parcels.values()
            boxes = {(p.tracking_carrier, p.tracking_ref) for p in parcels}
            boxes |= {(p.carrier, p.number) for p in parcels}
            self._box_told = {
                box: s for box, s in self._box_told.items() if box[:2] in boxes
            }
            self._box_fired = {box: s for box, s in self._box_fired.items() if box in boxes}
        today = dt_util.as_local(now).date()
        cleared = False
        for parcel in self.store.parcels.values():
            if parcel.delivery_code and parcel.active_code(today) is None:
                parcel.delivery_code = parcel.delivery_code_day = None
            if parcel.status is ParcelStatus.DELIVERED and parcel.clear_customs():
                # Import duty is due at delivery, however the delivery became known
                # (carrier, mail, "Erhalten", closed order): nothing left to keep.
                cleared = True
        return bool(removed) or cleared

    def _settle_orders(self, now: datetime) -> bool:
        """Close shop orders that get no "delivered" mail; True if something changed.

        First a delivered carrier parcel that a mail created on its own is folded into
        the one open order it belongs to (see ``fold_delivered``): the order is delivered
        and carries the number, the parcel of its own is gone, and its sensor with it
        (the sensor platform drops what is no longer stored). The delivery is announced
        once: it was announced with the carrier parcel, or still waits and is announced
        with the order, or nobody was told (the parcel had no status before) and the
        order tells it now.

        Then every order nobody can ask about whose delivery day is long over is closed
        (see ``order_overdue``; an order with a carrier number only if nobody can be
        asked about it at all, see ``_askable``). That fires the status event, marked
        ``assumed``, but sends no notification: nothing arrived just now.

        Runs with every refresh and after every mail import, so it also settles what
        was stored before this version. A delivered parcel is looked at once
        (``Parcel.order_checked``, stored): later changes of other orders never make it
        fit after all. A closed order is delivered and matches neither rule again.
        """
        changed = False
        for parcel in list(self.store.parcels.values()):
            if parcel.status is not ParcelStatus.DELIVERED or parcel.order_checked:
                continue
            parcel.order_checked = True
            changed = True
            delivered = parcel.result.delivered_at or parcel.last_change_at
            order = fold_delivered(
                self.store.parcels,
                parcel,
                dt_util.as_local(delivered),
                announced=parcel.number not in self._untold_delivery,
            )
            if order is None:
                continue
            self._announced.pop(parcel.number, None)
            waiting = order.unannounced_from
            if self._announcing and waiting is not None:
                # Nothing waits once announcing has started: tell it right away.
                order.unannounced_from = None
                if order.status is not waiting:
                    self._announce(order, waiting)
        self._untold_delivery.clear()
        today = dt_util.as_local(now).date()
        for parcel in self.store.parcels.values():
            zone = dt_util.get_default_time_zone()
            if not order_overdue(parcel, today, zone, self._askable(parcel)):
                continue
            old = parcel.status
            close_unconfirmed(parcel, now)
            if old is not None:
                self._fire(parcel, old)
            changed = True
        return changed

    # ----- mail import -----
    async def async_import_mail(self) -> None:
        """Fetch unseen mails, apply them to the parcels and file them away.

        Never raises: a broken mail import must not take down the parcel refresh.
        """
        if not self._mail_due(dt_util.utcnow()):
            return
        async with self._mail_lock:
            read = False
            # One after the other, each with its own waiting time: a mailbox that fails
            # neither stops nor delays the next one's turn.
            for box in self._mailboxes:
                now = dt_util.utcnow()
                if self._stopped or not box.due(now):
                    continue
                read = True
                # Set before fetching, so a failure can't make the next tick try again
                # at once.
                box.next = now + self._mail_interval
                box.last = now
                await self._read_mailbox(box, now)
            if not read:
                return
            # The refresh left settling the orders to this import (see
            # ``_async_update_data``): also when no mail came or the mailbox failed.
            async with self._lock:
                if not self._stopped and self._settle_orders(dt_util.utcnow()):
                    await self.store.async_save()

    def _mail_due(self, now: datetime) -> bool:
        """Does a call of ``async_import_mail`` read a mailbox now?"""
        return not self._mail_lock.locked() and any(box.due(now) for box in self._mailboxes)

    async def _read_mailbox(self, box: _Mailbox, now: datetime) -> None:
        """One import from one mailbox. Never raises: trouble is noted in its state."""
        try:
            await self._import_mail(box, now)
            await self._purge_processed(box, now)
        except ImapAuthError:
            box.failed(now, "auth")
            self._login_issue(box)
        except ImapFolderNotFound:
            # Once per outage, without the folder name; no repair: the options
            # form is where the folder is set and checked.
            if box.error != "folder":
                _LOGGER.warning(
                    "The mail folder set in the options cannot be opened (renamed or "
                    "deleted?); the mail import pauses until it is back or changed%s",
                    box.label,
                )
            box.failed(now, "folder")
        except ImapCertificateError:
            # Once per outage, whatever else fails in between, and only that it was
            # rejected: what the certificate says names the server. No repair: the
            # options form is where the kind of connection is chosen and checked.
            if "certificate" not in box.told:
                box.told.add("certificate")
                _LOGGER.warning(
                    "The mail server's TLS certificate was not accepted; the mail "
                    "import pauses until the certificate is valid or the connection "
                    "is changed in the options%s",
                    box.label,
                )
            box.failed(now, "certificate")
        except ImapLoginDisabled:
            # Likewise once per outage. User and password were not sent.
            if "login_disabled" not in box.told:
                box.told.add("login_disabled")
                _LOGGER.warning(
                    "The mail server accepts no login without encryption; the mail "
                    "import pauses until the connection is changed in the options "
                    "or the server allows it%s",
                    box.label,
                )
            box.failed(now, "login_disabled")
        except ImapUnavailable as err:
            _LOGGER.debug("Parcel mailbox not reachable: %s", err)
            box.unavailable_streak += 1
            # From the third failed call in a row, once per outage. Only the kind
            # of error: never host or user.
            if box.unavailable_streak >= 3 and "unavailable" not in box.told:
                box.told.add("unavailable")
                _LOGGER.warning(
                    "The mailbox could not be reached %d times in a row (%s); "
                    "the mail import keeps retrying%s",
                    box.unavailable_streak,
                    err,
                    box.label,
                )
            box.failed(now, "unavailable", unavailable_kind(err))
        except Exception as err:  # noqa: BLE001 - isolate the import from the refresh
            # Only the error type: mail contents never go into the log.
            _LOGGER.warning(
                "Mail import failed (%s); trying again later%s", type(err).__name__, box.label
            )
            box.failed(now, "error", type(err).__name__)

    async def _import_mail(self, box: _Mailbox, now: datetime) -> None:
        mails = await self.hass.async_add_executor_job(box.client.fetch_unseen)
        ir.async_delete_issue(self.hass, DOMAIN, login_issue_id(box.key))
        box.works()
        if not mails:
            return
        parsed = await self.hass.async_add_executor_job(
            _parse_mails,
            [raw for _, raw in mails],
            self._read_otp,
            now,
            self._plain_names,
            self.persons(),
            self.shared_addresses(),
        )
        async with self._lock:
            known = set(self.store.parcels)
            dispositions = [
                (uid, self._handle_mail(item, now, box.key))
                for (uid, _), item in zip(mails, parsed, strict=True)
            ]
            self._settle_orders(now)
            await self.store.async_save()
            added = self._added_since(known)
        if added:
            # Like the HTTP import and add_parcel: the sensors know the parcel first.
            self.async_set_updated_data(dict(self.store.parcels))
            self._fire_added_all(added)
        try:
            await self.hass.async_add_executor_job(
                box.client.finish, dispositions, self._move_processed
            )
        except (ImapAuthError, ImapUnavailable) as err:
            # Mails were fetched with PEEK and stay unseen. The next fetch skips the applied
            # ones (Message-ID) and reads the others again; they changed nothing and are
            # counted and logged only once (``_unrecognized``).
            _LOGGER.debug("Could not file processed mails: %s", err)

    async def _purge_processed(self, box: _Mailbox, now: datetime) -> None:
        """Delete old mails in Paket-Tracker-Verarbeitet, at most once a (local) day.

        Called after a fetch that worked. Never raises: a failure is one warning (only the
        kind of error, no folder or user) until it works again, and is not retried the
        same day. The Message-IDs of the mails deleted stay known.
        """
        if not self._purge_enabled:
            return
        purge = getattr(box.client, "purge_processed", None)
        today = dt_util.as_local(now).date()
        if not callable(purge) or box.purge_day == today:
            return
        box.purge_day = today
        try:
            count = await self.hass.async_add_executor_job(
                purge, self._delete_processed_days, today
            )
        except Exception as err:  # noqa: BLE001 - never stops the import
            # Refused EXPUNGE: the mails stay (marked), none counts as deleted.
            box.purge_last = 0 if isinstance(err, ImapExpungeRefused) else None
            if not box.purge_warned:
                box.purge_warned = True
                _LOGGER.warning(
                    "Could not delete old recognised mails (%s); the mail import goes on, "
                    "the next try is tomorrow%s",
                    type(err).__name__,
                    box.label,
                )
            return
        box.purge_warned = False
        box.purge_last = count if isinstance(count, int) else None

    def _login_issue(self, box: _Mailbox) -> None:
        """A repair for a refused login: a further mailbox has its own and is named by its
        user (as in the options), so it is clear whose password to enter."""
        first = box.key == PRIMARY_MAILBOX
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            login_issue_id(box.key),
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key="imap_auth" if first else "imap_auth_mailbox",
            translation_placeholders=None if first else {"mailbox": self._mailbox_user(box.key)},
        )

    def _mailbox_user(self, key: str) -> str:
        """The user of a further mailbox as set in the options ('' if there is none)."""
        return str(mailbox_entries(self.entry.options).get(key, {}).get("user") or "")

    def _handle_mail(
        self, item: _ParsedMail, now: datetime, mailbox: str | None = None
    ) -> str | None:
        """Apply one parsed mail; return its target folder (None = only mark seen).

        Only a mail that is applied is remembered by its Message-ID, before its first
        update: it must not change a parcel twice, also when applying fails halfway. A
        mail that told nothing (not recognised, ignored, too old, not readable) changed
        nothing and is read again when it comes back, so a later version can read what
        this one could not.

        ``mailbox``: the key of the mailbox it was read from, None for a mail handed in. It
        told of the parcel also if the mail changes nothing any more, because another
        mailbox held it too: whose parcel it is depends on it (``effective_owner``).
        """
        try:
            if item.message_id and item.message_id in self.store.message_ids:
                for update in item.result.updates if item.result else ():
                    self._note_mailbox_of(update, mailbox)
                return FOLDER_PROCESSED
            if item.stale:
                return None  # too old to say anything about today's parcels
            if item.error is not None:
                raise item.error
            result = item.result
            if result is None or result.ignored:
                return None
            if not result.updates:
                self._unrecognized(item, amazon=result.amazon)
                return FOLDER_UNRECOGNIZED
            if result.amazon:
                self._count_amazon(recognized=True)
            if item.message_id:
                self.store.remember_message(item.message_id)
            # An order that came along in the box of another (``MailUpdate.along``) is
            # told by that one: one box, one push - if that one's change told the same
            # status to the same targets. If not (it was new, so its first status is no
            # news; it is another person's), the order that came along tells it.
            told: set[tuple[tuple[str, ...], ParcelStatus]] = set()
            # Orders the box's mail shows only by their items come along as well (issue
            # #55), found before the mail changes anything.
            updates = along_by_items(self.store.parcels, result.updates)
            # Only a detected owner is stored; an unclear mail leaves the owner open and
            # the default person applies while it is open (``effective_owner``).
            for update in updates:
                if self._removed_lately(update):
                    continue
                typed = {
                    p.number: p.tracking_ref
                    for p in self.store.parcels.values()
                    if p.tracking_manual
                }
                known = set(self.store.parcels)
                change = apply_update(
                    self.store.parcels, update, now, self.gift_mode, item.owner
                )
                # Before anything is told: whom a parcel belongs to decides who hears of it.
                if change:
                    self._note_mailbox(change.parcel, mailbox)
                for number in self.store.parcels.keys() - known:
                    self._note_mailbox(self.store.parcels[number], mailbox)
                self._note_mailbox_of(update, mailbox)
                for number, ref in typed.items():
                    order = self.store.parcels.get(number)
                    if order is not None and order.tracking_ref != ref:
                        # The shop's mail named another number (``_take_shop_facts``):
                        # what the one typed in told is gone with it.
                        self._forget_typed(order)
                if change:
                    news = _news(change)
                    told_to = (self._audience(change.parcel), change.parcel.status)
                    # (only news: a change that tells nothing must leave no mark, or it
                    # would swallow the next push of that status)
                    change.told = change.told or (update.along and news and told_to in told)
                    if change.soon:
                        self._soon_now.add(change.parcel.number)
                    try:
                        self._mail_changed(change)
                    finally:
                        self._soon_now.clear()
                    if change.soon:
                        self._arriving_soon(change.parcel)
                    if news:
                        told.add(told_to)
        except Exception as err:  # noqa: BLE001 - one odd mail must not stop the import
            if self._unrecognized(item):
                # Only the error type: mail contents never go into the log.
                _LOGGER.warning(
                    "Could not read a mail (%s); moved it to %s",
                    type(err).__name__,
                    FOLDER_UNRECOGNIZED,
                )
            return FOLDER_UNRECOGNIZED
        self._mail_recognized += 1
        return FOLDER_PROCESSED

    def _note_mailbox(self, parcel: Parcel, key: str | None) -> None:
        """Remember that this mailbox told of the parcel, for its default person."""
        if key is not None and key not in parcel.mailboxes:
            parcel.mailboxes.append(key)

    def _note_mailbox_of(self, update: MailUpdate, key: str | None) -> None:
        """The same for the parcels a mail names, whether or not it changes them."""
        for parcel in parcels_named(self.store.parcels, update):
            self._note_mailbox(parcel, key)

    def _removed_lately(self, update: MailUpdate) -> bool:
        """A late mail about a parcel the cleanup just removed (``REMOVED_KEEP``) changes
        nothing: it would bring the parcel back and tell its status a second time. A parcel
        that is there again under that number takes the mail as usual."""
        # (an order number is never remembered: only the carrier's numbers count)
        own = None if update.carrier in SHOP_CARRIERS else update.number
        numbers = [n for n in (own, update.tracking_ref) if n]
        if not any(self.store.was_removed(n) for n in numbers):
            return False
        # An order that is still there (or one of its boxes, "…P2") takes its mail; items
        # cancelled from it (``cancelled_part``) take none and keep nothing there.
        if own is None and any(
            order_of(p.number) == update.number and not cancelled_part(p)
            for p in self.store.parcels.values()
        ):
            return False
        return not any(
            n in (p.number, p.tracking_ref)
            for p in self.store.parcels.values()
            for n in numbers
        )

    async def async_import_raw_mail(self, raw: bytes) -> dict[str, Any] | None:
        """Apply one raw RFC 822 mail handed in over the endpoint (no mailbox needed).

        Same parser, dedup (Message-ID) and age limit as the IMAP import. Returns what
        became of the mail and the numbers of the parcels that differ afterwards (the
        order instead of a parcel folded into it); None if this coordinator was
        unloaded in the meantime.
        """
        now = dt_util.utcnow()
        [item] = await self.hass.async_add_executor_job(
            _parse_mails,
            [raw],
            self._read_otp,
            now,
            self._plain_names,
            self.persons(),
            self.shared_addresses(),
        )
        async with self._lock:
            if self._stopped:
                return None
            duplicate = item.message_id in self.store.message_ids
            before = {number: parcel.to_dict() for number, parcel in self.store.parcels.items()}
            folder = self._handle_mail(item, now)
            self._settle_orders(now)
            after = {number: parcel.to_dict() for number, parcel in self.store.parcels.items()}
            await self.store.async_save()
            added = self._added_since(before)
        if after != before:
            # Not for a mail that changed nothing: every call would push the next tick back.
            self.async_set_updated_data(dict(self.store.parcels))
            self._fire_added_all(added)
        if duplicate:
            result = "duplicate"
        elif folder == FOLDER_PROCESSED:
            result = "recognized"
        elif folder == FOLDER_UNRECOGNIZED:
            result = "unrecognized"
        else:
            result = "stale" if item.stale else "ignored"
        parcels = sorted(number for number in after if before.get(number) != after[number])
        return {"result": result, "parcels": parcels}

    def _unrecognized(self, item: _ParsedMail, amazon: bool = False) -> bool:
        """Count an unrecognised mail; keep only its sender domain class and forwarded flag.

        False for a mail counted before: read again, it is neither counted nor logged.
        """
        if item.message_id:
            if item.message_id in self._mail_missed:
                return False
            self._mail_missed.append(item.message_id)
        self._mail_unrecognized += 1
        self.unrecognized_mails.append({"domain": item.domain, "forwarded": item.forwarded})
        if amazon:
            self._count_amazon(recognized=False)
        return True

    def _count_amazon(self, recognized: bool) -> None:
        if recognized:
            self._amazon_misses = 0
            ir.async_delete_issue(self.hass, DOMAIN, "amazon_unrecognized")
            return
        self._amazon_misses += 1
        if self._amazon_misses >= AMAZON_UNRECOGNIZED_LIMIT:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                "amazon_unrecognized",
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="amazon_unrecognized",
            )

    def _mail_changed(self, change: Change) -> None:
        parcel = change.parcel
        if change.old_status is None and parcel.status is ParcelStatus.DELIVERED:
            if change.announce:
                # Delivered as its first status, but news (see ``Change.announce``: a
                # carrier's parcel, or a further box of a shop order): told once like a
                # change to "delivered", by the parcel itself. Nobody told anything about
                # it before, so it had no status: "unknown".
                self._fire(parcel, ParcelStatus.UNKNOWN)
            else:
                self._untold(parcel)
        if change.told and parcel.tracking_ref is not None:
            # The order took in a carrier's parcel whose delivery was announced already
            # (see ``Change.told``): its own step is an event below, but the box is not
            # pushed again, also not after a restart emptied the push memory.
            box = (parcel.tracking_carrier, parcel.tracking_ref, self._audience(parcel))
            self._box_told[box] = parcel.status
        elif change.told and parcel.status is not None:
            # (a box without a carrier number: Amazon's own delivery)
            self._told_along[parcel.number] = parcel.status
        if change.old_status is None:
            if parcel.status is not ParcelStatus.DELIVERED and _news(change):
                # A mail created the parcel: its first status is news ("Bestellt",
                # "Unterwegs", …). It had none before: "unknown". After the marks above,
                # so a parcel that came along in a told box is not pushed again.
                self._fire(parcel, ParcelStatus.UNKNOWN)
        elif parcel.status is not None and change.old_status is not parcel.status:
            self._fire(parcel, change.old_status)

    # ----- polling -----
    def _check_ups_budget(self, now: datetime) -> None:
        """Once UPS calls are possible again (new month, higher budget), poll waiting parcels."""
        ups = self.carriers.get("ups")
        if isinstance(ups, UpsCarrier) and not ups.exhausted(now):
            ir.async_delete_issue(self.hass, DOMAIN, "ups_budget")
            for parcel in self.store.parcels.values():
                if parcel.last_error == "ups_budget":
                    parcel.next_poll_at = None

    def _budget_used_up(self, parcel: Parcel, now: datetime) -> None:
        """UPS only from mails until the month is over."""
        parcel.last_error = "ups_budget"
        parcel.next_poll_at = next_month_start(now)
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            "ups_budget",
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="ups_budget",
        )

    def _pollable(self, parcel: Parcel) -> bool:
        """A carrier can be asked (UPS only while its API is configured)."""
        target = parcel.poll_target
        if target is None:
            return False
        return target[0] not in OPTIONAL_API_CARRIERS or target[0] in self.carriers

    def _share_poll(self, parcel: Parcel, now: datetime) -> None:
        """Give what a lookup told about a shop order to the other orders of its box.

        One box may hold several orders (an AliExpress "Packstück" mail names them all):
        each carries the same carrier number. The carrier is asked once per cycle, for
        the first order that is due, and its answer (or its failure and the time of the
        next try) goes to the others, so none of them is asked on its own. Each order
        fires its own status event; see ``_announce`` for the one notification. Orders
        that are delivered are left as they are, like every delivered parcel (not one
        that was only closed on its own). A failure for one of them is that order's
        alone, as in ``_poll_safely``.
        """
        if parcel.tracking_ref is None:
            return
        answer = self._answer
        for other in self.store.parcels.values():
            if (
                other is parcel
                or other.tracking_ref is None
                or other.poll_target != parcel.poll_target
                or (other.status is ParcelStatus.DELIVERED and not other.assumed_delivered)
            ):
                continue
            try:
                other.last_poll_at = parcel.last_poll_at
                if answer is not None:
                    self._success(other, now, *answer)
                else:
                    other.last_error = parcel.last_error
                    other.error_streak = parcel.error_streak
                    other.first_error_at = parcel.first_error_at
                other.next_poll_at = parcel.next_poll_at
            except Exception:  # noqa: BLE001 - one odd order must not stop the refresh
                _LOGGER.exception("Unexpected error polling %s", other.number)
                key = other.tracking_carrier or "unknown"
                self._fail(other, now, key, "unavailable", backoff_only=True)

    def _askable(self, parcel: Parcel) -> bool:
        """Can anybody be asked about a parcel's number with the current settings?

        Told from the settings alone, never from what a lookup answered last: there is a
        lookup for its carrier (not UPS without its API, not DHL without a key, not a
        carrier without a client of ours), or the parcel is followed through 17track. A
        number whose carrier is not known yet ("Automatisch") may be asked anywhere.
        """
        if parcel.track17 and self.track17 is not None:
            return True
        target = parcel.poll_target
        if target is None:
            return False
        if target[0] is None:
            return True
        carrier = self.carriers.get(target[0])
        return carrier is not None and getattr(carrier, "configured", True) is not False

    def _count_dhl(self, now: datetime) -> None:
        today = dt_util.as_local(now).date()
        if self._dhl_day != today:
            self._dhl_day, self._dhl_calls = today, 0
        self._dhl_calls += 1

    async def _poll_safely(self, parcel: Parcel, now: datetime) -> bool:
        """Poll one parcel, never letting an unexpected error take down the refresh.

        True only when the one-time GLS question (see ``_gls_probe``) found that the
        parcel is tracked already under the 11-digit form of its number.
        """
        tried: list[str] = []
        twin = False
        try:
            await self._poll(parcel, now, tried)
        except Exception:  # noqa: BLE001 - isolate one bad parcel from the rest
            _LOGGER.exception("Unexpected error polling %s", parcel.number)
            self._fail(parcel, now, parcel.carrier or "unknown", "unavailable", backoff_only=True)
        else:
            # Only after the regular candidates (DHL) said they do not know the number.
            if parcel.last_error in _NO_CARRIER_ERRORS and self._gls_probe_due(parcel):
                twin = await self._gls_probe(parcel, now, tried)
        if "ups" in tried:
            self._ups_floor(parcel, now)
        if "gls" in tried:
            self._gls_floor(parcel, now)
        return twin

    @staticmethod
    def _gls_floor(parcel: Parcel, now: datetime) -> None:
        """GLS' open lookup is never asked again sooner than 30 minutes, whatever went
        wrong (error backoff, a short Retry-After)."""
        if parcel.next_poll_at is not None and parcel.next_poll_at < now + GLS_MIN_INTERVAL:
            parcel.next_poll_at = now + GLS_MIN_INTERVAL

    def _ups_floor(self, parcel: Parcel, now: datetime) -> None:
        """Every UPS call costs budget: never ask again sooner than the UPS interval,
        whatever went wrong (not found, errors, backoff)."""
        if parcel.next_poll_at is None:
            return
        # Only UPS's own status counts: a 17track "out for delivery" must not make the
        # paid UPS calls more frequent. No own status yet: the default interval (4 h).
        own = strip_enrichment(parcel.result)
        interval = poll_interval(own.status if own else None, now, "ups")
        if interval is not None and parcel.next_poll_at < now + interval:
            parcel.next_poll_at = now + interval

    async def _poll(self, parcel: Parcel, now: datetime, tried: list[str]) -> None:
        if not self._pollable(parcel):
            return
        carrier_key, number = parcel.poll_target
        if carrier_key:
            keys = [carrier_key] if carrier_key in self.carriers else []
        else:
            keys = candidates(number, self.carriers)
        probing = carrier_key is None  # "Automatisch": no carrier failure counted yet
        # Only a guess at Österreichische Post (24 digits, "…AT"): asked until it answers
        # "not found" once, with DHL after it as for an unknown number.
        guess = probing and keys == ["post_at"] and (
            PostAtCarrier.matches(number) is Match.POSSIBLE
        )
        if guess and parcel.last_error == "carrier_not_found":
            keys = []
        # No rule takes the number: DHL is the last candidate (see _dhl_fallback).
        fallback = (not keys or guess) and self._dhl_fallback(parcel)
        if fallback:
            keys = [*keys, "dhl"]
        parcel.last_poll_at = now
        if not keys:
            parcel.last_error = "carrier_not_found"
            parcel.error_streak = 0  # left over when the DHL fallback gave up
            parcel.first_error_at = None
            parcel.next_poll_at = now + timedelta(hours=1)
            return
        last_error = "not_found"
        # With several candidates a failing one must not stop the others.
        deferred: tuple[str, Exception] | None = None
        for key in keys:
            carrier = self.carriers[key]
            tried.append(key)
            if key == "dhl":
                self._count_dhl(now)
            try:
                result = await carrier.fetch(number, self._postcode)
            except NotFound:
                continue
            except BudgetExhausted:
                self._budget_used_up(parcel, now)
                return
            except MissingCredentials:
                last_error = "missing_key"
                continue
            except AuthError:
                self._fail(parcel, now, key, "auth", backoff_only=True)
                self._auth_issue(key)
                return
            except (RateLimited, CarrierUnavailable, ParseError) as err:
                _LOGGER.debug("%s failed for %s: %s", key, parcel.number, err)
                deferred = deferred or (key, err)
                continue
            except Exception:  # noqa: BLE001 - never let one carrier bug break polling
                _LOGGER.exception("Unexpected error polling %s", parcel.number)
                self._fail(parcel, now, key, "unavailable", backoff_only=True)
                return
            else:
                self._success(parcel, now, key, result)
                return
        if deferred is not None:
            key, err = deferred
            if isinstance(err, RateLimited):
                parcel.last_error = "rate_limited"
                parcel.next_poll_at = now + timedelta(seconds=err.retry_after or 3600)
                if fallback:
                    parcel.error_streak += 1  # counts towards DHL_FALLBACK_TRIES
            else:
                self._fail(parcel, now, key, "unavailable", backoff_only=probing)
            return
        if fallback or (guess and keys):
            # DHL does not know it either: unknown as without a key, and never asked again.
            last_error = "carrier_not_found"
            parcel.error_streak = 0
            parcel.first_error_at = None
        parcel.last_error = last_error
        parcel.next_poll_at = now + timedelta(hours=1)

    def _dhl_fallback(self, parcel: Parcel) -> bool:
        """Ask DHL about a number typed in with "Automatisch" that no carrier's rule takes?

        Only with a DHL key, and only until DHL gave an answer: "not found" marks the
        parcel "carrier_not_found" (as without a key), which ends the asking for good, so
        the hourly look at an unknown number and "Aktualisieren" cost no call. While DHL
        cannot be reached it is tried DHL_FALLBACK_TRIES times in all. Parcels that were
        unknown before v0.3.17 carry that marker already and are not asked.
        """
        return (
            parcel.carrier is None
            and parcel.tracking_ref is None
            and parcel.carrier_mode == "auto"
            and parcel.last_error != "carrier_not_found"
            and parcel.error_streak < DHL_FALLBACK_TRIES
            and getattr(self.carriers.get("dhl"), "configured", False)
        )

    def _gls_probe_due(self, parcel: Parcel) -> bool:
        """Ask GLS the one-time question about a 12-digit number typed in with "Automatisch"?

        12 digits are a GLS parcel number with its check digit, a DHL number or an eBay
        item number, so no rule makes GLS a candidate for them. Only a parcel added by
        hand or service with "Automatisch" that has no carrier yet is asked about, never
        one a mail created and never a shop order. An answer ends the asking for good
        (``Parcel.gls_probes``, stored); while GLS cannot be reached it is tried
        GLS_PROBE_TRIES times in all. Parcels stored unresolved by an older version carry
        no count and get the same single question.
        """
        return (
            parcel.carrier is None
            and parcel.tracking_ref is None
            and parcel.carrier_mode == "auto"
            and parcel.gls_probes < GLS_PROBE_TRIES
            and has_check_digit(parcel.number)
            and callable(getattr(self.carriers.get("gls"), "probe", None))
        )

    async def _gls_probe(self, parcel: Parcel, now: datetime, tried: list[str]) -> bool:
        """Ask GLS with all 12 digits; a hit makes the parcel an ordinary GLS parcel.

        Called after the regular poll left the parcel without a carrier. "Not found"
        leaves it exactly as that poll left it. So does a GLS that cannot be reached or
        limits the rate: no carrier failure, no repair issue, and the next try comes with
        the parcel's next regular poll (never sooner than GLS_MIN_INTERVAL, see
        ``_gls_floor``, and not before a Retry-After is over).

        Returns True when GLS knows the parcel but its 11-digit form is tracked already:
        the parcel then stays as it is and no second GLS entry appears (``async_add``
        refuses the new parcel as a duplicate).
        """
        tried.append("gls")
        parcel.gls_probes += 1
        try:
            result = await self.carriers["gls"].probe(parcel.number)
        except NotFound:
            parcel.gls_probes = GLS_PROBE_TRIES
            return False
        except RateLimited as err:
            _LOGGER.debug("GLS did not answer the question about %s: %s", parcel.number, err)
            wait = now + timedelta(seconds=err.retry_after or 0)
            if parcel.next_poll_at is not None and parcel.next_poll_at < wait:
                parcel.next_poll_at = wait
            return False
        except CarrierError as err:
            _LOGGER.debug("GLS did not answer the question about %s: %s", parcel.number, err)
            return False
        except Exception:  # noqa: BLE001 - a bug here must not touch the parcel's own state
            _LOGGER.exception("Unexpected error asking GLS about %s", parcel.number)
            return False
        parcel.gls_probes = GLS_PROBE_TRIES
        if self._gls_other_form(parcel.number) is not None:
            return True
        self._success(parcel, now, "gls", result)
        return False

    def _fail(
        self, parcel: Parcel, now: datetime, key: str, code: str, backoff_only: bool = False
    ) -> None:
        parcel.last_error = code
        parcel.error_streak += 1
        parcel.first_error_at = parcel.first_error_at or now
        parcel.next_poll_at = now + backoff(parcel.error_streak)
        if backoff_only:
            return
        first = self._first_fail.setdefault(key, now)
        if now - first >= CARRIER_BROKEN_AFTER:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                f"carrier_broken_{key}",
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="carrier_broken",
                translation_placeholders={"carrier": self.carriers[key].name},
            )

    def _forget_idle_carriers(self) -> None:
        """Drop the failure memory and the repair issue of carriers nobody asks any more.

        Called when a parcel was removed or marked as received: without a parcel to ask
        about, no answer would ever clear ``carrier_broken_<key>`` (see ``_success``).
        A parcel without a carrier yet ("Automatisch") may be asked at any of them.
        """
        asked: set[str | None] = set()
        for parcel in self.store.parcels.values():
            if parcel.status is not ParcelStatus.DELIVERED and self._pollable(parcel):
                asked.add(parcel.poll_target[0])
        if None in asked:
            return
        for key in self.carriers:
            if key not in asked:
                self._first_fail.pop(key, None)
                ir.async_delete_issue(self.hass, DOMAIN, f"carrier_broken_{key}")

    def _success(self, parcel: Parcel, now: datetime, key: str, result: TrackingResult) -> None:
        self._answer = (key, result)
        self._first_fail.pop(key, None)
        ir.async_delete_issue(self.hass, DOMAIN, f"carrier_broken_{key}")
        if key in ("dhl", "ups"):
            ir.async_delete_issue(self.hass, DOMAIN, f"{key}_auth")
        if parcel.manual_delivered:
            # Marked as received by hand: the answer changes nothing (see
            # async_mark_delivered), and the carrier is not asked again.
            parcel.next_poll_at = None
            return
        # An order closed on its own: a live "delivered" gives it its time of delivery
        # (no event: delivered before and after). Any other status opens it again, told
        # like every status change, but only if it tells something newer than the
        # closing: a carrier that goes on saying what it said before changes nothing.
        before = parcel.carrier_status
        parcel.carrier_status = result.status
        if self._keeps_closing(parcel, result, before):
            parcel.last_error = None
            parcel.error_streak = 0
            parcel.first_error_at = None
            parcel.next_poll_at = self._next_poll(result.status, now, key)
            return
        parcel.assumed_delivered = False
        known = strip_enrichment(parcel.result)  # the carrier's or a mail's own values
        if (
            key in KEEP_STATUS_CARRIERS
            and result.status is ParcelStatus.UNKNOWN
            and known is not None
            and known.status is not ParcelStatus.UNKNOWN
        ):
            # A step the carrier's page added and nobody knows yet: what was known stays,
            # with the carrier's history (the step was warned about in the log).
            result = replace(
                result,
                status=known.status,
                status_text=known.status_text,
                eta_date=result.eta_date or known.eta_date,
                eta_latest=result.eta_latest or known.eta_latest,
                eta_from=result.eta_from or known.eta_from,
                eta_to=result.eta_to or known.eta_to,
                delivered_at=known.delivered_at,
            )
        answered = result.status  # (how often to ask: what the carrier itself said)
        if shop := self._on_way_by_shop(parcel, known, result):
            result = kept_on_way(result, known, shop)
        if (
            result.status is ParcelStatus.EXCEPTION
            and result.tour_aborted_at is not None
            and known is not None
            and known.eta_date is not None
            and known.eta_date > dt_util.as_local(result.tour_aborted_at).date()
        ):
            # Only the day of the aborted tour no longer holds: a later one stays. If a mail
            # told it ("Neuer Zustelltermin", on that day "kommt heute"), the parcel is on its
            # way again, whether it was read before or after this answer, and the problem is
            # not announced once more. ("Out for delivery" before that day was the aborted tour.)
            if known.status is ParcelStatus.IN_TRANSIT or (
                known.status is ParcelStatus.OUT_FOR_DELIVERY
                and known.eta_date <= dt_util.as_local(now).date()
            ):
                result = replace(
                    result, status=known.status, status_text=known.status_text
                )
            result = replace(
                result,
                eta_date=known.eta_date,
                eta_latest=known.eta_latest,
                eta_from=known.eta_from,
                eta_to=known.eta_to,
            )
        if (
            result.status is ParcelStatus.OUT_FOR_DELIVERY
            and known is not None
            and parcel.soon_until is not None
            and known.eta_to == parcel.soon_until
            and now < parcel.soon_until
        ):
            # The window of a "wird gleich zugestellt" (minutes from the mail on) is
            # closer than any the carrier computes: it holds until it is over.
            result = replace(
                result,
                eta_date=known.eta_date,
                eta_latest=known.eta_latest,
                eta_from=known.eta_from,
                eta_to=known.eta_to,
            )
        elif (
            key in MAIL_ETA_CARRIERS
            and result.eta_date is None
            and known is not None
            and known.eta_date is not None
            and result.status not in NO_ETA_STATUSES
        ):
            # Hermes never tells a day, GLS not always, DPD (my.dpd.de) only for "out for
            # delivery": keep the day a mail or an earlier lookup named, but not once the
            # parcel is delivered, waits for pickup or ran into a problem (that day no
            # longer holds).
            result = replace(
                result,
                eta_date=known.eta_date,
                eta_latest=known.eta_latest,
                eta_from=known.eta_from,
                eta_to=known.eta_to,
            )
        elif (
            key == "dpd"
            and known is not None
            and known.eta_from is not None
            and known.eta_to is not None
            and result.eta_date is not None
            and result.eta_date == known.eta_date
            and result.eta_date >= dt_util.as_local(now).date()
            and result.eta_from is None
            and result.eta_to is None
            and result.status not in NO_ETA_STATUSES
        ):
            # DPD's lookup (my.dpd.de) names the day once the parcel is out for delivery,
            # but never a window, so a known one is the one its mail of that day gave: it
            # stays with that day until the day is over; the same holds for a window
            # mydpd.at named before. (GLS names windows itself: one it no longer names is
            # gone.)
            result = replace(result, eta_from=known.eta_from, eta_to=known.eta_to)
        elif (
            key in KEEP_ETA_UNTIL_DAY_CARRIERS
            and known is not None
            and known.eta_date is not None
            and result.eta_date in (None, known.eta_date)
            and result.eta_from is None
            and result.eta_to is None
            and result.status not in NO_ETA_STATUSES
            and known.eta_date >= dt_util.as_local(now).date()
        ):
            # DHL may take its estimate back and compute it anew: the day and window
            # named before stay while the parcel is on its way, until that day is over.
            # An answer with the same day but without window keeps the window too.
            result = replace(
                result,
                eta_date=known.eta_date,
                eta_latest=known.eta_latest,
                eta_from=known.eta_from,
                eta_to=known.eta_to,
            )
        if (
            result.status is ParcelStatus.AWAITING_PICKUP
            and known is not None
            and known.status is ParcelStatus.AWAITING_PICKUP
        ):
            # Still waiting at the pickup point: the place and the last day a mail or an
            # earlier lookup named stay, as long as the carrier names none of its own
            # (Hermes names neither; Amazon's pickup mail does). Any other status drops them.
            # DHL names only the town, a DHL mail the branch with its street: the place
            # known before stays (it is the town again if DHL named it before). A parcel
            # moved on while waiting (a full Packstation, then a branch) keeps the old place
            # until the next mail names the new one: DHL's town cannot tell them apart.
            exact = known.pickup_point if key == "dhl" else None
            result = replace(
                result,
                pickup_point=exact or result.pickup_point or known.pickup_point,
                pickup_until=result.pickup_until or known.pickup_until,
            )
        # 17track only fills what the carrier left empty (place, day/window, history).
        result = with_track17(result, parcel.track17_result)
        if result.status is ParcelStatus.DELIVERED:
            parcel.track17_next_at = None
        old = parcel.status
        took_over = parcel.result is not None and known is None  # shown was 17track's alone
        if parcel.carrier is None:
            parcel.carrier = key
        if parcel.result is None or parcel.result.to_dict() != result.to_dict():
            parcel.last_change_at = now
        parcel.result = result
        parcel.last_error = None
        parcel.error_streak = 0
        parcel.first_error_at = None
        parcel.next_poll_at = self._next_poll(answered, now, key)
        if old is None and result.status is ParcelStatus.DELIVERED:
            self._untold(parcel)
        elif old is None and _first_news(parcel):
            # A mail made the parcel but told no status: the carrier tells the first one.
            self._fire(parcel, ParcelStatus.UNKNOWN)
        if old is not None and old != result.status and self._news(parcel, old, took_over):
            self._fire(parcel, old)

    def _on_way_by_shop(
        self, parcel: Parcel, known: TrackingResult | None, result: TrackingResult
    ) -> TrackingResult | None:
        """The result that tells an order's box is on its way while the carrier's answer only
        announces it (AHEAD_OF_CARRIER_SHOPS); None if there is none.

        The order's own, else that of another order in the same box, whether a mail or an
        earlier answer of the carrier told it ("announced" never takes it back): some
        mails about a box name one of its orders only, and orders of one box are one row on
        the card only while they have one status.
        """
        if (
            parcel.carrier not in AHEAD_OF_CARRIER_SHOPS
            or parcel.tracking_ref is None
            or result.status is not ParcelStatus.PRE_TRANSIT
        ):
            return None
        box = [known] + [
            strip_enrichment(other.result)
            for other in self.store.parcels.values()
            if other is not parcel
            and other.carrier == parcel.carrier
            and other.poll_target == parcel.poll_target
        ]
        return next((r for r in box if r and r.status is ParcelStatus.IN_TRANSIT), None)

    def _next_poll(self, status: ParcelStatus, now: datetime, key: str) -> datetime | None:
        """When a carrier that answered is asked again; None if never."""
        interval = poll_interval(status, now, key)
        if interval and key == "dhl" and self._dhl_calls > DHL_DAILY_SOFT_LIMIT:
            interval *= 2
        return now + interval if interval else None

    @staticmethod
    def _keeps_closing(
        parcel: Parcel, result: TrackingResult, before: ParcelStatus | None
    ) -> bool:
        """Does an order closed on its own stay closed after this answer?

        It does while the answer is not "delivered" and tells nothing newer than the
        closing: the same status as the answer ``before`` it (stored with the order,
        so this holds after a restart; None if there was none, and then every status
        is new), and no history line dated after the closing (``tells_newer``). So the
        shop's word holds against a carrier stuck on "Unterwegs", and the order is
        opened again as soon as the carrier moves on or answers for the first time.
        """
        if not parcel.assumed_delivered or result.status is ParcelStatus.DELIVERED:
            return False
        return result.status is before and not tells_newer(parcel, result.events)

    def _news(self, parcel: Parcel, old: ParcelStatus, took_over: bool) -> bool:
        """Is the carrier's new status worth a status event?

        A parcel shown from 17track alone may be ahead of the carrier. When the carrier's
        first own answer is a step backwards (PROGRESS_STEP), that is no news: no event,
        and the status 17track had announced is remembered, so the carrier reaching it
        later is not announced a second time. Kept in memory only: after a restart in
        between, that one status is announced again.
        """
        status = parcel.result.status
        # A problem the carrier reports is always announced, also right at the takeover.
        if (
            took_over
            and status is not ParcelStatus.EXCEPTION
            and PROGRESS_STEP[status] < PROGRESS_STEP[old]
        ):
            self._announced[parcel.number] = old
            return False
        announced = self._announced.get(parcel.number)
        if announced is not None and PROGRESS_STEP[status] >= PROGRESS_STEP[announced]:
            del self._announced[parcel.number]  # caught up (or beyond): normal from now on
        return status is not announced

    def _untold(self, parcel: Parcel) -> None:
        """A parcel's very first status is "delivered": no news, nobody is told.

        Remembered for the next ``_settle_orders`` and, stored, for an order that takes
        the parcel in later (``Parcel.delivery_announced``): it tells the delivery then.
        """
        self._untold_delivery.add(parcel.number)
        parcel.delivery_announced = False

    def _fire(self, parcel: Parcel, old: ParcelStatus) -> None:
        """A parcel's status changed: announce it, or keep it until announcing starts.

        Kept in the parcel; every caller saves the store afterwards.
        """
        if self._announcing:
            self._announce(parcel, old)
        elif parcel.unannounced_from is None:
            parcel.unannounced_from = old
        elif parcel.status is parcel.unannounced_from:
            # Back at the status it had before the first change: nothing to tell, and
            # nothing told along in a box any more (a later step there is its own news).
            parcel.unannounced_from = None
            self._told_along.pop(parcel.number, None)
        # Otherwise several changes in a row become one, from the oldest status to
        # the latest.

    def _fire_added(self, parcel: Parcel) -> None:
        """A parcel is new in the store: tell automations (``parcel_tracker_parcel_added``).

        Only what the sensors show as well: the display name (a gift's is its gift name,
        never the real one), no title, no link, no mail subject.
        """
        self.hass.bus.async_fire(
            EVENT_PARCEL_ADDED,
            {
                "entry_id": self.entry.entry_id,
                "number": parcel.number,
                "name": self.display_name(parcel),
                "carrier": parcel.carrier,
                # Whom it belongs to (person entity ID), None for everybody.
                "owner": self.effective_owner(parcel),
                "gift": parcel.gift,
                # Sent by the user (a DHL receipt of a handover), not coming to the home.
                "outgoing": parcel.outgoing,
            },
        )

    def _added_since(self, known: Collection[str]) -> list[Parcel]:
        """The entries stored now that are new to ``known`` (the numbers stored before).

        A mail import creates its entries deep in ``mail.apply`` (a new parcel, an order,
        a further box): comparing the numbers before and after is the one place that sees
        each of them. An entry folded into another one within the same import is gone
        again; a mail that only changes an entry or is merged into one that exists adds
        no number. One box, one event: a new order that took in a parcel stored before
        (it carries that parcel's number, and the parcel is gone) is no new box - the
        parcel was announced already.
        """
        return [
            parcel
            for number, parcel in self.store.parcels.items()
            if number not in known
            and not (
                parcel.tracking_ref in known and parcel.tracking_ref not in self.store.parcels
            )
        ]

    def _fire_added_all(self, parcels: list[Parcel]) -> None:
        """Announce the new entries (``_added_since``), except items cancelled from an
        order (``cancelled_part``): they tell what will not come, not a new parcel."""
        for parcel in parcels:
            if not cancelled_part(parcel):
                self._fire_added(parcel)

    def _announce(self, parcel: Parcel, old: ParcelStatus) -> None:
        r = parcel.result
        if r.status is ParcelStatus.DELIVERED and not parcel.assumed_delivered:
            # Stored with the parcel (every caller saves afterwards): told for good.
            parcel.delivery_announced = True
        # One box, several orders (they share a carrier number), or a carrier's parcel
        # and the order that took it in: the event below is each entry's own, the
        # notification is the box's. An order does not push a status that was pushed
        # for its box already - to the same targets: orders of two persons in one box
        # tell each person once, and two owners without targets of their own share
        # the general targets' one push. Only a notification that really went out counts: an
        # assumed closing or a hand mark of one order says nothing about the box.
        # The event marks a status the box told already (``repeat``), pushed or not, so an
        # automation can leave it out like the built-in push: the blueprint and the device
        # triggers know no owners and tell a box once.
        shared = parcel.tracking_ref is not None and parcel.carrier in SHOP_CARRIERS
        try:
            box = self._box_key(parcel)
        except Exception:  # noqa: BLE001 - odd stored targets: the event still goes out
            box = None  # (and no push: it could not find its targets either)
        pushed = (
            # (told by the order whose box it came along in, see ``_mail_changed``)
            self._told_along.pop(parcel.number, None) is r.status
            or (shared and box is not None and self._box_told.get(box) is r.status)
        )
        ref = (parcel.tracking_carrier, parcel.tracking_ref)
        repeat = pushed or (shared and self._box_fired.get(ref) is r.status)
        if shared and not (parcel.assumed_delivered or parcel.manual_delivered):
            # (like the push: an assumed closing or a hand mark says nothing about the box)
            self._box_fired[ref] = r.status
        self.hass.bus.async_fire(
            EVENT_STATUS_CHANGED,
            {
                # Whose parcel it is: the device triggers filter by it (see device_trigger).
                "entry_id": self.entry.entry_id,
                "number": parcel.number,
                "name": self.display_name(parcel),
                "carrier": parcel.carrier,
                "carrier_name": carrier_name(parcel),
                "old_status": old.value,
                "new_status": r.status.value,
                # The event of the options the new status belongs to: the status, but
                # "ordered" or "announced" for "pre_transit" (see ``notify_event``).
                "event": notify_event(parcel),
                "eta_date": r.eta_date.isoformat() if r.eta_date else None,
                "eta_from": r.eta_from.isoformat() if r.eta_from else None,
                "eta_to": r.eta_to.isoformat() if r.eta_to else None,
                "location": r.location,
                # True for a shop order closed without a delivery mail ("delivered" is
                # only assumed); such a change is never pushed.
                "assumed": parcel.assumed_delivered,
                # True when the user marked the parcel as received ("Erhalten"); such a
                # change is never pushed either.
                "manual": parcel.manual_delivered,
                # Whom it belongs to (person entity ID), None for everybody.
                "owner": self.effective_owner(parcel),
                # A gift (its name is the gift name then); whom it is for is never told.
                "gift": parcel.gift,
                # Sent by the user: the built-in push only tells its arrival.
                "outgoing": parcel.outgoing,
                # The parcel's box told this status already (see above).
                "repeat": repeat,
            },
        )
        if not pushed and box is not None:
            if self._notify(parcel, old):
                self._box_told[box] = r.status
            else:
                self._box_told.pop(box, None)
        # A sent parcel arrives once (pushed or not, e.g. "delivered" not chosen): a later
        # arrival after a step back of the carrier is not told again. Stored with the parcel
        # (every caller saves afterwards).
        if parcel.outgoing and r.status in (ParcelStatus.DELIVERED, ParcelStatus.AWAITING_PICKUP):
            parcel.arrival_told = True

    def _arriving_soon(self, parcel: Parcel) -> None:
        """A mail said the parcel comes within minutes (``Change.soon``): tell it, or keep
        it until announcing starts."""
        if self._announcing:
            self._announce_soon(parcel)
        else:
            self._soon_waiting.add(parcel.number)

    def _announce_soon(self, parcel: Parcel) -> None:
        """``parcel_tracker_arriving_soon`` and the push "Kommt gleich", while it holds.

        No status change: the parcel stays "out for delivery", its window is the one of
        the mail. Same fields as the status event, without the statuses. Nothing once the
        window is over or the parcel moved on (delivered while Home Assistant started).
        Never raises: the mail it came with is applied already.
        """
        if not _soon_holds(parcel):
            return
        try:
            self._fire_soon(parcel, parcel.result)
        except Exception as err:  # noqa: BLE001 - one parcel must not stop the import
            # Only the error type: no parcel data in the log.
            _LOGGER.warning("Could not announce an arriving parcel (%s)", type(err).__name__)

    def _fire_soon(self, parcel: Parcel, r: TrackingResult) -> None:
        self.hass.bus.async_fire(
            EVENT_ARRIVING_SOON,
            {
                "entry_id": self.entry.entry_id,
                "number": parcel.number,
                "name": self.display_name(parcel),
                "carrier": parcel.carrier,
                "carrier_name": carrier_name(parcel),
                "event": "arriving_soon",
                "eta_from": r.eta_from.isoformat() if r.eta_from else None,
                "eta_to": r.eta_to.isoformat() if r.eta_to else None,
                "owner": self.effective_owner(parcel),
                "gift": parcel.gift,
                "outgoing": parcel.outgoing,
            },
        )
        if not parcel.outgoing:
            self._push(
                parcel,
                "arriving_soon",
                lambda: build_soon_notification(parcel, dt_util.now(), self.hide_names),
            )

    def _audience(self, parcel: Parcel) -> tuple[str, ...]:
        """The notify targets a push about this parcel goes to (its owner's or the general)."""
        return tuple(sorted(self.push_targets(parcel)))

    def push_targets(self, parcel: Parcel) -> list[str]:
        """Where a push about this parcel goes: its owner's targets (``owner_targets``)
        without those of the persons a gift is for (``Parcel.gift_for``). A general target
        no person is set up with cannot be told apart and stays."""
        targets = self.owner_targets(self.effective_owner(parcel))
        if not parcel.gift or not parcel.gift_for:
            return targets
        theirs = {
            target
            for person in self.persons()
            if person.person in parcel.gift_for
            for target in person.notify_targets
        }
        return [target for target in targets if target not in theirs]

    def _box_key(self, parcel: Parcel) -> tuple[str | None, str, tuple[str, ...]]:
        """The push memory's key: the box (the carrier's number of a shop order, else
        the parcel's own) and whom it is told to (the targets of its effective owner)."""
        audience = self._audience(parcel)
        if parcel.tracking_ref is not None and parcel.carrier in SHOP_CARRIERS:
            return (parcel.tracking_carrier, parcel.tracking_ref, audience)
        return (parcel.carrier, parcel.number, audience)

    # ----- push notifications -----
    def _notify(self, parcel: Parcel, old: ParcelStatus) -> bool:
        """Push the status change to the chosen notify entities and classic services;
        True if a notification was built and handed to the sender.

        Called exactly where the status event fires. The text is built right away
        (from the parcel as it is now); sending runs in a task of its own, so it can
        neither delay nor break the refresh or the caller. An order closed without a
        delivery mail is never pushed (``build_notification`` gives no text for it).
        """
        # A sent parcel only tells its arrival, chosen with "delivered" (see
        # ``build_notification``).
        event = "delivered" if parcel.outgoing else notify_event(parcel)
        # "Kommt gleich" follows right away (``_soon_now``) and says more: one push, if
        # that is chosen.
        soon = event == "out_for_delivery" and parcel.number in self._soon_now
        return self._push(
            parcel,
            event,
            lambda: build_notification(parcel, old, dt_util.now(), self.hide_names),
            instead="arriving_soon" if soon else None,
        )

    def _push(
        self,
        parcel: Parcel,
        event: str | None,
        build: Callable[[], tuple[str, str] | None],
        instead: str | None = None,
    ) -> bool:
        """Push what ``build`` makes to the parcel's targets if ``event`` is chosen in the
        options, and ``instead`` (an event pushed right after this one) is not; True if a
        notification was built and handed to the sender."""
        try:
            targets = self.push_targets(parcel)
            chosen = self._notify_events
            if not targets or event not in chosen or instead in chosen:
                return False
            built = build()
            tag = notification_tag(parcel.number)
        except Exception as err:  # noqa: BLE001 - a notification must never break a refresh
            # Only the error type: no parcel data in the log.
            _LOGGER.warning("Could not build a notification (%s)", type(err).__name__)
            return False
        if built is None:
            return False
        coro = None
        try:
            coro = self._send_notification(targets, *built, tag)
            self.entry.async_create_task(
                self.hass, coro, f"{DOMAIN} notification", eager_start=False
            )
        except Exception as err:  # noqa: BLE001 - a notification must never break a refresh
            if coro is not None:
                coro.close()  # never started: nothing is left un-awaited
            _LOGGER.warning("Could not start sending a notification (%s)", type(err).__name__)
            return False
        return True

    async def _send_notification(
        self, targets: list[str], title: str, message: str, tag: str
    ) -> None:
        """One service call per target, so one broken or hanging target does not keep
        the others from getting the message. Never raises.

        A notify entity gets ``notify.send_message``; a classic service
        (``service:<name>``) is called as ``notify.<name>`` with title and message.
        Only the classic services of the Home Assistant app also get ``tag``, so the
        later notification of a parcel replaces the earlier one on the phone.
        """

        async def send(service: str, data: dict[str, Any]) -> None:
            async with asyncio.timeout(NOTIFY_TIMEOUT):
                await self.hass.services.async_call("notify", service, data, blocking=True)

        # Skipped quietly: removed entities (no state), unavailable ones, and classic
        # services that are not registered (any more, or not yet).
        calls: list[tuple[str, dict[str, Any]]] = []
        for target in targets:
            if not isinstance(target, str):
                continue
            if target.startswith(NOTIFY_SERVICE_PREFIX):
                name = service_name(target)
                if name is None or not self.hass.services.has_service("notify", name):
                    continue
                data: dict[str, Any] = {"title": title, "message": message}
                if name.startswith(NOTIFY_APP_SERVICE_PREFIX):
                    data["data"] = {"tag": tag}
                calls.append((name, data))
            elif (
                state := self.hass.states.get(target)
            ) is not None and state.state != STATE_UNAVAILABLE:
                calls.append(
                    ("send_message", {"entity_id": target, "title": title, "message": message})
                )
        results = await asyncio.gather(*(send(*call) for call in calls), return_exceptions=True)
        errors = [r for r in results if isinstance(r, Exception)]
        if errors:
            # Only counts and error types: no parcel data, no target names in the log.
            _LOGGER.warning(
                "Could not send a notification to %d of %d targets (%s)",
                len(errors),
                len(calls),
                ", ".join(sorted({type(err).__name__ for err in errors})),
            )

    def _auth_issue(self, key: str) -> None:
        if key not in ("dhl", "ups"):
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            f"{key}_auth",
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key=f"{key}_auth",
        )
        if key == "dhl":
            self.entry.async_start_reauth(self.hass)

    # ----- 17track (optional; registration only on explicit request) -----
    def _t17_client(self) -> Track17Client:
        if self.track17 is None:
            raise Track17Disabled("no 17track key configured")
        if self.track17_blocked:
            raise AuthError("17track key rejected; waiting for a reload")
        return self.track17

    def _track17_auth(self) -> None:
        """Key rejected: no more 17track calls until the integration reloads."""
        self.track17_blocked = True
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            "track17_auth",
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key="track17_auth",
        )
        self.async_update_listeners()

    def _quota_issues(self, remain: int) -> None:
        """track17_quota_low at 10 or fewer numbers left, track17_quota_exhausted at none."""
        if remain <= 0:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                "track17_quota_exhausted",
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="track17_quota_exhausted",
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, "track17_quota_exhausted")
        if 0 < remain <= TRACK17_QUOTA_LOW:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                "track17_quota_low",
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="track17_quota_low",
                translation_placeholders={"remain": str(remain)},
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, "track17_quota_low")

    async def async_update_quota(self) -> None:
        """Read the 17track quota (free) for the sensor and the repairs."""
        if self.track17 is None or self.track17_blocked:
            return
        now = dt_util.utcnow()
        self._t17_quota_next = now + TRACK17_QUOTA_INTERVAL
        try:
            quota = await self.track17.getquota()
        except AuthError:
            self._track17_auth()
            return
        except CarrierError as err:
            _LOGGER.debug("17track quota not available: %s", err)
            self._t17_quota_next = now + TRACK17_QUOTA_RETRY
            return
        self.track17_quota = quota
        ir.async_delete_issue(self.hass, DOMAIN, "track17_auth")
        self._quota_issues(quota.remain)
        self.async_update_listeners()

    async def _quota_if_due(self) -> None:
        if self.track17 is None or self.track17_blocked:
            return
        if self._t17_quota_next is None or self._t17_quota_next <= dt_util.utcnow():
            await self.async_update_quota()

    async def _poll_track17(self, now: datetime) -> bool:
        """Ask 17track (free) for registered parcels that are due, in batched calls."""
        if self.track17 is None or self.track17_blocked:
            return False
        due = [
            p
            for p in self.store.parcels.values()
            if p.track17
            and p.track17_next_at is not None
            and p.track17_next_at <= now
            and p.track17_target is not None
        ]
        if not due:
            return False
        try:
            # (each number once: several orders of one box share a registration)
            infos = await self.track17.gettrackinfo(
                list(dict.fromkeys((p.track17_target[1], p.track17_carrier) for p in due))
            )
        except AuthError:
            self._track17_auth()
            return False
        except CarrierError as err:  # network, 5xx, 429, odd answers: back off, never register
            _LOGGER.debug("17track not reachable: %s", err)
            self._t17_streak += 1
            for parcel in due:
                parcel.track17_next_at = now + backoff(self._t17_streak)
            return True
        self._t17_streak = 0
        for parcel in due:
            self._apply_track17(parcel, infos.get(parcel.track17_target[1]), now)
        return True

    def _apply_track17(
        self, parcel: Parcel, info: Track17Info | CarrierError | None, now: datetime
    ) -> None:
        if parcel.manual_delivered:
            # Marked as received by hand: 17track changes nothing and is not asked again.
            parcel.track17_next_at = None
            return
        if isinstance(info, NotRegistered):
            # Gone at 17track: never register again on our own; the card offers it anew.
            parcel.track17 = False
            parcel.track17_next_at = None
            if parcel.carrier == CARRIER_OTHER:
                parcel.last_error = "track17_not_registered"
            else:
                # Nothing of 17track stays behind; the carrier's own error is not touched.
                parcel.track17_result = None
                self._show(parcel, now, strip_enrichment(parcel.result))
            return
        if not isinstance(info, Track17Info):
            # No data yet (-18019909) or an odd answer: quietly again in 6 h.
            parcel.track17_next_at = now + TRACK17_INTERVAL
            return
        if parcel.track17_carrier is None:
            parcel.track17_carrier = info.carrier
        if parcel.carrier == CARRIER_OTHER:
            # 17track is its only source.
            self._show(parcel, now, info.result)
            parcel.last_error = None
        else:
            # Fill the carrier's gaps; without any carrier answer show 17track's whole one.
            before = parcel.track17_result.status if parcel.track17_result else None
            parcel.track17_result = info.result
            base = strip_enrichment(parcel.result)
            if parcel.assumed_delivered:
                # An order closed on its own: what 17track knows replaces the assumption
                # as a whole (the closing is no carrier's answer). While 17track knows
                # nothing, or nothing newer than the closing (see ``_keeps_closing``),
                # the assumption stays and 17track is asked again.
                if info.result.status is ParcelStatus.UNKNOWN or self._keeps_closing(
                    parcel, info.result, before
                ):
                    parcel.track17_next_at = None if info.expired else now + TRACK17_INTERVAL
                    return
                base, parcel.assumed_delivered = None, False
            self._show(parcel, now, with_track17(base, info.result))
        ended = info.expired or parcel.status is ParcelStatus.DELIVERED
        parcel.track17_next_at = None if ended else now + TRACK17_INTERVAL

    def _show(self, parcel: Parcel, now: datetime, result: TrackingResult | None) -> None:
        """Take what a 17track answer made of the parcel's result."""
        old = parcel.status
        before = parcel.result.to_dict() if parcel.result is not None else None
        if before != (result.to_dict() if result is not None else None):
            parcel.last_change_at = now
        parcel.result = result
        if old is None and result is not None and result.status is ParcelStatus.DELIVERED:
            self._untold(parcel)
        elif old is None and result is not None and _first_news(parcel):
            # A mail made the parcel but told no status: 17track tells the first one.
            self._fire(parcel, ParcelStatus.UNKNOWN)
        if old is not None and result is not None and old != result.status:
            self._fire(parcel, old)

    async def _register17(self, number: str, carrier_key: str | None) -> int | None:
        """Register at 17track (costs 1 number); return the carrier code 17track uses."""
        client = self._t17_client()
        code = TRACK17_CARRIER_CODES.get(carrier_key) if carrier_key else None
        try:
            registration = await client.register(number, code)
        except AuthError:
            self._track17_auth()
            raise
        except QuotaExhausted:
            self._quota_issues(0)
            await self.async_update_quota()  # don't leave a stale count on the sensor
            raise
        return registration.carrier or code

    async def async_track17(self, number: str) -> Parcel:
        """Send a tracked parcel to 17track on explicit request."""
        self._t17_client()
        parcel = self.store.parcels[normalize(number)]  # KeyError: not tracked
        # Everything is checked under the lock: a poll or a mail may change the parcel
        # while this call waits.
        async with self._lock:
            if parcel.track17 or self.store.get(parcel.number) is not parcel:
                return parcel  # already registered (nothing to spend), or removed meanwhile
            target = parcel.track17_target
            if target is None or parcel.status is ParcelStatus.DELIVERED:
                raise ValueError("track17_not_possible")
            carrier_key, poll_number = target
            # One box, several orders: the number is registered once (it costs one
            # number of the quota); every further order shares that registration.
            twin = next(
                (
                    p
                    for p in self.store.parcels.values()
                    if p is not parcel and p.track17 and p.track17_target == target
                ),
                None,
            )
            if twin is not None:
                parcel.track17, parcel.track17_carrier = True, twin.track17_carrier
                parcel.track17_next_at = twin.track17_next_at
                parcel.track17_result = twin.track17_result
                await self.store.async_save()
                self.async_set_updated_data(dict(self.store.parcels))
                return parcel
            parcel.track17_carrier = await self._register17(poll_number, carrier_key)
            parcel.track17 = True
            if parcel.last_error == "track17_not_registered":
                parcel.last_error = None
            parcel.track17_next_at = dt_util.utcnow() + TRACK17_FIRST_POLL
            await self.store.async_save()
            self.async_set_updated_data(dict(self.store.parcels))
        await self.async_update_quota()
        return parcel

    async def _add_other(
        self, number: str, name: str | None, owner: str | None = None, outgoing: bool = False
    ) -> Parcel:
        """A carrier without own connection: adding it registers it at 17track first."""
        self._t17_client()
        async with self._lock:
            if self.store.get(number) is not None:
                raise DuplicateParcel(number)  # before registering: nothing spent
            code = await self._register17(number, None)
            now = dt_util.utcnow()
            given = (name or "").strip() or None
            parcel = Parcel(
                number=number,
                carrier=CARRIER_OTHER,
                carrier_mode="manual",
                name=given,
                name_manual=given is not None,
                added_at=now,
                last_change_at=now,
                track17=True,
                track17_carrier=code,
                track17_next_at=now + TRACK17_FIRST_POLL,
                gift=self.gift_mode and not outgoing,  # (a sent parcel is never a gift)
                outgoing=outgoing,
            )
            if owner is not None:
                self._give_owner(parcel, owner)
            self.store.add(parcel)
            await self.store.async_save()
            self.async_set_updated_data(dict(self.store.parcels))
            self._fire_added(parcel)
        await self.async_update_quota()
        return parcel

    # ----- diagnostics -----
    def diagnostics(self) -> dict[str, Any]:
        """Runtime state for the diagnostics download: counters, times and flags only."""
        today = dt_util.as_local(dt_util.utcnow()).date()
        quota = self.track17_quota
        return {
            "pending_announcements": sum(
                1
                for parcel in self.store.parcels.values()
                if parcel.unannounced_from is not None
                and parcel.status is not parcel.unannounced_from
            ),
            "dhl_calls_today": self._dhl_calls if self._dhl_day == today else 0,
            "track17": {
                "configured": self.track17 is not None,
                "blocked": self.track17_blocked,
                "quota": (
                    {"total": quota.total, "used": quota.used, "remain": quota.remain}
                    if quota is not None
                    else None
                ),
                "quota_next_check": (
                    self._t17_quota_next.isoformat() if self._t17_quota_next else None
                ),
                "error_streak": self._t17_streak,
            },
            "mail_import": {
                **self._mailbox_state(self._mailboxes[0]),
                "interval_minutes": int(self._mail_interval.total_seconds() // 60),
                "recognized": self._mail_recognized,
                "unrecognized": self._mail_unrecognized,
                "amazon_misses": self._amazon_misses,
                "known_message_ids": len(self.store.message_ids),
                "last_unrecognized": [dict(item) for item in self.unrecognized_mails],
                # In the order of the options.
                "further_mailboxes": [self._mailbox_state(box) for box in self._mailboxes[1:]],
            },
        }

    def _mailbox_state(self, box: _Mailbox) -> dict[str, Any]:
        """The state of one mailbox for the diagnostics: never its key, host or user."""
        filing = getattr(box.client, "filing_state", None)
        security = getattr(box.client, "security", None)
        return {
            "configured": box.client is not None,
            "position": box.position,  # "(mailbox 2)" in the log
            # Only whether another folder than INBOX is read, never its name.
            "custom_folder": getattr(box.client, "custom_folder", False) is True,
            # Only whether another port than 993 is used, never the port; the kind
            # of connection is one of three fixed words.
            "custom_port": getattr(box.client, "custom_port", False) is True,
            "security": security if security in IMAP_SECURITIES else None,
            # Only whether unclear parcels go to a person of this mailbox, never who.
            "default_owner": self._mailbox_owner([box.key]) is not None,
            "last_run": box.last.isoformat() if box.last else None,
            # After an error this is the end of the backoff (see error_streak).
            "next_run": box.next.isoformat() if box.next else None,
            "last_error": box.error,
            "last_error_kind": box.error_kind,
            "error_streak": box.streak,
            # How mails were filed: MOVE/UIDPLUS, the server's namespace prefix and
            # delimiter (fixed words only), whether the two folders were found or
            # created, the last filing problem. None without a mailbox.
            "filing": filing() if callable(filing) else None,
            # Deleting recognised mails: only whether it is on and how many went the
            # last time (None: not run yet or failed), never the days or a folder.
            "delete_processed": {
                "enabled": box.client is not None and self._purge_enabled,
                "last_deleted": box.purge_last,
            },
        }

    # ----- public API used by services -----
    def _check_owner(self, person: str) -> None:
        """An owner is "all" or a person set up here that exists in Home Assistant."""
        if person != DEFAULT_OWNER and not (
            person in {cfg.person for cfg in self.persons()}
            and self.hass.states.get(person) is not None
        ):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="owner_unknown"
            )

    @staticmethod
    def _give_owner(parcel: Parcel, person: str) -> None:
        parcel.owner = None if person == DEFAULT_OWNER else person
        parcel.owner_manual = True  # a mail never overwrites it

    async def async_set_owner(
        self, number: str, person: str, user_id: str | None = None
    ) -> None:
        """Hand a parcel to a person ("all": to everybody). KeyError: not tracked."""
        async with self._lock:  # not while a refresh or a mail works on the parcels
            parcel = self.store.parcels[normalize(number)]
            # One box, one push: every entry of the same box changes hands together.
            group = [parcel]
            if parcel.tracking_ref is not None and parcel.tracking_carrier is not None:
                group += [
                    p
                    for p in self.store.parcels.values()
                    if p is not parcel
                    and (p.tracking_carrier, p.tracking_ref)
                    == (parcel.tracking_carrier, parcel.tracking_ref)
                ]
            # Only the parcel asked for is refused when it is a gift the user may not
            # change; a gift in the same box is left as it is, without a word (that
            # would tell there is a gift in it).
            self._guard_gift(parcel, user_id, "gift_owner_not_allowed")
            group = [
                item for item in group if item is parcel or self._may_change_gift(item, user_id)
            ]
            self._check_owner(person)
            for item in group:
                self._give_owner(item, person)
            await self.store.async_save()
            self.async_set_updated_data(dict(self.store.parcels))

    async def async_add(
        self,
        number: str,
        carrier: str,
        name: str | None,
        owner: str | None = None,
        outgoing: bool = False,
    ) -> Parcel:
        """Add a parcel typed in. ``outgoing``: the user sent it, exactly like a parcel a
        receipt of the handover created (see ``Parcel.outgoing``); the Geschenkmodus does
        not make it a gift, as it does not for such a receipt. A number already tracked is
        refused (DuplicateParcel), whatever its direction: ``set_outgoing`` turns that.
        """
        if owner is not None:
            self._check_owner(owner)
        norm = normalize(number)
        keys = candidates(norm, self.carriers)  # raises UnsupportedNumber
        if carrier == CARRIER_OTHER:
            return await self._add_other(norm, name, owner, outgoing)
        mode = "auto" if carrier == CARRIER_AUTO else "manual"
        if carrier == CARRIER_AUTO and not keys and UpsCarrier.matches(norm) is Match.SURE:
            carrier = "ups"  # mail-only until UPS API credentials are configured
        if (
            carrier != CARRIER_AUTO
            and carrier not in self.carriers
            and carrier not in OPTIONAL_API_CARRIERS
        ):
            raise ValueError("unknown_carrier")
        now = dt_util.utcnow()
        given = (name or "").strip() or None
        parcel = Parcel(
            number=norm,
            carrier=None if carrier == CARRIER_AUTO else carrier,
            carrier_mode=mode,
            name=given,
            name_manual=given is not None,  # typed in: shown with "Namen ausblenden" too
            added_at=now,
            last_change_at=now,
            gift=self.gift_mode and not outgoing,  # (a sent parcel is never a gift)
            outgoing=outgoing,
        )
        if owner is not None:
            self._give_owner(parcel, owner)
        async with self._lock:
            if self._gls_twin(parcel) is not None:
                raise DuplicateParcel(norm)
            self.store.add(parcel)  # raises DuplicateParcel
            if (
                parcel.carrier is None
                and not keys
                and not self._dhl_fallback(parcel)
                and not self._gls_probe_due(parcel)
            ):
                parcel.last_error = "carrier_not_found"
                parcel.last_poll_at = now
                parcel.next_poll_at = now + timedelta(hours=1)
            elif parcel.carrier in OPTIONAL_API_CARRIERS and not self._pollable(parcel):
                # UPS without API credentials is never asked: say so the way DHL does
                # without a key. The first poll with credentials replaces the marker.
                parcel.last_error = "missing_key"
            elif await self._poll_safely(parcel, now):
                # GLS knows these 12 digits, and the parcel is tracked with its 11.
                self.store.remove(norm)
                raise DuplicateParcel(norm)
            await self.store.async_save()
            self.async_set_updated_data(dict(self.store.parcels))
            self._fire_added(parcel)
        return parcel

    def _gls_twin(self, parcel: Parcel) -> Parcel | None:
        """The GLS parcel already tracked under the other form of this number.

        GLS shows a parcel number with 11 digits or, with its check digit, with 12 (see
        ``gls_number``). Only looked for when "GLS" was chosen for the new parcel: with
        "Automatisch" 12 digits may be another carrier's number.
        """
        if parcel.carrier != "gls":
            return None
        return self._gls_other_form(parcel.number)

    def _forget_typed(self, order: Parcel) -> None:
        """Forget what was told about a number typed in that the order no longer has.

        The order went back to its result from before (``unlink_tracking``): nothing the
        wrong number told waits to be told, and the order's next change is measured
        against what it has now, not against what was told about that number.
        """
        order.unannounced_from = None
        if order.status is not ParcelStatus.DELIVERED:
            order.delivery_announced = None
        self._announced.pop(order.number, None)
        self._told_along.pop(order.number, None)
        self._untold_delivery.discard(order.number)

    def _gls_other_form(self, number: str) -> Parcel | None:
        """The GLS parcel stored under the other form (11 or 12 digits) of a GLS number."""
        short = gls_number(number)
        return next(
            (
                p
                for p in self.store.parcels.values()
                if p.carrier == "gls"
                and p.tracking_ref is None
                and p.number != number
                and short in (p.number, gls_number(p.number))
            ),
            None,
        )

    def _may_change_gift(self, parcel: Parcel, user_id: str | None) -> bool:
        """A gift is changed only by a gift viewer it is not for, or a call without a user."""
        return (
            not parcel.gift
            or user_id is None
            or (self.is_gift_viewer(user_id) and not self.is_gift_recipient(parcel, user_id))
        )

    def _guard_gift(self, parcel: Parcel, user_id: str | None, key: str) -> None:
        if not self._may_change_gift(parcel, user_id):
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key=key)

    async def async_remove(self, number: str, user_id: str | None = None) -> None:
        async with self._lock:  # not while a refresh or a registration works on the parcels
            # Removing a gift would drop its mark: a mail would bring it back as no gift.
            if (parcel := self.store.parcels.get(normalize(number))) is not None:
                self._guard_gift(parcel, user_id, "gift_remove_not_allowed")
            self.store.remove(normalize(number))  # KeyError: not tracked
            self._announced.pop(normalize(number), None)
            self._forget_idle_carriers()
            await self.store.async_save()
            self.async_set_updated_data(dict(self.store.parcels))

    async def async_rename(
        self, number: str, name: str | None, user_id: str | None = None
    ) -> None:
        """Give a parcel the name the user typed in; an empty one takes its name away.

        The card prefills the field with the name it shows. Saved as it is, nothing
        changes: a name a mail gave does not become a typed-in one (it would be shown
        with "Namen ausblenden"), and the neutral name shown while that option is on
        does not replace the stored name.
        """
        parcel = self.store.parcels[normalize(number)]
        self._guard_gift(parcel, user_id, "gift_rename_not_allowed")
        given = (name or "").strip() or None
        # (the card offers the name without its further items, "(+2)": ``name_parts``)
        if given is not None and given in (
            parcel.name, self.display_name(parcel), name_parts(parcel)[0]
        ):
            return
        parcel.name = given
        parcel.name_manual = given is not None
        await self.store.async_save()
        self.async_set_updated_data(dict(self.store.parcels))

    async def async_mark_delivered(self, number: str) -> None:
        """Mark a parcel as received by hand ("Erhalten", see ``mark_received``).

        KeyError for a number that is not tracked, ValueError "cancelled" for an order the
        shop cancelled (nothing comes, as the card has no button for it either) and
        "already_delivered" for a parcel that is
        delivered already (an order closed without a delivery mail is not: marking it
        confirms the delivery, and only that - it does not count as delivered today
        and is kept no longer than before). The hand mark wins from now on: the parcel
        is asked about nowhere (delivered parcels never are), and an answer or a mail
        that comes anyway changes nothing (``_success``, ``_apply_track17``,
        ``mail.apply._forward``). The status event fires with ``manual``; nothing is
        pushed. The mark is about this one entry: it never closes an order
        (``fold_delivered``).
        """
        async with self._lock:  # not while a refresh or a mail works on the parcels
            parcel = self.store.parcels[normalize(number)]
            old = parcel.status
            if old is ParcelStatus.CANCELLED:
                raise ValueError("cancelled")
            if old is ParcelStatus.DELIVERED and not parcel.assumed_delivered:
                raise ValueError("already_delivered")
            now = dt_util.utcnow()
            mark_received(parcel, now)
            self._announced.pop(parcel.number, None)
            self._forget_idle_carriers()
            if old is not ParcelStatus.DELIVERED:
                # (a parcel nobody told anything about yet had no status: "unknown")
                self._fire(parcel, old or ParcelStatus.UNKNOWN)
            self._settle_orders(now)
            await self.store.async_save()
            self.async_set_updated_data(dict(self.store.parcels))

    async def async_set_outgoing(self, number: str, outgoing: bool) -> None:
        """Turn the direction of a parcel by hand ("Als versendet markieren" / "Als erwartet
        markieren"): sent by the user (``outgoing``) or coming to them.

        KeyError for a number that is not tracked, ValueError "outgoing_order" for a shop
        order (an order comes to the user; its box may have a carrier's number, but the
        entry stays an order), and "gift_outgoing" for a gift made a sent parcel. The choice
        is stored as the user's (``Parcel.outgoing_manual``): no mail turns it back.

        Switching tells nothing: no status event, no push, no line in the history. The
        sensors, counters and the calendar follow from the stored flag. What was told
        before stays told: a parcel that already arrived (delivered or ready for pickup)
        made a sent one has its arrival told (``arrival_told``), so the carrier's next step
        pushes no arrival; a delivered parcel in either direction counts as announced
        (``delivery_announced``), so no order that takes it in later pushes its delivery.
        """
        async with self._lock:  # not while a refresh or a mail works on the parcels
            parcel = self.store.parcels[normalize(number)]  # KeyError: not tracked
            if parcel.carrier in SHOP_CARRIERS:
                raise ValueError("outgoing_order")
            if outgoing and parcel.gift:
                raise ValueError("gift_outgoing")
            if parcel.outgoing == outgoing:
                if not parcel.outgoing_manual:  # same direction: only pin it as the user's
                    parcel.outgoing_manual = True
                    await self.store.async_save()
                return
            parcel.outgoing = outgoing
            parcel.outgoing_manual = True
            # (a push still held back, e.g. right after a start, was for the old direction)
            parcel.unannounced_from = None
            status = parcel.status
            if outgoing and status in (ParcelStatus.DELIVERED, ParcelStatus.AWAITING_PICKUP):
                parcel.arrival_told = True
            if status is ParcelStatus.DELIVERED:
                parcel.delivery_announced = True
                self._untold_delivery.discard(parcel.number)
            await self.store.async_save()
            self.async_set_updated_data(dict(self.store.parcels))

    async def async_set_tracking(
        self, number: str, tracking: str | None, carrier: str, user_id: str | None = None
    ) -> Parcel:
        """Give a shop order the carrier's number typed in ("Sendungsnummer eintragen").

        See ``mail.apply.link_tracking``. KeyError for an order that is not tracked,
        UnsupportedNumber for a number nobody can track (Amazon's own TBA…), ValueError
        "unknown_carrier", "no_carrier" for a number no carrier's format fits with
        "Automatisch" (a typo would be asked about for nothing) and the refusals of
        ``link_tracking``. A gift order is changed only by someone who may see it. A
        parcel of another person (both have an owner, ``effective_owner``) is refused
        with "other_owner", and so is a gift parcel hidden from the user: the refusal
        does not tell that a gift is there.

        - A new number is asked about right away, as if the parcel was added (UPS without
          its API as in ``async_add``: known as UPS, "missing_key"). What the carrier
          answers is told like every answer (``_success``).
        - A carrier's parcel tracked under it (a GLS one also under the other form of its
          number) is folded into the order, and its sensor goes. Its news was told with the
          parcel already, so the order tells nothing again (``fold_delivered`` the same): a
          change still waiting to be told goes over to the order.
        - No number (empty) takes one typed in away again (``unlink_tracking``); a number
          typed in before is replaced the same way. The order goes back quietly: what the
          wrong number told is not taken back with a notification.
        """
        if not (tracking or "").strip():
            async with self._lock:
                order = self.store.parcels[normalize(number)]  # KeyError: not tracked
                self._guard_gift(order, user_id, "gift_tracking_not_allowed")
                if order.carrier not in SHOP_CARRIERS:
                    raise ValueError("not_an_order")
                if order.tracking_ref is None:
                    return order
                unlink_tracking(order)
                self._forget_typed(order)
                now = dt_util.utcnow()
                order.last_change_at = now
                self._forget_idle_carriers()
                self._settle_orders(now)
                await self.store.async_save()
                self.async_set_updated_data(dict(self.store.parcels))
            return order
        tracking_number = normalize(tracking)
        keys = candidates(tracking_number, self.carriers)  # raises UnsupportedNumber
        key = None if carrier == CARRIER_AUTO else carrier
        if key is not None and key not in self.carriers and key not in OPTIONAL_API_CARRIERS:
            raise ValueError("unknown_carrier")
        if key is None and len(keys) == 1:
            # (only one carrier knows the format: the order links to its page at once)
            key = keys[0]
        elif key is None and not keys and UpsCarrier.matches(tracking_number) is Match.SURE:
            key = "ups"  # mail-only until UPS API credentials are configured
        async with self._lock:  # not while a refresh or a mail works on the parcels
            order = self.store.parcels[normalize(number)]  # KeyError: not tracked
            self._guard_gift(order, user_id, "gift_tracking_not_allowed")
            if tracking_number not in self.store.parcels and carrier in (CARRIER_AUTO, "gls"):
                # (12 digits are also a DHL number: not when another carrier was chosen)
                twin = self._gls_other_form(tracking_number)
                tracking_number = twin.number if twin is not None else tracking_number
            own = self.store.parcels.get(tracking_number)
            if own is not None and not self._may_change_gift(own, user_id):
                # A gift hidden from the user is not named, not even in the refusal: it is
                # a parcel of somebody else, as the card sees it.
                raise ValueError("other_owner")
            owners = {self.effective_owner(p) for p in (own, order) if p is not None}
            if own is not None and own is not order and None not in owners and len(owners) > 1:
                # Another person's box (the card with ``person`` does not show it): two
                # people's parcels are never joined. One for everybody (no owner) may be.
                raise ValueError("other_owner")
            if (
                own is None
                and key is None
                and not keys
                and tracking_number != order.tracking_ref
                and not own_number(order, tracking_number)  # (that refusal says more)
            ):
                # No carrier knows the format, and no parcel is tracked under it: a typo.
                raise ValueError("no_carrier")
            typed = order.tracking_manual and order.tracking_ref != tracking_number
            # (a number typed in before goes first: the order is back where it was then)
            before = order.result_before_tracking if typed else order.result
            old = before.status if before is not None else None
            now = dt_util.utcnow()
            folded = link_tracking(self.store.parcels, order, tracking_number, key, now)
            if typed:
                # (what was told about the number typed in before is gone with it)
                self._forget_typed(order)
            if folded is not None:
                # As in ``fold_delivered``: what the parcel still had to tell goes over to
                # the order; what it told already, the order does not tell again.
                waiting = folded.unannounced_from is not None
                order.unannounced_from = (order.unannounced_from or old) if waiting else None
                if folded.delivery_announced:
                    order.delivery_announced = True
                self._announced.pop(folded.number, None)
                self._told_along.pop(folded.number, None)
                self._untold_delivery.discard(folded.number)
                self._forget_idle_carriers()
            elif self._pollable(order):
                await self._poll_safely(order, now)
            elif order.tracking_carrier in OPTIONAL_API_CARRIERS:
                order.last_error = "missing_key"  # as for a UPS parcel added by hand
            self._settle_orders(now)
            await self.store.async_save()
            self.async_set_updated_data(dict(self.store.parcels))
        return order

    async def async_refresh_parcels(self, number: str | None) -> None:
        targets = [self.store.parcels[normalize(number)]] if number else self.store.parcels.values()
        now = dt_util.utcnow()
        for parcel in targets:
            parcel.next_poll_at = None
            # 17track is free: ask it now too, but not in the first minutes after registering.
            if (
                parcel.track17_next_at is not None
                and parcel.track17_next_at > now + TRACK17_FIRST_POLL
            ):
                parcel.track17_next_at = now
        # Also check the mailboxes now, even while an error backoff is running
        # (an import already in progress still wins via the mail lock).
        for box in self._mailboxes:
            box.next = None
        await self.async_refresh()
