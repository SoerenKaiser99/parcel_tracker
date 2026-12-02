"""Card: sent parcels by hand (issue #101). The add form's "Richtung", the button that turns
a parcel's direction (set_outgoing) and the option ``show_outgoing`` for ``show: active``.
Run in Node."""

import json
import shutil
import subprocess

import pytest

from custom_components.parcel_tracker.card_install import BUNDLED_CARD

NODE = shutil.which("node")
SOURCE = BUNDLED_CARD.read_text(encoding="utf-8")
SENT = "00340999999999999931"
OTHER = "00340999999999999932"
ORDER = "AMZ99999999999999901"
GIFT = "00340999999999999933"

SCRIPT = r"""
const fs = require("fs");
const vm = require("vm");
const defined = {};
const fakeEl = () => {
  let html = "";
  const el = {
    hidden: false, value: "", textContent: "", className: "", title: "",
    listeners: {}, attrs: {}, kids: {}, children: [], dataset: {},
    get innerHTML() { return html; },
    set innerHTML(value) { html = value; el.children = []; },
    addEventListener(name, fn) { el.listeners[name] = fn; },
    setAttribute(name, value) { el.attrs[name] = String(value); },
    toggleAttribute(name, force) { if (name === "hidden") el.hidden = !!force; },
    focus() {},
    contains() { return false; },
    appendChild(child) { el.children.push(child); },
    querySelector(sel) {
      if (sel === 'option[value="other"]') return null;
      return (el.kids[sel] ||= fakeEl());
    },
    querySelectorAll() { return []; },
    insertAdjacentHTML() {},
  };
  return el;
};
class FakeHost {
  constructor() { this.hidden = false; }
  toggleAttribute(name, force) { if (name === "hidden") this.hidden = !!force; }
  dispatchEvent() { return true; }
}
const sandbox = {
  HTMLElement: FakeHost,
  customElements: { get: (n) => defined[n], define: (n, c) => { defined[n] = c; } },
  window: {}, Event: class { constructor(n, init) { this.type = n; Object.assign(this, init); } },
  document: { createElement: () => fakeEl() },
  location: { reload() {} },
};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8")
  + "\n;globalThis.__shown = outgoingShown; globalThis.__show = shouldShow;", sandbox);
const Card = defined["parcel-tracker-card"];
const [SENT, OTHER, ORDER, GIFT] = process.argv.slice(2);

const parcel = (number, state, extra) => ({ entity_id: `sensor.paket_${number}`, state,
  last_updated: "t0", attributes: Object.assign({ number, name: `Paket ${number.slice(-2)}`,
    carrier: "dhl", carrier_name: "DHL", days_until: 1, progress: 3,
    events: [], gift: false, owner: null }, extra) });

// sensor.pakete_unterwegs as the integration builds it: no sent parcel in it.
function hass(parcels) {
  const open = parcels.filter((p) => !p.attributes.outgoing
    && !["delivered", "cancelled"].includes(p.state)).map((p) => ({ number: p.attributes.number }));
  const states = {
    "sensor.pakete_heute": { entity_id: "sensor.pakete_heute", state: "0", last_updated: "t0",
      attributes: { parcels: [], possible: [], possible_count: 0, delivered_today: [],
        delivered_today_count: 0 } },
    "sensor.pakete_unterwegs": { entity_id: "sensor.pakete_unterwegs",
      state: String(open.length), last_updated: "t0", attributes: { parcels: open } },
  };
  const entities = {};
  for (const p of parcels) {
    states[p.entity_id] = p;
    entities[p.entity_id] = { platform: "parcel_tracker" };
  }
  return { states, entities, user: { id: "u1" },
    callWS: async () => { throw new Error("unknown"); } };
}

function mount(config, parcels, open = []) {
  const card = new Card();
  const els = {};
  const root = { innerHTML: "", activeElement: null,
    getElementById(id) { return (els[id] ||= fakeEl()); } };
  card.attachShadow = () => root;
  card.setConfig(config);
  const calls = [];
  const h = hass(parcels);
  h.callService = async (...args) => { calls.push(args); };
  card.hass = h;
  for (const n of open) card._open.add(n);
  if (open.length) card._renderList();
  const items = Object.fromEntries(els.list.children.map((item) =>
    [/data-number="([^"]+)"/.exec(item.innerHTML)[1], item]));
  return { card, els, calls, items, $: (id) => root.getElementById(id) };
}

(async () => {
  const out = {};
  const sent = parcel(SENT, "in_transit", { outgoing: true });
  const other = parcel(OTHER, "in_transit", { outgoing: false });
  const order = parcel(ORDER, "in_transit", { carrier: "amazon" });
  const gift = parcel(GIFT, "in_transit", { gift: true });
  const m = mount({}, [sent, other, order, gift], [SENT, OTHER, ORDER, GIFT]);
  out.rows = Object.fromEntries(Object.entries(m.items).map(([n, it]) => [n, it.innerHTML]));
  await m.items[OTHER].kids['[data-a="direction"]'].listeners.click();
  await m.items[SENT].kids['[data-a="direction"]'].listeners.click();
  out.turnCalls = m.calls.map((c) => [c[0], c[1], c[2]]);
  // A refusal is shown in the error line.
  m.card._hass.callService = async () => { throw { code: "outgoing_order" }; };
  await m.items[OTHER].kids['[data-a="direction"]'].listeners.click();
  out.refused = m.$("err").innerHTML;

  // The add form: "Erwarte ich" sends nothing new, "Habe ich verschickt" sends outgoing.
  const f = mount({ add_form: "always" }, []);
  out.form = f.card._root.innerHTML;
  f.$("num").value = SENT; f.$("dir").value = "in";
  await f.card._add();
  f.$("num").value = OTHER; f.$("dir").value = "out";
  await f.card._add();
  out.addCalls = f.calls.map((c) => [c[1], c[2]]);
  out.dirAfter = f.$("dir").value;

  // show_outgoing
  out.shown = [undefined, true, "true", " TRUE ", false, "false", "yes", 1]
    .map((v) => sandbox.__shown(v === undefined ? {} : { show_outgoing: v }));
  const onTheWay = hass([sent]);
  const delivered = hass([parcel(SENT, "delivered", { outgoing: true })]);
  const pickup = hass([parcel(SENT, "awaiting_pickup", { outgoing: true })]);
  out.decide = {
    sentOff: sandbox.__show("active", onTheWay),
    sentOn: sandbox.__show("active", onTheWay, null, "show", true),
    deliveredOn: sandbox.__show("active", delivered, null, "show", true),
    pickupOn: sandbox.__show("active", pickup, null, "show", true),
    keptOut: sandbox.__show("active", onTheWay, new Set([OTHER]), "show", true),
    keptIn: sandbox.__show("active", onTheWay, new Set([SENT]), "show", true),
    todayOn: sandbox.__show("today", onTheWay, null, "show", true),
  };
  out.cardOff = mount({ show: "active" }, [sent]).card.hidden;
  out.cardOn = mount({ show: "active", show_outgoing: true }, [sent]).card.hidden;
  out.cardDone = mount({ show: "active", show_outgoing: true },
    [parcel(SENT, "delivered", { outgoing: true })]).card.hidden;
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


@pytest.fixture(scope="module")
def card():
    if NODE is None:
        pytest.skip("node not installed")
    run = subprocess.run(
        [NODE, "-e", SCRIPT, str(BUNDLED_CARD), SENT, OTHER, ORDER, GIFT],
        capture_output=True, text=True, check=True,
    )
    return json.loads(run.stdout)


def test_turn_button_names_the_other_direction(card):
    rows = card["rows"]
    assert "Als versendet markieren" in rows[OTHER]
    assert "Als erwartet markieren" not in rows[OTHER]
    assert "Als erwartet markieren" in rows[SENT]
    assert "Als versendet markieren" not in rows[SENT]


def test_no_turn_button_for_an_order_or_a_gift(card):
    for number in (ORDER, GIFT):
        assert 'data-a="direction"' not in card["rows"][number]


def test_turn_button_calls_set_outgoing(card):
    assert card["turnCalls"] == [
        ["parcel_tracker", "set_outgoing", {"number": OTHER, "outgoing": True}],
        ["parcel_tracker", "set_outgoing", {"number": SENT, "outgoing": False}],
    ]
    assert card["refused"] == "Eine Bestellung lässt sich nicht als versendet markieren."


def test_add_form_has_the_direction_choice(card):
    form = card["form"]
    assert 'id="dir"' in form
    assert '<option value="in">Erwarte ich</option>' in form
    assert '<option value="out">Habe ich verschickt</option>' in form
    assert '<label for="dir">' in form


def test_add_form_sends_outgoing_only_when_chosen(card):
    (first, data_in), (second, data_out) = card["addCalls"]
    assert first == second == "add_parcel"
    assert "outgoing" not in data_in
    assert data_out["outgoing"] is True and data_out["number"] == OTHER
    assert card["dirAfter"] == "in"


def test_show_outgoing_option_parsing(card):
    assert card["shown"] == [False, True, True, True, False, False, False, False]


def test_show_active_counts_sent_parcels_only_with_the_option(card):
    d = card["decide"]
    assert d["sentOff"] is False and d["sentOn"] is True
    assert d["deliveredOn"] is False
    assert d["pickupOn"] is True  # (not delivered yet: still on its way to the recipient)
    assert d["keptOut"] is False and d["keptIn"] is True
    assert d["todayOn"] is False  # only `show: active` looks at it
    assert card["cardOff"] is True and card["cardOn"] is False and card["cardDone"] is True
