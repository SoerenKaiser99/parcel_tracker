"""#106: several mailboxes are read one after the other, each with a state of its own.

A mailbox that fails must not stop another one, a mail that lies in two mailboxes counts
once, and a parcel nobody is named for belongs to the default person of its mailbox.
"""

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.parcel_tracker.const import (
    CONF_DEFAULT_OWNER,
    CONF_IMAP_HOST,
    CONF_IMAP_PASSWORD,
    CONF_IMAP_USER,
    CONF_MAIL_INTERVAL,
    CONF_MAILBOX_PASSWORDS,
    CONF_MAILBOXES,
    CONF_PERSONS,
    DOMAIN,
    FOLDER_PROCESSED,
    PRIMARY_MAILBOX,
)
from custom_components.parcel_tracker.coordinator import ParcelCoordinator, _ParsedMail
from custom_components.parcel_tracker.mail.apply import _fold, parcels_named
from custom_components.parcel_tracker.mail.base import MailResult, MailUpdate
from custom_components.parcel_tracker.mail.imap import ImapAuthError, ImapUnavailable
from custom_components.parcel_tracker.models import Parcel, ParcelStatus
from custom_components.parcel_tracker.store import ParcelStore

from .test_coordinator_mail import FakeMailbox, dated_mail
from .test_mail_amazon_box_items import CABLE, ID_A, ID_B, ID_C, LAMP, SOAP, A, B, C, _shipped
from .test_mail_amazon_box_items import _box as _box_mail

ANNA = "person.anna"
BEN = "person.ben"
CARLA = "person.carla"
DATE = "Wed, 30 Sep 2026 08:00:00 +0000"
FIRST = {CONF_IMAP_USER: "pakete@example.org", CONF_IMAP_HOST: "imap.example.org"}
PERSONS = [
    {"person": ANNA, "addresses": ["anna@example.org"], "notify_targets": []},
    {"person": BEN, "addresses": ["ben@example.org"], "notify_targets": []},
    {"person": CARLA, "addresses": ["carla@example.org"], "notify_targets": []},
]


def _box(key, owner=None):
    box = {"key": key, "host": "imap.web.de", "user": f"{key}@web.de"}
    return {**box, "default_owner": owner} if owner else box


OPTIONS = {
    **FIRST,
    CONF_PERSONS: PERSONS,
    CONF_MAILBOXES: [_box("anna", ANNA), _box("ben", BEN)],
}
DATA = {
    "postcode": "10115",
    CONF_IMAP_PASSWORD: "p1",
    CONF_MAILBOX_PASSWORDS: {"anna": "p2", "ben": "p3"},
}


@pytest.fixture(autouse=True)
def accept_old_mails():
    with patch(
        "custom_components.parcel_tracker.coordinator.MAIL_MAX_AGE", timedelta(days=36500)
    ):
        yield


@pytest.fixture(autouse=True)
def persons(hass):
    for person in (ANNA, BEN, CARLA):
        hass.states.async_set(person, "home")


def _mail(i: int, to: str | None = None) -> bytes:
    mail = dated_mail(i, DATE)
    return f"Delivered-To: {to}\r\n".encode() + mail if to else mail


def _number(i: int) -> str:
    return f"0034099999999999991{i}"


async def _coordinator(hass, first, further, options=None):
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, options=options or OPTIONS)
    entry.add_to_hass(hass)
    store = ParcelStore(hass)
    await store.async_load()
    return ParcelCoordinator(hass, entry, store, {}, first, further=further)


# ----- reading -----


async def test_every_mailbox_is_read_and_filed_for_itself(hass):
    first, anna = FakeMailbox([("1", _mail(1))]), FakeMailbox([("1", _mail(2))])
    coord = await _coordinator(hass, first, {"anna": anna})
    await coord.async_import_mail()
    assert set(coord.store.parcels) == {_number(1), _number(2)}
    # The same UID in two mailboxes: each is filed in the one it came from.
    assert first.finished == [([("1", FOLDER_PROCESSED)], True)]
    assert anna.finished == [([("1", FOLDER_PROCESSED)], True)]


async def test_a_further_mailbox_is_read_without_a_first_one(hass):
    anna = FakeMailbox([("1", _mail(1))])
    coord = await _coordinator(hass, None, {"anna": anna})
    await coord.async_import_mail()
    assert set(coord.store.parcels) == {_number(1)}
    assert coord.mailbox is None
    assert coord.has_mailbox


