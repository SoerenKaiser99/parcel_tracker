"""Paket Tracker integration."""

from __future__ import annotations

import logging
from collections.abc import Collection, Iterable
from pathlib import Path

import voluptuous as vol
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .card_install import BUNDLED_CARD, card_hash, card_url, remove_old_copy
from .carriers import build_carriers
from .carriers.base import AuthError, CarrierError
from .carriers.track17 import (
    CarrierNotDetected,
    QuotaExhausted,
    Track17Client,
    Track17Disabled,
)
from .carriers.ups import ApiBudget, UpsCarrier
from .config_flow import mailbox_context
from .const import (
    CARD_URL,
    CARRIER_AUTO,
    CARRIER_OTHER,
    CONF_DHL_API_KEY,
    CONF_IMAP_HOST,
    CONF_IMAP_PASSWORD,
    CONF_IMAP_USER,
    CONF_NOTIFY_EVENTS,
    CONF_NOTIFY_TARGETS,
    CONF_TRACK17_API_KEY,
    CONF_UPS_BUDGET,
    CONF_UPS_CLIENT_ID,
    CONF_UPS_CLIENT_SECRET,
    DEFAULT_UPS_BUDGET,
    DOMAIN,
    IMAP_SECURITY_SSL,
    LEGACY_IMAP_HOST,
    LEGACY_NOTIFY_EVENTS,
    PRIMARY_MAILBOX,
    SELECTABLE_CARRIERS,
    entry_country,
)
from .coordinator import ParcelCoordinator, login_issue_id
from .detect import UnsupportedNumber
from .device import async_register_device
from .http import ImportMailView
from .lovelace_resource import async_ensure_resource
from .mail.imap import MailboxClient, looks_local
from .mail.mailboxes import MailboxConfig, mailbox_configs, mailbox_entries
from .models import person_configs
from .store import DuplicateParcel, ParcelStore
from .websocket import async_register_websocket

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.CALENDAR, Platform.SWITCH]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type ParcelConfigEntry = ConfigEntry[ParcelCoordinator]

TRACK17_ISSUES = ("track17_auth", "track17_quota_low", "track17_quota_exhausted")


def _coordinator(hass: HomeAssistant) -> ParcelCoordinator:
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_tracked")
    return entries[0].runtime_data


def _err(key: str) -> ServiceValidationError:
    return ServiceValidationError(translation_domain=DOMAIN, translation_key=key)


def _track17_err(err: Exception) -> ServiceValidationError:
    """German/English text for a failed 17track request."""
    if isinstance(err, Track17Disabled):
        return _err("track17_off")
    if isinstance(err, CarrierNotDetected):
        return _err("track17_carrier")
    if isinstance(err, QuotaExhausted):
        return _err("track17_quota")
    if isinstance(err, AuthError):
        return _err("track17_auth")
    return _err("track17_unavailable")


def _dhl_key(entry: ConfigEntry) -> str | None:
    """Read the DHL key from entry.data (the single source of truth)."""
    return entry.data.get(CONF_DHL_API_KEY)


def _client(config: MailboxConfig) -> MailboxClient:
    """IMAP client for one configured mailbox (see ``mail.mailboxes``)."""
    # Nothing stored (every entry from before v0.3.32): TLS with a checked certificate
    # on port 993, as always. The TLS context comes from Home Assistant, ready-made.
    return MailboxClient(
        config.host,
        config.user,
        config.password,
        ssl_context=mailbox_context(config.security),
        # No folder stored (every entry from before v0.3.29): INBOX, as always.
        folder=config.folder,
        port=config.port,
        security=config.security,
    )


def _mailboxes(entry: ConfigEntry) -> dict[str, MailboxClient]:
    """One IMAP client per complete mailbox by its key, the first one first (#106)."""
    return {
        config.key: _client(config) for config in mailbox_configs(entry.options, entry.data)
    }


def _mailbox(entry: ConfigEntry) -> MailboxClient | None:
    """IMAP client of the first mailbox when user, password and host are configured."""
    return _mailboxes(entry).get(PRIMARY_MAILBOX)


def _insecure_mail_hint(hass: HomeAssistant, mailboxes: Iterable[MailboxClient]) -> None:
    """A hint in the repairs while a mailbox is read without verified encryption from
    a server that does not look like one in the own network (see ``looks_local``).

    The options flow cannot warn after saving, so this stands in for it. It can be
    ignored, and stays ignored over reloads; it goes away on its own once the
    connection is verified again, the host is a local one or the import is off.
    """
    if any(
        mailbox.security != IMAP_SECURITY_SSL and not looks_local(mailbox.host)
        for mailbox in mailboxes
    ):
        ir.async_create_issue(
            hass,
            DOMAIN,
            "imap_insecure",
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="imap_insecure",
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, "imap_insecure")


