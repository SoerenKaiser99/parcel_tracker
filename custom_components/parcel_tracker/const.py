"""Constants for Paket Tracker."""

from collections.abc import Mapping
from datetime import timedelta
from typing import Any, Protocol

DOMAIN = "parcel_tracker"
VERSION = "0.3.71"

CONF_DHL_API_KEY = "dhl_api_key"
CONF_COUNTRY = "country"
CONF_POSTCODE = "postcode"
CONF_KEEP_DELIVERED_DAYS = "keep_delivered_days"
CONF_HIDE_NAMES = "hide_names"
# Section of the options form for hide_names, read_otp and plain_names (stored flat).
CONF_PRIVACY_SECTION = "privacy"
CONF_MAIL_SECTION = "mail"
CONF_MAIL_ENABLED = "mail_enabled"
CONF_IMAP_HOST = "imap_host"
CONF_IMAP_USER = "imap_user"
CONF_IMAP_PASSWORD = "imap_password"
CONF_IMAP_FOLDER = "imap_folder"
CONF_IMAP_PORT = "imap_port"
CONF_IMAP_SECURITY = "imap_security"
CONF_MOVE_PROCESSED = "move_processed"
CONF_DELETE_PROCESSED_DAYS = "delete_processed_days"
CONF_READ_OTP = "read_otp"
CONF_PLAIN_NAMES = "plain_names"
CONF_MAIL_INTERVAL = "mail_interval"
# Further mailboxes (#106), next to the first one in the fields above: a list of
# {"key", "host", "user", "folder", "port", "security", "default_owner"} in the
# options, their passwords as {key: password} in the data. Only stored once there is one.
CONF_MAILBOXES = "mailboxes"
CONF_MAILBOX_PASSWORDS = "mailbox_passwords"
# The key of the first mailbox (the fields above); no further mailbox may use it.
PRIMARY_MAILBOX = "primary"
# The default person of the first mailbox: whom a parcel from it belongs to when its
# mail names nobody. Only stored once chosen; without one "default_owner" applies.
CONF_IMAP_DEFAULT_OWNER = "imap_default_owner"
# Only fields of the options form "Postfächer", never stored: the mailbox picked (its key
# or "new"), its default person ("default": as for unclear parcels in general) and the
# tick box that removes it.
CONF_MAILBOX = "mailbox"
CONF_MAILBOX_OWNER = "mailbox_owner"
CONF_REMOVE_MAILBOX = "remove"
NEW_MAILBOX = "new"
GENERAL_OWNER = "default"
CONF_UPS_SECTION = "ups"
CONF_GIFT_SECTION = "gift"
CONF_GIFT_VIEWERS = "gift_viewers"
CONF_UPS_ENABLED = "ups_enabled"
CONF_UPS_CLIENT_ID = "ups_client_id"
CONF_UPS_CLIENT_SECRET = "ups_client_secret"
CONF_UPS_BUDGET = "ups_monthly_budget"
CONF_TRACK17_API_KEY = "track17_api_key"
# Tick boxes of the options form (never stored): drop the saved key.
CONF_DHL_API_KEY_REMOVE = "dhl_api_key_remove"
CONF_TRACK17_API_KEY_REMOVE = "track17_api_key_remove"
CONF_NOTIFY_SECTION = "notify"
CONF_NOTIFY_ENABLED = "notify_enabled"
CONF_NOTIFY_TARGETS = "notify_targets"
CONF_NOTIFY_EVENTS = "notify_events"
# Persons (#39): a list of {"person": <person entity ID>, "addresses": [<lower case
# mail addresses>], "notify_targets": [<targets as CONF_NOTIFY_TARGETS>]}; only stored
# once a person has been set up.
CONF_PERSONS = "persons"
CONF_PERSON = "person"
# Picks a person already in ``persons`` (also one no longer in Home Assistant).
CONF_CONFIGURED_PERSON = "configured_person"
CONF_ADDRESSES = "addresses"
CONF_REMOVE_PERSON = "remove"
# Who a parcel belongs to when its mail names no or several persons: a person entity
# ID, only stored when it is not "all" (DEFAULT_OWNER: everybody, as before persons).
CONF_DEFAULT_OWNER = "default_owner"
DEFAULT_OWNER = "all"
# Addresses several persons share ("familie@…"): a mail to one of them belongs to
# everybody, whatever else it names. Lower case; only stored when there is one.
CONF_SHARED_ADDRESSES = "shared_addresses"

