"""Card: option ``show`` – the card hides itself while nothing is due (run in Node)."""

import json
import shutil
import subprocess

import pytest

from custom_components.parcel_tracker.card_install import BUNDLED_CARD

NODE = shutil.which("node")
SOURCE = BUNDLED_CARD.read_text(encoding="utf-8")

SCRIPT = r"""
const fs = require("fs");
const vm = require("vm");
const defined = {};
// The host element as Home Assistant's hui-card sees it: the `hidden` property mirrors the
// attribute, events are collected.
class FakeHost {
  constructor() { this.hidden = false; this.events = []; }
  toggleAttribute(name, force) { if (name === "hidden") this.hidden = !!force; }
  dispatchEvent(ev) { this.events.push(ev); return true; }
}
class FakeEvent {
  constructor(type, init) { this.type = type; Object.assign(this, init); }
}
const sandbox = {
  HTMLElement: FakeHost,
  Event: FakeEvent,
  customElements: { get: (n) => defined[n], define: (n, c) => { defined[n] = c; } },
  window: {},
  location: { reload() {} },
  document: { createElement: () => fakeEl() },
};
vm.createContext(sandbox);
vm.runInContext(
  fs.readFileSync(process.argv[1], "utf8")
    + "\n;globalThis.__mode = showMode; globalThis.__show = shouldShow;"
    + "globalThis.__modes = SHOW_MODES; globalThis.__note = hiddenNote;",
  sandbox,
);
const Card = defined["parcel-tracker-card"];

const fakeEl = () => {
  const el = {
    hidden: false, value: "", innerHTML: "", textContent: "", className: "", title: "",
    listeners: {}, attrs: {}, kids: {}, dataset: {},
    addEventListener(name, fn) { el.listeners[name] = fn; },
    setAttribute(name, value) { el.attrs[name] = String(value); },
    focus() {},
    contains() { return false; },
    querySelector(sel) {
      if (sel === 'option[value="other"]') return null;
      return (el.kids[sel] ||= fakeEl());
    },
    querySelectorAll() { return []; },
    appendChild() {},
    toggleAttribute() {},
    insertAdjacentHTML() {},
  };
  return el;
};

let tick = 0;
// today: [sure, possible, delivered] of sensor.pakete_heute, active: sensor.pakete_unterwegs.
function hassWith({ today = [0, 0, 0], active = 0 } = {}) {
  const states = {};
  tick += 1;
  if (today !== null) {
    const [sure, possible, delivered] = today;
    const attributes = {};
    if (possible !== undefined) attributes.possible_count = possible;
    if (delivered !== undefined) attributes.delivered_today_count = delivered;
    states["sensor.pakete_heute"] = { state: String(sure), attributes, last_updated: "t" + tick };
  }
  if (active !== null) {
    states["sensor.pakete_unterwegs"] = {
      state: String(active), attributes: {}, last_updated: "t" + tick };
  }
  return { states, entities: {}, callService: async () => {} };
}

function mount(config, hass, before, after = hass) {
  const card = new Card();
  const els = {};
  const root = {
    innerHTML: "", activeElement: null,
    getElementById(id) { return (els[id] ||= fakeEl()); },
  };
  card.attachShadow = () => root;
  if (before) before(card);
  card.setConfig(config);
  card.hass = after;
  return { card, els, root };
}
const look = (m) => ({
  hidden: m.card.hidden,
  note: m.els["hidden-note"].hidden ? null : m.els["hidden-note"].textContent,
  events: m.card.events.map((e) => [e.type, e.detail.value, e.bubbles, e.composed]),
});

const out = { modes: sandbox.__modes };
out.mode = {
  none: sandbox.__mode(undefined), empty: sandbox.__mode({}),
  always: sandbox.__mode({ show: "always" }), active: sandbox.__mode({ show: "active" }),
  today: sandbox.__mode({ show: "today" }),
  todayPossible: sandbox.__mode({ show: "today_possible" }),
  upper: sandbox.__mode({ show: " Today_Possible " }), unknown: sandbox.__mode({ show: "never" }),
  soon: sandbox.__mode({ show: "SOON" }),
  bool: sandbox.__mode({ show: true }), nothing: sandbox.__mode({ show: null }),
};

// The decision: every mode against every situation.
const CASES = {
  nothing: hassWith(),
  activeOnly: hassWith({ active: 2 }),
  sure: hassWith({ today: [1, 0, 0], active: 1 }),
  possible: hassWith({ today: [0, 1, 0], active: 1 }),
  delivered: hassWith({ today: [0, 0, 1], active: 0 }),
  noActiveSensor: hassWith({ active: null }),
  noTodaySensor: hassWith({ today: null }),
  noSensors: hassWith({ today: null, active: null }),
  oldTodaySensor: hassWith({ today: [0, undefined, undefined] }),
  oldTodaySensorPossible: hassWith({ today: [0, 0, undefined] }),
  unavailable: { states: {
    "sensor.pakete_heute": { state: "unavailable", attributes: {} },
    "sensor.pakete_unterwegs": { state: "unavailable", attributes: {} } } },
  unknown: { states: {
    "sensor.pakete_heute": { state: "unknown", attributes: {} },
    "sensor.pakete_unterwegs": { state: "unknown", attributes: {} } } },
  noHass: undefined,
  noStates: {},
};
out.decision = {};
for (const mode of sandbox.__modes) {
  out.decision[mode] = Object.fromEntries(
    Object.entries(CASES).map(([name, hass]) => [name, sandbox.__show(mode, hass)]));
}
out.note = sandbox.__note("active");

// On a dashboard.
const quiet = mount({ show: "active" }, hassWith());
out.hiddenAtStart = look(quiet);
quiet.card.hass = hassWith();  // still nothing: no second event
out.stillHidden = look(quiet);
quiet.card.hass = hassWith({ active: 1 });
out.shownAgain = look(quiet);
quiet.card.hass = hassWith({ active: 0 });
out.hiddenAgain = look(quiet);

out.always = look(mount({}, hassWith()));
out.visible = look(mount({ show: "active" }, hassWith({ active: 3 })));
out.oldIntegration = look(mount({ show: "active" }, hassWith({ active: null })));
const possibleOnly = () => hassWith({ today: [0, 1, 0], active: 1 });
out.today = look(mount({ show: "today" }, possibleOnly()));
out.todayPossible = look(mount({ show: "today_possible" }, possibleOnly()));

// In edit mode / the card preview Home Assistant sets `preview` (and `editMode`) before hass.
const edited = mount({ show: "active" }, hassWith(),
  (card) => { card.preview = true; card.editMode = true; });
out.preview = look(edited);
edited.card.preview = false; edited.card.editMode = false;
out.previewOff = look(edited);
edited.card.preview = true;
out.previewOn = look(edited);
const legacy = mount({ show: "today" }, hassWith(), (card) => { card.editMode = true; });
out.editModeOnly = look(legacy);
out.previewGetter = [edited.card.preview, legacy.card.preview, legacy.card.editMode];
const busy = mount({ show: "active" }, hassWith({ active: 2 }), (card) => { card.preview = true; });
out.previewWithParcels = look(busy);

// The add form keeps the card while it is open.
const form = mount({ show: "active" }, hassWith({ active: 1 }));
form.els.toggle.listeners.click();
form.card.hass = hassWith({ active: 0 });
out.formOpen = look(form);
form.els.toggle.listeners.click();
out.formClosed = look(form);

// A changed option takes effect on a built card.
const changed = mount({ show: "active" }, hassWith());
changed.card.setConfig({});
out.configChanged = look(changed);
changed.card.setConfig({ show: "today" });
out.configChangedBack = look(changed);

// ---- show: soon ----------------------------------------------------------------------
// parcels: [state, days_until, more]; more: attributes (`number`), `closed` (not in
// sensor.pakete_unterwegs), `gone` (in its list, without a sensor of its own).
function soonHass(parcels, { delivered = [], active = {}, today = {} } = {}) {
  tick += 1;
  const states = {};
  const entities = {};
  const open = [];
  parcels.forEach(([state, days, { closed, gone, listed, listedGift, ...more } = {}], i) => {
    const number = listed || more.number || `99999999990${i}`;
    if (!closed) open.push({ number, gift: listedGift || more.gift === true });
    if (gone) return;
    const id = `sensor.paket_${i}`;
    entities[id] = { platform: "parcel_tracker" };
    states[id] = { entity_id: id, state, last_updated: "t" + tick,
      attributes: { number, carrier: "dhl", days_until: days, events: [], ...more } };
  });
  states["sensor.pakete_unterwegs"] = { state: String(open.length),
    attributes: { parcels: open }, last_updated: "t" + tick, ...active };
  states["sensor.pakete_heute"] = { state: "0", last_updated: "t" + tick,
    attributes: { parcels: [], possible: [], possible_count: 0,
      delivered_today: delivered.map((number) => ({ number, gift: number === "G" })),
      delivered_today_count: delivered.length }, ...today };
  return { states, entities, callService: async () => {} };
}
const soon = (...args) => sandbox.__show("soon", soonHass(...args));
out.soonDays = {};
for (const state of ["pre_transit", "unknown", "in_transit", "at_delivery_depot", "exception",
                     "out_for_delivery", "awaiting_pickup"]) {
  out.soonDays[state] = [-5, 0, 1, 2, 3, 166, null].map((days) => soon([[state, days]]));
}
out.soon = {
  nothing: soon([]),
  // The first day of a span counts, its last day does not.
  spanFrom2: soon([["in_transit", 2, { eta_date: "2030-01-03", eta_latest: "2030-01-09" }]]),
  spanFrom3: soon([["in_transit", 3, { eta_date: "2030-01-04", eta_latest: "2030-01-09" }]]),
  spanRunning: soon([["pre_transit", -4, { eta_date: "2030-01-01", eta_latest: "2030-01-09" }]]),
  oneOfMany: soon([["pre_transit", 166], ["pre_transit", null], ["in_transit", 2]]),
  noneOfMany: soon([["pre_transit", 166], ["pre_transit", null], ["in_transit", 3]]),
  closed: soon([["in_transit", 0, { closed: true, outgoing: true }],
                ["in_transit", null, { closed: true, outgoing: true }],
                ["cancelled", 0, { closed: true }], ["delivered", 0, { closed: true }]]),
  deliveredToday: soon([["delivered", null, { closed: true, number: "N" }]],
                       { delivered: ["N"] }),
  // Unreadable sources keep the card.
  noActive: soon([["pre_transit", 9]], { active: { state: "unavailable", attributes: {} } }),
  oldActive: soon([["pre_transit", 9]], { active: { attributes: {} } }),
  noToday: soon([["pre_transit", 9]], { today: { state: "unavailable", attributes: {} } }),
  parcelGone: soon([["pre_transit", 9, { gone: true }]]),
  parcelUnavailable: soon([["unavailable", null]]),
  noDaysAttribute: soon([["pre_transit", undefined]]),
};
const soonKeep = (parcels, keep, opts) =>
  sandbox.__show("soon", soonHass(parcels, opts), new Set(keep));
const TWO = [["in_transit", 1, { number: "A" }], ["pre_transit", 9, { number: "B" }]];
out.soonKeep = {
  mine: soonKeep(TWO, ["A"]), other: soonKeep(TWO, ["B"]), none: soonKeep(TWO, []),
  delivered: soonKeep([], ["D"], { delivered: ["D"] }),
  deliveredOther: soonKeep([], ["B"], { delivered: ["D"] }),
  // A parcel without a sensor is no row of the card: with a filter it does not count.
  gone: soonKeep([["in_transit", 1, { number: "A", gone: true }]], []),
};

// On a dashboard: options person / include_unassigned / gifts, and the states changing.
const ANNA = [["in_transit", 1, { owner: "person.anna" }],
  ["pre_transit", 9, { owner: "person.ben" }]];
const ALL = [["in_transit", 1, { owner: null }]];
const at = (config, parcels, opts) =>
  look(mount({ show: "soon", ...config }, soonHass(parcels, opts))).hidden;
out.soonPerson = {
  all: at({}, ANNA), anna: at({ person: "person.anna" }, ANNA),
  ben: at({ person: "person.ben" }, ANNA),
  unassigned: at({ person: "person.ben" }, ALL),
  strict: at({ person: "person.ben", include_unassigned: false }, ALL),
};
const GIFT = [["in_transit", 1, { gift: true, number: "G" }], ["pre_transit", 9]];
const GIFT_DONE = [["delivered", null, { gift: true, number: "G", closed: true }]];
out.soonGifts = {
  show: at({}, GIFT), hide: at({ gifts: "hide" }, GIFT),
  others: at({ gifts: "hide_for_others" }, GIFT),
  deliveredShow: at({}, GIFT_DONE, { delivered: ["G"] }),
  deliveredHide: at({ gifts: "hide" }, GIFT_DONE, { delivered: ["G"] }),
};
// The gift is for the user, who is a gift viewer (gift_viewer names it as `hidden`), and its
// sensor is missing or cannot be read: the card cannot tell that it has to hide it.
const CardSet = vm.runInContext("Set", sandbox);  // the card's own `Set` (instanceof)
const ownGift = (gifts, [state, days, more], opts = {}, hidden = ["G"]) => {
  const m = mount({ show: "soon", gifts }, undefined, (card) => {
    card._viewer = true; card._viewerUser = "u1"; card._hidden = new CardSet(hidden);
    card._viewerGifts = new CardSet(["G"]);
  }, { ...soonHass([[state, days, { gift: true, number: "G", ...more }], ["pre_transit", 9]], opts),
       user: { id: "u1" } });
  return look(m).hidden;
};
const DONE_OPTS = { delivered: ["G"] };
out.soonOwnGift = {};
for (const gifts of ["show", "hide_for_others", "hide"]) {
  out.soonOwnGift[gifts] = {
    missing: ownGift(gifts, ["in_transit", 1, { gone: true }]),
    unavailable: ownGift(gifts, ["unavailable", null, {}]),
    // As Home Assistant restores it: no attributes of the integration, or only some.
    restored: ownGift(gifts, ["unavailable", null, { number: null, listed: "G" }]),
    noGiftFlag: ownGift(gifts, ["unavailable", null, { gift: undefined, listedGift: true }]),
    readable: ownGift(gifts, ["in_transit", 1, {}]),
    delivered: ownGift(gifts, ["delivered", null, { gone: true, closed: true }], DONE_OPTS),
  };
}
// The viewer of somebody else's gift still has it counted while its sensor can be read.
out.soonOtherGift = ownGift("hide_for_others", ["in_transit", 1, {}], {}, []);
// A plain parcel that cannot be read keeps the card, whatever `gifts` says.
out.soonPlainUnreadable = [
  at({ gifts: "hide_for_others" }, [["unavailable", null]]),
  at({ gifts: "hide" }, [["unavailable", null]]),
];
const moving = mount({ show: "soon" }, soonHass([["pre_transit", 3]]));
out.soonAtStart = look(moving);
moving.card.hass = soonHass([["pre_transit", 2]]);  // midnight: the sensor counts down
out.soonNextDay = look(moving);
moving.card.hass = soonHass([["pre_transit", 12]]);  // postponed
out.soonPostponed = look(moving);
moving.card.preview = true;
out.soonPreview = look(moving);
console.log(JSON.stringify(out));
"""