async def test_the_same_mail_in_two_mailboxes_counts_once(hass):
    first, anna = FakeMailbox([("1", _mail(1))]), FakeMailbox([("7", _mail(1))])
    coord = await _coordinator(hass, first, {"anna": anna})
    with patch.object(coord, "_mail_changed", wraps=coord._mail_changed) as changed:
        await coord.async_import_mail()
    assert changed.call_count == 1
    assert len(coord.store.message_ids) == 1
    assert anna.finished == [([("7", FOLDER_PROCESSED)], True)]  # filed there all the same


@pytest.mark.parametrize("error", [ImapAuthError("x"), ImapUnavailable("x"), ValueError("x")])
@pytest.mark.parametrize("broken", ["first", "further"])
async def test_a_failing_mailbox_does_not_stop_the_others(hass, error, broken):
    bad, good = FakeMailbox(error=error), FakeMailbox([("1", _mail(1))])
    first, anna = (bad, good) if broken == "first" else (good, bad)
    coord = await _coordinator(hass, first, {"anna": anna})
    await coord.async_import_mail()
    assert set(coord.store.parcels) == {_number(1)}


async def test_backoff_only_for_the_mailbox_that_fails(hass, freezer):
    first, anna = FakeMailbox(), FakeMailbox(error=ImapUnavailable("x"))
    options = {**OPTIONS, CONF_MAIL_INTERVAL: 5}
    coord = await _coordinator(hass, first, {"anna": anna}, options)
    for _ in range(4):
        await coord.async_import_mail()
        freezer.tick(timedelta(minutes=5))
    # 0, 5, 10, 15 min for the one that works; 0, 5 and 15 min for the other (5, then 10).
    assert (first.fetches, anna.fetches) == (4, 3)
    assert coord._mail_streak == 0
    anna.error = None
    await coord.async_refresh_parcels(None)  # first refresh: the mailboxes come next
    await coord.async_refresh_parcels(None)  # "Aktualisieren" ends every waiting time
    assert anna.fetches == 4


async def test_unload_stops_before_the_next_mailbox(hass):
    anna = FakeMailbox([("1", _mail(1))])
    first = FakeMailbox()
    coord = await _coordinator(hass, first, {"anna": anna})
    fetch = first.fetch_unseen

    def stop_meanwhile():
        coord._stopped = True
        return fetch()

    first.fetch_unseen = stop_meanwhile
    await coord.async_import_mail()
    assert anna.fetches == 0


# ----- repairs and log -----


async def test_each_mailbox_has_its_own_login_repair(hass):
    first, anna = FakeMailbox(error=ImapAuthError("x")), FakeMailbox(error=ImapAuthError("x"))
    coord = await _coordinator(hass, first, {"anna": anna})
    await coord.async_import_mail()
    registry = ir.async_get(hass)
    assert registry.async_get_issue(DOMAIN, "imap_auth").translation_key == "imap_auth"
    issue = registry.async_get_issue(DOMAIN, "imap_auth_anna")
    assert issue.translation_key == "imap_auth_mailbox"
    assert issue.translation_placeholders == {"mailbox": "anna@web.de"}
    # The first one works again: the other's repair stays.
    first.error = None
    coord._mail_next = None
    await coord.async_import_mail()
    assert registry.async_get_issue(DOMAIN, "imap_auth") is None
    assert registry.async_get_issue(DOMAIN, "imap_auth_anna") is not None


async def test_the_log_tells_which_mailbox_without_host_or_user(hass, caplog, freezer):
    anna = FakeMailbox(error=ImapUnavailable("timeout"))
    coord = await _coordinator(hass, FakeMailbox(), {"anna": anna})
    for _ in range(3):
        await coord.async_import_mail()
        freezer.tick(timedelta(hours=1))
    [record] = [r for r in caplog.records if "could not be reached" in r.getMessage()]
    assert "(mailbox 2)" in record.getMessage()
    assert "web.de" not in caplog.text


async def test_the_position_is_the_one_in_the_options(hass):
    clients = {"anna": FakeMailbox(), "ben": FakeMailbox()}
    coord = await _coordinator(hass, FakeMailbox(), clients)
    assert [box.position for box in coord._mailboxes] == [1, 2, 3]