# Countries on offer (ISO 3166-1 alpha-2, lower case: selector option values double as
# translation keys, which hassfest only accepts as [a-z0-9-_]+). An entry without one
# behaves as Germany.
COUNTRIES = ("de", "at", "ch")
DEFAULT_COUNTRY = "de"
# Digits of a postcode per country.
POSTCODE_DIGITS = {"de": 5, "at": 4, "ch": 4}
DEFAULT_POSTCODE = ""
DEFAULT_KEEP_DELIVERED_DAYS = 3
DEFAULT_HIDE_NAMES = False
# Person entities that may see what is in a gift (Geschenkmodus); nobody by default.
DEFAULT_GIFT_VIEWERS: tuple = ()
MIN_KEEP_DELIVERED_DAYS = 0  # 0: only on the day of delivery, gone at midnight
MAX_KEEP_DELIVERED_DAYS = 30
STALE_REMOVE_DAYS = 30
# Only for the one-time migration of entries from before v0.3.42, which had no host
# stored and relied on this being the silent default. Never a fallback or a prefill.
LEGACY_IMAP_HOST = "imap.mailbox.org"
# The port and the kind of connection of the mail server; entries from before v0.3.32
# store neither. The kinds are selector option values and so translation keys (lower
# case): TLS with a checked certificate, TLS without checking it (a self-signed
# certificate of an own server at home), no TLS at all. STARTTLS is never tried.
DEFAULT_IMAP_PORT = 993
MIN_IMAP_PORT = 1
MAX_IMAP_PORT = 65535
IMAP_SECURITY_SSL = "ssl"
IMAP_SECURITY_NOVERIFY = "ssl_noverify"
IMAP_SECURITY_PLAIN = "plain"
IMAP_SECURITIES = (IMAP_SECURITY_SSL, IMAP_SECURITY_NOVERIFY, IMAP_SECURITY_PLAIN)
DEFAULT_IMAP_SECURITY = IMAP_SECURITY_SSL
DEFAULT_MOVE_PROCESSED = True
# Recognised mails in Paket-Tracker-Verarbeitet are deleted after this many days; 0: never.
DEFAULT_DELETE_PROCESSED_DAYS = 0
MIN_DELETE_PROCESSED_DAYS = 1
MAX_DELETE_PROCESSED_DAYS = 365
DEFAULT_READ_OTP = False
DEFAULT_PLAIN_NAMES = False
DEFAULT_MAIL_INTERVAL = 5
MIN_MAIL_INTERVAL = 1
MAX_MAIL_INTERVAL = 1440
DEFAULT_UPS_BUDGET = 100
MIN_UPS_BUDGET = 0
MAX_UPS_BUDGET = 10000

TICK = timedelta(minutes=1)
# A late mail about a parcel the cleanup removed within this time does not bring it back.
REMOVED_KEEP = timedelta(days=2)
DHL_DAILY_SOFT_LIMIT = 200
CARRIER_BROKEN_AFTER = timedelta(hours=24)

EVENT_STATUS_CHANGED = "parcel_tracker_status_changed"
# A parcel is new in the store (mail, service, card); never for loading or merging.
EVENT_PARCEL_ADDED = "parcel_tracker_parcel_added"
# The carrier says the parcel comes within minutes (DHL "wird gleich zugestellt"); no
# status change, the parcel stays "out for delivery". Once a day per parcel.
EVENT_ARRIVING_SOON = "parcel_tracker_arriving_soon"
# Status changes found while Home Assistant starts are announced once it has started,
# but never later than this after the first refresh (a start can hang for minutes).
ANNOUNCE_MAX_WAIT = timedelta(seconds=120)
# Events a push notification can announce (in the order the options show them, the
# steps of the card's bar first) and the ones ticked by default. Mostly a status; the
# status "pre_transit" is two events: "ordered" for a shop's order, "announced" for a
# carrier's parcel (see ``notification.notify_event``). "arriving_soon" is no status: the
# moment a parcel out for delivery is minutes away (``EVENT_ARRIVING_SOON``).
NOTIFY_EVENTS = (
    "ordered",
    "announced",
    "in_transit",
    "at_delivery_depot",
    "out_for_delivery",
    "arriving_soon",
    "awaiting_pickup",
    "delivered",
    "exception",
    "cancelled",
)
# "Ready for pickup" asks the recipient to act, "cancelled" tells that nothing comes,
# "arriving soon" is the moment to go to the door: on from the start, like the last steps
# of a delivery. The early steps come often.
DEFAULT_NOTIFY_EVENTS = (
    "out_for_delivery",
    "arriving_soon",
    "awaiting_pickup",
    "delivered",
    "cancelled",
)
# The default up to v0.3.63, before "cancelled" and "arriving_soon" were added to it:
# stored once for an entry that has targets but never saved its choice
# (``async_migrate_entry``), so that a new default event is not switched on unasked.
LEGACY_NOTIFY_EVENTS = ("out_for_delivery", "awaiting_pickup", "delivered")
# A stored notify target is either the ID of a notify entity ("notify.tablet") or,
# with this prefix, the name of a classic notify service ("service:pushover" is the
# service notify.pushover). No entity ID contains a colon, so the two never collide.
NOTIFY_SERVICE_PREFIX = "service:"
# Registered under "notify" but no targets of their own: the service for notify
# entities and the notifications inside Home Assistant.
NOTIFY_SERVICES_HIDDEN = frozenset({"send_message", "persistent_notification"})
# The catch-all notify.notify: on offer, but last.
NOTIFY_SERVICE_ALL = "notify"
# Classic services of the Home Assistant app; they understand ``data.tag``.
NOTIFY_APP_SERVICE_PREFIX = "mobile_app_"