MODES = ["always", "active", "today", "today_possible", "soon"]
NOTE = "Ausgeblendet, solange nichts ansteht (show: {})"


@pytest.fixture(scope="module")
def card():
    if NODE is None:
        pytest.skip("node not installed")
    run = subprocess.run(
        [NODE, "-e", SCRIPT, str(BUNDLED_CARD)], capture_output=True, text=True, check=True
    )
    return json.loads(run.stdout)


HIDE = ["card-visibility-changed", False, True, True]
SHOW = ["card-visibility-changed", True, True, True]


def test_show_option_has_five_values_and_falls_back_to_always(card):
    assert card["modes"] == MODES
    assert card["mode"] == {
        "none": "always", "empty": "always", "always": "always", "active": "active",
        "today": "today", "todayPossible": "today_possible", "upper": "today_possible",
        "soon": "soon", "unknown": "always", "bool": "always", "nothing": "always",
    }


def test_always_is_always_visible(card):
    assert set(card["decision"]["always"].values()) == {True}
    assert card["always"] == {"hidden": False, "note": None, "events": []}


def test_active_follows_the_sensor_of_parcels_on_the_way(card):
    decision = card["decision"]["active"]
    assert decision["nothing"] is False
    assert decision["delivered"] is False  # delivered today, nothing on the way any more
    for case in ("activeOnly", "sure", "possible"):
        assert decision[case] is True, case


