"""Options "Postfächer" (#106): every mailbox is an entry of the same kind, the first one too."""

from unittest.mock import patch

import pytest
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.parcel_tracker.carriers.base import NotFound
from custom_components.parcel_tracker.const import (
    CONF_IMAP_FOLDER,
    CONF_IMAP_HOST,
    CONF_IMAP_PASSWORD,
    CONF_IMAP_USER,
    CONF_MAIL_SECTION,
    CONF_MAILBOX_PASSWORDS,
    CONF_MAILBOXES,
    CONF_PERSONS,
    DOMAIN,
    PRIMARY_MAILBOX,
)
from custom_components.parcel_tracker.mail.imap import ImapAuthError, ImapFolderNotFound
from custom_components.parcel_tracker.mail.mailboxes import mailbox_configs
from custom_components.parcel_tracker.models import Parcel

from .test_config_flow_persons import ANNA, ANNA_CONFIG, BEN, _step
from .test_config_flow_untouched import CHECKS, DATA, OPTIONS, _fields, _frontend_initial, _save

LOGIN = CHECKS["imap"]
NEW = {
    "imap_host": "imap.web.de",
    "imap_user": "anna@web.de",
    "imap_password": "geheim",
    "imap_port": 993,
    "imap_security": "ssl",
    "imap_folder": "INBOX",
    "mailbox_owner": "default",
}
ANNA_BOX = {
    "key": "anna1",
    "host": "imap.web.de",
    "user": "anna@web.de",
    "folder": "INBOX",
    "port": 993,
    "security": "ssl",
    "default_owner": ANNA,
}


@pytest.fixture(autouse=True)
def _persons(hass):
    hass.states.async_set(ANNA, "home", {"friendly_name": "Anna"})
    hass.states.async_set(BEN, "home", {"friendly_name": "Ben"})


def _entry(hass, *boxes, data=None, options=None, **extra) -> MockConfigEntry:
    data = dict(DATA if data is None else data)
    options = {**(OPTIONS if options is None else options), CONF_PERSONS: [ANNA_CONFIG], **extra}
    if boxes:
        options[CONF_MAILBOXES] = [dict(box) for box in boxes]
        data[CONF_MAILBOX_PASSWORDS] = {box["key"]: "geheim" for box in boxes}
    entry = MockConfigEntry(domain=DOMAIN, data=data, options=options)
    entry.add_to_hass(hass)
    return entry


async def _open(hass, entry):
    result = await hass.config_entries.options.async_init(entry.entry_id)
    return await _step(hass, result["flow_id"], {"next_step_id": "mailboxes"})


async def _open_box(hass, entry, key="new"):
    result = await _open(hass, entry)
    assert result["step_id"] == "mailboxes"
    return await _step(hass, result["flow_id"], {"mailbox": key})


async def _submit(hass, result, change, error=None):
    """Send the form as the frontend does, with ``change`` typed in."""
    assert result["step_id"] == "mailbox", result
    values = {**_frontend_initial(_fields(result)), **change}
    with patch(LOGIN, side_effect=error) as login:
        result = await _step(hass, result["flow_id"], values)
    return result, login


def _options_of(result, name) -> list[dict]:
    field = next(f for f in _fields(result) if f["name"] == name)
    return field["selector"]["select"]["options"]


async def test_menu_offers_mailboxes(hass):
    result = await hass.config_entries.options.async_init(_entry(hass).entry_id)
    assert result["menu_options"] == ["settings", "persons", "mailboxes"]


async def test_the_first_mailbox_is_entry_one_of_the_same_list(hass):
    result = await _open(hass, _entry(hass, ANNA_BOX))
    options = _options_of(result, "mailbox")
    assert [o["value"] for o in options] == ["new", PRIMARY_MAILBOX, "anna1"]
    assert [o["label"] for o in options[1:]] == [
        "pakete@example.org (imap.example.org)",
        "anna@web.de (imap.web.de)",
    ]


async def test_both_kinds_have_the_same_form(hass):
    entry = _entry(hass, ANNA_BOX)
    forms = [_fields(await _open_box(hass, entry, key)) for key in (PRIMARY_MAILBOX, "anna1")]
    names = [[field["name"] for field in form] for form in forms]
    assert names[0] == names[1] == [*NEW, "remove"]