STORAGE_KEY = DOMAIN
STORAGE_VERSION = 1

CARD_URL = "/parcel_tracker/parcel-tracker-card.js"
LOCAL_CARD_URL = "/local/parcel_tracker/parcel-tracker-card.js"

CARRIER_AUTO = "auto"
MAX_EVENTS = 5
GLS_MAX_EVENTS = 20  # GLS history entries kept per parcel
MAX_ORDER_ITEMS = 50  # items of a shop's order kept per entry (see models.OrderItem)

# Shops whose orders become parcels ("AMZ…", "EBAY…", "ALI…", "EVT…"); only mails or a
# merged carrier number (tracking_ref) tell their status, the order itself is never polled.
SHOP_CARRIERS = frozenset({"amazon", "ebay", "aliexpress", "eventim"})
MAIL_CARRIERS = SHOP_CARRIERS
# Their mails name the items of an order in turn (Eventim: one event of several): a mail
# with another item is never a further shipment, the order stays one parcel.
SINGLE_PARCEL_SHOPS = frozenset({"aliexpress", "eventim"})
# Their orders are often sent weeks or months after the order mail (tickets for an event
# far ahead), and a shipping notice comes when they are: an order that is only "Bestellt"
# is never closed on its own (see schedule.order_overdue). Unchanged for 30 days it leaves
# the list like every parcel (STALE_REMOVE_DAYS); the shipping notice brings it back.
SHIP_LATER_SHOPS = frozenset({"eventim"})
# A shop order without a carrier number is known only from mails, and a marketplace
# seller's parcel often gets no "delivered" mail. Such an order is closed on its own
# ("Abgeschlossen ohne Zustellbestätigung") once its last delivery day lies more than
# ORDER_OVERDUE_DAYS full days back; without any delivery day ORDER_NO_ETA_DAYS days
# after its last change. A mail that changes the order starts the wait anew.
ORDER_OVERDUE_DAYS = 3
ORDER_NO_ETA_DAYS = 14
# A delivered carrier parcel is folded into an order afterwards (mail.apply.fold_delivered)
# only if it came around the days the order names: carriers are a day early or late, and a
# box often comes just before a window starts. Not earlier than FOLD_DAYS_BEFORE days
# before the first day and not later than FOLD_DAYS_AFTER days after the last one; a box
# that comes a week before the window is somebody else's.
FOLD_DAYS_BEFORE = 3
FOLD_DAYS_AFTER = 3
# A carrier's mail finds a shop order (mail.apply._merge_candidate) only if its day lies
# in the order's day or window - for a shipped Amazon order also up to CARRIER_DAYS_EARLY
# days before it or CARRIER_DAYS_LATE days after it: Amazon's day is a cautious estimate,
# the carrier knows the real one and is often a day or two earlier, now and then later.
CARRIER_DAYS_EARLY = 2
CARRIER_DAYS_LATE = 1
# A carrier mail that makes a parcel which is delivered right away is announced if it
# names a shop or a company - but only if the mail is no older than this: a mail read
# late tells nothing that came just now.
NEW_DELIVERY_MAX_AGE = timedelta(hours=24)
# Polled only while their optional API is configured; otherwise mail-only.
OPTIONAL_API_CARRIERS = frozenset({"ups"})
# Carriers a user can pick for a manually added parcel.
SELECTABLE_CARRIERS = ("dhl", "dpd", "gls", "hermes", "hes", "post_at", "ups")
# Their lookup often tells no delivery day: the day a mail named is kept then. (DPD names
# a day only once the parcel is out for delivery; its announcement mail gives an estimate.)
MAIL_ETA_CARRIERS = frozenset({"hermes", "gls", "dpd", "post_at"})
# Their answer "unknown" (a step nobody knows yet) keeps the status known before instead of
# replacing it: HES may add steps to its page at any time.
KEEP_STATUS_CARRIERS = frozenset({"hes"})
# Their mails tell the way of a box long before the carrier at its end has it: AliExpress
# announces the number at DHL while the box still flies. The carrier's "announced" does not
# take an order on its way back to "Bestellt" then, whoever told that it is.
# (Not the other shops: a seller there calls an order shipped with the label, and the carrier
# knows better.)
AHEAD_OF_CARRIER_SHOPS = frozenset({"aliexpress"})
# DHL may take an estimate back and compute it anew: a day and window it named are kept
# while the parcel is on its way, until that day is over.
KEEP_ETA_UNTIL_DAY_CARRIERS = frozenset({"dhl"})
# "Automatisch" with a number no rule takes: with a DHL key DHL is asked (it knows all
# its own formats, e.g. Express). At most this often while DHL cannot be reached; an
# answer "not found" ends it at once.
DHL_FALLBACK_TRIES = 3
# "Automatisch" with 12 digits that no carrier knows (or without a DHL key): GLS is asked
# once with all 12 digits, as GLS only finds a parcel for the right check digit. At most
# this often while GLS cannot be reached; an answer (hit or "not found") ends it at once.
GLS_PROBE_TRIES = 3
# A carrier without own connection: status only via 17track (needs a 17track key).
CARRIER_OTHER = "other"
CARRIER_NAMES = {
    "dhl": "DHL",
    "dpd": "DPD",
    "gls": "GLS",
    "hermes": "Hermes",
    "hes": "Hermes Einrichtungs Service",
    "post_at": "Österreichische Post",
    "ups": "UPS",
    "amazon": "Amazon",
    "ebay": "eBay",
    "aliexpress": "AliExpress",
    "eventim": "Eventim",
    "other": "17track",
}