def _ups_carrier(hass: HomeAssistant, entry: ConfigEntry, budget: ApiBudget) -> UpsCarrier | None:
    """UPS Track API client when ID and secret (data) and a budget > 0 (options) are set."""
    client_id = entry.data.get(CONF_UPS_CLIENT_ID)
    secret = entry.data.get(CONF_UPS_CLIENT_SECRET)
    limit = int(entry.options.get(CONF_UPS_BUDGET, DEFAULT_UPS_BUDGET))
    if not client_id or not secret or limit <= 0:
        return None
    return UpsCarrier(async_get_clientsession(hass), client_id, secret, budget, limit)


def _track17_client(hass: HomeAssistant, entry: ConfigEntry) -> Track17Client | None:
    """17track client when a key is stored in entry.data."""
    key = entry.data.get(CONF_TRACK17_API_KEY)
    return Track17Client(async_get_clientsession(hass), key) if key else None


async def _register_card(hass: HomeAssistant, url: str) -> None:
    """Register the resource; drop the copy older versions left in www only afterwards.

    Until the dashboard resource is confirmed on the new URL, a /local entry may
    still point at that copy, so it has to stay.
    """
    if await async_ensure_resource(hass, url):
        await hass.async_add_executor_job(remove_old_copy, Path(hass.config.path("www")))


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register card and services once."""
    # In the test harness `http` may not be set up, so hass.http can be None.
    # Guard the static-path registration; the card is exercised in a real HA.
    if getattr(hass, "http", None) is not None:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL, str(BUNDLED_CARD), False)]
        )
        hass.http.register_view(ImportMailView())

    try:
        digest = await hass.async_add_executor_job(lambda: card_hash(BUNDLED_CARD.read_bytes()))
    except OSError as err:
        _LOGGER.warning("Could not read the bundled card (%s)", err)
        digest = "0"
    url = card_url(digest)

    # The card is delivered only as a Lovelace resource, never as a frontend
    # extra module (add_extra_js_url): index.html imports extra modules in
    # parallel with app.js, whose scoped-custom-element-registry polyfill replaces
    # window.customElements. A card evaluated before that registers on the native
    # registry and the dashboard reports "Custom element doesn't exist".
    # Lovelace is an after_dependency, so its resource collection is ready here;
    # don't wait for EVENT_HOMEASSISTANT_STARTED, which can come very late.
    hass.async_create_task(_register_card(hass, url), eager_start=False)

    async def add(call: ServiceCall) -> None:
        try:
            await _coordinator(hass).async_add(
                call.data["number"],
                call.data.get("carrier", CARRIER_AUTO),
                call.data.get("name"),
                call.data.get("owner"),
                call.data.get("outgoing", False),
            )
        except UnsupportedNumber as err:
            raise _err(err.reason) from err
        except DuplicateParcel as err:
            raise _err("duplicate") from err
        except (Track17Disabled, CarrierError) as err:
            raise _track17_err(err) from err
        except ValueError as err:
            raise _err("unknown_carrier") from err

    async def remove(call: ServiceCall) -> None:
        try:
            await _coordinator(hass).async_remove(
                call.data["number"], call.context.user_id
            )
        except KeyError as err:
            raise _err("not_tracked") from err

    async def rename(call: ServiceCall) -> None:
        try:
            await _coordinator(hass).async_rename(
                call.data["number"], call.data.get("name"), call.context.user_id
            )
        except KeyError as err:
            raise _err("not_tracked") from err

    async def mark_delivered(call: ServiceCall) -> None:
        try:
            await _coordinator(hass).async_mark_delivered(call.data["number"])
        except KeyError as err:
            raise _err("not_tracked") from err
        except ValueError as err:
            raise _err("cancelled" if str(err) == "cancelled" else "already_delivered") from err

    async def set_tracking_number(call: ServiceCall) -> None:
        try:
            await _coordinator(hass).async_set_tracking(
                call.data["number"],
                call.data["tracking_number"],
                call.data.get("carrier", CARRIER_AUTO),
                call.context.user_id,
            )
        except UnsupportedNumber as err:
            raise _err(err.reason) from err
        except KeyError as err:
            raise _err("not_tracked") from err
        except ValueError as err:
            raise _err(str(err)) from err

    async def set_outgoing(call: ServiceCall) -> None:
        try:
            await _coordinator(hass).async_set_outgoing(
                call.data["number"], call.data["outgoing"]
            )
        except KeyError as err:
            raise _err("not_tracked") from err
        except ValueError as err:
            raise _err(str(err)) from err

    async def refresh(call: ServiceCall) -> None:
        try:
            await _coordinator(hass).async_refresh_parcels(call.data.get("number"))
        except KeyError as err:
            raise _err("not_tracked") from err

    async def set_owner(call: ServiceCall) -> None:
        try:
            await _coordinator(hass).async_set_owner(
                call.data["number"], call.data["person"], call.context.user_id
            )
        except KeyError as err:
            raise _err("not_tracked") from err

    async def track_17track(call: ServiceCall) -> None:
        try:
            await _coordinator(hass).async_track17(call.data["number"])
        except KeyError as err:
            raise _err("not_tracked") from err
        except (Track17Disabled, CarrierError) as err:
            raise _track17_err(err) from err
        except ValueError as err:
            raise _err("track17_not_possible") from err

    async def set_gift(call: ServiceCall) -> None:
        try:
            await _coordinator(hass).async_set_gift(
                call.data.get("number"),
                call.data["open_parcels"],
                call.data["gift"],
                call.context.user_id,
                call.data.get("gift_for"),
            )
        except KeyError as err:
            raise _err("not_tracked") from err
        except ValueError as err:
            raise _err("gift_target") from err

    number = vol.All(cv.string, vol.Length(min=1))
    owner_id = vol.Any("all", vol.Match(r"^person\.[a-z0-9_]+$"))
    hass.services.async_register(
        DOMAIN, "add_parcel", add,
        schema=vol.Schema({
            vol.Required("number"): number,
            vol.Optional("carrier", default=CARRIER_AUTO): vol.In(
                [CARRIER_AUTO, *SELECTABLE_CARRIERS, CARRIER_OTHER]
            ),
            vol.Optional("name"): cv.string,
            vol.Optional("owner"): owner_id,
            # (the user sent it: like a parcel a receipt of the handover created)
            vol.Optional("outgoing", default=False): cv.boolean,
        }),
    )
    hass.services.async_register(
        DOMAIN, "remove_parcel", remove, schema=vol.Schema({vol.Required("number"): number})
    )
    hass.services.async_register(
        DOMAIN, "rename_parcel", rename,
        schema=vol.Schema({vol.Required("number"): number, vol.Optional("name"): cv.string}),
    )
    hass.services.async_register(
        DOMAIN, "mark_delivered", mark_delivered,
        schema=vol.Schema({vol.Required("number"): number}),
    )
    hass.services.async_register(
        DOMAIN, "set_tracking_number", set_tracking_number,
        schema=vol.Schema({
            vol.Required("number"): number,
            # (empty or left out: a number typed in is taken away again)
            vol.Optional("tracking_number", default=""): cv.string,
            vol.Optional("carrier", default=CARRIER_AUTO): vol.In(
                [CARRIER_AUTO, *SELECTABLE_CARRIERS]
            ),
        }),
    )
    hass.services.async_register(
        DOMAIN, "set_outgoing", set_outgoing,
        schema=vol.Schema({
            vol.Required("number"): number,
            vol.Required("outgoing"): cv.boolean,
        }),
    )
    hass.services.async_register(
        DOMAIN, "refresh", refresh, schema=vol.Schema({vol.Optional("number"): number})
    )
    hass.services.async_register(
        DOMAIN, "track_17track", track_17track,
        schema=vol.Schema({vol.Required("number"): number}),
    )
    hass.services.async_register(
        DOMAIN, "set_gift", set_gift,
        schema=vol.Schema({
            vol.Optional("number"): number,
            vol.Optional("open_parcels", default=False): cv.boolean,
            vol.Required("gift"): cv.boolean,
            vol.Optional("gift_for"): vol.All(
                cv.ensure_list, [vol.Match(r"^person\.[a-z0-9_]+$")]
            ),
        }),
    )
    hass.services.async_register(
        DOMAIN, "set_owner", set_owner,
        schema=vol.Schema({
            vol.Required("number"): number,
            vol.Required("person"): owner_id,
        }),
    )
    async_register_websocket(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ParcelConfigEntry) -> bool:
    """Set up from a config entry."""
    _migrate_legacy_imap_host(hass, entry)
    store = ParcelStore(hass)
    await store.async_load()
    if store.keep_mailboxes(mailbox_entries(entry.options)):
        await store.async_save()
    carriers = build_carriers(
        async_get_clientsession(hass), _dhl_key(entry), entry_country(entry)
    )
    if ups := _ups_carrier(hass, entry, store.ups_budget):
        carriers["ups"] = ups
    else:
        for issue in ("ups_auth", "ups_budget"):
            ir.async_delete_issue(hass, DOMAIN, issue)
    mailboxes = _mailboxes(entry)
    _insecure_mail_hint(hass, mailboxes.values())
    mailbox = mailboxes.pop(PRIMARY_MAILBOX, None)
    if mailbox is None:
        _mail_import_off(hass, entry, further=bool(mailboxes))
    _drop_old_login_issues(hass, mailboxes)
    track17 = _track17_client(hass, entry)
    if track17 is None:
        for issue in TRACK17_ISSUES:
            ir.async_delete_issue(hass, DOMAIN, issue)
    coordinator = ParcelCoordinator(
        hass, entry, store, carriers, mailbox, track17=track17, further=mailboxes
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    async_register_device(hass, entry.entry_id)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Bring an entry of an older version up to date (config entry 1.1 -> 1.2).

    1.2 stores the notify events. Before, an entry whose choice was never saved (targets
    only under "Personen") followed the default, so every event added to it ("Storniert"
    in v0.3.64, "Kommt gleich") came unasked. Such an entry gets the default it had before
    (``LEGACY_NOTIFY_EVENTS``), once; one without targets stores nothing and takes the
    default of the day once notifications are set up. An entry of a later minor version
    (downgrade) is left as it is.
    """
    if entry.minor_version < 2:
        options = entry.options
        targets = options.get(CONF_NOTIFY_TARGETS) or any(
            person.notify_targets for person in person_configs(options)
        )
        if targets and CONF_NOTIFY_EVENTS not in options:
            options = {**options, CONF_NOTIFY_EVENTS: list(LEGACY_NOTIFY_EVENTS)}
            _LOGGER.info("Notifications: the previous default events are now stored")
        hass.config_entries.async_update_entry(entry, options=options, minor_version=2)
    return True