def test_today_needs_a_sure_or_a_delivered_parcel(card):
    decision = card["decision"]["today"]
    assert decision["sure"] is True
    assert decision["delivered"] is True
    for case in ("nothing", "activeOnly", "possible"):
        assert decision[case] is False, case


def test_today_possible_also_counts_possible_parcels(card):
    decision = card["decision"]["today_possible"]
    for case in ("sure", "delivered", "possible"):
        assert decision[case] is True, case
    for case in ("nothing", "activeOnly"):
        assert decision[case] is False, case


def test_missing_sensor_keeps_the_card_visible(card):
    """An integration from before v0.3.11 has no sensor.pakete_unterwegs: do not hide."""
    decision = card["decision"]
    for case in ("noActiveSensor", "noSensors", "unavailable", "unknown", "noHass", "noStates"):
        assert decision["active"][case] is True, case
    assert decision["active"]["noTodaySensor"] is False  # not needed for `active`
    for mode in ("today", "today_possible"):
        for case in ("noTodaySensor", "noSensors", "unavailable", "unknown", "noHass",
                     "noStates", "oldTodaySensor"):
            assert decision[mode][case] is True, (mode, case)
        assert decision[mode]["noActiveSensor"] is False  # not needed for these
    # Only the value the mode needs has to be there.
    assert decision["today"]["oldTodaySensorPossible"] is True
    assert decision["today_possible"]["oldTodaySensorPossible"] is True
    assert card["oldIntegration"] == {"hidden": False, "note": None, "events": []}


