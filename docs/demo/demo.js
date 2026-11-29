// Demo and developer preview for the Paket Tracker card: a mock `hass` with invented
// parcels. Nothing here is real - numbers are 9-style placeholders, places do not exist.
//
//   ?theme=dark   dark theme
//   ?open=<n>     expand the n-th parcel of the list (or a parcel number)
//   ?add=open     open the add form behind the plus button (default: collapsed)
//   ?add=always   card option add_form: always (form always shown, no plus button)
//   ?add=never    card option add_form: never (no form, no plus button)
//   ?hint=1       pretend the integration was updated: the card shows its reload hint
//   ?added=missing_key  add a DHL parcel through the form, as without a DHL key: the card
//                 shows its note under the head (?added=ups: the same for UPS without
//                 credentials; with ?add=always the note stands under the form)
//   ?show=active  card option show (also ?show=today, ?show=today_possible, ?show=soon):
//                 the card is only there while something is due; with the demo's parcels
//                 it stays
//   ?empty=1      no parcels at all: together with ?show=… the card hides itself
//   ?edit=1       pretend the dashboard is being edited (preview): a hidden card stays and
//                 says in one line why it would be hidden
//   ?shot=1       only the card (used for the README screenshots), without the sent parcel
//                 and without the parcel of two orders
//   ?person=person.anna  card option person: only Anna's parcels and everybody's
//                 (?unassigned=0: card option include_unassigned: false, only Anna's)
//   ?gifts=hide   card option gifts: hide (no gift at all, for a shared display); with
//                 ?gifts=hide_for_others&viewer=0 the demo user may not see gifts
//
// Geschenkmodus: the switch is on, one parcel is a gift and the demo user is a gift viewer
// (the mock answers the card's WebSocket commands), so the gift box shows the real name.
//
// Persons: two invented persons, Anna (the demo user) and Ben. Some parcels are theirs (a
// mail named them), the rest belongs to everybody; „Gehört“ in an expanded parcel changes it.
(function () {
  "use strict";
  const params = new URLSearchParams(location.search);
  if (params.get("theme") === "dark") document.documentElement.dataset.theme = "dark";
  if (params.has("shot")) document.documentElement.dataset.shot = "1";

  // Minimal stand-ins for the two Home Assistant elements the card uses.
  if (!customElements.get("ha-card")) {
    customElements.define("ha-card", class extends HTMLElement {
      constructor() {
        super();
        this.attachShadow({ mode: "open" }).innerHTML = `
          <style>
            :host {
              display: block; box-sizing: border-box;
              background: var(--ha-card-background, var(--card-background-color));
              color: var(--primary-text-color);
              border: 1px solid var(--ha-card-border-color, var(--divider-color));
              border-radius: var(--ha-card-border-radius, 12px);
            }
          </style><slot></slot>`;
      }
    });
  }
  if (!customElements.get("ha-icon")) {
    // Own, simple drawings: the truck and the receipt behind the numbers, a box for every
    // other icon name. The size follows --mdc-icon-size, like in Home Assistant.
    const drawings = {
      "mdi:truck-delivery-outline":
        '<path d="M2 7h11v9H2zM13 10h4l3 3v3h-7z"/><circle cx="6" cy="17.5" r="1.8"/>'
        + '<circle cx="17" cy="17.5" r="1.8"/>',
      "mdi:receipt-text-outline":
        '<path d="M6 3h12v18l-2-1.5-2 1.5-2-1.5-2 1.5-2-1.5L6 21z"/><path d="M9 8h6M9 12h6M9 16h4"/>',
      "mdi:gift":
        '<path d="M4 11h16v9H4zM3 7h18v4H3zM12 7v13"/><path d="M12 7C10 3 6 4 7.5 6.5 8.3 7 12 7 12 7s3.7 0 4.5-.5C18 4 14 3 12 7z"/>',
    };
    drawings["mdi:gift-outline"] = drawings["mdi:gift"];
    const box = '<path d="M12 3 20 7v10l-8 4-8-4V7z"/><path d="M4 7l8 4 8-4M12 11v10M8 5l8 4"/>';
    customElements.define("ha-icon", class extends HTMLElement {
      connectedCallback() {
        if (this.shadowRoot) return;
        const size = "var(--mdc-icon-size, 24px)";
        this.attachShadow({ mode: "open" }).innerHTML = `
          <style>:host { display: inline-flex; width: ${size}; height: ${size}; }</style>
          <svg viewBox="0 0 24 24" width="100%" height="100%" fill="none" stroke="currentColor"
               stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">
            ${drawings[this.getAttribute("icon")] || box}
          </svg>`;
      }
    });
  }

  // --- dates relative to today, so the page never looks stale -----------------------
  const pad = (n) => String(n).padStart(2, "0");
  const at = (days, hour = 0, minute = 0) => {
    const d = new Date();
    d.setDate(d.getDate() + days);
    d.setHours(hour, minute, 0, 0);
    return d;
  };
  const stamp = (days, hour, minute) => at(days, hour, minute).toISOString();
  const localDay = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const day = (days) => localDay(at(days));
  const event = (days, hour, minute, text, location = null) => (
    { timestamp: stamp(days, hour, minute), text, location });
  const UPDATED = stamp(0, 9, 12);

  const STEP = { pre_transit: 1, in_transit: 2, at_delivery_depot: 3, out_for_delivery: 4,
    awaiting_pickup: 4, delivered: 5, exception: 0, unknown: 0 };
  const CARRIER_NAME = { dhl: "DHL", dpd: "DPD", gls: "GLS", hermes: "Hermes",
    hes: "Hermes Einrichtungs Service", ups: "UPS", amazon: "Amazon", ebay: "eBay", aliexpress: "AliExpress", other: "17track" };
  // The carrier's tracking page, as links.py builds the attribute tracking_url: by the
  // number of the parcel, for a shop order by the carrier number it took over.
  const TRACKING_PAGE = {
    dhl: "https://www.dhl.de/de/privatkunden/pakete-empfangen/verfolgen.html?piececode=",
    dpd: "https://tracking.dpd.de/status/de_DE/parcel/",
    gls: "https://www.gls-pakete.de/sendungsverfolgung?match=",
    hermes: "https://www.myhermes.de/empfangen/sendungsverfolgung/sendungsinformation#",
    hes: "https://myhes.de/de/tracking/",
    post_at: "https://www.post.at/s/sendungsdetails?snr=",
    ups: "https://www.ups.com/track?loc=de_DE&tracknum=",
  };
  const trackingUrl = (carrier, number) => (
    TRACKING_PAGE[carrier] ? TRACKING_PAGE[carrier] + encodeURIComponent(number) : null);

  // The attributes of sensor.paket_<nummer> (see sensor.py), with defaults.
  function parcel(state, carrier, number, name, extra = {}) {
    const eta = extra.eta_days;
    const attrs = {
      carrier, carrier_name: CARRIER_NAME[carrier], number, name,
      eta_date: eta == null ? null : day(eta),
      eta_latest: null, eta_from: null, eta_to: null,
      days_until: eta == null ? null : eta,
      location: null, location_source: null, pickup_point: null, pickup_until: null,
      status_text: null, last_update: UPDATED, stale: false, last_error: null,
      progress: STEP[state], delivered_at: null, events: [],
      tracking_ref: null, tracking_carrier: null, shipping_carrier_hint: null,
      has_delivery_code: false, track17: false, track17_carrier: null, gift: false, outgoing: false,
      owner: null, owner_detected: false, friendly_name: name,
    };
    delete extra.eta_days;
    Object.assign(attrs, extra);
    attrs.tracking_url = attrs.tracking_ref
      ? trackingUrl(attrs.tracking_carrier, attrs.tracking_ref)
      : trackingUrl(carrier, number);
    // A gift (Geschenkmodus) gives out no link, like sensor.py.
    if (attrs.gift) attrs.tracking_url = null;
    return { state, attributes: attrs };
  }

  const ALL_PARCELS = [
    // Comes today for sure: in delivery, with a fixed day and a time window.
    parcel("out_for_delivery", "dhl", "00340999999999999901", "Druckerpatronen", {
      eta_days: 0, owner: "person.anna", owner_detected: true, eta_from: stamp(0, 14, 0), eta_to: stamp(0, 16, 0),
      location: "Zustellbasis Musterstadt",
      events: [
        event(0, 8, 31, "Die Sendung wurde in das Zustellfahrzeug geladen.", "Musterstadt"),
        event(0, 6, 48, "Im Ziel-Paketzentrum bearbeitet", "Musterstadt"),
        event(-1, 21, 15, "Im Start-Paketzentrum bearbeitet", "Beispielstadt"),
        event(-1, 16, 2, "Vom Absender eingeliefert", "Beispielstadt"),
        event(-2, 11, 30, "Elektronisch angekündigt"),
      ],
    }),
    parcel("in_transit", "dpd", "09999999999901", "Laufschuhe", {
      eta_days: 1, owner: "person.ben", owner_detected: true, location: "Depot Musterstadt", location_source: "17track", track17: true,
      events: [
        event(0, 7, 20, "Im Paketzustellzentrum", "Musterstadt"),
        event(-1, 19, 5, "Unterwegs", "Beispielstadt"),
      ],
    }),
    parcel("at_delivery_depot", "gls", "99999999902", "Kaffeebohnen", {
      eta_days: 1, location: "Depot Beispielstadt",
      events: [event(0, 5, 40, "Das Paket ist im Zustelldepot eingetroffen.", "Beispielstadt")],
    }),
    // A gift (Geschenkmodus): shown by its gift name; the real one is in GIFT_NAMES below,
    // the card gets it through the WebSocket command parcel_tracker/gift_name.
    parcel("pre_transit", "hermes", "H9999999999999999903", "Geschenk · Hermes-Paket …9903", {
      eta_days: 2, eta_latest: day(4), gift: true, owner: "person.ben", owner_detected: true,
      events: [event(0, 8, 10, "Die Sendung wurde Hermes elektronisch angekündigt.")],
    }),
    // Waits at a pickup point: the row says "Abholbereit" instead of a day.
    parcel("awaiting_pickup", "ups", "1Z9999999999999904", "Schreibtischlampe", {
      owner: "person.anna", owner_detected: true,
      pickup_point: "Paketshop Musterdorf", pickup_until: stamp(6, 18, 0),
      events: [
        event(0, 7, 50, "Zur Abholung bereit", "Musterdorf"),
        event(-1, 22, 30, "Abfahrt vom Standort", "Beispielhausen"),
      ],
    }),
    // A shop order that took over the carrier's number: it links to the carrier's page
    // ("Sendung verfolgen") and to the order at the shop ("Bestellung öffnen").
    parcel("in_transit", "amazon", "AMZ99999999999999905", "Wasserfilter, 3er-Pack", {
      eta_days: 1, has_delivery_code: true,
      tracking_ref: "00340999999999999914", tracking_carrier: "dhl",
      events: [
        event(0, 4, 55, "Im Start-Paketzentrum bearbeitet", "Beispielstadt"),
        event(-1, 17, 40, "Versendet"),
      ],
    }),
    // Possible today: the delivery window ("Bis …") starts today, no fixed day yet.
    parcel("in_transit", "ebay", "EBAY999999999906", "Fahrradklingel", {
      eta_days: 0, owner: "person.ben", owner_detected: true, eta_latest: day(2), shipping_carrier_hint: "hermes",
      events: [event(-1, 15, 20, "Versendet")],
    }),
    parcel("in_transit", "other", "999999999907", "Ersatzteil Kaffeemaschine", {
      eta_days: 5, location: "Sortierzentrum Beispielhausen", location_source: "17track",
      track17: true,
      events: [event(-1, 13, 45, "Im Sortierzentrum angekommen", "Beispielhausen")],
    }),
    // An AliExpress order without a carrier number: only mails tell its way, the history
    // carries AliExpress's own words. It links to the order, not to a carrier.
    parcel("in_transit", "aliexpress", "ALI9999999999999913", "USB-C-Kabel 2 m", {
      eta_days: 6, status_text: "Zollabfertigung beendet",
      events: [
        event(-1, 10, 15, "Zollabfertigung beendet"),
        event(-4, 3, 40, "Abflugregion verlassen"),
        event(-6, 12, 5, "Versendet"),
        event(-8, 19, 30, "Bestellt"),
      ],
    }),
    // Two AliExpress orders in one DHL parcel: one row "AliExpress · 2 Bestellungen" (only on
    // the demo page, the README screenshots show the twelve parcels they describe).
    Object.assign(parcel("in_transit", "aliexpress", "ALI9999999999999916", "Handyhülle", {
      eta_days: 4, tracking_ref: "00340999999999999917", tracking_carrier: "dhl",
      shipping_carrier_hint: "dhl",
      events: [event(-1, 8, 30, "Die Sendung ist im Zielland angekommen.", "Beispielstadt")],
    }), { demoOnly: true }),
    Object.assign(parcel("in_transit", "aliexpress", "ALI9999999999999918", "Displayschutzfolie", {
      eta_days: 4, tracking_ref: "00340999999999999917", tracking_carrier: "dhl",
      shipping_carrier_hint: "dhl",
      events: [event(-1, 8, 30, "Die Sendung ist im Zielland angekommen.", "Beispielstadt")],
    }), { demoOnly: true }),
    parcel("in_transit", "dpd", "09999999999908", "Gartenschlauch", {
      eta_days: 2, stale: true, last_error: "unavailable",
      events: [event(-1, 18, 0, "Im Paketzustellzentrum", "Musterdorf")],
    }),
    // No DHL key and no result from a mail or 17track: "Kein Live-Status" in the row, the
    // reason only in the expanded details (?open=10).
    parcel("unknown", "dhl", "00340999999999999911", "Ersatzakku", {
      last_error: "missing_key",
    }),
    // Sent by the demo user (a DHL receipt of a handover): the badge "Versendet", no
    // "Erhalten", counted in no sensor.
    parcel("in_transit", "dhl", "00340999999999999915", "Buch an Oma", {
      eta_days: 1, outgoing: true,
      events: [event(0, 10, 5, "Die Sendung wurde in der Filiale eingeliefert.", "Musterstadt")],
    }),
    // Delivered today: the third badge ("zugestellt").
    parcel("delivered", "gls", "99999999910", "Hundefutter", {
      delivered_at: stamp(0, 9, 5),
      events: [
        event(0, 9, 5, "Das Paket wurde zugestellt.", "Musterstadt"),
        event(0, 6, 20, "Das Paket ist in der Zustellung.", "Musterstadt"),
      ],
    }),
  ];
  // The README screenshots (?shot=1) show the twelve incoming parcels they describe; the
  // sent one and the parcel of two orders are only on the demo page.
  const PARCELS = params.has("empty") ? []
    : ALL_PARCELS.filter((p) => !(params.has("shot") && (p.attributes.outgoing || p.demoOnly)));
  // The real names of gifts, as the integration keeps them (number -> name, mail title).
  const GIFT_NAMES = { H9999999999999999903: ["Geburtstagsgeschenk", "Ihre Bestellung: Brettspiel"] };
  const GIFT_ENTITY = "switch.paket_tracker_geschenkmodus";
  const SHOPS = ["amazon", "ebay", "aliexpress", "eventim"];

  // --- the mock hass ----------------------------------------------------------------
  const states = {};
  const entities = {};
  const add = (entity_id, state, attributes) => {
    states[entity_id] = { entity_id, state, attributes, last_updated: UPDATED, last_changed: UPDATED };
    entities[entity_id] = { entity_id, platform: "parcel_tracker" };
  };
  for (const p of PARCELS) {
    add(`sensor.paket_${p.attributes.number.toLowerCase()}`, p.state, p.attributes);
  }
  // sensor.pakete_heute, by the rule of today_group() in schedule.py: "sure" is in delivery
  // or a fixed day today, "possible" a delivery window of several days that includes today.
  // In delivery ends with the estimate; without one it holds on the day of the last change
  // (here: the newest event, the demo's parcels carry no other time of change).
  // A sent parcel (outgoing) is in no list, like summarize() leaves it out.
  const todayGroup = (p) => {
    const a = p.attributes;
    if (p.state === "delivered" || a.outgoing) return null;
    if (p.state === "out_for_delivery") {
      const end = a.eta_latest || a.eta_date;
      if (end) return end >= day(0) ? "sure" : null;
      const changed = a.events && a.events[0] ? a.events[0].timestamp : null;
      return changed && localDay(new Date(changed)) === day(0) ? "sure" : null;
    }
    if (a.eta_date == null) return null;
    if (a.eta_latest == null || a.eta_latest <= a.eta_date) return a.days_until === 0 ? "sure" : null;
    return a.eta_date <= day(0) && day(0) <= a.eta_latest ? "possible" : null;
  };
  // Delivered today, by the rule of delivered_today() in schedule.py: the time of delivery
  // decides, without one the day of the last change (here again: the newest event).
  const deliveredToday = (p) => {
    const a = p.attributes;
    if (p.state !== "delivered" || a.outgoing) return false;
    const when = a.delivered_at || (a.events && a.events[0] ? a.events[0].timestamp : null);
    return !!when && localDay(new Date(when)) === day(0);
  };
  const item = (p) => (
    { number: p.attributes.number, name: p.attributes.name, carrier: p.attributes.carrier,
      eta_from: p.attributes.eta_from, eta_to: p.attributes.eta_to, gift: p.attributes.gift });
  const items = (group) => PARCELS.filter((p) => todayGroup(p) === group).map(item);
  const delivered = PARCELS.filter(deliveredToday).map(item);
  const counted = PARCELS.filter((p) => !p.attributes.outgoing);
  const pickup = counted.filter((p) => p.state === "awaiting_pickup").map(item);
  add("sensor.pakete_heute", String(items("sure").length), {
    friendly_name: "Pakete heute",
    parcels: items("sure"), possible: items("possible"),
    possible_count: items("possible").length,
    delivered_today: delivered,
    delivered_today_count: delivered.length,
    awaiting_pickup: pickup,
    awaiting_pickup_count: pickup.length,
    // CARD_VERSION is the card's own constant: equal means "no reload needed".
    integration_version: params.has("hint") ? `${CARD_VERSION}-neu` : CARD_VERSION,
    // The persons set up under „Personen“ (the card offers „Gehört“ only with them) and the
    // default person for unclear parcels: none, they belong to everybody („allen“).
    persons: ["person.anna", "person.ben"],
    default_owner: null,
  });
  // The count sensors: not delivered yet, possible today, delivered today, ready for pickup.
  const active = counted.filter((p) => p.state !== "delivered").map(item);
  add("sensor.pakete_unterwegs", String(active.length), {
    friendly_name: "Pakete unterwegs", parcels: active });
  add("sensor.pakete_moeglich", String(items("possible").length), {
    friendly_name: "Pakete möglich", parcels: items("possible") });
  add("sensor.pakete_zugestellt_heute", String(delivered.length), {
    friendly_name: "Pakete zugestellt heute", parcels: delivered });
  add("sensor.pakete_abholbereit", String(pickup.length), {
    friendly_name: "Pakete abholbereit", parcels: pickup });
  add("sensor.paket_tracker_17track_kontingent", "187", {
    friendly_name: "Paket Tracker 17track-Kontingent", total: 200, used: 13 });
  add(GIFT_ENTITY, "on", { friendly_name: "Geschenkmodus" });
  // The persons of Home Assistant (invented): Anna is the demo user.
  states["person.anna"] = { entity_id: "person.anna", state: "home", last_updated: UPDATED,
    attributes: { friendly_name: "Anna", user_id: "demo" } };
  states["person.ben"] = { entity_id: "person.ben", state: "not_home", last_updated: UPDATED,
    attributes: { friendly_name: "Ben", user_id: "demo-ben" } };

  // A changed sensor gets a new time, so the card draws anew.
  const touch = (entity_id) => {
    const changed = new Date().toISOString();
    states[entity_id] = { ...states[entity_id], last_updated: changed, last_changed: changed };
  };
  const sensorOf = (number) => `sensor.paket_${String(number).toLowerCase()}`;
  // set_gift as the integration does it: a gift shows its gift name and no link.
  const setGift = (p, gift) => {
    const a = p.attributes;
    if (a.gift === gift) return;
    if (gift) {
      GIFT_NAMES[a.number] = [a.name, null];
      Object.assign(a, { gift: true, tracking_url: null,
        name: `Geschenk · ${a.carrier_name}-${SHOPS.includes(a.carrier) ? "Bestellung" : "Paket"} …${a.number.slice(-4)}` });
    } else {
      const real = GIFT_NAMES[a.number] ? GIFT_NAMES[a.number][0] : a.name;
      Object.assign(a, { gift: false, name: real, tracking_url: a.tracking_ref
        ? trackingUrl(a.tracking_carrier, a.tracking_ref) : trackingUrl(a.carrier, a.number) });
    }
    touch(sensorOf(a.number));
  };

  // The delivery codes the integration gives through parcel_tracker/delivery_code.
  const DELIVERY_CODES = { AMZ99999999999999905: "990099" };
  const hass = {
    states,
    entities,
    // The demo user (Anna) is a gift viewer.
    user: { id: "demo", name: "Anna", is_admin: true },
    callWS: (msg) => {
      if (msg.type === "parcel_tracker/gift_viewer") {
        return Promise.resolve({ viewer: params.get("viewer") !== "0" });
      }
      if (msg.type === "parcel_tracker/gift_name") {
        const p = PARCELS.find((x) => x.attributes.number === msg.number);
        if (!p) return Promise.reject({ code: "not_found", message: "Parcel not found" });
        const [name, mail_title] = GIFT_NAMES[msg.number] || [p.attributes.name, null];
        return Promise.resolve({ name, mail_title,
          tracking_url: trackingUrl(p.attributes.carrier, p.attributes.number) });
      }
      // The delivery code is no attribute: the card asks for it when it is revealed.
      if (msg.type === "parcel_tracker/delivery_code") {
        return Promise.resolve({ code: DELIVERY_CODES[msg.number] || null });
      }
      return Promise.reject({ code: "unknown_command", message: "Unknown command." });
    },
    callService: (domain, service, data) => {
      console.log(`[Demo] Dienst ${domain}.${service} (nicht ausgeführt)`, data);
      // The Geschenkmodus works in the demo: the switch and set_gift change the mock.
      if (domain === "switch" && data.entity_id === GIFT_ENTITY) {
        states[GIFT_ENTITY].state = service === "turn_on" ? "on" : "off";
        touch(GIFT_ENTITY);
        card.hass = { ...hass };
      }
      if (service === "set_gift") {
        const targets = data.open_parcels
          ? PARCELS.filter((p) => p.state !== "delivered")
          : PARCELS.filter((p) => p.attributes.number === data.number);
        targets.forEach((p) => setGift(p, data.gift));
        card.hass = { ...hass };
      }
      // set_owner as the integration does it: the owner is the parcel's own now.
      if (service === "set_owner") {
        const p = PARCELS.find((x) => x.attributes.number === data.number);
        if (p) {
          Object.assign(p.attributes, { owner: data.person === "all" ? null : data.person,
            owner_detected: data.person !== "all" });
          touch(sensorOf(data.number));
          card.hass = { ...hass };
        }
      }
      // ?added=…: pretend the integration created the parcel, as it does without a key.
      if (service === "add_parcel" && params.has("added")) {
        const p = parcel("unknown", ADDED.carrier, data.number, data.name || null, {
          last_error: "missing_key", last_update: null,
          owner: data.owner && data.owner !== "all" ? data.owner : null,
          owner_detected: !!data.owner && data.owner !== "all" });
        add(`sensor.paket_${data.number.toLowerCase()}`, p.state, p.attributes);
        card.hass = hass;
      }
      return Promise.resolve();
    },
  };
  const ADDED = params.get("added") === "ups"
    ? { carrier: "ups", number: "1Z9999999999999912" }
    : { carrier: "dhl", number: "00340999999999999912" };

  const card = document.createElement("parcel-tracker-card");
  const addForm = params.get("add");
  card.setConfig({
    type: "custom:parcel-tracker-card",
    ...(addForm === "always" || addForm === "never" ? { add_form: addForm } : {}),
    ...(params.has("show") ? { show: params.get("show") } : {}),
    ...(params.has("person") ? { person: params.get("person") } : {}),
    ...(params.get("unassigned") === "0" ? { include_unassigned: false } : {}),
    ...(params.has("gifts") ? { gifts: params.get("gifts") } : {}),
  });
  // Home Assistant sets this while the dashboard is edited.
  if (params.has("edit")) card.preview = true;
  card.hass = hass;
  document.getElementById("card").appendChild(card);

  // ?open=<n>: click the n-th row (or the row of that parcel number) like a user would.
  const open = params.get("open");
  if (open) {
    const rows = Array.from(card.shadowRoot.querySelectorAll(".row-toggle"));
    const row = rows.find((r) => r.dataset.number === open) || rows[Number(open) - 1];
    if (row) row.click();
  }
  // ?add=open: click the plus button like a user would.
  if (addForm === "open") card.shadowRoot.getElementById("toggle").click();

  window.demo = { hass, card, todayGroup, deliveredToday };
  // For the screenshot script: the page is rendered, and this is how tall its content is.
  const main = document.querySelector("main");
  const measure = () => {
    document.documentElement.dataset.height = String(Math.ceil(main.getBoundingClientRect().height));
  };
  measure();
  // ?added=…: type a number into the form and add it like a user would.
  if (params.has("added")) {
    const root = card.shadowRoot;
    if (addForm !== "always" && addForm !== "open") root.getElementById("toggle").click();
    root.getElementById("num").value = ADDED.number;
    root.getElementById("car").value = ADDED.carrier;
    root.getElementById("add").click();
    setTimeout(measure, 0);
  }
})();