async def test_without_a_first_mailbox_the_further_ones_count_from_one(hass):
    options = {key: value for key, value in OPTIONS.items() if key not in FIRST}
    clients = {"anna": FakeMailbox(), "ben": FakeMailbox()}
    coord = await _coordinator(hass, None, clients, options)
    assert [box.label for box in coord._mailboxes[1:]] == ["", " (mailbox 2)"]


# ----- diagnostics -----


async def test_diagnostics_tell_the_state_of_each_mailbox_without_naming_it(hass):
    anna = FakeMailbox(error=ImapUnavailable("x"))
    coord = await _coordinator(hass, FakeMailbox(), {"anna": anna})
    await coord.async_import_mail()
    state = coord.diagnostics()["mail_import"]
    assert (state["last_error"], state["error_streak"]) == (None, 0)
    [further] = state["further_mailboxes"]
    assert (further["last_error"], further["error_streak"]) == ("unavailable", 1)
    assert further["default_owner"] is True
    assert "anna" not in str(state)
    assert "web.de" not in str(state)


async def test_diagnostics_without_further_mailboxes(hass):
    coord = await _coordinator(hass, FakeMailbox(), {}, dict(FIRST))
    assert coord.diagnostics()["mail_import"]["further_mailboxes"] == []


# ----- default person of a mailbox -----


async def test_unclear_parcels_belong_to_the_person_of_their_mailbox(hass):
    first = FakeMailbox([("1", _mail(1))])
    anna = FakeMailbox([("1", _mail(2)), ("2", _mail(3, "ben@example.org"))])
    options = {**OPTIONS, CONF_DEFAULT_OWNER: CARLA}
    coord = await _coordinator(hass, first, {"anna": anna}, options)
    await coord.async_import_mail()
    p1, p2, p3 = (coord.store.get(_number(i)) for i in (1, 2, 3))
    assert coord.effective_owner(p1) == CARLA  # first mailbox: "Unklare Pakete gehören"
    assert coord.effective_owner(p2) == ANNA
    assert coord.effective_owner(p3) == BEN  # the mail names a person: she wins
    assert p2.owner is None  # like the general default: never stored as the owner
    assert not coord.has_own_owner(p2)


async def test_the_first_mailbox_can_have_a_person_too(hass):
    options = {**OPTIONS, "imap_default_owner": BEN, CONF_DEFAULT_OWNER: CARLA}
    coord = await _coordinator(hass, FakeMailbox([("1", _mail(1))]), {}, options)
    await coord.async_import_mail()
    assert coord.effective_owner(coord.store.get(_number(1))) == BEN


async def test_the_first_push_already_goes_to_the_person_of_the_mailbox(hass):
    coord = await _coordinator(hass, None, {"anna": FakeMailbox([("1", _mail(1))])})
    seen = []
    changed = coord._mail_changed

    def note(change):
        seen.append(coord.effective_owner(change.parcel))
        changed(change)

    with patch.object(coord, "_mail_changed", side_effect=note):
        await coord.async_import_mail()
    assert seen == [ANNA]


async def test_a_changed_or_missing_person_of_the_mailbox_applies_at_once(hass):
    options = {**OPTIONS, CONF_DEFAULT_OWNER: CARLA}
    coord = await _coordinator(hass, None, {"anna": FakeMailbox([("1", _mail(1))])}, options)
    await coord.async_import_mail()
    parcel = coord.store.get(_number(1))

    def set_boxes(*boxes):
        hass.config_entries.async_update_entry(
            coord.entry, options={**options, CONF_MAILBOXES: list(boxes)}
        )

    set_boxes(_box("anna", BEN))
    assert coord.effective_owner(parcel) == BEN
    set_boxes(_box("anna", "person.gone"))  # not set up here: the general default
    assert coord.effective_owner(parcel) == CARLA
    set_boxes(_box("anna"))
    assert coord.effective_owner(parcel) == CARLA
    set_boxes()  # the mailbox was removed
    assert coord.effective_owner(parcel) == CARLA
    set_boxes(_box("anna", ANNA))
    hass.states.async_remove(ANNA)  # gone from Home Assistant
    assert coord.effective_owner(parcel) == CARLA


async def test_everybody_set_by_hand_stays_everybodys(hass):
    coord = await _coordinator(hass, None, {"anna": FakeMailbox([("1", _mail(1))])})
    await coord.async_import_mail()
    await coord.async_set_owner(_number(1), "all")
    assert coord.effective_owner(coord.store.get(_number(1))) is None