async def test_a_new_mailbox_is_checked_and_stored_apart_from_its_password(hass):
    entry = _entry(hass)
    result, login = await _submit(
        hass, await _open_box(hass, entry), {**NEW, "mailbox_owner": ANNA}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert login.call_count == 1
    [box] = entry.options[CONF_MAILBOXES]
    key = box["key"]
    assert key and key != PRIMARY_MAILBOX
    assert box == {**ANNA_BOX, "key": key}
    assert entry.data[CONF_MAILBOX_PASSWORDS] == {key: "geheim"}
    assert "geheim" not in str(entry.options)
    # Nothing else changed: the first mailbox stays as it is.
    assert {k: v for k, v in entry.options.items() if k != CONF_MAILBOXES} == {
        **OPTIONS, CONF_PERSONS: [ANNA_CONFIG],
    }
    assert {k: v for k, v in entry.data.items() if k != CONF_MAILBOX_PASSWORDS} == DATA
    assert [c.key for c in mailbox_configs(entry.options, entry.data)] == [PRIMARY_MAILBOX, key]


async def test_two_new_mailboxes_get_keys_of_their_own(hass):
    entry = _entry(hass)
    for user in ("anna@web.de", "ben@web.de"):
        await _submit(hass, await _open_box(hass, entry), {**NEW, "imap_user": user})
    keys = [box["key"] for box in entry.options[CONF_MAILBOXES]]
    assert len(set(keys)) == 2
    assert set(entry.data[CONF_MAILBOX_PASSWORDS]) == set(keys)


async def test_without_any_mailbox_the_new_one_is_the_first(hass):
    """Set up here or under "Einstellungen": the same fields, no second kind."""
    entry = _entry(hass, data={}, options={"postcode": "10115"})
    result = await _open(hass, entry)  # nothing to pick from: the form right away
    result, _ = await _submit(hass, result, {**NEW, "mailbox_owner": ANNA})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert CONF_MAILBOXES not in entry.options
    assert entry.options[CONF_IMAP_HOST] == "imap.web.de"
    assert entry.options[CONF_IMAP_USER] == "anna@web.de"
    assert entry.options["imap_default_owner"] == ANNA
    assert entry.data == {CONF_IMAP_PASSWORD: "geheim"}


@pytest.mark.parametrize("key", [PRIMARY_MAILBOX, "anna1"])
async def test_an_untouched_form_changes_nothing_and_logs_in_nowhere(hass, key):
    entry = _entry(hass, ANNA_BOX)
    before = (dict(entry.data), dict(entry.options))
    result, login = await _submit(hass, await _open_box(hass, entry, key), {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert login.call_count == 0
    assert (dict(entry.data), dict(entry.options)) == before


async def test_changing_a_further_mailbox(hass):
    entry = _entry(hass, ANNA_BOX)
    result = await _open_box(hass, entry, "anna1")
    result, login = await _submit(
        hass, result, {"imap_folder": "Pakete", "imap_password": "neu", "mailbox_owner": "default"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert login.call_count == 1
    expected = {k: v for k, v in ANNA_BOX.items() if k != "default_owner"}
    assert entry.options[CONF_MAILBOXES] == [{**expected, "folder": "Pakete"}]
    assert entry.data[CONF_MAILBOX_PASSWORDS] == {"anna1": "neu"}


async def test_changing_the_first_mailbox_writes_its_old_fields(hass):
    entry = _entry(hass, ANNA_BOX)
    result = await _open_box(hass, entry, PRIMARY_MAILBOX)
    result, _ = await _submit(hass, result, {"imap_folder": "Pakete", "mailbox_owner": ANNA})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_IMAP_FOLDER] == "Pakete"
    assert entry.options["imap_default_owner"] == ANNA
    assert entry.options[CONF_MAILBOXES] == [ANNA_BOX]
    assert entry.data[CONF_IMAP_PASSWORD] == DATA[CONF_IMAP_PASSWORD]


async def test_removing_a_further_mailbox_drops_its_password(hass):
    entry = _entry(hass, ANNA_BOX)
    result, login = await _submit(hass, await _open_box(hass, entry, "anna1"), {"remove": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert login.call_count == 0
    assert CONF_MAILBOXES not in entry.options
    assert CONF_MAILBOX_PASSWORDS not in entry.data
    assert entry.data[CONF_IMAP_PASSWORD] == DATA[CONF_IMAP_PASSWORD]


async def test_removing_the_first_mailbox_leaves_the_others(hass):
    entry = _entry(hass, ANNA_BOX, imap_default_owner=ANNA)
    result = await _open_box(hass, entry, PRIMARY_MAILBOX)
    result, _ = await _submit(hass, result, {"remove": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert not entry.options[CONF_IMAP_USER]
    assert "imap_default_owner" not in entry.options
    assert CONF_IMAP_PASSWORD not in entry.data
    assert [c.key for c in mailbox_configs(entry.options, entry.data)] == ["anna1"]


@pytest.mark.parametrize(
    ("change", "error", "code"),
    [
        ({}, ImapAuthError("x"), "imap_auth"),
        ({"imap_folder": "Gibtsnicht"}, ImapFolderNotFound("x"), "folder_not_found"),
        ({"imap_folder": "Paket-Tracker-Verarbeitet"}, None, "folder_reserved"),
        ({"imap_host": " "}, None, "host_required"),
        ({"imap_user": " "}, None, "user_required"),
        ({"imap_password": ""}, None, "imap_password_missing"),
        # the same server, user and folder as the first or as a further mailbox
        (
            {"imap_host": "IMAP.example.org", "imap_user": "Pakete@example.org"},
            None,
            "mailbox_twice",
        ),
        ({"imap_user": "ben@web.de"}, None, "mailbox_twice"),
    ],
)
async def test_errors_store_nothing(hass, change, error, code):
    entry = _entry(hass, {**ANNA_BOX, "user": "ben@web.de"})
    before = (dict(entry.data), dict(entry.options))
    result, login = await _submit(hass, await _open_box(hass, entry), {**NEW, **change}, error)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": code}
    assert login.call_count == (1 if error else 0)
    assert (dict(entry.data), dict(entry.options)) == before
    # What was typed in is still there, but never the password.
    shown = _frontend_initial(_fields(result))
    assert "imap_password" not in shown
    if code == "imap_auth":
        assert shown["imap_user"] == "anna@web.de"


async def test_only_persons_set_up_here_are_offered(hass):
    result = await _open_box(hass, _entry(hass))
    assert [o["value"] for o in _options_of(result, "mailbox_owner")] == ["default", ANNA]


async def test_settings_keep_the_further_mailboxes_and_the_owner(hass):
    entry = _entry(hass, ANNA_BOX, imap_default_owner=ANNA)
    before = (dict(entry.data), dict(entry.options))
    result, _ = await _save(hass, entry, _frontend_initial)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert (dict(entry.data), dict(entry.options)) == before


async def test_import_switched_off_in_the_settings_leaves_the_further_mailboxes(hass):
    entry = _entry(hass, ANNA_BOX, imap_default_owner=ANNA)

    def off(fields):
        values = _frontend_initial(fields)
        values[CONF_MAIL_SECTION]["mail_enabled"] = False
        return values

    result, _ = await _save(hass, entry, off)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert "imap_default_owner" not in entry.options
    assert [c.key for c in mailbox_configs(entry.options, entry.data)] == ["anna1"]


async def test_setup_reads_all_and_drops_the_repair_of_a_removed_mailbox(hass):
    for issue in ("imap_auth_anna1", "imap_auth_gone"):
        ir.async_create_issue(
            hass, DOMAIN, issue, is_fixable=False, severity=ir.IssueSeverity.ERROR,
            translation_key="imap_auth_mailbox", translation_placeholders={"mailbox": "x"},
        )
    entry = _entry(hass, ANNA_BOX, data={CONF_IMAP_PASSWORD: "p"})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    boxes = entry.runtime_data._mailboxes
    assert [(b.key, b.client.user) for b in boxes] == [
        (PRIMARY_MAILBOX, "pakete@example.org"), ("anna1", "anna@web.de"),
    ]
    registry = ir.async_get(hass)
    assert registry.async_get_issue(DOMAIN, "imap_auth_gone") is None
    assert registry.async_get_issue(DOMAIN, "imap_auth_anna1") is not None


async def test_an_entry_without_further_mailboxes_runs_unchanged(hass):
    """No migration (#106): the entry of an older version is read as it is."""
    entry = MockConfigEntry(
        domain=DOMAIN, data={CONF_IMAP_PASSWORD: "p"}, options=dict(OPTIONS), minor_version=2
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.options == OPTIONS
    assert entry.data == {CONF_IMAP_PASSWORD: "p"}
    assert entry.minor_version == 2
    [box] = entry.runtime_data._mailboxes
    assert (box.key, box.client.user) == (PRIMARY_MAILBOX, "pakete@example.org")


async def test_a_new_first_mailbox_does_not_get_the_parcels_of_the_removed_one(hass, hass_storage):
    """The first mailbox always has the same key, so a parcel must forget a removed one."""
    parcel = Parcel(
        "00340999999999999911", "dhl", "mail", None, dt_util.utcnow(), dt_util.utcnow(),
        mailboxes=[PRIMARY_MAILBOX, "anna1"],
    )
    hass_storage["parcel_tracker"] = {
        "version": 1, "key": "parcel_tracker", "data": {"parcels": [parcel.to_dict()]},
    }
    entry = _entry(hass, {**ANNA_BOX, "default_owner": None}, data={CONF_IMAP_PASSWORD: "p"})
    with patch(
        "custom_components.parcel_tracker.carriers.dhl.DhlCarrier.fetch",
        side_effect=NotFound(),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert entry.runtime_data.store.get(parcel.number).mailboxes == [PRIMARY_MAILBOX, "anna1"]
        for change in ({"imap_user": ""}, {"imap_user": "neu@web.de", "imap_default_owner": ANNA}):
            hass.config_entries.async_update_entry(
                entry,
                data={**entry.data, CONF_IMAP_PASSWORD: "p"},
                options={**entry.options, **change},
            )
            await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert coordinator.mailbox.user == "neu@web.de"
    stored = coordinator.store.get(parcel.number)
    assert stored.mailboxes == ["anna1"]
    assert coordinator.effective_owner(stored) is None


@pytest.mark.parametrize("key", [PRIMARY_MAILBOX, "anna1"])
async def test_an_untouched_form_keeps_a_person_missing_in_home_assistant(hass, key):
    entry = _entry(hass, ANNA_BOX, imap_default_owner=ANNA)
    options, data = dict(entry.options), dict(entry.data)
    hass.states.async_remove(ANNA)
    result = await _open_box(hass, entry, key)
    assert _options_of(result, "mailbox_owner")[1:] == [
        {"value": ANNA, "label": f"{ANNA} (no longer in Home Assistant)"}
    ]
    result, login = await _submit(hass, result, {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert login.call_count == 0
    assert dict(entry.options) == options
    assert dict(entry.data) == data


async def test_a_missing_person_can_be_unset_and_survives_a_form_error(hass):
    entry = _entry(hass, ANNA_BOX)
    hass.states.async_remove(ANNA)
    result, _ = await _submit(
        hass, await _open_box(hass, entry, "anna1"), {"imap_password": "neu"}, ImapAuthError("x")
    )
    assert result["errors"]
    assert _frontend_initial(_fields(result))["mailbox_owner"] == ANNA
    result, _ = await _submit(hass, result, {"mailbox_owner": "default"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert "default_owner" not in entry.options[CONF_MAILBOXES][0]


async def test_a_missing_person_is_offered_to_no_other_mailbox(hass):
    entry = _entry(hass, ANNA_BOX)
    hass.states.async_remove(ANNA)
    for key in (PRIMARY_MAILBOX, "new"):
        result = await _open_box(hass, entry, key)
        assert [o["value"] for o in _options_of(result, "mailbox_owner")] == ["default"]


async def test_a_person_no_longer_set_up_here_is_not_kept(hass):
    """Removed under "Personen" on purpose: not offered, and gone after saving."""
    entry = _entry(hass, {**ANNA_BOX, "default_owner": BEN})
    result = await _open_box(hass, entry, "anna1")
    assert [o["value"] for o in _options_of(result, "mailbox_owner")] == ["default", ANNA]
    await _submit(hass, result, {})
    assert "default_owner" not in entry.options[CONF_MAILBOXES][0]