def test_card_hides_the_way_home_assistant_expects(card):
    """`hidden` on the card plus the event hui-card listens to (bubbling, composed)."""
    assert card["hiddenAtStart"] == {"hidden": True, "note": None, "events": [HIDE]}
    assert card["stillHidden"]["events"] == [HIDE]  # fired on changes only
    assert card["shownAgain"] == {"hidden": False, "note": None, "events": [HIDE, SHOW]}
    assert card["hiddenAgain"] == {"hidden": True, "note": None, "events": [HIDE, SHOW, HIDE]}
    assert card["visible"] == {"hidden": False, "note": None, "events": []}
    assert card["today"]["hidden"] is True
    assert card["todayPossible"]["hidden"] is False


def test_card_stays_visible_in_edit_mode_with_a_note(card):
    assert card["note"] == NOTE.format("active")
    assert card["preview"] == {"hidden": False, "note": NOTE.format("active"), "events": []}
    assert card["previewOff"] == {"hidden": True, "note": None, "events": [HIDE]}
    assert card["previewOn"] == {
        "hidden": False, "note": NOTE.format("active"), "events": [HIDE, SHOW],
    }
    # Older frontends only set `editMode`.
    assert card["editModeOnly"] == {"hidden": False, "note": NOTE.format("today"), "events": []}
    assert card["previewGetter"] == [True, False, True]
    assert card["previewWithParcels"] == {"hidden": False, "note": None, "events": []}