async def test_the_first_mailbox_with_a_person_keeps_the_parcel(hass):
    coord = await _coordinator(hass, FakeMailbox(), {})
    parcel = Parcel("1", "dhl", "mail", None, dt_util.utcnow(), None)
    coord._note_mailbox(parcel, PRIMARY_MAILBOX)
    assert coord.effective_owner(parcel) is None
    coord._note_mailbox(parcel, "anna")  # the first one names nobody
    assert coord.effective_owner(parcel) == ANNA
    coord._note_mailbox(parcel, "ben")
    coord._note_mailbox(parcel, None)  # handed in over HTTP: no mailbox
    coord._note_mailbox(parcel, "anna")
    assert coord.effective_owner(parcel) == ANNA
    assert parcel.mailboxes == [PRIMARY_MAILBOX, "anna", "ben"]


def _status_mail(subject: str, message_id: str, number: str = _number(7)) -> bytes:
    return (
        "From: DHL <noreply@dhl.de>\r\n"
        f"Message-ID: <{message_id}@example.org>\r\nSubject: {subject}\r\nDate: {DATE}\r\n"
        "Content-Type: text/plain; charset=utf-8\r\n\r\n"
        f"Sendungsnummer {number}\r\n"
    ).encode()


ON_ITS_WAY, DELIVERED = "Ihre Sendung ist unterwegs", "Ihre Sendung wurde zugestellt"


@pytest.mark.parametrize("same_id", [True, False])
async def test_a_mail_in_two_mailboxes_belongs_to_the_one_with_a_person(hass, same_id):
    """The first mailbox names nobody, Anna's holds the same mail: it changes nothing any
    more, but her mailbox told of the parcel all the same - and "Zugestellt" is hers."""
    first, anna = FakeMailbox(), FakeMailbox()
    options = {**OPTIONS, CONF_DEFAULT_OWNER: CARLA}
    coord = await _coordinator(hass, first, {"anna": anna}, options)
    seen = []
    changed = coord._mail_changed

    def note(change):
        seen.append((change.parcel.status.value, coord.effective_owner(change.parcel)))
        changed(change)

    with patch.object(coord, "_mail_changed", side_effect=note):
        for subject, name in ((ON_ITS_WAY, "x1"), (DELIVERED, "x2")):
            first.mails = [("1", _status_mail(subject, name))]
            anna.mails = [("1", _status_mail(subject, name if same_id else f"{name}b"))]
            for box in coord._mailboxes:
                box.next = None
            await coord.async_import_mail()
    parcel = coord.store.get(_number(7))
    assert parcel.mailboxes == [PRIMARY_MAILBOX, "anna"]
    assert coord.effective_owner(parcel) == ANNA
    assert parcel.owner is None  # still only looked up, never stored
    # Told once each. The very first news came before Anna's mailbox was read.
    assert seen == [("in_transit", CARLA), ("delivered", ANNA)]


async def test_a_known_mail_does_not_move_a_parcel_to_another_person(hass):
    """Two mailboxes with a person: the first one keeps the parcel. An owner the mail
    named and "everybody" set by hand stay as well."""
    mails = [("1", _mail(1)), ("2", _mail(2, "carla@example.org")), ("3", _mail(3))]
    anna, ben = FakeMailbox(mails), FakeMailbox()
    coord = await _coordinator(hass, None, {"anna": anna, "ben": ben})
    await coord.async_import_mail()
    await coord.async_set_owner(_number(3), "all")
    ben.mails = list(mails)
    coord._mailboxes[2].next = None
    await coord.async_import_mail()
    owners = [coord.effective_owner(coord.store.get(_number(i))) for i in (1, 2, 3)]
    assert owners == [ANNA, CARLA, None]


async def test_a_known_mail_touches_no_other_parcel_and_brings_none_back(hass):
    """Only the parcel the mail names gets the mailbox; one that was removed stays away."""
    first, anna = FakeMailbox([(str(i), _mail(i)) for i in (1, 2, 3)]), FakeMailbox()
    coord = await _coordinator(hass, first, {"anna": anna})
    await coord.async_import_mail()
    coord.store.remove(_number(3))
    anna.mails = [("1", _mail(1)), ("3", _mail(3))]
    coord._mailboxes[1].next = None
    await coord.async_import_mail()
    assert set(coord.store.parcels) == {_number(1), _number(2)}
    assert coord.store.get(_number(1)).mailboxes == [PRIMARY_MAILBOX, "anna"]
    assert coord.store.get(_number(2)).mailboxes == [PRIMARY_MAILBOX]