def _migrate_legacy_imap_host(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Entries from before v0.3.42 had the IMAP server as an implicit default.

    With a mail import set up (user stored) and no host, store the host they have
    been using, once. Without a user (import never set up or switched off) the old
    forms still wrote that default into the options; it was never chosen, so it is
    dropped and not prefilled when the import is switched on later. Any other host
    stays. Runs before the update listener exists, so saving here does not reload
    the entry. Nothing about the user or the server goes to the log.
    """
    options = entry.options
    host = options.get(CONF_IMAP_HOST)
    if options.get(CONF_IMAP_USER):
        if not host:
            hass.config_entries.async_update_entry(
                entry, options={**options, CONF_IMAP_HOST: LEGACY_IMAP_HOST}
            )
            _LOGGER.info("Mail import: the previously implicit IMAP server is now stored")
    elif host == LEGACY_IMAP_HOST:
        hass.config_entries.async_update_entry(
            entry, options={k: v for k, v in options.items() if k != CONF_IMAP_HOST}
        )
        _LOGGER.info("Mail import is off: the previously implicit IMAP server was dropped")


def _drop_old_login_issues(hass: HomeAssistant, further: Collection[str]) -> None:
    """Drop the login repairs of further mailboxes that were removed in the options."""
    keep = {login_issue_id(key) for key in (PRIMARY_MAILBOX, *further)}
    issues = [issue_id for domain, issue_id in ir.async_get(hass).issues if domain == DOMAIN]
    for issue_id in issues:
        if issue_id.startswith(login_issue_id("")) and issue_id not in keep:
            ir.async_delete_issue(hass, DOMAIN, issue_id)


def _mail_import_off(hass: HomeAssistant, entry: ConfigEntry, further: bool = False) -> None:
    """No first mailbox configured: drop its repair issue and an orphaned password; the
    one about unread Amazon mails only if no ``further`` mailbox is read either."""
    ir.async_delete_issue(hass, DOMAIN, login_issue_id(PRIMARY_MAILBOX))
    if not further:
        ir.async_delete_issue(hass, DOMAIN, "amazon_unrecognized")
    if not entry.options.get(CONF_IMAP_USER) and CONF_IMAP_PASSWORD in entry.data:
        data = {k: v for k, v in entry.data.items() if k != CONF_IMAP_PASSWORD}
        hass.config_entries.async_update_entry(entry, data=data)


async def _reload(hass: HomeAssistant, entry: ParcelConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ParcelConfigEntry) -> bool:
    """Unload."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
