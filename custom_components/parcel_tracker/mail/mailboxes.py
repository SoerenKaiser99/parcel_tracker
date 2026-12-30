"""Which mailboxes are read (#106): the first one and any further ones.

The first mailbox stays in the fields it always had (``imap_host``, ``imap_user`` … in
the options, ``imap_password`` in the data), so no entry needs a migration. Further
mailboxes are a list under ``mailboxes`` in the options; their passwords lie in the
data under ``mailbox_passwords``, keyed like the list, never in the options.

Each further mailbox may name a default person: who a parcel from that mailbox belongs
to when its mail names no person; so may the first one (``imap_default_owner``). Without
one the general default (``default_owner``) applies, as before.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from ..const import (
    CONF_IMAP_DEFAULT_OWNER,
    CONF_IMAP_FOLDER,
    CONF_IMAP_HOST,
    CONF_IMAP_PASSWORD,
    CONF_IMAP_PORT,
    CONF_IMAP_SECURITY,
    CONF_IMAP_USER,
    CONF_MAILBOX_PASSWORDS,
    CONF_MAILBOXES,
    PRIMARY_MAILBOX,
)
from .imap import clean_folder, clean_port, clean_security

__all__ = [
    "CONF_MAILBOXES",
    "CONF_MAILBOX_PASSWORDS",
    "PRIMARY_MAILBOX",
    "MailboxConfig",
    "mailbox_configs",
    "mailbox_entries",
    "mailbox_identity",
    "mailbox_owners",
]


@dataclass(frozen=True)
class MailboxConfig:
    """One mailbox as configured; complete (host, user, password) or not built at all."""

    key: str
    host: str
    user: str
    password: str = field(repr=False)
    folder: str
    port: int
    security: str
    # A person entity ID, or None: the global default person applies.
    default_owner: str | None = None

    @property
    def identity(self) -> tuple[str, str, str]:
        return mailbox_identity(self.host, self.user, self.folder)


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _owner(value: Any) -> str | None:
    text = _text(value)
    return text if text.startswith("person.") and len(text) > len("person.") else None


def _primary(options: Mapping[str, Any], data: Mapping[str, Any]) -> MailboxConfig | None:
    user = options.get(CONF_IMAP_USER)
    password = data.get(CONF_IMAP_PASSWORD)
    host = options.get(CONF_IMAP_HOST)
    # No host, no import: the credentials are never sent to a server nobody chose.
    if not user or not password or not host:
        return None
    return MailboxConfig(
        key=PRIMARY_MAILBOX,
        host=host,
        user=user,
        password=password,
        # Nothing stored (entries from before v0.3.29/v0.3.32): INBOX, TLS on 993.
        folder=clean_folder(options.get(CONF_IMAP_FOLDER)),
        port=clean_port(options.get(CONF_IMAP_PORT)),
        security=clean_security(options.get(CONF_IMAP_SECURITY)),
        default_owner=_owner(options.get(CONF_IMAP_DEFAULT_OWNER)),
    )


def _further(raw: Any, passwords: Mapping[str, Any]) -> MailboxConfig | None:
    if not isinstance(raw, Mapping):
        return None
    key = _text(raw.get("key"))
    host = _text(raw.get("host"))
    user = _text(raw.get("user"))
    password = passwords.get(key) if key else None
    if not key or key == PRIMARY_MAILBOX or not host or not user:
        return None
    if not isinstance(password, str) or not password:
        return None
    return MailboxConfig(
        key=key,
        host=host,
        user=user,
        password=password,
        folder=clean_folder(raw.get("folder")),
        port=clean_port(raw.get("port")),
        security=clean_security(raw.get("security")),
        default_owner=_owner(raw.get("default_owner")),
    )


def mailbox_configs(options: Mapping[str, Any], data: Mapping[str, Any]) -> list[MailboxConfig]:
    """All complete mailboxes, the first one first; each key and each folder only once.

    An entry that is incomplete, broken or a second time the same server, user and
    folder is left out: a folder read twice would apply each mail twice. Broken lists
    never cost the first mailbox.
    """
    configs: list[MailboxConfig] = []
    if (first := _primary(options, data)) is not None:
        configs.append(first)
    raw_list = options.get(CONF_MAILBOXES)
    raw_passwords = data.get(CONF_MAILBOX_PASSWORDS)
    passwords = raw_passwords if isinstance(raw_passwords, Mapping) else {}
    if not isinstance(raw_list, list):
        return configs
    keys = {config.key for config in configs}
    identities = {config.identity for config in configs}
    for raw in raw_list:
        config = _further(raw, passwords)
        if config is None or config.key in keys or config.identity in identities:
            continue
        keys.add(config.key)
        identities.add(config.identity)
        configs.append(config)
    return configs


def mailbox_entries(options: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """The mailboxes as set up in the options, by key: the first one in the same shape as
    the further ones. For the options form, so also one whose password is missing."""
    entries: dict[str, dict[str, Any]] = {}
    if user := _text(options.get(CONF_IMAP_USER)):
        entries[PRIMARY_MAILBOX] = {
            "key": PRIMARY_MAILBOX,
            "host": options.get(CONF_IMAP_HOST),
            "user": user,
            "folder": options.get(CONF_IMAP_FOLDER),
            "port": options.get(CONF_IMAP_PORT),
            "security": options.get(CONF_IMAP_SECURITY),
            "default_owner": options.get(CONF_IMAP_DEFAULT_OWNER),
        }
    raw_list = options.get(CONF_MAILBOXES)
    for raw in raw_list if isinstance(raw_list, list) else ():
        if isinstance(raw, Mapping) and (key := _text(raw.get("key"))):
            entries.setdefault(key, dict(raw))
    return entries


def mailbox_identity(host: Any, user: Any, folder: Any) -> tuple[str, str, str]:
    """What makes two entries the same mailbox folder (server and user without case)."""
    return (_text(host).lower(), _text(user).lower(), clean_folder(folder))


def mailbox_owners(options: Mapping[str, Any]) -> dict[str, str]:
    """The default person of each mailbox that names one, by its key.

    From the options alone, also for a mailbox that is not read right now (its password
    is missing): the parcels it told of keep their person.
    """
    owners: dict[str, str] = {}
    if first := _owner(options.get(CONF_IMAP_DEFAULT_OWNER)):
        owners[PRIMARY_MAILBOX] = first
    raw_list = options.get(CONF_MAILBOXES)
    for raw in raw_list if isinstance(raw_list, list) else ():
        if isinstance(raw, Mapping) and (key := _text(raw.get("key"))):
            if key != PRIMARY_MAILBOX and (owner := _owner(raw.get("default_owner"))):
                owners.setdefault(key, owner)
    return owners