def test_open_add_form_keeps_the_card(card):
    assert card["formOpen"] == {"hidden": False, "note": None, "events": []}
    assert card["formClosed"] == {"hidden": True, "note": None, "events": [HIDE]}


def test_config_change_on_a_built_card_takes_effect(card):
    assert card["configChanged"] == {"hidden": False, "note": None, "events": [HIDE, SHOW]}
    assert card["configChangedBack"]["hidden"] is True


def test_soon_starts_two_days_before_the_delivery_day(card):
    """-5, 0, 1, 2 | 3, 166 | no day known."""
    days = card["soonDays"]
    for state in ("pre_transit", "unknown"):
        assert days[state] == [True] * 4 + [False, False] + [False], state
    for state in ("in_transit", "at_delivery_depot", "exception"):
        assert days[state] == [True] * 4 + [False, False] + [True], state
    # In delivery is today, ready for pickup is there: whatever the estimate says.
    for state in ("out_for_delivery", "awaiting_pickup"):
        assert days[state] == [True] * 7, state


def test_soon_counts_the_first_day_of_a_span(card):
    soon = card["soon"]
    assert (soon["spanFrom2"], soon["spanFrom3"], soon["spanRunning"]) == (True, False, True)


def test_soon_needs_one_parcel_that_counts(card):
    soon = card["soon"]
    assert soon["oneOfMany"] is True
    for case in ("nothing", "noneOfMany", "closed"):
        assert soon[case] is False, case


