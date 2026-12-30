"""#106: further mailboxes next to the first one, each with an own default person.

Step 1 only reads the configuration: the first mailbox stays in the old fields (no
migration), further ones come from ``options["mailboxes"]`` with their passwords in
``data["mailbox_passwords"]``.
"""

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.parcel_tracker import _mailbox, _mailboxes
from custom_components.parcel_tracker.const import (
    CONF_IMAP_HOST,
    CONF_IMAP_PASSWORD,
    CONF_IMAP_USER,
    DOMAIN,
)
from custom_components.parcel_tracker.mail.mailboxes import (
    CONF_MAILBOX_PASSWORDS,
    CONF_MAILBOXES,
    PRIMARY_MAILBOX,
    mailbox_configs,
)

FIRST = {CONF_IMAP_USER: "pakete@example.org", CONF_IMAP_HOST: "imap.example.org"}
FIRST_DATA = {CONF_IMAP_PASSWORD: "p1"}


def _extra(key="anna", **overrides):
    return {
        "key": key,
        "host": "imap.web.de",
        "user": "anna@web.de",
        "default_owner": "person.anna",
        **overrides,
    }


def test_without_further_mailboxes_only_the_first_one_as_before():
    configs = mailbox_configs(FIRST, FIRST_DATA)
    assert [c.key for c in configs] == [PRIMARY_MAILBOX]
    first = configs[0]
    assert (first.host, first.user, first.password) == (
        "imap.example.org",
        "pakete@example.org",
        "p1",
    )
    # the first mailbox has no own default person: the global one applies, as before
    assert first.default_owner is None
    assert (first.folder, first.port, first.security) == ("INBOX", 993, "ssl")


def test_nothing_configured_gives_no_mailbox():
    assert mailbox_configs({}, {}) == []
    assert mailbox_configs({CONF_IMAP_USER: "u"}, {}) == []
    assert mailbox_configs({CONF_IMAP_USER: "u", CONF_IMAP_HOST: "h"}, {}) == []


def test_a_further_mailbox_with_its_own_server_folder_and_person():
    options = {
        **FIRST,
        CONF_MAILBOXES: [
            _extra(folder="Pakete", port=143, security="plain"),
        ],
    }
    data = {**FIRST_DATA, CONF_MAILBOX_PASSWORDS: {"anna": "p2"}}
    configs = mailbox_configs(options, data)
    assert [c.key for c in configs] == [PRIMARY_MAILBOX, "anna"]
    anna = configs[1]
    assert (anna.host, anna.user, anna.password) == ("imap.web.de", "anna@web.de", "p2")
    assert (anna.folder, anna.port, anna.security) == ("Pakete", 143, "plain")
    assert anna.default_owner == "person.anna"


def test_a_further_mailbox_works_without_the_first_one():
    options = {CONF_MAILBOXES: [_extra()]}
    data = {CONF_MAILBOX_PASSWORDS: {"anna": "p2"}}
    assert [c.key for c in mailbox_configs(options, data)] == ["anna"]


def test_incomplete_or_broken_entries_are_left_out():
    options = {
        **FIRST,
        CONF_MAILBOXES: [
            "not a dict",
            _extra("no_password"),
            _extra("no_host", host=""),
            _extra("no_user", user="  "),
            _extra(PRIMARY_MAILBOX),  # reserved for the first mailbox
            _extra(""),
            _extra(None),
            _extra("ok"),
        ],
    }
    passwords = {key: "x" for key in ("no_host", "no_user", PRIMARY_MAILBOX, "", "ok")}
    data = {**FIRST_DATA, CONF_MAILBOX_PASSWORDS: passwords}
    assert [c.key for c in mailbox_configs(options, data)] == [PRIMARY_MAILBOX, "ok"]


def test_broken_lists_do_not_break_the_first_mailbox():
    for mailboxes, passwords in (("x", {}), (None, None), ([_extra()], "x"), ({}, [])):
        options = {**FIRST, CONF_MAILBOXES: mailboxes}
        data = {**FIRST_DATA, CONF_MAILBOX_PASSWORDS: passwords}
        assert [c.key for c in mailbox_configs(options, data)] == [PRIMARY_MAILBOX]


def test_the_same_key_twice_only_the_first_counts():
    options = {CONF_MAILBOXES: [_extra(), _extra(user="other@web.de")]}
    data = {CONF_MAILBOX_PASSWORDS: {"anna": "p2"}}
    configs = mailbox_configs(options, data)
    assert [(c.key, c.user) for c in configs] == [("anna", "anna@web.de")]


def test_the_same_mailbox_and_folder_is_read_only_once():
    # same server, user and folder as the first mailbox (case aside): one read is enough,
    # otherwise each mail would be applied twice.
    options = {
        **FIRST,
        CONF_MAILBOXES: [
            _extra("twin", host="IMAP.example.org", user="Pakete@Example.org"),
            _extra(
                "other_folder", host="imap.example.org", user="pakete@example.org", folder="Anna"
            ),
        ],
    }
    data = {**FIRST_DATA, CONF_MAILBOX_PASSWORDS: {"twin": "x", "other_folder": "x"}}
    assert [c.key for c in mailbox_configs(options, data)] == [PRIMARY_MAILBOX, "other_folder"]


def test_default_owner_only_a_person_entity():
    for value, expected in (
        ("person.anna", "person.anna"),
        ("all", None),
        ("", None),
        (None, None),
        ("sensor.anna", None),
        (5, None),
    ):
        options = {CONF_MAILBOXES: [_extra(default_owner=value)]}
        data = {CONF_MAILBOX_PASSWORDS: {"anna": "p2"}}
        assert mailbox_configs(options, data)[0].default_owner == expected


def test_password_is_not_in_the_repr():
    options = {CONF_MAILBOXES: [_extra()]}
    data = {CONF_MAILBOX_PASSWORDS: {"anna": "geheim"}}
    assert "geheim" not in repr(mailbox_configs(options, data)[0])


def test_entry_builds_one_client_per_mailbox_first_one_stays_mailbox():
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**FIRST_DATA, CONF_MAILBOX_PASSWORDS: {"anna": "p2"}},
        options={**FIRST, CONF_MAILBOXES: [_extra(folder="Pakete")]},
    )
    clients = _mailboxes(entry)
    assert [(c.host, c.user, c.folder) for c in clients.values()] == [
        ("imap.example.org", "pakete@example.org", "INBOX"),
        ("imap.web.de", "anna@web.de", "Pakete"),
    ]
    assert _mailbox(entry).user == "pakete@example.org"


def test_entry_without_any_mailbox():
    entry = MockConfigEntry(domain=DOMAIN, data={}, options={})
    assert _mailboxes(entry) == {}
    assert _mailbox(entry) is None