def test_parcels_named_finds_the_entries_an_update_is_about():
    now = dt_util.utcnow()

    def entry(number, carrier, ref=None):
        return Parcel(number, carrier, "mail", None, now, None, tracking_ref=ref)

    parcels = {
        p.number: p
        for p in (
            entry("AMZ1", "amazon"),
            entry("AMZ1P2", "amazon", _number(1)),
            entry("AMZ12", "amazon"),
            entry(_number(2), "dhl"),
            entry("123456789012", "gls"),
        )
    }

    def named(carrier, number):
        update = MailUpdate(number, carrier, None, now)
        return [p.number for p in parcels_named(parcels, update)]

    assert named("amazon", "AMZ1") == ["AMZ1", "AMZ1P2"]  # every box of the order, not AMZ12
    assert named("dhl", _number(1)) == ["AMZ1P2"]  # the order that took the parcel in
    assert named("dhl", _number(2)) == [_number(2)]
    assert named("dhl", _number(3)) == []
    assert named("gls", "12345678901") == ["123456789012"]  # typed in with its check digit
    assert named("dhl", "12345678901") == []
    assert named("aliexpress", "") == []  # names no order: nothing to go by


async def test_an_order_keeps_the_person_when_it_takes_in_a_carriers_parcel(hass):
    """The order was told in the first mailbox, the carrier's parcel in Anna's: folded
    into one entry it is still hers."""
    now = dt_util.utcnow()
    order = Parcel("AMZ1", "amazon", "mail", None, now, None, mailboxes=[PRIMARY_MAILBOX])
    parcel = Parcel(_number(1), "dhl", "mail", None, now, None, mailboxes=["anna"])
    parcels = {p.number: p for p in (order, parcel)}
    _fold(parcels, parcel, order)
    assert parcels == {"AMZ1": order}
    coord = await _coordinator(hass, FakeMailbox(), {})
    assert coord.effective_owner(order) == ANNA


def test_the_mailboxes_are_stored_with_the_parcel():
    parcel = Parcel("1", "dhl", "mail", None, dt_util.utcnow(), None, mailboxes=["anna"])
    assert Parcel.from_dict(parcel.to_dict()).mailboxes == ["anna"]
    old = parcel.to_dict()
    del old["mailboxes"]  # stored by an older version
    assert Parcel.from_dict(old).mailboxes == []
    for odd in (5, "anna", None):
        assert Parcel.from_dict({**old, "mailboxes": odd}).mailboxes == []
    assert Parcel.from_dict({**old, "mailboxes": ["a", 5, "a"]}).mailboxes == ["a"]


async def test_an_order_in_the_box_of_another_gets_the_mailbox_too(hass):
    """Issue #55: the mail in Anna's mailbox shows the second order only by its items. It
    is hers as well, before it is told; an order that is not in the box is not."""
    options = {**OPTIONS, CONF_DEFAULT_OWNER: CARLA}
    coord = await _coordinator(hass, FakeMailbox(), {"anna": FakeMailbox()}, options)
    now = dt_util.utcnow()
    seen = {}
    changed = coord._mail_changed

    def note(change):
        seen[change.parcel.number] = coord.effective_owner(change.parcel)
        changed(change)

    def handle(name, update, mailbox):
        mail = _ParsedMail(message_id=f"<{name}@example.org>", result=MailResult([update]))
        coord._handle_mail(mail, now, mailbox)

    handle("a", _shipped(A, ID_A, LAMP), PRIMARY_MAILBOX)
    handle("b", _shipped(B, ID_B, CABLE), PRIMARY_MAILBOX)
    handle("c", _shipped(C, ID_C, SOAP), PRIMARY_MAILBOX)
    with patch.object(coord, "_mail_changed", side_effect=note):
        handle("box", _box_mail(ParcelStatus.DELIVERED, LAMP, CABLE), "anna")
    assert seen == {A: ANNA, B: ANNA}
    assert coord.store.get(B).mailboxes == [PRIMARY_MAILBOX, "anna"]
    assert coord.store.get(C).mailboxes == [PRIMARY_MAILBOX]
    assert coord.store.get(C).status is ParcelStatus.IN_TRANSIT