def test_soon_shows_what_was_delivered_today(card):
    assert card["soon"]["deliveredToday"] is True
    assert card["decision"]["soon"]["delivered"] is True


def test_soon_stays_visible_when_a_source_cannot_be_read(card):
    soon = card["soon"]
    for case in ("noActive", "oldActive", "noToday", "parcelGone", "parcelUnavailable",
                 "noDaysAttribute"):
        assert soon[case] is True, case
    decision = card["decision"]["soon"]
    for case in ("noActiveSensor", "noTodaySensor", "noSensors", "oldTodaySensor",
                 "unavailable", "unknown", "noHass", "noStates"):
        assert decision[case] is True, case
    assert decision["nothing"] is False  # no list, but the sensor says 0


def test_soon_counts_only_the_parcels_of_the_card(card):
    assert card["soonKeep"] == {
        "mine": True, "other": False, "none": False, "delivered": True,
        "deliveredOther": False, "gone": False,
    }
    hidden = card["soonPerson"]
    assert hidden == {
        "all": False, "anna": False, "ben": True, "unassigned": False, "strict": True,
    }


def test_soon_is_not_triggered_by_hidden_gifts(card):
    assert card["soonGifts"] == {
        "show": False, "hide": True, "others": True, "deliveredShow": False,
        "deliveredHide": True,
    }


def test_soon_is_not_triggered_by_a_gift_without_a_readable_sensor(card):
    """A hidden gift must not show the card, even if the card cannot see that it is one."""
    unreadable = ("missing", "unavailable", "restored", "noGiftFlag", "delivered")
    for gifts in ("hide_for_others", "hide"):
        hidden = card["soonOwnGift"][gifts]
        for case in (*unreadable, "readable"):
            assert hidden[case] is True, (gifts, case)
    # Without hidden gifts an unreadable parcel keeps the card, a gift too.
    assert set(card["soonOwnGift"]["show"].values()) == {False}
    assert card["soonOtherGift"] is False
    assert card["soonPlainUnreadable"] == [False, False]


def test_soon_follows_the_sensors_on_the_dashboard(card):
    assert card["soonAtStart"] == {"hidden": True, "note": None, "events": [HIDE]}
    assert card["soonNextDay"] == {"hidden": False, "note": None, "events": [HIDE, SHOW]}
    assert card["soonPostponed"] == {"hidden": True, "note": None, "events": [HIDE, SHOW, HIDE]}
    assert card["soonPreview"] == {
        "hidden": False, "note": NOTE.format("soon"), "events": [HIDE, SHOW, HIDE, SHOW],
    }


def test_source_names_the_sensor_and_has_the_note_line():
    assert 'const ACTIVE_ENTITY = "sensor.pakete_unterwegs";' in SOURCE
    assert 'id="hidden-note"' in SOURCE
    assert "card-visibility-changed" in SOURCE