# Base of the error backoff (5, 10, 20, 40, 60 min); the regular schedule is an option.
MAIL_INTERVAL = timedelta(minutes=5)
MAIL_MAX_BACKOFF = timedelta(minutes=60)
# Older mails (e.g. a forwarded archive) are only marked read, never applied.
MAIL_MAX_AGE = timedelta(days=14)
MAIL_DEDUP_KEEP = 500
AMAZON_UNRECOGNIZED_LIMIT = 5
# The folder read when none is set; entries from before v0.3.29 store none.
DEFAULT_IMAP_FOLDER = "INBOX"
FOLDER_PROCESSED = "Paket-Tracker-Verarbeitet"
FOLDER_UNRECOGNIZED = "Paket-Tracker-Nicht-erkannt"

# 17track (optional, registration only on explicit request; tracking API v2.2)
TRACK17_SOURCE = "17track"
TRACK17_BATCH = 40  # numbers per API call
TRACK17_MAX_EVENTS = 20
TRACK17_FIRST_POLL = timedelta(minutes=2)
TRACK17_INTERVAL = timedelta(hours=6)  # 17track itself updates every 6-12 h
TRACK17_QUOTA_INTERVAL = timedelta(days=1)
TRACK17_QUOTA_RETRY = timedelta(hours=1)
TRACK17_QUOTA_LOW = 10
# 17track carrier codes of our carriers (sent when registering) and names of known codes.
TRACK17_CARRIER_CODES = {
    "dpd": 100007,
    "dhl": 7041,
    "hermes": 100031,
    "ups": 100002,
    "gls": 101070,
}
TRACK17_CARRIER_NAMES = {
    100007: "DPD",
    7041: "DHL",
    100031: "Hermes",
    100002: "UPS",
    101070: "GLS",
}


class _Entry(Protocol):
    data: Mapping[str, Any]
    options: Mapping[str, Any]


def known_country(value: object) -> str:
    """``value`` (any case) as one of ``COUNTRIES``, else Germany."""
    if isinstance(value, str) and (country := value.strip().lower()) in COUNTRIES:
        return country
    return DEFAULT_COUNTRY


def entry_country(entry: _Entry) -> str:
    """The country of a config entry: options before data, Germany if none is stored."""
    return known_country(entry.options.get(CONF_COUNTRY, entry.data.get(CONF_COUNTRY)))
