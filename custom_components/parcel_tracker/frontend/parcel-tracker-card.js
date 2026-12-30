const CARRIER_ICONS = {"dhl": {"path": "M4.22 10.303l-.767 1.043h4.18c.21 0 .208.078.105.218-.105.142-.28.39-.386.534-.054.073-.154.207.171.207h1.71l.505-.69c.314-.426.028-1.312-1.095-1.312H4.22zM11.424 10.303l-1.475 2.002h5.39l1.473-2.002H14.61l-.843 1.146h-.985l.846-1.146h-2.203zM17.529 10.303l-1.474 2.002h2.334l1.472-2.002H17.53zM4.684 11.603l-1.54 2.094h3.754c1.24 0 1.932-.844 2.145-1.136h-2.56c-.326 0-.226-.133-.172-.207.107-.143.283-.388.388-.53.104-.14.107-.22-.105-.22h-1.91zM9.762 12.562l-.836 1.136h2.203l.836-1.136H9.762zM12.947 12.562l-.836 1.136h2.203l.836-1.136h-2.203zM15.865 12.562s-.159.22-.238.326c-.276.374-.033.81.87.81h3.538l.834-1.136h-5.004z", "color": "#FFCC00", "mark": "#D40511"}, "dpd": {"path": "M16.01 10.71a.364.364 0 01-.343-.006l-.558-.331a.43.43 0 01-.182-.312l-.014-.65a.363.363 0 01.165-.3l6.7-3.902L12.377.085A.799.799 0 0012 0a.798.798 0 00-.377.085l-9.4 5.124 10.53 6.13c.098.054.172.181.172.295v8.944c0 .112-.08.241-.178.294l-.567.315c-.171.062-.256.043-.361 0l-.569-.315a.362.362 0 01-.175-.294v-7.973a.223.223 0 00-.095-.156L1.702 7.048v10.579c0 .236.167.528.371.648l9.556 5.636c.102.06.237.09.371.089a.745.745 0 00.371-.09l9.557-5.635a.835.835 0 00.37-.648V7.047Z", "color": "#DC0032"}, "amazon": {"path": "M.045 18.02c.072-.116.187-.124.348-.022 3.636 2.11 7.594 3.166 11.87 3.166 2.852 0 5.668-.533 8.447-1.595l.315-.14c.138-.06.234-.1.293-.13.226-.088.39-.046.525.13.12.174.09.336-.12.48-.256.19-.6.41-1.006.654-1.244.743-2.64 1.316-4.185 1.726a17.617 17.617 0 01-10.951-.577 17.88 17.88 0 01-5.43-3.35c-.1-.074-.151-.15-.151-.22 0-.047.021-.09.051-.13zm6.565-6.218c0-1.005.247-1.863.743-2.577.495-.71 1.17-1.25 2.04-1.615.796-.335 1.756-.575 2.912-.72.39-.046 1.033-.103 1.92-.174v-.37c0-.93-.105-1.558-.3-1.875-.302-.43-.78-.65-1.44-.65h-.182c-.48.046-.896.196-1.246.46-.35.27-.575.63-.675 1.096-.06.3-.206.465-.435.51l-2.52-.315c-.248-.06-.372-.18-.372-.39 0-.046.007-.09.022-.15.247-1.29.855-2.25 1.82-2.88.976-.616 2.1-.975 3.39-1.05h.54c1.65 0 2.957.434 3.888 1.29.135.15.27.3.405.48.12.165.224.314.283.45.075.134.15.33.195.57.06.254.105.42.135.51.03.104.062.3.076.615.01.313.02.493.02.553v5.28c0 .376.06.72.165 1.036.105.313.21.54.315.674l.51.674c.09.136.136.256.136.36 0 .12-.06.226-.18.314-1.2 1.05-1.86 1.62-1.963 1.71-.165.135-.375.15-.63.045a6.062 6.062 0 01-.526-.496l-.31-.347a9.391 9.391 0 01-.317-.42l-.3-.435c-.81.886-1.603 1.44-2.4 1.665-.494.15-1.093.227-1.83.227-1.11 0-2.04-.343-2.76-1.034-.72-.69-1.08-1.665-1.08-2.94l-.05-.076zm3.753-.438c0 .566.14 1.02.425 1.364.285.34.675.512 1.155.512.045 0 .106-.007.195-.02.09-.016.134-.023.166-.023.614-.16 1.08-.553 1.424-1.178.165-.28.285-.58.36-.91.09-.32.12-.59.135-.8.015-.195.015-.54.015-1.005v-.54c-.84 0-1.484.06-1.92.18-1.275.36-1.92 1.17-1.92 2.43l-.035-.02zm9.162 7.027c.03-.06.075-.11.132-.17.362-.243.714-.41 1.05-.5a8.094 8.094 0 011.612-.24c.14-.012.28 0 .41.03.65.06 1.05.168 1.172.33.063.09.099.228.099.39v.15c0 .51-.149 1.11-.424 1.8-.278.69-.664 1.248-1.156 1.68-.073.06-.14.09-.197.09-.03 0-.06 0-.09-.012-.09-.044-.107-.12-.064-.24.54-1.26.806-2.143.806-2.64 0-.15-.03-.27-.087-.344-.145-.166-.55-.257-1.224-.257-.243 0-.533.016-.87.046-.363.045-.7.09-1 .135-.09 0-.148-.014-.18-.044-.03-.03-.036-.047-.02-.077 0-.017.006-.03.02-.063v-.06z", "color": "#FF9900"}, "ups": {"path": "M11.668 14.544l-.028-5.226c.138-.055.387-.111.608-.111.995 0 1.41.774 1.41 2.682 0 1.853-.47 2.765-1.438 2.765-.22 0-.441-.055-.552-.11zM3.124 7.438c4.203-3.843 9.29-4.866 14.018-4.866 1.3 0 2.544.083 3.76.194h-.028v11.253c0 2.184-.774 3.926-2.295 5.171-1.355 1.134-5.447 2.959-6.581 3.456-1.161-.525-5.253-2.378-6.581-3.456-1.493-1.244-2.295-3.014-2.295-5.171V7.438zm12.664 2.599c.028.912.276 1.576 1.687 2.406.747.442 1.051.747 1.051 1.272 0 .581-.387.94-1.023.94-.553 0-1.189-.304-1.631-.691v1.576c.553.304 1.217.525 1.88.525 1.687 0 2.433-1.189 2.461-2.267.028-.995-.249-1.742-1.659-2.571-.608-.387-1.134-.636-1.106-1.244 0-.581.525-.802.995-.802.581 0 1.161.332 1.521.691V8.378c-.304-.221-.94-.581-1.88-.553-1.135.028-2.296.829-2.296 2.212zm-5.834 9.484h1.714l-.028-3.594c.166.028.415.083.774.083 1.908 0 2.986-1.687 2.986-4.175 0-2.461-1.106-4.009-3.152-4.009-.94 0-1.687.221-2.295.608v11.087zm-5.945-6.166c0 1.797.829 2.71 2.516 2.71 1.051 0 1.908-.249 2.571-.691V7.991H7.41v6.387c-.194.138-.47.221-.802.221-.774 0-.885-.719-.885-1.189V7.991H4.009v5.364zM22.12 2.295v11.723c0 2.516-.94 4.645-2.765 6.111-1.549 1.3-6.332 3.429-7.355 3.871-1.023-.442-5.806-2.571-7.355-3.843-1.797-1.465-2.765-3.594-2.765-6.111V2.295C4.756.747 8.074 0 12 0s7.244.747 10.12 2.295zm-.304.221c-2.71-1.465-6-2.184-9.788-2.184s-7.079.746-9.788 2.184v11.502c0 2.433.912 4.452 2.627 5.862 1.576 1.3 6.581 3.484 7.161 3.76.581-.249 5.585-2.433 7.161-3.733 1.714-1.41 2.627-3.429 2.627-5.862V2.516zm-2.433 20.295c0 .47-.387.829-.829.829a.831.831 0 0 1-.829-.829c0-.47.387-.829.829-.829.441 0 .801.359.829.829zm-.166 0a.679.679 0 0 0-.664-.691c-.359 0-.664.332-.664.691 0 .359.304.664.664.664a.673.673 0 0 0 .664-.664zm-.553.055c.028.055.304.442.304.442h-.221s-.276-.387-.276-.415h-.028v.415h-.194v-.995l.304-.028c.249 0 .332.166.332.304s-.083.25-.221.277zm.027-.276c0-.055 0-.138-.166-.138h-.083v.304h.028c.194 0 .221-.083.221-.166z", "color": "var(--primary-text-color)"}, "ebay": {"path": "M6.056 12.132v-4.92h1.2v3.026c.59-.703 1.402-.906 2.202-.906 1.34 0 2.828.904 2.828 2.855 0 .233-.015.457-.06.668.24-.953 1.274-1.305 2.896-1.344.51-.018 1.095-.018 1.56-.018v-.135c0-.885-.556-1.244-1.53-1.244-.72 0-1.245.3-1.305.81h-1.275c.136-1.29 1.5-1.62 2.686-1.62 1.064 0 1.995.27 2.415 1.02l-.436-.84h1.41l2.055 4.125 2.055-4.126H24l-3.72 7.305h-1.346l1.07-2.04-2.33-4.38c.13.255.2.555.2.93v2.46c0 .346.01.69.04 1.005H16.8a6.543 6.543 0 01-.046-.765c-.603.734-1.32.96-2.32.96-1.48 0-2.272-.78-2.272-1.695 0-.15.015-.284.037-.405-.3 1.246-1.36 2.086-2.767 2.086-.87 0-1.694-.315-2.2-.93 0 .24-.015.494-.04.734h-1.18c.02-.39.04-.855.04-1.245v-1.05h-4.83c.065 1.095.818 1.74 1.853 1.74.718 0 1.355-.3 1.568-.93h1.24c-.24 1.29-1.61 1.725-2.79 1.725C.95 15.009 0 13.822 0 12.232c0-1.754.982-2.91 3.116-2.91 1.688 0 2.93.886 2.94 2.806v.005zm9.137.183c-1.095.034-1.77.233-1.77.95 0 .465.36.97 1.305.97 1.26 0 1.935-.69 1.935-1.814v-.13c-.45 0-.99.006-1.484.022h.012zm-6.06 1.875c1.11 0 1.876-.806 1.876-2.02s-.768-2.02-1.893-2.02c-1.11 0-1.89.806-1.89 2.02s.765 2.02 1.875 2.02h.03zm-4.35-2.514c-.044-1.125-.854-1.546-1.725-1.546-.944 0-1.694.474-1.815 1.546z", "color": "#E53238"}};
// The version of the integration this file ships with. The browser keeps an old card after
// an update until the page is reloaded: sensor.pakete_heute names the installed version.
const CARD_VERSION = "0.3.70";
const CARRIER_LABEL = { dhl: "DHL", dpd: "DPD", gls: "GLS", hermes: "Hermes", hes: "Hermes Einrichtungs Service", post_at: "Österreichische Post", ups: "UPS", amazon: "Amazon", ebay: "eBay", aliexpress: "AliExpress", eventim: "Eventim", other: "17track" };
// Simple Icons' "hermes" is not used for the parcel service, it has no GLS logo, and
// "other" has no logo: a coloured dot with letters instead. AliExpress and Eventim likewise.
const DOTS = {
  gls: { color: "#061AB1", letter: "G", size: 13, y: 16.5 },
  hermes: { color: "#0091CD", letter: "H", size: 13, y: 16.5 },
  hes: { color: "#0091CD", letter: "HE", size: 10, y: 15.5 },
  post_at: { color: "#FFDC00", letter: "P", size: 13, y: 16.5, text: "#000" },
  aliexpress: { color: "#E43225", letter: "A", size: 13, y: 16.5 },
  eventim: { color: "#002B55", letter: "E", size: 13, y: 16.5 },
  other: { color: "#757575", letter: "17", size: 10, y: 15.5 },
};
const QUOTA_ENTITY = "sensor.paket_tracker_17track_kontingent";
const TODAY_ENTITY = "sensor.pakete_heute";
const ACTIVE_ENTITY = "sensor.pakete_unterwegs";
const SHOPS = ["amazon", "ebay", "aliexpress", "eventim"];
const STEPS = 5;
const PICKUP = "awaiting_pickup";
const DONE = "delivered";
const CANCELLED = "cancelled";
// Nothing more comes: greyed out, at the end of the list.
const isClosed = (s) => s === DONE || s === CANCELLED;
const hasDate = (a) => a.days_until != null && a.days_until >= 0;
const ORDER = (s, a) => {
  if (isClosed(s)) return 5;
  if (a.days_until === 0) return 0;
  if (s === PICKUP) return 1;
  if (hasDate(a)) return 2;
  return 3;
};

const fmtTime = (iso) => new Date(iso).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
const fmtDate = (iso) => new Date(iso).toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit" });
const isLocalMidnight = (iso) => {
  const d = new Date(iso);
  return d.getHours() === 0 && d.getMinutes() === 0 && d.getSeconds() === 0;
};
const fmtDateTime = (iso) => (isLocalMidnight(iso) ? fmtDate(iso) : `${fmtDate(iso)} ${fmtTime(iso)}`);

const ESC_MAP = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const esc = (s) => (s == null ? "" : String(s).replace(/[&<>"']/g, (c) => ESC_MAP[c]));
// How many further items a box holds besides the one it is named after (the attribute
// ``more_items``): shown as "(+2)", "" for none or anything that is no count.
const moreText = (more) => (Number.isInteger(more) && more > 0 ? `(+${more})` : "");
// A name with the further items behind it: the name is cut to the card's width, the
// further items always stay.
const nameHtml = (name, more) => {
  const extra = moreText(more);
  return `<span>${esc(name)}</span>${extra ? `<span class="more">${extra}</span>` : ""}`;
};

const ERROR_TEXT = {
  auth: "DHL-API-Key abgelehnt – in den Integrations-Optionen prüfen",
  carrier_not_found: "Carrier nicht gefunden – wähle den Carrier aus",
  not_found: "Noch keine Daten vom Carrier",
  unavailable: "Carrier gerade nicht erreichbar",
  rate_limited: "Zu viele Abfragen – nächster Versuch später",
  ups_auth: "UPS-Zugangsdaten abgelehnt – in den Integrations-Optionen prüfen",
  ups_budget: "UPS-Monatsbudget verbraucht – Status bis Monatsende aus Mails",
  track17_not_registered: "Bei 17track nicht mehr angemeldet",
};

// "auth" means the DHL key, except for UPS parcels (UPS client ID/secret).
// Merged parcels (e.g. Amazon + UPS mail) are polled at their tracking carrier.
// Carrier errors that only say "the carrier delivers nothing".
const GAP_ERRORS = new Set(["missing_key", "not_found", "carrier_not_found"]);

// 17track fills that gap: the parcel is registered there and shows a real status.
function coveredBy17track(a, s) {
  return a.track17 === true && !!s && s !== "unknown" && GAP_ERRORS.has(a.last_error);
}

// No key or credentials entered: the carrier cannot be asked at all. Not a fault, so it is
// no warning in the row: a quiet note in the expanded details (keyNote) says it.
const KEY_ERRORS = new Set(["missing_key"]);
const KEY_NOTE = {
  dhl: "Kein Live-Status: DHL-API-Key fehlt (unter „Konfigurieren“ eintragen).",
  ups: "Kein Live-Status: UPS-Zugangsdaten fehlen (unter „Konfigurieren“ eintragen).",
};
const NO_LIVE_STATUS = "Kein Live-Status";

function keyNote(a, s) {
  if (!KEY_ERRORS.has(a.last_error) || coveredBy17track(a, s)) return null;
  return (a.tracking_carrier || a.carrier) === "ups" ? KEY_NOTE.ups : KEY_NOTE.dhl;
}

// Nothing known about the parcel: no status from the carrier, a mail or 17track.
function noResult(state, a) {
  return (!state || state === "unknown") && a.days_until == null && !a.status_text
    && !(Array.isArray(a.events) && a.events.length);
}

// The carrier cannot be asked (no key, no credentials) and nothing else told a status.
const cannotQuery = (state, a) => KEY_ERRORS.has(a.last_error) && noResult(state, a);

// Said once under the add form, right after such a parcel was added by hand: without
// this line a new user sees a parcel that never changes and takes the card for broken.
const ADDED_NOTE = {
  dhl: "Hinzugefügt. Ohne DHL-API-Key gibt es dafür keinen Live-Status: Key unter „Konfigurieren“ eintragen – oder der Status kommt aus den DHL-Mails über den Mail-Import.",
  ups: "Hinzugefügt. Ohne UPS-Zugangsdaten gibt es dafür keinen Live-Status: Zugangsdaten unter „Konfigurieren“ eintragen – oder der Status kommt aus den UPS-Mails über den Mail-Import.",
};
const ADDED_CLOSE_LABEL = "Hinweis schließen";

// The note for a parcel sensor (state object), or null when its carrier can be asked,
// it already has a status, or the sensor is not there (yet).
function addedNote(st) {
  if (!st || !st.attributes || !cannotQuery(st.state, st.attributes)) return null;
  const a = st.attributes;
  return (a.tracking_carrier || a.carrier) === "ups" ? ADDED_NOTE.ups : ADDED_NOTE.dhl;
}

// A number as the integration stores it: no spaces or hyphens, upper case.
const numberKey = (number) => String(number == null ? "" : number).replace(/[\s-]+/g, "").toUpperCase();

// The sensor of the parcel just added through the form. `added` holds the typed number
// (`key`) and the numbers the list had before (`before`): a parcel that was there already
// or came from a mail in the meantime is never taken for it.
function addedParcel(parcels, added) {
  if (!added) return null;
  return parcels.find((st) => !added.before.has(st.attributes.number)
    && numberKey(st.attributes.number) === added.key) || null;
}

function errorLine(a, s) {
  if (!a.last_error || KEY_ERRORS.has(a.last_error) || coveredBy17track(a, s)) return null;
  const polled = a.tracking_carrier || a.carrier;
  const key = a.last_error === "auth" && polled === "ups" ? "ups_auth" : a.last_error;
  return ERROR_TEXT[key] || null;
}

// The warning line under a parcel: its error, else a note that the shown state is old.
function staleLine(a, s) {
  const msg = errorLine(a, s);
  if (msg || KEY_ERRORS.has(a.last_error) || coveredBy17track(a, s)) return msg;
  return a.stale && a.last_update ? `Stand ${fmtTime(a.last_update)}, Carrier nicht erreichbar` : null;
}

const SERVICE_ERRORS = {
  duplicate: "Dieses Paket ist schon in der Liste.",
  amazon: "Amazon-Nummern (TBA…) lassen sich nicht direkt verfolgen. Leite die Amazon-Mails ins Paket-Postfach weiter.",
  empty: "Gib eine Sendungsnummer ein.",
  unknown_carrier: "Unbekannter Carrier.",
  not_tracked: "Dieses Paket ist nicht in der Liste.",
  already_delivered: "Dieses Paket ist schon zugestellt.",
  cancelled: "Diese Bestellung ist storniert, es kommt nichts mehr.",
  track17_off: "Kein 17track-API-Key eingetragen. Trag ihn in den Optionen von Paket Tracker ein.",
  track17_carrier: "17track hat den Carrier dieser Nummer nicht erkannt.",
  track17_quota: "Das 17track-Kontingent ist erschöpft.",
  track17_auth: "17track hat den API-Key abgelehnt. Prüf ihn in den Optionen von Paket Tracker.",
  track17_unavailable: "17track ist gerade nicht erreichbar. Versuch es später noch einmal.",
  track17_not_possible: "Dieses Paket lässt sich nicht an 17track schicken (zugestellt oder noch keine Sendungsnummer).",
  gift_mode_not_allowed: "Nur wer Geschenke sehen darf, kann den Geschenkmodus ausschalten.",
  gift_not_allowed: "Nur wer Geschenke sehen darf, kann ein Geschenk wieder sichtbar machen.",
  gift_remove_not_allowed: "Nur wer Geschenke sehen darf, kann ein Geschenk löschen.",
  gift_rename_not_allowed: "Nur wer Geschenke sehen darf, kann ein Geschenk umbenennen.",
  gift_target: "Gib entweder eine Sendungsnummer an oder wähle alle offenen Pakete.",
  gift_owner_not_allowed: "Nur wer Geschenke sehen darf, kann ändern, wem ein Geschenk gehört.",
  gift_outgoing: "Ein versendetes Paket kann kein Geschenk sein.",
  outgoing_order: "Eine Bestellung lässt sich nicht als versendet markieren.",
  owner_unknown: "Diese Person ist im Paket Tracker nicht eingerichtet.",
  not_an_order: "Eine Sendungsnummer lässt sich nur bei einer Bestellung eintragen.",
  has_tracking: "Die Sendungsnummer dieser Bestellung kam per Mail oder mit einem zusammengeführten Paket und lässt sich nicht ändern.",
  no_carrier: "Zu dieser Nummer passt kein Paketdienst. Prüf, ob sie richtig abgetippt ist.",
  own_number: "Das ist die Nummer der Bestellung selbst, nicht die des Paketdienstes.",
  not_a_carrier_parcel: "Diese Nummer gehört zu einer anderen Bestellung oder einem versendeten Paket.",
  other_owner: "Diese Nummer gehört zum Paket einer anderen Person.",
  gift_tracking_not_allowed: "Nur wer Geschenke sehen darf, kann bei einem Geschenk eine Sendungsnummer eintragen.",
};

// Geschenkmodus. Without the switch (an older integration) nothing of it shows; the card asks the integration once per
// user (WebSocket parcel_tracker/gift_viewer) whether this user may see what a gift is.
const GIFT_ENTITY = "switch.paket_tracker_geschenkmodus";
const GIFT_LABEL = "Geschenkmodus";
const GIFT_VIEWER_TRIES = 5;
// A gift viewer's card asks again this often (and when the tab is shown again): set_gift may
// have changed whom a gift is for without anything on the sensors changing. The same for
// every viewer, so it tells nothing about any gift.
const GIFT_RECHECK_MS = 60000;
const GIFT_SHOW = "Inhalt anzeigen";
const GIFT_HINT = "Wandtablets und Kinder-Handys brauchen einen eigenen Benutzer in Home Assistant.";
// The button that marks one parcel as a gift, and its question for a user who cannot take
// the mark back (only a gift viewer can).
const GIFT_MARK = "Geschenk";
const GIFT_MARK_TITLE = "Als Geschenk kennzeichnen";
const GIFT_PICK = "Einzeln auswählen";
const GIFT_PICK_TEXT = "Welche Pakete sollen Geschenke sein?";
const GIFT_PICK_NONE = "Keine offenen Pakete mehr.";
const GIFT_NO_VIEWER = "Wähle zuerst unter Konfigurieren aus, wer Geschenke sehen darf. Sonst lässt sich der Geschenkmodus nur per Automation wieder ausschalten.";
// The delivery code is no attribute (a secret in the state machine): the integration gives it
// on request (WebSocket parcel_tracker/delivery_code), asked only when it is revealed.
const CODE_NONE = "Kein gültiger Zustell-Code mehr vorhanden.";
// Errors of the WebSocket command parcel_tracker/gift_name (codes, not translation keys).
const GIFT_WS_ERRORS = {
  not_allowed: "Nur wer Geschenke sehen darf, sieht, was drin ist.",
  not_found: SERVICE_ERRORS.not_tracked,
};

// "on" / "off" of the switch; null without it (an integration before the Geschenkmodus).
function giftMode(hass) {
  const st = hass && hass.states ? hass.states[GIFT_ENTITY] : null;
  return st && (st.state === "on" || st.state === "off") ? st.state : null;
}

// A parcel the user sent (a DHL receipt of a handover): it comes to somebody else. The
// sensors count it nowhere; the card lists it with the badge "Versendet".
const isOutgoing = (a) => a.outgoing === true;
// A sent parcel is never a gift (the integration refuses it).
const isGift = (a) => a.gift === true && !isOutgoing(a);

// The badge beside a sent parcel's status: the look of "möglich", read as text.
const outgoingBadge = (a) => (isOutgoing(a) ? `<span class="badge possible sent">Versendet</span>` : "");

// The direction of a parcel is turned by hand (set_outgoing): "Als versendet markieren" on a
// parcel that comes, "Als erwartet markieren" on a sent one. Not for a shop order (it comes
// to the user) and not for a gift (a gift is never sent); the integration refuses both.
const OUT_MARK = "Als versendet markieren";
const IN_MARK = "Als erwartet markieren";
const canTurn = (a) => !SHOPS.includes(a.carrier) && a.gift !== true;

// The add form's choice of the direction: "in" sends nothing (as before), "out" sends
// `outgoing: true` to add_parcel.
const DIR_LABEL = "Richtung";
const DIR_IN = "Erwarte ich";
const DIR_OUT = "Habe ich verschickt";

// The question when the mode is switched on: open parcels are those the service would mark
// (set_gift with open_parcels: everything neither delivered nor cancelled) and that are not a gift yet.
const giftQuestion = (count) => (count === 1
  ? "Auch das offene Paket verbergen?"
  : `Auch die ${count} offenen Pakete verbergen?`);

function giftErrorText(e) {
  const code = e && (e.code || (e.error && e.error.code));
  if (typeof code === "string" && Object.prototype.hasOwnProperty.call(GIFT_WS_ERRORS, code)) return GIFT_WS_ERRORS[code];
  return errorText(e);
}

function errorText(e) {
  const keys = [e && e.translation_key, e && e.code, e && e.error && e.error.translation_key, e && e.error && e.error.code];
  for (const k of keys) {
    if (typeof k === "string" && Object.prototype.hasOwnProperty.call(SERVICE_ERRORS, k)) return SERVICE_ERRORS[k];
  }
  const msg = e && (e.message || (e.error && e.error.message));
  return "Das hat nicht geklappt: " + esc(msg == null ? "" : msg);
}

// The card is German only, so it names the states itself: Home Assistant's own label
// follows the user's language and put "Delivered" between the card's German texts.
const STATE_LABEL = {
  pre_transit: "Angekündigt", in_transit: "Unterwegs", at_delivery_depot: "Im Zustelldepot",
  out_for_delivery: "In Zustellung", awaiting_pickup: "Abholbereit", delivered: "Zugestellt",
  exception: "Problem", cancelled: "Storniert", unknown: "Unbekannt",
};
// A shop's first stage is an order, not a carrier announcement. A shop order closed
// without a delivery mail (assumed_delivered) is "closed", not "delivered"; a parcel
// marked as received by hand (manual_delivered) says so.
function stateLabel(st) {
  if (st.state === "pre_transit" && SHOPS.includes(st.attributes.carrier)) return "Bestellt";
  if (st.state === DONE && st.attributes.assumed_delivered) return "Abgeschlossen";
  if (st.state === DONE && st.attributes.manual_delivered) return "Erhalten";
  return Object.prototype.hasOwnProperty.call(STATE_LABEL, st.state)
    ? STATE_LABEL[st.state] : STATE_LABEL.unknown;
}

const MONTH_SHORT = ["Jan.", "Feb.", "März", "Apr.", "Mai", "Juni", "Juli", "Aug.", "Sep.", "Okt.", "Nov.", "Dez."];
const parseDay = (iso) => {
  const [y, m, d] = String(iso).slice(0, 10).split("-").map(Number);
  return { y, m, d, t: Date.UTC(y, m - 1, d) };
};
const fmtDay = (p) => `${p.d}. ${MONTH_SHORT[p.m - 1]}`;

function rangeText(a) {
  const first = parseDay(a.eta_date);
  const last = parseDay(a.eta_latest);
  const lastDays = a.days_until + Math.round((last.t - first.t) / 864e5);
  if (lastDays < 0) return "Termin überschritten";
  if (a.days_until <= 0) return `Bis ${fmtDay(last)}`;
  return first.m === last.m ? `${first.d}.–${fmtDay(last)}` : `${fmtDay(first)}–${fmtDay(last)}`;
}

const carrierLabel = (key) => CARRIER_LABEL[key] || String(key).toUpperCase();

// "eBay · Unterwegs · via Hermes": carrier, state, place, carrier a shop mail named.
// A place 17track filled in for a carrier says so ("Ort via 17track").
function subText(label, a, s) {
  const hint = a.shipping_carrier_hint ? `via ${CARRIER_LABEL[a.shipping_carrier_hint] || a.shipping_carrier_hint}` : null;
  // A sent parcel's pickup point is the recipient's: not shown.
  const place = s === PICKUP ? (isOutgoing(a) ? null : a.pickup_point) : a.location;
  const via17 = s !== PICKUP && place && a.location_source === "17track" && a.carrier !== "other"
    ? "Ort via 17track" : null;
  const carrier = a.carrier ? (a.carrier_name || carrierLabel(a.carrier)) : null;
  return [carrier, label, place, via17, hint].filter(Boolean).map(esc).join(" · ");
}

function etaText(state, a) {
  if (state === CANCELLED) return "Storniert";
  if (state === DONE) {
    if (a.assumed_delivered) return "Abgeschlossen (ohne Zustellbestätigung)";
    if (!a.delivered_at) return "Zugestellt";
    const d = Math.round((new Date().setHours(0,0,0,0) - new Date(a.delivered_at).setHours(0,0,0,0)) / 864e5);
    return d === 0 ? "Zugestellt heute" : d === 1 ? "Zugestellt gestern" : `Zugestellt am ${fmtDate(a.delivered_at)}`;
  }
  // Without a key the carrier is never asked: "no date yet" would promise a parcel.
  if (cannotQuery(state, a)) return NO_LIVE_STATUS;
  if (a.days_until == null) return "Noch kein Termin";
  if (a.eta_latest && a.eta_date && a.eta_latest !== a.eta_date) return rangeText(a);
  if (a.days_until < 0) return "Termin überschritten";
  if (a.days_until === 0) {
    return a.eta_from && a.eta_to ? `Heute ${fmtTime(a.eta_from)}–${fmtTime(a.eta_to)} Uhr` : "Heute";
  }
  if (a.days_until === 1) return "Morgen";
  return `In ${a.days_until} Tagen`;
}

// Green only when the parcel comes today for sure. The card has no rule of its own:
// sensor.pakete_heute lists these parcels in `parcels` (the ones its state counts), so
// the highlight and the badge cannot disagree. Ranges that include today ("möglich")
// are in `possible` and stay neutral.
function sureToday(today, number) {
  const sure = today && today.attributes ? today.attributes.parcels : null;
  return number != null && Array.isArray(sure) && sure.some((p) => p && p.number === number);
}

// The badges in the card's head, from sensor.pakete_heute: its state counts the parcels that
// come today for sure, possible_count those whose delivery window only includes today,
// delivered_today_count those delivered today. Each one only with a count: nothing comes
// today, no "0 heute" (since v0.3.46; a sensor from before v0.3.10 has no
// delivered_today_count).
// With the card option `person` (`keep`: the numbers the card shows) the badges count only
// the parcels of the sensor's lists that the card shows; a list the sensor lacks keeps its count.
function todayBadges(st, keep = null) {
  const count = (v) => (Number.isFinite(Number(v)) && Number(v) > 0 ? Math.floor(Number(v)) : 0);
  const a = st && st.attributes ? st.attributes : {};
  const mine = (list, n) => (keep ? keptCount(list, keep, n) : n);
  const possible = count(mine(a.possible, a.possible_count));
  const delivered = count(mine(a.delivered_today, a.delivered_today_count));
  const sure = st ? count(mine(a.parcels, st.state)) : 0;
  const badges = [];
  if (sure) badges.push({ kind: "sure", text: `${sure} heute`, title: "Kommt heute sicher" });
  if (possible) badges.push({ kind: "possible", text: `${possible} möglich`, title: "Lieferzeitraum schließt heute ein" });
  if (delivered) badges.push({ kind: "delivered", text: `${delivered} zugestellt`, title: "Heute zugestellt" });
  return badges;
}

// How many entries of a sensor's list (items with a `number`) the card shows; `fallback`
// when the list is not there.
function keptCount(list, keep, fallback) {
  return Array.isArray(list) ? list.filter((p) => p && keep.has(p.number)).length : fallback;
}

// role="img" lets the label (count and explanation) stand for the badge's short text.
const badgesHtml = (badges) => badges.map((b) => (
  `<span class="badge ${b.kind}" role="img" title="${esc(b.title)}" aria-label="${esc(b.text)} – ${esc(b.title)}">${esc(b.text)}</span>`
)).join("");

// 17track is offered only with a key: then the quota sensor is available.
function track17State(hass) {
  const st = hass && hass.states ? hass.states[QUOTA_ENTITY] : null;
  const on = !!st && st.state !== "unavailable";
  const n = on && st.state !== "unknown" && st.state !== "" ? Number(st.state) : NaN;
  return { on, rest: Number.isFinite(n) ? n : null };
}

// Registering costs a number: not offered once none is left (a count not read yet still is).
const canSpend17 = (t17) => t17.on && t17.rest !== 0;

// Not for delivered parcels, parcels already at 17track, or shop orders without a carrier number.
const canTrack17 = (a, s, t17) => canSpend17(t17) && s !== DONE && !a.track17
  && !(SHOPS.includes(a.carrier) && !a.tracking_ref);

// A shop order's parcel number: "AMZ"/"EBAY"/"ALI"/"EVT" + the order number's digits; a
// further shipment of an Amazon or eBay order ends in "P2", "P3", ….
const AMAZON_ORDER = /^AMZ(\d{3})(\d{7})(\d{7})(?:P\d+)?$/;
const EBAY_ORDER = /^EBAY(\d{2})(\d{5})(\d{5})(?:P\d+)?$/;
const ALIEXPRESS_ORDER = /^ALI(\d{12,20})$/;
const EVENTIM_ORDER = /^EVT(\d{6,12})$/;

// The shop's page of an order. null for every other parcel, also for an Eventim order:
// its mails name no page of the order that works without signing in.
function orderUrl(number) {
  const amazon = AMAZON_ORDER.exec(number || "");
  if (amazon) return `https://www.amazon.de/gp/your-account/order-details?orderID=${amazon.slice(1).join("-")}`;
  const ebay = EBAY_ORDER.exec(number || "");
  if (ebay) return `https://order.ebay.de/ord/show?orderId=${ebay.slice(1).join("-")}`;
  const aliexpress = ALIEXPRESS_ORDER.exec(number || "");
  if (aliexpress) return `https://www.aliexpress.com/p/order/detail.html?orderId=${aliexpress[1]}`;
  return null;
}

// The order number as the shop writes it ("999-9999999-9999999" at Amazon, "99-99999-99999"
// at eBay, the digits at AliExpress and Eventim), without the card's prefix and without the
// "P2" of a further shipment. null for anything else.
function orderNumber(number) {
  const dashed = AMAZON_ORDER.exec(number || "") || EBAY_ORDER.exec(number || "");
  if (dashed) return dashed.slice(1).join("-");
  const digits = ALIEXPRESS_ORDER.exec(number || "") || EVENTIM_ORDER.exec(number || "");
  return digits ? digits[1] : null;
}

// The pages a number leads to, as a small symbol behind it: [icon, words for the reader].
const TRACK_LINK = ["mdi:truck-delivery-outline", "Sendung verfolgen"];
const ORDER_LINK = ["mdi:receipt-text-outline", "Bestellung öffnen"];
// Amazon's own tracking page of a shipment (see links.py).
const AMAZON_TRACKING = "https://www.amazon.de/progress-tracker/";

// Amazon's page of the shipment, built like links.py builds it: for Amazon's id that stays
// below a carrier's number (the integration's tracking_url leads to the carrier then).
function amazonPage(a) {
  const order = AMAZON_ORDER.exec(a.number || "");
  if (!order || typeof a.amazon_shipment !== "string" || !a.amazon_shipment) return null;
  return `${AMAZON_TRACKING}package?orderId=${order.slice(1).join("-")}&packageIndex=0`
    + `&shipmentId=${encodeURIComponent(a.amazon_shipment)}`;
}

// The numbers in a parcel's details, to be read off or copied, each with the pages it leads
// to: a carrier's parcel has its tracking number; a shop order its order number and, once a
// mail named it, the carrier's tracking number, else an Amazon order Amazon's id of its
// newest shipment (attribute amazon_shipment). The tracking page stands behind the number of
// the shipment, or behind the order number of an order that knows none. Numbers are shown
// also with "Namen ausblenden" (that hides names only). The carrier's number is always the
// last line, where "Sendungsnummer: eintragen" stood before it came.
function numberLines(a) {
  const track = [trackingUrl(a), TRACK_LINK];
  if (SHOPS.includes(a.carrier)) {
    const order = orderNumber(a.number) || a.number;
    const shop = [orderUrl(a.number), ORDER_LINK];
    const amazon = typeof a.amazon_shipment === "string" && a.amazon_shipment;
    if (!a.tracking_ref && !amazon) return [["Bestellnummer", order, [track, shop]]];
    // A carrier without a tracking page of ours: the page is Amazon's (links.py), and it
    // belongs behind Amazon's shipment, not behind the carrier's number.
    const atAmazon = amazon && (trackingUrl(a) || "").startsWith(AMAZON_TRACKING);
    const lines = [["Bestellnummer", order, [shop]]];
    // Amazon's id stays when a carrier's number came: it tells who sends the box ("D…": the
    // seller), and Amazon's page of it stays behind it (the carrier's is at its number).
    if (amazon) {
      lines.push(["Amazon-Sendung", amazon,
        !a.tracking_ref || atAmazon ? [track] : [[amazonPage(a), TRACK_LINK]]]);
    }
    if (a.tracking_ref) lines.push(["Sendungsnummer", a.tracking_ref, atAmazon ? [] : [track]]);
    return lines;
  }
  return a.number ? [["Sendungsnummer", a.number, [track]]] : [];
}

// The card's rows: shop orders in one parcel (same carrier and tracking number, same state,
// same shop) become one row from two on, standing where the first of them stands. A gift
// never joins one (the row would tell it is there); carrier parcels are never grouped.
// [{ key, states }]: key is the parcel number of a single row, "box:<carrier>:<ref>" of a
// group (with ":<state>" for a second group of the same parcel in another state).
function groupRows(states) {
  const rows = [];
  const groups = new Map();
  const boxes = new Set();
  for (const st of states) {
    const a = st.attributes;
    const groupable = SHOPS.includes(a.carrier) && a.tracking_ref && a.tracking_carrier && !isGift(a);
    if (!groupable) {
      rows.push({ key: String(a.number), states: [st] });
      continue;
    }
    const inner = `${a.carrier}|${a.tracking_carrier}|${a.tracking_ref}|${st.state}`;
    let row = groups.get(inner);
    if (!row) {
      row = { box: `box:${a.tracking_carrier}:${a.tracking_ref}`, states: [] };
      groups.set(inner, row);
      rows.push(row);
    }
    row.states.push(st);
  }
  for (const row of rows) {
    if (!row.box) continue;
    if (row.states.length < 2) {
      row.key = String(row.states[0].attributes.number);
    } else {
      const first = row.states[0];
      let key = row.box;
      if (boxes.has(key)) key += `:${first.state}`;
      if (boxes.has(key)) key += `:${first.attributes.carrier}`; // two shops in one parcel
      row.key = key;
      boxes.add(key);
    }
    delete row.box;
  }
  return rows;
}

// Links, not buttons: the browser opens the page, the card has nothing to do.
const pageLink = ([url, [icon, words]]) => (url
  ? `<a class="go" href="${esc(url)}" target="_blank" rel="noopener noreferrer" title="${words}" aria-label="${words}"><ha-icon icon="${icon}"></ha-icon></a>`
  : "");

// A gift leads nowhere: its pages would tell what is inside (the gift viewer gets them with
// the real name, see _giftInfoHtml).
// `more`: a line of the card's own after the numbers ("Sendungsnummer: eintragen", or the
// field that takes the place of a carrier's number typed in while it is changed); `change`:
// the end of the line of the carrier's number ("ändern"), or null while `more` takes its
// place.
function numbersHtml(a, more = "", change = "") {
  const ref = (label) => label === "Sendungsnummer" && SHOPS.includes(a.carrier);
  const lines = numberLines(a).filter(([label]) => change !== null || !ref(label));
  return lines.length
    ? `<div class="detail ids">${lines.map(([label, value, links]) => `<div>${label}: <span class="num">${esc(value)}</span>${isGift(a) ? "" : links.map(pageLink).join("")}${ref(label) ? change || "" : ""}</div>`).join("")}${more}</div>`
    : "";
}

// A shop order whose box no carrier's number is known for takes one typed in
// (set_tracking_number): not a cancelled one, nothing comes, and not a delivered one (one
// closed without a delivery mail is not delivered; one marked by hand stays as it is). An
// Amazon order only if a carrier
// of its own brings the box: the seller sends it (Amazon's shipment id begins with "D"), or a
// carrier's parcel naming Amazon waits alone in the list (`amazonWaits`). Amazon's own
// delivery has no number to type in, and its ids ("T…", "U…") are those of a box Amazon hands
// to DHL as well.
const canAddRef = (a, s, amazonWaits = false) => SHOPS.includes(a.carrier) && !a.tracking_ref
  && s !== "cancelled" && (s !== "delivered" || a.assumed_delivered === true)
  && a.manual_delivered !== true
  && (a.carrier !== "amazon" || amazonWaits
    || (typeof a.amazon_shipment === "string" && a.amazon_shipment.startsWith("D")));

// A carrier's number typed in that no mail named yet is changed or taken away again
// (set_tracking_number): not on an order marked as received by hand or cancelled.
const canChangeRef = (a, s) => SHOPS.includes(a.carrier) && Boolean(a.tracking_ref)
  && a.tracking_manual === true && a.manual_delivered !== true && s !== "cancelled";

// The card's form of a number as the integration stores it (detect.normalize).
const normNumber = (text) => String(text).replace(/[\s-]+/g, "").toUpperCase();

// Import duty (Zoll) still to pay at delivery, as a DHL mail named it (attributes
// customs_amount, customs_currency, customs_cash). null without an amount; the integration
// leaves the attributes empty once the parcel is delivered.
function customs(a) {
  if (isOutgoing(a)) return null; // the recipient of a sent parcel pays it
  const amount = a.customs_amount;
  if (typeof amount !== "number" || !(amount > 0)) return null;
  const currency = typeof a.customs_currency === "string" && a.customs_currency ? a.customs_currency : "EUR";
  let money;
  try {
    money = new Intl.NumberFormat("de-DE", { style: "currency", currency }).format(amount);
  } catch {
    money = `${amount.toFixed(2).replace(".", ",")} ${currency}`; // a currency Intl does not know
  }
  return { money: money.replace(/\u00a0/g, " "), cash: a.customs_cash === true };
}

// One line in the details: "Einfuhrabgaben: 12,34 € in bar bei Zustellung".
function customsDetail(a) {
  const c = customs(a);
  return c ? `<div class="detail duty">Einfuhrabgaben: ${esc(c.money)}${c.cash ? " in bar" : ""} bei Zustellung</div>` : "";
}

// A small badge in the collapsed row, so the duty is seen without opening the parcel.
function customsBadge(a) {
  const c = customs(a);
  return c
    ? `<span class="badge duty" role="img" title="Einfuhrabgaben bei Zustellung${c.cash ? " in bar" : ""}" aria-label="Einfuhrabgaben ${esc(c.money)}${c.cash ? " in bar" : ""} bei Zustellung">Zoll ${esc(c.money)}</span>`
    : "";
}

// The carrier's tracking page of a parcel: the integration builds it (attribute
// tracking_url), the card only links to it. null without one; anything but https is no link.
function trackingUrl(a) {
  const url = a.tracking_url;
  return typeof url === "string" && url.startsWith("https://") ? url : null;
}

const track17Question = (rest) => (rest == null
  ? "Verbraucht 1 17track-Nummer. Fortfahren?"
  : `Verbraucht 1 von ${rest} verbleibenden 17track-Nummern. Fortfahren?`);

// "Erhalten" marks a parcel as received by hand. Offered for every parcel that is not
// delivered or cancelled, and for an order closed without a delivery mail (the tap
// confirms it). A cancelled order comes no more: a tap would make it delivered today.
// Never for a parcel the user sent: it is received somewhere else.
const canMarkReceived = (a, s) => !isOutgoing(a)
  && ((s !== DONE && s !== CANCELLED) || a.assumed_delivered === true);

// Card option add_form: "button" (the form opens behind the plus), "always" (form always
// shown, no plus), "never" (neither). Anything else is "button".
const ADD_FORM_MODES = ["button", "always", "never"];
function addFormMode(config) {
  const value = config && typeof config.add_form === "string" ? config.add_form.trim().toLowerCase() : "";
  return ADD_FORM_MODES.includes(value) ? value : "button";
}

// Card option header: the head with title, badges, gift switch and plus. `false` (also the
// text "false") leaves it out; then a line "Paket hinzufügen" stands for the plus
// (add_form: button). Anything else shows the head.
function headerShown(config) {
  const value = config ? config.header : undefined;
  return !(value === false || (typeof value === "string" && value.trim().toLowerCase() === "false"));
}

// Card option show: when the card is on the dashboard at all. "always" (default), "active"
// (while a parcel is not delivered yet: sensor.pakete_unterwegs > 0), "today" (something
// comes today for sure or was delivered today), "today_possible" (like "today", also when
// a delivery window includes today), "soon" (a parcel can come within SOON_DAYS days or is
// on its way without a day, see soonCount; or something was delivered today). Anything else
// is "always".
const SHOW_MODES = ["always", "active", "today", "today_possible", "soon"];
function showMode(config) {
  const value = config && typeof config.show === "string" ? config.show.trim().toLowerCase() : "";
  return SHOW_MODES.includes(value) ? value : "always";
}

// Card option gifts: "show" (default, as before), "hide_for_others" (only users who may see
// gifts see them; the others, and a user the integration has not answered for yet, see no
// gift at all), "hide" (never, for a shared display). Anything else is "show".
const GIFTS_MODES = ["show", "hide_for_others", "hide"];
function giftsMode(config) {
  const value = config && typeof config.gifts === "string" ? config.gifts.trim().toLowerCase() : "";
  return GIFTS_MODES.includes(value) ? value : "show";
}

// A count as a sensor names it; null when it cannot be read (no sensor, no attribute,
// "unavailable", "unknown").
function readCount(value) {
  if (value == null || value === "" || typeof value === "boolean") return null;
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
}

// The parcel sensors the card knows (state objects), in no order.
function parcelStates(hass) {
  const entities = (hass && hass.entities) || {};
  const states = (hass && hass.states) || {};
  return Object.keys(entities)
    .filter((id) => entities[id].platform === "parcel_tracker" && id.startsWith("sensor.paket_"))
    .map((id) => states[id])
    .filter((st) => st && st.attributes && st.attributes.number != null);
}

// Option `show: soon`: today, tomorrow and the day after.
const SOON_DAYS = 2;
// Only ordered or announced: nothing is on its way yet.
const NOT_SENT = ["pre_transit", "unknown"];

// Whether an open parcel counts for `show: soon`; null when its sensor does not tell.
// days_until is the first day of a delivery window, negative once it has begun or is over.
// A parcel in delivery comes today (sensor.pakete_heute counts it even if its estimate
// begins later), one ready for pickup is there: their day does not matter.
function comesSoon(st) {
  if (!Object.prototype.hasOwnProperty.call(STATE_LABEL, st.state)) return null;
  if (st.state === "out_for_delivery" || st.state === PICKUP) return true;
  const days = st.attributes.days_until;
  if (days === null) return !NOT_SENT.includes(st.state);
  return typeof days === "number" ? days <= SOON_DAYS : null;
}

// How many open parcels count for `show: soon`. Which parcels are open says
// sensor.pakete_unterwegs (no sent, delivered or cancelled ones), when they come their own
// sensors. null when that cannot be read and no other parcel counts. A gift whose sensor
// cannot be read does not count unless `gifts` is "show": the card cannot tell whether it
// hides that gift (the list entry's `gift` is all it knows of it).
function soonCount(hass, active, keep, gifts) {
  if (!active) return null;
  const list = (active.attributes || {}).parcels;
  if (!Array.isArray(list)) return readCount(active.state) === 0 ? 0 : null;
  const open = list.filter((p) => p && (!keep || keep.has(p.number)));
  if (!open.length) return 0;
  const sensors = new Map(parcelStates(hass).map((st) => [st.attributes.number, st]));
  const soon = open.map((p) => {
    const is = sensors.has(p.number) ? comesSoon(sensors.get(p.number)) : null;
    return is === null && p.gift && gifts !== "show" ? false : is;
  });
  const n = soon.filter((x) => x === true).length;
  return n === 0 && soon.includes(null) ? null : n;
}

// What was delivered today, for `show: soon`: gifts without a readable sensor as above.
function soonDelivered(hass, list, gifts) {
  if (!Array.isArray(list) || gifts === "show" || !list.some((p) => p && p.gift)) return list;
  const readable = new Set(parcelStates(hass).filter((st) => comesSoon(st) !== null)
    .map((st) => st.attributes.number));
  return list.filter((p) => p && (!p.gift || readable.has(p.number)));
}

// Whether the card has something to show for its option. The counts come from the
// integration's sensors; a count that cannot be read (an integration from before v0.3.11
// has no sensor.pakete_unterwegs) keeps the card visible rather than hiding it for good.
// With the card option `person` (`keep`: the numbers the card shows) only those parcels count.
// With `outgoing` (option show_outgoing) `show: active` counts the sent parcels on their way too.
function shouldShow(mode, hass, keep = null, gifts = "show", outgoing = false) {
  if (mode === "always" || !SHOW_MODES.includes(mode)) return true;
  const states = hass && hass.states ? hass.states : {};
  const mine = (list, n) => (keep ? keptCount(list, keep, n) : n);
  let counts;
  if (mode === "active") {
    const active = states[ACTIVE_ENTITY];
    counts = [active ? readCount(mine((active.attributes || {}).parcels, active.state)) : null];
    if (outgoing) counts.push(sentOnTheWay(hass, keep));
  } else if (mode === "soon") {
    const today = states[TODAY_ENTITY];
    const a = today && today.attributes ? today.attributes : {};
    const done = soonDelivered(hass, a.delivered_today, gifts);
    counts = [soonCount(hass, states[ACTIVE_ENTITY], keep, gifts),
      readCount(mine(done, done === a.delivered_today ? a.delivered_today_count : done.length))];
  } else {
    const today = states[TODAY_ENTITY];
    const a = today && today.attributes ? today.attributes : {};
    counts = [today ? readCount(mine(a.parcels, today.state)) : null,
      readCount(mine(a.delivered_today, a.delivered_today_count))];
    if (mode === "today_possible") counts.push(readCount(mine(a.possible, a.possible_count)));
  }
  return counts.some((n) => n === null) || counts.some((n) => n > 0);
}

// Card option show_outgoing (with `show: active`): the card stays while a parcel the user
// sent is not delivered yet (or cancelled). sensor.pakete_unterwegs counts no sent parcel,
// so their own sensors tell. `true` (also the text "true") turns it on; anything else is off.
function outgoingShown(config) {
  const value = config ? config.show_outgoing : undefined;
  return value === true || (typeof value === "string" && value.trim().toLowerCase() === "true");
}

// How many sent parcels are on their way (only those the card shows, see `keep`).
function sentOnTheWay(hass, keep) {
  return parcelStates(hass).filter((st) => isOutgoing(st.attributes) && !isClosed(st.state)
    && (!keep || keep.has(st.attributes.number))).length;
}

// The one line a hidden card shows while the dashboard is edited.
const hiddenNote = (mode) => `Ausgeblendet, solange nichts ansteht (show: ${mode})`;

// Card option person: only the parcels of this person (attribute `owner`, the effective
// owner), with include_unassigned (default true) also everybody's (owner null). Anything but
// a person entity id (or `auto`): no filter. `auto` is resolved against the logged-in user
// by resolveFilter, every time the card needs it (a user switch, person states arriving later).
function ownerFilter(config) {
  const person = config && typeof config.person === "string" ? config.person.trim() : "";
  if (person !== OWNER_AUTO && !/^person\.[a-z0-9_]+$/.test(person)) return null;
  return { person, unassigned: config.include_unassigned !== false };
}

const OWNER_AUTO = "auto";

// The filter in effect: `auto` becomes the person whose user_id is the logged-in user's (the
// mapping of the add form), or null person when the user has none: then only everybody's
// parcels (with include_unassigned) match. Display only, not a protection.
function resolveFilter(filter, hass) {
  if (!filter || filter.person !== OWNER_AUTO) return filter;
  const user = hass && hass.user && hass.user.id != null ? hass.user.id : null;
  const mine = user == null ? null : personsOf(hass).find((p) => p.user === user);
  return { person: mine ? mine.id : null, unassigned: filter.unassigned, auto: true };
}

const ownedBy = (filter, a) => !filter || (filter.person != null && a.owner === filter.person)
  || (filter.unassigned && a.owner == null);

// The persons of Home Assistant (person.* in hass.states), by name: [{id, name, user}].
function personsOf(hass) {
  const states = hass && hass.states ? hass.states : {};
  return Object.keys(states).filter((id) => id.startsWith("person.") && states[id])
    .map((id) => {
      const a = states[id].attributes || {};
      return { id, name: a.friendly_name ? String(a.friendly_name) : id, user: a.user_id };
    })
    .sort((x, y) => x.name.localeCompare(y.name, "de") || x.id.localeCompare(y.id));
}

// The persons set up in the integration („Personen“; attribute `persons` of
// sensor.pakete_heute) that Home Assistant has, by name. None set up, or an integration from
// before: none – then the card says nothing about owners and sends none (as v0.3.40).
function ownerPersons(hass) {
  const today = hass && hass.states ? hass.states[TODAY_ENTITY] : null;
  const ids = today && today.attributes && Array.isArray(today.attributes.persons)
    ? today.attributes.persons : [];
  return personsOf(hass).filter((p) => ids.includes(p.id));
}

// The person unclear parcels go to (attribute `default_owner`), null: everybody („allen“).
function defaultOwnerOf(hass) {
  const today = hass && hass.states ? hass.states[TODAY_ENTITY] : null;
  const owner = today && today.attributes ? today.attributes.default_owner : null;
  return typeof owner === "string" && owner.startsWith("person.") ? owner : null;
}

const OWNER_ALL = "all";
const OWNER_ALL_LABEL = "allen";
const OWNER_LABEL = "Gehört";

// „Standard“: no owner of its own, the default person („Unklare Pakete gehören“) applies.
const OWNER_STANDARD = "";
const OWNER_STANDARD_LABEL = "Standard";

const personName = (persons, id) => {
  const p = persons.find((x) => x.id === id);
  return p ? p.name : id;
};

// The options of a select „Gehört“: `standard` (a label, or null for none) first, then
// „allen“ and every person; `value` is selected. An owner that is no person any more stays
// selectable by its id.
function ownerOptions(persons, value, standard = null) {
  const list = persons.slice();
  if (value !== OWNER_ALL && value !== OWNER_STANDARD && !list.some((p) => p.id === value)) {
    list.push({ id: value, name: value });
  }
  const opt = (id, name) => `<option value="${esc(id)}"${id === value ? " selected" : ""}>${esc(name)}</option>`;
  return (standard == null ? "" : opt(OWNER_STANDARD, standard))
    + opt(OWNER_ALL, OWNER_ALL_LABEL) + list.map((p) => opt(p.id, p.name)).join("");
}

// The options of the add form's „Gehört“: „Standard (…)“ first (sends no owner), then every
// person. „allen“ only with a default person: while unclear parcels belong to everybody,
// „Standard (allen)“ is the same.
function addOwnerOptions(persons, value, defaultOwner) {
  const opt = (id, name) => `<option value="${esc(id)}"${id === value ? " selected" : ""}>${esc(name)}</option>`;
  const standard = `${OWNER_STANDARD_LABEL} (${defaultOwner ? personName(persons, defaultOwner) : OWNER_ALL_LABEL})`;
  return opt(OWNER_STANDARD, standard) + persons.map((p) => opt(p.id, p.name)).join("")
    + (defaultOwner ? opt(OWNER_ALL, OWNER_ALL_LABEL) : "");
}

const ADD_LABEL = "Sendung hinzufügen";
const CLOSE_LABEL = "Eingabe schließen";
// The line that stands for the plus when the card has no head (option `header: false`).
const ADD_LINE_LABEL = "Paket hinzufügen";

const EMPTY_TEXT = {
  button: "Noch keine Pakete. Über das Plus oben fügst du eine Sendung hinzu.",
  always: "Noch keine Pakete. Trag oben eine Sendungsnummer ein.",
  never: "Noch keine Pakete.",
};
const EMPTY_TEXT_NO_HEAD = "Noch keine Pakete. Über „Paket hinzufügen“ oben fügst du eine Sendung hinzu.";
const emptyText = (mode, header = true) => (
  !header && (EMPTY_TEXT[mode] ? mode : "button") === "button"
    ? EMPTY_TEXT_NO_HEAD
    : EMPTY_TEXT[mode] || EMPTY_TEXT.button
);

// True when the integration (attribute of sensor.pakete_heute) is another version than this
// file: the browser still runs the card from before the update. No attribute, no hint.
function needsReload(today) {
  const version = today && today.attributes ? today.attributes.integration_version : null;
  return typeof version === "string" && version !== "" && version !== CARD_VERSION;
}

class ParcelTrackerCard extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
    this._mode = addFormMode(this._config);
    this._header = headerShown(this._config);
    this._show = showMode(this._config);
    this._showOutgoing = outgoingShown(this._config);
    this._filter = ownerFilter(this._config);
    this._gifts = giftsMode(this._config);
    // Open or closed is kept per card and across renders, not stored anywhere.
    this._formOpen = this._mode === "button" && this._formOpen === true;
    this._open = new Set();
    this._renaming = new Map(); // number -> current input text
    this._refAdding = new Map(); // number of an order -> carrier's number typed in so far
    this._refMerging = new Set(); // orders asked whether the parcel of that number joins them
    this._refSending = new Set(); // orders whose number is on its way to the integration
    this._confirming = new Set(); // numbers awaiting delete confirmation
    this._receiving = new Set(); // numbers awaiting the "Erhalten" confirmation
    this._code = new Map(); // number -> "ask" | "show" (delivery code reveal)
    // number -> the delivery code fetched on a reveal; only for the user logged in now.
    this._codes = new Map();
    this._t17ask = new Set(); // numbers awaiting the 17track confirmation
    this._addAsk = false; // adding with "Andere (über 17track)" awaits confirmation
    this._addAskText = null; // the question currently shown in #addask
    this._ownTouched = false; // the add form's „Gehört“ was changed by hand
    this._ownHtml = null; // the options currently in #own
    this._added = null; // {key, before}: the parcel just added through the form
    this._pendingFocus = null; // {number, a} to focus after the next render
    // Geschenkmodus: whether this user may see gifts (asked once per user), the real names
    // shown on a tap (only in this card, gone on reload or with another user) and the
    // question while the mode is switched on.
    this._viewer = this._viewer === true;
    // The gifts for the user's own person (answer `hidden`, see gift_for): shown as to a user
    // who may not see gifts. And the gifts the last answer knew of: one new since is shown
    // as such as well until the next answer.
    this._hidden = this._hidden instanceof Set ? this._hidden : new Set();
    this._viewerGifts = this._viewerGifts instanceof Set ? this._viewerGifts : null;
    this._revealed = new Map(); // number -> the answer of parcel_tracker/gift_name
    this._giftAsk = false;
    // "Einzeln auswählen": the numbers ticked in the list under the head (null: no list).
    this._giftPick = null;
    this._giftPickSig = null; // the list currently shown
    this._giftMarking = new Set(); // numbers awaiting the "Geschenk" confirmation
    // {number, toggles}: a parcel just marked as a gift; the focus goes to the first of these
    // rows (data-number) until its sensor says it is a gift.
    this._giftFocus = null;
    this._error = "";
    this._lastSig = null; // the empty-list text depends on the option
    this._syncForm();
    this._syncAdded();
    this._syncVisibility();
  }

  // Home Assistant's hui-card sets `preview` while the dashboard is edited and in the card
  // editor's preview (and `editMode`, the older name, to the same value): the card stays
  // visible there, otherwise it could not be edited.
  set preview(value) { this._preview = value === true; this._syncVisibility(); }
  get preview() { return this._preview === true; }
  set editMode(value) { this._editMode = value === true; this._syncVisibility(); }
  get editMode() { return this._editMode === true; }

  // Hides the card the way Home Assistant's own cards do (entity filter, conditional): the
  // `hidden` attribute on the card plus the event "card-visibility-changed". The wrapping
  // hui-card then takes the card out of the layout, so no gap stays in masonry and
  // sections views. While hidden the card still gets `hass` and shows itself again.
  _syncVisibility() {
    const wanted = shouldShow(this._show, this._hass, this._keep(), this._gifts, this._showOutgoing);
    const editing = this._preview === true || this._editMode === true;
    // An open add form is being typed into: the card stays until it is closed. So does
    // a card that still shows the note about the parcel just added.
    const visible = wanted || editing || this._formOpen === true || this._addedText != null;
    if (this._root) {
      const note = this._root.getElementById("hidden-note");
      note.hidden = wanted || !editing;
      note.textContent = note.hidden ? "" : hiddenNote(this._show);
    }
    if (!!this.hidden === !visible) return;
    this.toggleAttribute("hidden", !visible);
    const ev = new Event("card-visibility-changed", { bubbles: true, cancelable: false, composed: true });
    ev.detail = { value: visible };
    this.dispatchEvent(ev);
  }

  getCardSize() { return 4; }

  connectedCallback() {
    this._connected = true;
    if (typeof document !== "undefined" && document && typeof document.addEventListener === "function") {
      if (!this._onVisible) {
        this._onVisible = () => {
          if (document.visibilityState === "visible") this._askGiftsAgain();
        };
      }
      document.addEventListener("visibilitychange", this._onVisible);
    }
    this._syncGiftTimer();
  }

  disconnectedCallback() {
    this._connected = false;
    if (this._onVisible && typeof document !== "undefined" && document
      && typeof document.removeEventListener === "function") {
      document.removeEventListener("visibilitychange", this._onVisible);
    }
    this._syncGiftTimer();
  }

  // The timer of GIFT_RECHECK_MS: only while a gift viewer may be shown a gift (not with
  // `gifts: hide`, and not without any gift).
  _syncGiftTimer() {
    const want = this._connected !== false && this._viewer === true && !!this._hass
      && this._gifts !== "hide" && this._parcels().some((st) => isGift(st.attributes));
    if (want && this._giftTimer == null && typeof setInterval === "function") {
      this._giftTimer = setInterval(() => this._askGiftsAgain(), GIFT_RECHECK_MS);
    } else if (!want && this._giftTimer != null) {
      if (typeof clearInterval === "function") clearInterval(this._giftTimer);
      this._giftTimer = null;
    }
  }

  // Asks the integration again for a gift viewer (timer, tab shown again).
  _askGiftsAgain() {
    if (this._viewer !== true || !this._hass || this._connected === false) return;
    this._viewerKey = null;
    this._syncViewer();
  }

  set hass(hass) {
    this._hass = hass;
    this._syncViewer();
    this._syncGiftTimer();
    if (!this._root) {
      this._build();
      this._renderList();
      this._syncAdded();
      this._syncVisibility();
      return;
    }
    this._syncAdded();
    this._syncVisibility();
    const sig = this._signature();
    if (sig === this._lastSig) return;
    this._renderList();
  }

  // Asks the integration once per user whether this user is a gift viewer (the card never
  // decides that itself), and again whenever a gift turns up, goes or changes its status
  // (set_gift may have changed whom it is for; see also _syncGiftTimer). Another user on the same card sees nothing the one before
  // revealed.
  _syncViewer() {
    const h = this._hass;
    const user = h && h.user && h.user.id != null ? String(h.user.id) : null;
    if (user !== this._viewerUser) {
      this._viewerUser = user;
      this._viewerAsked = undefined;
      this._viewerTries = 0;
      this._viewer = false;
      this._hidden = new Set();
      this._viewerGifts = null;
      // The add form's „Gehört“ starts again with the new user's person.
      this._ownTouched = false;
      // Whatever the user before had open or typed (a revealed name in the rename field, too)
      // is not shown to the next one.
      for (const kept of [this._revealed, this._renaming, this._open, this._confirming,
        this._receiving, this._code, this._codes, this._t17ask, this._giftMarking]) {
        if (kept) kept.clear();
      }
      this._giftPick = null;
      this._giftFocus = null;
    }
    if (giftMode(h) === null || typeof h.callWS !== "function") return;
    const gifts = this._parcels().filter((st) => isGift(st.attributes));
    const key = gifts.map((st) => `${st.attributes.number}@${st.state}`).sort().join(",");
    if (this._viewerAsked === user && this._viewerKey === key) return;
    // The gifts changed since the last answer: a new question, not a retry.
    if (this._viewerAsked === user) this._viewerTries = 0;
    // A refused question is asked again with the next update, a few times at most.
    if (this._viewerTries >= GIFT_VIEWER_TRIES) return;
    this._viewerAsked = user;
    this._viewerKey = key;
    this._viewerTries += 1;
    const seq = (this._viewerSeq = (this._viewerSeq || 0) + 1);
    const known = new Set(gifts.map((st) => String(st.attributes.number)));
    h.callWS({ type: "parcel_tracker/gift_viewer" }).then((r) => {
      // Another user, or a newer question on its way: not this answer.
      if (this._viewerUser !== user || seq !== this._viewerSeq) return;
      this._viewer = !!r && r.viewer === true;
      this._hidden = new Set(r && Array.isArray(r.hidden) ? r.hidden.map(String) : []);
      this._viewerGifts = known;
      // What was revealed or typed for a gift hidden now is not shown any more.
      for (const num of this._hidden) {
        this._revealed.delete(num);
        this._renaming.delete(num);
        this._confirming.delete(num);
      }
      if (this._root) this._renderList();
      // With the option `gifts` the answer can change what the option `show` counts.
      this._syncVisibility();
      this._syncGiftTimer();
    }, () => {
      // Not answered (connection, an integration without the command): not a viewer for now.
      if (this._viewerUser === user && seq === this._viewerSeq) this._viewerAsked = undefined;
    });
  }

  // Whether this user sees what this gift is: a gift viewer, the gift known to the last
  // answer and not for the user's own person (answer `hidden`).
  _seesGift(a) {
    const num = String(a.number);
    return this._viewer === true && this._viewerGifts !== null && this._viewerGifts.has(num)
      && !this._hidden.has(num);
  }

  // The integration said "not allowed" to a user the card took for a gift viewer (the
  // persons were changed in the options): hide everything and ask again.
  _dropViewer() {
    this._viewer = false;
    this._viewerAsked = undefined;
    this._viewerTries = 0;
    this._revealed.clear();
    for (const num of Array.from(this._renaming.keys())) {
      const st = this._parcels().find((x) => x.attributes.number === num);
      if (st && isGift(st.attributes)) this._renaming.delete(num);
    }
    this._syncVisibility();
    this._syncGiftTimer();
  }

  _signature() {
    const h = this._hass;
    const today = h.states[TODAY_ENTITY];
    const parcels = this._parcels();
    return parcels.map((st) => `${st.entity_id}:${st.last_updated}`).join(",")
      + "|today:" + (today ? today.last_updated : "")
      + "|open:" + Array.from(this._open).sort().join(",")
      + "|ren:" + Array.from(this._renaming.keys()).sort().join(",")
      + "|ref:" + Array.from(this._refAdding.keys()).sort().join(",")
      + "|refm:" + Array.from(this._refMerging).sort().join(",")
      + "|del:" + Array.from(this._confirming).sort().join(",")
      + "|rcv:" + Array.from(this._receiving).sort().join(",")
      + "|gmk:" + Array.from(this._giftMarking).sort().join(",")
      + "|code:" + Array.from(this._code.entries()).map(([n, v]) => `${n}=${v}`).sort().join(",")
      + "|t17:" + Array.from(this._t17ask).sort().join(",")
      + "|quota:" + (h.states[QUOTA_ENTITY] ? `${h.states[QUOTA_ENTITY].state}@${h.states[QUOTA_ENTITY].last_updated}` : "")
      + "|gift:" + (h.states[GIFT_ENTITY] ? `${h.states[GIFT_ENTITY].state}@${h.states[GIFT_ENTITY].last_updated}` : "")
      + "|viewer:" + (this._viewer ? "1" : "0")
      + "|hid:" + Array.from(this._hidden).sort().join(",")
      + "|known:" + (this._viewerGifts ? Array.from(this._viewerGifts).sort().join(",") : "-")
      + "|rev:" + Array.from(this._revealed.keys()).sort().join(",")
      + "|persons:" + personsOf(h).map((p) => `${p.id}=${p.name}=${p.user}`).join(",")
      + "|user:" + (h.user && h.user.id != null ? h.user.id : "");
  }

  _parcels() {
    return parcelStates(this._hass)
      .sort((x, y) => ORDER(x.state, x.attributes) - ORDER(y.state, y.attributes)
        || (hasDate(x.attributes) ? x.attributes.days_until : 99) - (hasDate(y.attributes) ? y.attributes.days_until : 99));
  }

  // Whether gifts are left out for the user logged in now (option `gifts`). With
  // "hide_for_others" only the integration's answer makes a gift viewer (_syncViewer):
  // before it, and from the moment another user takes over the card, gifts are hidden.
  // So are the gifts for the viewer's own person and one new since the answer.
  _hidesGifts() {
    if (this._gifts === "hide") return true;
    if (this._gifts !== "hide_for_others") return false;
    return this._viewer !== true
      || this._parcels().some((st) => isGift(st.attributes) && !this._seesGift(st.attributes));
  }

  // The parcels the card shows: all, or with the option `person` that person's; without
  // the gifts the option `gifts` hides.
  _shown() {
    const noGifts = this._hidesGifts();
    const all = this._gifts === "hide";
    const filter = resolveFilter(this._filter, this._hass);
    return this._parcels().filter((st) => ownedBy(filter, st.attributes)
      && !(noGifts && isGift(st.attributes) && (all || !this._seesGift(st.attributes))));
  }

  // The numbers the card shows when it filters (option `person`, hidden gifts), else null:
  // the badges and the option `show` count only these.
  _keep() {
    if ((!this._filter && !this._hidesGifts()) || !this._hass) return null;
    return new Set(this._shown().map((st) => st.attributes.number));
  }

  _build() {
    this._root = this.attachShadow({ mode: "open" });
    this._root.innerHTML = `
      <style>
        ha-card { padding: 16px; }
        .head { display:flex; align-items:flex-start; gap:4px; margin-bottom:12px; }
        .lead { flex:1; min-width:0; display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:6px 8px; }
        .title { font-size:16px; font-weight:500; display:flex; gap:8px; align-items:center; }
        .badges { display:flex; flex-wrap:wrap; align-items:center; gap:4px; }
        .badge { font-size:12px; line-height:1.4; padding:1px 8px; border-radius:8px; border:1px solid transparent; white-space:nowrap; }
        .badge.sure { background:var(--primary-color); color:var(--text-primary-color); }
        .badge.possible { border-color:var(--divider-color); color:var(--secondary-text-color); }
        .badge.delivered { border-color:var(--success-color); color:var(--success-color); }
        .badge.sent { margin-left:6px; }
        .badge.duty { border-color:var(--warning-color, #ff9800); color:var(--warning-color, #ff9800); margin-left:6px; }
        @supports (color:color-mix(in srgb, red 50%, blue)) {
          .badge.delivered { border-color:transparent; background:color-mix(in srgb, var(--success-color) 18%, transparent); color:color-mix(in srgb, var(--success-color) 72%, var(--primary-text-color)); }
        }
        .row { display:grid; grid-template-columns:minmax(0,1fr) auto; gap:8px; margin-bottom:8px; }
        input, select { font:inherit; padding:8px; border-radius:6px; border:1px solid var(--divider-color); background:var(--card-background-color); color:var(--primary-text-color); min-width:0; }
        button { font:inherit; padding:8px 12px; border-radius:6px; border:1px solid var(--divider-color); background:none; color:var(--primary-text-color); cursor:pointer; }
        .err { color:var(--error-color); font-size:13px; min-height:18px; }
        .err.bare:empty { display:none; }
        .plus { width:36px; height:36px; margin:-6px -4px -6px 0; padding:0; border:none; border-radius:50%; display:grid; place-items:center; flex:none; }
        .plus span { box-sizing:border-box; width:28px; height:28px; border-radius:50%; border:1px solid var(--divider-color); display:grid; place-items:center; }
        .plus:hover span { border-color:var(--primary-color); color:var(--primary-color); }
        .plus:focus-visible { outline:2px solid var(--primary-color); outline-offset:-2px; }
        .plus svg { transition:transform .15s ease; }
        .plus[aria-expanded="true"] svg { transform:rotate(45deg); }
        @media (prefers-reduced-motion: reduce) { .plus svg { transition:none; } }
        .addline { margin:0 0 12px; }
        .addline button { display:inline-flex; align-items:center; gap:6px; min-height:36px; padding:6px 12px 6px 8px; border-radius:18px; font-size:14px; }
        .addline button:hover { border-color:var(--primary-color); color:var(--primary-color); }
        .addline button:focus-visible { outline:2px solid var(--primary-color); outline-offset:2px; }
        .addline svg { transition:transform .15s ease; }
        .addline button[aria-expanded="true"] svg { transform:rotate(45deg); }
        @media (prefers-reduced-motion: reduce) { .addline svg { transition:none; } }
        .hint { display:flex; justify-content:space-between; align-items:center; gap:8px; margin:-4px 0 12px; font-size:12px; color:var(--secondary-text-color); }
        .hint button { flex:none; padding:4px 10px; font-size:12px; }
        .hint.muted { margin:0 0 12px; font-style:italic; }
        .added { display:flex; align-items:flex-start; gap:8px; margin:0 0 12px; padding-left:8px; border-left:2px solid var(--divider-color); font-size:12px; line-height:1.5; color:var(--secondary-text-color); }
        .added span { flex:1; min-width:0; }
        .added button { flex:none; width:28px; height:28px; margin:-5px -4px -5px 0; padding:0; border:none; border-radius:50%; font-size:18px; line-height:1; color:inherit; }
        .added button:hover { color:var(--primary-text-color); }
        .added button:focus-visible { outline:2px solid var(--primary-color); outline-offset:-2px; }
        .item { border-top:1px solid var(--divider-color); padding:12px 0; }
        /* Nothing above the list (no head, no line, no form): no divider over the first parcel. */
        .flush > .item:first-child { border-top:none; }
        .row-toggle { display:block; width:100%; border:none; background:none; padding:0; margin:0; text-align:left; font:inherit; color:inherit; cursor:pointer; }
        .top { display:flex; justify-content:space-between; gap:8px; align-items:baseline; }
        .name { font-weight:500; display:flex; gap:8px; align-items:center; min-width:0; flex:1 1 auto; }
        .name span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
        .name .more { flex:none; overflow:visible; margin-left:-4px; font-weight:400; color:var(--secondary-text-color); }
        .eta { font-size:13px; white-space:nowrap; color:var(--secondary-text-color); }
        .eta.today { color:var(--success-color); font-weight:500; }
        .chev { flex:none; align-self:center; box-sizing:border-box; width:7px; height:7px; margin:0 2px 0 -1px; border-right:1.5px solid currentColor; border-bottom:1.5px solid currentColor; color:var(--secondary-text-color); transform:rotate(-45deg); transition:transform .15s ease; }
        .row-toggle[aria-expanded="true"] .chev { transform:translateY(-2px) rotate(45deg); }
        @media (prefers-reduced-motion: reduce) { .chev { transition:none; } }
        .sub { font-size:13px; color:var(--secondary-text-color); margin:2px 0 8px; }
        .bar { display:grid; grid-template-columns:repeat(${STEPS},1fr); gap:3px; }
        .bar i { height:4px; border-radius:2px; background:var(--divider-color); }
        .bar i.on { background:var(--primary-color); }
        .pickup { font-size:12px; padding:2px 8px; border-radius:6px; background:var(--warning-color); color:var(--text-primary-color); }
        .done { opacity:.55; }
        .done:has(.receipt) { opacity:1; }
        .done:has(.receipt) > :not(.gline), .done .gline .row-toggle:has(+ .receipt) { opacity:.65; }
        .detail { margin-top:10px; font-size:12px; color:var(--secondary-text-color); line-height:1.6; }
        .ev { padding-inline-start:1em; text-indent:-1em; }
        .member { padding:6px 0; border-top:1px solid var(--divider-color); }
        .member .mname { font-weight:500; }
        .note { margin-top:4px; }
        .ids { margin-top:4px; }
        /* Each line as high as a symbol's hit area (24px, the WCAG minimum for a target): two
           lines' areas never overlap. */
        .ids > div { line-height:24px; }
        /* (the padding makes the symbol easier to hit, wider than high to keep the lines close;
           the negative margin keeps the line) */
        /* As high as the line and at its top, the symbol in its middle: the text stands in the
           middle of its 24px line too. (Without line-height:0 the icon builds a line of its own
           inside and sits on its baseline, below the text.) */
        .ids a.go { display:inline-flex; align-items:center; vertical-align:top; box-sizing:border-box; height:24px; padding:0 6px; line-height:0; border-radius:6px; color:var(--primary-color); }
        .ids a.go ha-icon { --mdc-icon-size:18px; display:flex; }
        /* "eintragen": a word in the link colour where the number would stand, not a button
           of the action row (same hit area as the symbols beside the numbers) */
        .ids button.add { margin:-3px 0; padding:3px 6px; border:none; border-radius:6px; background:none; font:inherit; color:var(--primary-color); cursor:pointer; }
        .ids button.add:focus-visible { outline:2px solid var(--primary-color); outline-offset:-2px; }
        .num { color:var(--primary-text-color); -webkit-user-select:all; user-select:all; cursor:text; overflow-wrap:anywhere; }
        .actions { display:flex; gap:8px; margin-top:8px; flex-wrap:wrap; }
        .actions input { flex:1 1 140px; }
        button.danger { color:var(--error-color); border-color:var(--error-color); }
        .stale { font-size:12px; color:var(--warning-color); }
        .code { align-items:center; font-size:13px; }
        .code strong { font-size:16px; letter-spacing:2px; color:var(--primary-text-color); }
        svg { width:18px; height:18px; flex:none; }
        svg.dhl { width:30px; }
        [hidden] { display:none !important; }
        .actions span { align-self:center; }
        .gm { flex:none; display:inline-flex; align-items:center; gap:4px; height:28px; margin:-4px 0 -4px -2px; padding:0 6px; border:none; border-radius:14px; font-size:12px; color:var(--secondary-text-color); --mdc-icon-size:18px; }
        button.gm:hover { color:var(--primary-color); }
        button.gm:focus-visible, .giftbox:focus-visible { outline:2px solid var(--primary-color); outline-offset:-2px; }
        .gm[aria-checked="true"], span.gm { color:var(--primary-color); }
        .giftask { margin:-4px 0 12px; padding-left:8px; border-left:2px solid var(--primary-color); font-size:13px; line-height:1.5; }
        .giftask p { margin:0 0 4px; }
        .giftask .muted { font-size:12px; color:var(--secondary-text-color); }
        .giftpick { display:flex; flex-direction:column; gap:2px; margin:0 0 4px; }
        .giftpick label { display:flex; align-items:center; gap:8px; min-height:32px; cursor:pointer; }
        .giftpick input { flex:none; width:18px; height:18px; margin:0; accent-color:var(--primary-color); }
        .giftpick .muted { color:var(--secondary-text-color); }
        .receipt { display:grid; place-items:center; width:44px; height:44px; flex:none;
          border:0; background:transparent; color:var(--secondary-text-color, #888); cursor:pointer; padding:0; }
        .receipt[aria-pressed="true"] { color:var(--success-color, #329b54); }
        .receipt svg { width:26px; height:26px; }
        .gline { display:flex; align-items:center; gap:6px; }
        .gline .row-toggle { flex:1 1 auto; min-width:0; }
        .giftbox { flex:none; display:inline-grid; place-items:center; width:28px; height:28px; margin:-4px 0; padding:0; border:none; border-radius:50%; color:var(--primary-color); --mdc-icon-size:18px; }
        button.giftbox[aria-pressed="true"] { background:var(--divider-color); }
        .giftinfo { display:flex; flex-wrap:wrap; align-items:center; gap:4px 8px; margin:0 0 8px; font-size:13px; }
        .giftinfo a.go { display:inline-flex; padding:3px 6px; border-radius:6px; color:var(--primary-color); --mdc-icon-size:18px; }
        .giftinfo .muted { color:var(--secondary-text-color); }
        .giftinfo button { padding:4px 10px; font-size:12px; }
        .ownrow { display:flex; align-items:center; gap:8px; margin-bottom:8px; font-size:13px; color:var(--secondary-text-color); }
        .ownrow select { flex:1 1 auto; }
        .owner { align-items:center; font-size:13px; }
        .owner select { padding:4px 8px; font-size:13px; }
      </style>
      <ha-card>
        <div class="hint muted" id="hidden-note" hidden></div>
        <div class="hint" id="reload" role="status" hidden>
          <span>Neue Version installiert – Seite neu laden, um die Karte zu aktualisieren.</span>
          <button type="button" id="reload-btn">Neu laden</button>
        </div>
        <div class="head" id="head">
          <div class="lead">
            <div class="title"><ha-icon icon="mdi:package-variant"></ha-icon>Pakete<button type="button" class="gm" id="gm" role="switch" aria-checked="false" aria-label="${GIFT_LABEL}" title="${GIFT_LABEL}" hidden><ha-icon id="gm-icon" icon="mdi:gift-outline"></ha-icon><span id="gm-text" hidden>${GIFT_LABEL}</span></button><span class="gm" id="gm-on" role="img" tabindex="-1" aria-label="${GIFT_LABEL} an" title="${GIFT_LABEL} an – ausschalten kann nur, wer Geschenke sehen darf" hidden><ha-icon icon="mdi:gift"></ha-icon><span>${GIFT_LABEL}</span></span></div>
            <div class="badges" id="today"></div>
          </div>
          <button type="button" class="plus" id="toggle" aria-label="${ADD_LABEL}" title="${ADD_LABEL}" aria-expanded="false" aria-controls="form">
            <span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></span>
          </button>
        </div>
        <div class="addline" id="addline" hidden>
          <button type="button" id="toggle-line" aria-expanded="false" aria-controls="form"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg><span id="toggle-line-text">${ADD_LINE_LABEL}</span></button>
        </div>
        <div class="giftask" id="giftask" role="group" aria-label="${GIFT_LABEL} einschalten" hidden>
          <div id="giftask-text"></div>
          <div class="actions">
            <button type="button" id="giftask-all">Ja, verbergen</button>
            <button type="button" id="giftask-new">Nein, nur neue Pakete</button>
            <button type="button" id="giftask-pick">${GIFT_PICK}</button>
            <button type="button" id="giftask-on">Einschalten</button>
            <button type="button" id="giftask-cancel">Abbrechen</button>
          </div>
          <div id="giftpick" hidden>
            <div class="giftpick" id="giftpick-list" role="group" aria-label="Pakete als Geschenk auswählen"></div>
            <div class="actions">
              <button type="button" id="giftpick-mark">Als Geschenk markieren</button>
              <button type="button" id="giftpick-done">Fertig</button>
            </div>
          </div>
        </div>
        <div id="form" hidden>
          <div class="row">
            <input id="num" placeholder="Sendungsnummer" autocomplete="off">
            <select id="car"><option value="auto">Automatisch</option><option value="dhl">DHL</option><option value="dpd">DPD</option><option value="gls">GLS</option><option value="hermes">Hermes</option><option value="hes">Hermes Einrichtungs Service</option><option value="post_at">Österreichische Post</option><option value="ups">UPS</option></select>
          </div>
          <div class="ownrow" id="own-row" hidden>
            <label for="own">${OWNER_LABEL}:</label>
            <select id="own"></select>
          </div>
          <div class="ownrow">
            <label for="dir">${DIR_LABEL}:</label>
            <select id="dir"><option value="in">${DIR_IN}</option><option value="out">${DIR_OUT}</option></select>
          </div>
          <div class="row">
            <input id="nm" placeholder="Name (optional), z. B. Druckerpatronen">
            <button id="add">Hinzufügen</button>
          </div>
          <div class="actions" id="addask" role="group" aria-label="17track bestätigen" hidden></div>
        </div>
        <div class="added" id="added" role="status" hidden>
          <span id="added-text"></span>
          <button type="button" id="added-close" aria-label="${ADDED_CLOSE_LABEL}" title="${ADDED_CLOSE_LABEL}">×</button>
        </div>
        <div class="err" id="err"></div>
        <div id="list"></div>
      </ha-card>`;
    const $ = (id) => this._root.getElementById(id);
    // The confirmation was for the number as it stood: another number asks again.
    $("num").addEventListener("input", () => { this._setError(""); this._dismissAddAsk(); });
    $("add").addEventListener("click", () => this._add());
    $("num").addEventListener("keydown", (e) => { if (e.key === "Enter") this._add(); });
    $("car").addEventListener("change", () => this._dismissAddAsk());
    $("own").addEventListener("change", () => { this._ownTouched = true; });
    const toggleForm = () => {
      this._setFormOpen(!this._formOpen);
      if (this._formOpen) $("num").focus();
    };
    $("toggle").addEventListener("click", toggleForm);
    $("toggle-line").addEventListener("click", toggleForm);
    // Escape closes the form again and hands the focus back to the plus.
    $("form").addEventListener("keydown", (e) => {
      if (e.key !== "Escape" || !this._formOpen) return;
      e.preventDefault();
      this._setFormOpen(false);
      this._toggleEl().focus();
    });
    $("reload-btn").addEventListener("click", () => location.reload());
    $("gm").addEventListener("click", () => this._toggleGiftMode());
    $("giftask-all").addEventListener("click", () => this._giftModeOn(true));
    $("giftask-new").addEventListener("click", () => this._giftModeOn(false));
    $("giftask-on").addEventListener("click", () => this._giftModeOn(false));
    $("giftask-pick").addEventListener("click", () => this._giftModeOn("pick"));
    $("giftask-cancel").addEventListener("click", () => this._setGiftAsk(false));
    $("giftpick-list").addEventListener("change", (e) => {
      const box = e.target;
      const num = box && box.dataset ? box.dataset.number : undefined;
      if (this._giftPick === null || num == null) return;
      box.checked ? this._giftPick.add(num) : this._giftPick.delete(num);
    });
    $("giftpick-mark").addEventListener("click", () => this._giftPickMark());
    $("giftpick-done").addEventListener("click", () => this._setGiftPick(null));
    $("giftask").addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      e.preventDefault();
      if (this._giftPick !== null) this._setGiftPick(null);
      else this._setGiftAsk(false);
    });
    // The × is gone with its line: the focus goes to where the next parcel is entered.
    $("added-close").addEventListener("click", () => {
      this._setAdded(null);
      (this._mode === "always" ? $("num") : this._toggleEl()).focus();
    });
    this._syncForm();
  }

  // The parcel the note under the form is about (null: none). The note itself appears
  // once the parcel's sensor is there and says that its carrier cannot be asked.
  _setAdded(added) {
    this._added = added;
    this._syncAdded();
    this._syncVisibility();
  }

  // Shows, keeps or hides the note. Called with every `hass`: the sensor of a new parcel
  // can arrive after the service call returned. The same text is left alone, so a focused
  // × keeps the focus across re-renders.
  _syncAdded() {
    if (!this._root) return;
    const text = this._added && this._hass ? addedNote(addedParcel(this._parcels(), this._added)) : null;
    if (text === this._addedText) return;
    this._addedText = text; // the note currently shown in #added (null: none)
    this._root.getElementById("added").hidden = text == null;
    this._root.getElementById("added-text").textContent = text || "";
  }

  // Closing dismisses a pending 17track confirmation (nothing is added), the error and
  // the note about the parcel added before.
  _setFormOpen(open) {
    this._formOpen = open && this._mode === "button";
    if (!this._formOpen) {
      this._added = null;
      this._syncAdded();
      this._dismissAddAsk();
      this._setError("");
    }
    this._syncForm();
    this._syncVisibility();
  }

  // What opens and closes the form: the plus in the head, or the line without a head.
  _toggleEl() {
    return this._root.getElementById(this._header ? "toggle" : "toggle-line");
  }

  // Head, plus button (or the line for it), form and error line as the options and the
  // open state say.
  _syncForm() {
    if (!this._root) return;
    const $ = (id) => this._root.getElementById(id);
    const visible = this._mode === "always" || this._formOpen;
    const toggle = $("toggle");
    const label = this._formOpen ? CLOSE_LABEL : ADD_LABEL;
    $("head").hidden = !this._header;
    toggle.hidden = this._mode !== "button" || !this._header;
    const line = $("toggle-line");
    $("addline").hidden = this._mode !== "button" || this._header;
    line.setAttribute("aria-expanded", this._formOpen ? "true" : "false");
    $("toggle-line-text").textContent = this._formOpen ? CLOSE_LABEL : ADD_LINE_LABEL;
    toggle.setAttribute("aria-expanded", this._formOpen ? "true" : "false");
    toggle.setAttribute("aria-label", label);
    toggle.title = label;
    $("form").hidden = !visible;
    // header: false with add_form: never leaves nothing above the list.
    $("list").className = !this._header && this._mode === "never" ? "flush" : "";
    // The empty error line keeps its room under the form only: nothing moves when it fills.
    $("err").className = visible ? "err" : "err bare";
  }

  async _add(confirmed = false) {
    const $ = (id) => this._root.getElementById(id);
    const number = $("num").value.trim();
    if (!number) { this._setError(SERVICE_ERRORS.empty); return; }
    const carrier = $("car").value;
    if (carrier === "other" && !confirmed) {
      // Adding via 17track spends one of the account's numbers: ask first.
      this._addAsk = true;
      this._renderAddAsk(track17State(this._hass));
      return;
    }
    this._addAsk = false;
    this._renderAddAsk(track17State(this._hass));
    // Another parcel is being added: the note about the one before ends here.
    this._setAdded(null);
    const before = new Set(this._parcels().map((st) => st.attributes.number));
    // Without persons set up in the integration nothing is said about an owner (as before).
    const owner = ownerPersons(this._hass).length && $("own").value ? $("own").value : null;
    const outgoing = $("dir").value === "out";
    try {
      await this._hass.callService("parcel_tracker", "add_parcel", {
        number, carrier, ...($("nm").value.trim() ? { name: $("nm").value.trim() } : {}),
        ...(owner ? { owner } : {}), ...(outgoing ? { outgoing: true } : {}),
      }, undefined, false);
      this._setError("");
      $("num").value = ""; $("nm").value = ""; $("car").value = "auto"; $("dir").value = "in";
      this._ownTouched = false;
      this._syncOwnerSelect();
      if (this._formOpen) {
        // Done: collapse again. The focused field is hidden now, so the plus takes the focus.
        this._setFormOpen(false);
        this._toggleEl().focus();
      }
      // After the form closed: the note stands under the head (with add_form: always
      // under the form) until the form is closed again, the next add or its ×.
      this._setAdded({ key: numberKey(number), before });
    } catch (e) {
      this._setError(errorText(e));
    }
  }

  _setError(html) {
    this._error = html;
    this._root.getElementById("err").innerHTML = html;
  }

  async _call(service, data) {
    try {
      await this._hass.callService("parcel_tracker", service, data, undefined, false);
      this._setError("");
      return true;
    } catch (e) {
      this._setError(errorText(e));
      return false;
    }
  }

  // The switch in the head: off -> the question first; on -> off at once (only a viewer
  // sees the button then, the integration checks it again).
  async _toggleGiftMode() {
    const mode = giftMode(this._hass);
    if (mode === "off") { this._setGiftAsk(!this._giftAsk); return; }
    if (mode !== "on" || !this._viewer) return;
    try {
      await this._hass.callService("switch", "turn_off", { entity_id: GIFT_ENTITY }, undefined, false);
      this._setError("");
    } catch (e) {
      this._setError(errorText(e));
    }
  }

  // Yes: the parcels on their way become gifts as well; no: only parcels from now on;
  // "pick": on like no, then the open parcels to tick one by one.
  async _giftModeOn(openParcels) {
    if (openParcels === "pick") {
      this._giftAsk = false;
      this._setGiftPick(new Set());
      openParcels = false;
    } else {
      this._setGiftAsk(false);
    }
    try {
      await this._hass.callService("switch", "turn_on", { entity_id: GIFT_ENTITY }, undefined, false);
      if (openParcels) {
        await this._hass.callService("parcel_tracker", "set_gift", { open_parcels: true, gift: true }, undefined, false);
      }
      this._setError("");
    } catch (e) {
      // Not switched on: nothing to pick either.
      if (this._giftPick !== null) this._setGiftPick(null);
      this._setError(errorText(e));
    }
  }

  // Opens (a Set of ticked numbers) or closes (null) the list of "Einzeln auswählen". Open:
  // the focus on the first parcel (or "Fertig"); closed: back on the switch like the question.
  _setGiftPick(pick) {
    this._giftPick = pick;
    this._renderGiftHead();
    const $ = (id) => this._root.getElementById(id);
    if (pick !== null) {
      const first = $("giftpick-0");
      (first && this._giftPickSig !== "[]" ? first : $("giftpick-done")).focus();
    } else {
      this._focusGiftSwitch();
    }
  }

  // The switch, or, switched on by someone who cannot switch it off, the sign in its place.
  _focusGiftSwitch() {
    if (!this._header) return;
    const $ = (id) => this._root.getElementById(id);
    ($("gm").hidden && !$("gm-on").hidden ? $("gm-on") : $("gm")).focus();
  }

  // "Als Geschenk markieren": set_gift for each ticked parcel still open, one after the other.
  // A refused one stops (its error is shown) and the list stays with what is left ticked.
  async _giftPickMark() {
    if (this._giftPick === null || this._giftPickBusy) return;
    const open = new Set(this._openNotGiftStates().map((st) => String(st.attributes.number)));
    const numbers = Array.from(this._giftPick).filter((n) => open.has(n));
    this._giftPickBusy = true;
    try {
      for (const num of numbers) {
        if (!(await this._call("set_gift", { number: num, gift: true }))) {
          this._renderGiftHead();
          return;
        }
        if (this._giftPick) this._giftPick.delete(num);
      }
    } finally {
      this._giftPickBusy = false;
    }
    if (this._giftPick !== null) this._setGiftPick(null);
  }

  _setGiftAsk(asking) {
    this._giftAsk = asking;
    this._renderGiftHead();
    const $ = (id) => this._root.getElementById(id);
    // Asking: the focus on "Abbrechen", so Enter or a double tap never switches it on. Done:
    // back on the switch (without a head there is none to go back to).
    if (this._giftAsk) $("giftask-cancel").focus();
    else if (this._header) $("gm").focus();
  }

  // Parcels the question is about: neither delivered nor cancelled, not a gift yet, and not
  // sent by the user (set_gift with open_parcels leaves those out). Also the list of
  // "Einzeln auswählen".
  _openNotGiftStates() {
    return this._parcels().filter(
      (st) => st.state !== DONE && st.state !== CANCELLED && !isGift(st.attributes)
        && !isOutgoing(st.attributes),
    );
  }

  _openNotGift() {
    return this._openNotGiftStates().length;
  }

  // Switch, its question and the "on" sign for those who cannot switch it off.
  _renderGiftHead() {
    const $ = (id) => this._root.getElementById(id);
    const mode = giftMode(this._hass);
    // Without a head there is no switch to ask from (switch.paket_tracker_geschenkmodus).
    if (mode !== "off" || !this._header) this._giftAsk = false;
    if (mode === null || !this._header) this._giftPick = null;
    const gm = $("gm");
    const on = mode === "on";
    const hadFocus = this._root.activeElement === gm;
    gm.hidden = mode === null || (on && !this._viewer);
    gm.setAttribute("aria-checked", on ? "true" : "false");
    $("gm-icon").setAttribute("icon", on ? "mdi:gift" : "mdi:gift-outline");
    $("gm-text").hidden = !on;
    $("gm-on").hidden = !(on && !this._viewer);
    // Switched on by someone who cannot switch it off: the switch is gone, the focus goes to
    // the sign that stands in its place.
    if (hadFocus && gm.hidden && !$("gm-on").hidden) $("gm-on").focus();
    const box = $("giftask");
    const picking = this._giftPick !== null;
    box.hidden = !this._giftAsk && !picking;
    $("giftpick").hidden = !picking;
    for (const id of ["giftask-all", "giftask-new", "giftask-pick", "giftask-on", "giftask-cancel"]) {
      $(id).hidden = picking;
    }
    box.setAttribute("aria-label", picking ? "Geschenke auswählen" : `${GIFT_LABEL} einschalten`);
    if (picking) { this._renderGiftPick(); return; }
    this._giftPickSig = null;
    if (!this._giftAsk) return;
    const count = this._openNotGift();
    const lines = [];
    if (count) lines.push(`<p>${esc(giftQuestion(count))}</p>`);
    if (!this._viewer) lines.push(`<p>${esc(GIFT_NO_VIEWER)}</p>`);
    lines.push(`<p class="muted">${esc(GIFT_HINT)}</p>`);
    const text = lines.join("");
    const el = $("giftask-text");
    if (el.innerHTML !== text) el.innerHTML = text;
    $("giftask-all").hidden = !count;
    $("giftask-new").hidden = !count;
    $("giftask-pick").hidden = !count;
    $("giftask-on").hidden = !!count;
  }

  // The list of "Einzeln auswählen": the open parcels (as the question counts them) with a
  // box each. Written again only when the parcels change, so a focused box keeps the focus;
  // a parcel gone from the list (a gift now, delivered) is no longer ticked.
  _renderGiftPick() {
    const $ = (id) => this._root.getElementById(id);
    const states = this._openNotGiftStates();
    const nums = states.map((st) => String(st.attributes.number));
    for (const num of Array.from(this._giftPick)) if (!nums.includes(num)) this._giftPick.delete(num);
    const text = `<p>${esc(states.length ? GIFT_PICK_TEXT : GIFT_PICK_NONE)}</p>`;
    const el = $("giftask-text");
    if (el.innerHTML !== text) el.innerHTML = text;
    $("giftpick-mark").hidden = !states.length;
    const rows = states.map((st) => [String(st.attributes.number), st.attributes.name || String(st.attributes.number)]);
    const sig = JSON.stringify(rows);
    if (sig === this._giftPickSig) return;
    const list = $("giftpick-list");
    const active = this._root.activeElement;
    const focused = active && active.dataset && active.dataset.pick != null ? active.dataset.number : null;
    this._giftPickSig = sig;
    list.hidden = !rows.length;
    list.innerHTML = rows.map(([num, name], i) => `<label for="giftpick-${i}"><input type="checkbox" id="giftpick-${i}" data-pick="" data-number="${esc(num)}"${this._giftPick.has(num) ? " checked" : ""}><span>${esc(name)}</span>${name !== num ? ` <span class="muted">…${esc(num.slice(-4))}</span>` : ""}</label>`).join("");
    const again = focused == null ? -1 : nums.indexOf(focused);
    if (again >= 0) $(`giftpick-${again}`).focus();
  }

  // The gift box at the start of a gift's row: for a viewer a button that shows the real
  // name in this row, for everybody else only the sign.
  _giftBoxHtml(a) {
    if (!isGift(a)) return "";
    if (!this._seesGift(a)) {
      return `<span class="giftbox" role="img" aria-label="Geschenk" title="Geschenk"><ha-icon icon="mdi:gift"></ha-icon></span>`;
    }
    const shown = this._revealed.has(a.number);
    return `<button type="button" class="giftbox" data-a="gift" data-number="${esc(a.number)}" aria-pressed="${shown ? "true" : "false"}" aria-label="${GIFT_SHOW}" title="${GIFT_SHOW}"><ha-icon icon="mdi:gift"></ha-icon></button>`;
  }

  // The real name, mail title and pages of a gift, after a viewer's tap on its box.
  _giftInfoHtml(a) {
    const info = isGift(a) && this._seesGift(a) ? this._revealed.get(a.number) : null;
    if (!info) return "";
    const name = typeof info.name === "string" && info.name ? info.name : null;
    const title = typeof info.mail_title === "string" && info.mail_title && info.mail_title !== name ? info.mail_title : null;
    const more = name ? moreText(info.more_items) : "";
    const words = name || title
      ? `<span><strong>${esc(name || title)}</strong>${more ? ` ${more}` : ""}${name && title ? ` <span class="muted">· ${esc(title)}</span>` : ""}</span>`
      : `<span class="muted">Kein Name bekannt</span>`;
    const links = [[trackingUrl(info), TRACK_LINK], [orderUrl(a.number), ORDER_LINK]].map(pageLink).join("");
    return `<div class="giftinfo" role="group" aria-label="Inhalt">${words}${links}<button type="button" data-a="gift-unhide" data-number="${esc(a.number)}">Nicht mehr verbergen</button></div>`;
  }

  // The add form's „Gehört“: „Standard (…)“ and every person set up in the integration,
  // preselected with the person of the logged-in user (else „Standard“) until changed by
  // hand. Hidden while no person is set up there.
  _syncOwnerSelect() {
    if (!this._root || !this._hass) return;
    const $ = (id) => this._root.getElementById(id);
    const persons = ownerPersons(this._hass);
    const defaultOwner = defaultOwnerOf(this._hass);
    $("own-row").hidden = !persons.length;
    const user = this._hass.user && this._hass.user.id != null ? this._hass.user.id : null;
    const mine = persons.find((p) => user != null && p.user === user);
    const fallback = mine ? mine.id : OWNER_STANDARD;
    const sel = $("own");
    const current = sel.value;
    const valid = current === OWNER_STANDARD || (current === OWNER_ALL && defaultOwner !== null)
      || persons.some((p) => p.id === current);
    const value = this._ownTouched && valid ? current : fallback;
    if (value !== current) this._ownTouched = false;
    const html = addOwnerOptions(persons, value, defaultOwner);
    if (html !== this._ownHtml) {
      this._ownHtml = html;
      sel.innerHTML = html;
    }
    sel.value = value;
  }

  // „Gehört: …“ in an expanded parcel. Not without persons set up in the integration, and
  // not for a gift the user may not see (the integration refuses the change anyway).
  _ownerHtml(a) {
    const persons = ownerPersons(this._hass);
    if (!persons.length || (isGift(a) && !this._seesGift(a))) return "";
    // The default person (no owner of its own): „Standard (Name)“, the person listed apart,
    // so choosing the person stores it as the parcel's own.
    const standard = a.owner != null && a.owner_detected !== true;
    const value = standard ? OWNER_STANDARD : a.owner == null ? OWNER_ALL : String(a.owner);
    const label = standard ? `${OWNER_STANDARD_LABEL} (${personName(persons, String(a.owner))})` : null;
    return `<div class="actions owner"><label for="owner-${esc(a.number)}">${OWNER_LABEL}:</label><select id="owner-${esc(a.number)}" data-a="owner" data-number="${esc(a.number)}" aria-label="${OWNER_LABEL}">${ownerOptions(persons, value, label)}</select></div>`;
  }

  _icon(carrier) {
    const dot = DOTS[carrier];
    if (dot) {
      return `<svg viewBox="0 0 24 24" width="18" height="18" aria-label="${esc(carrier)}"><circle cx="12" cy="12" r="11" fill="${dot.color}"/><text x="12" y="${dot.y}" text-anchor="middle" font-size="${dot.size}" font-weight="700" font-family="sans-serif" fill="${dot.text || "#fff"}">${dot.letter}</text></svg>`;
    }
    const ic = CARRIER_ICONS[carrier];
    if (!ic) return `<ha-icon icon="mdi:package-variant-closed"></ha-icon>`;
    if (ic.mark) {
      // DHL: the letters of the wordmark (x 3.1-20.9, y 10.3-13.7 of the 24x24 box) in red on
      // a yellow rounded badge. The viewBox crops the box to the letters: 30x18 px.
      return `<svg class="dhl" viewBox="1.6 5.76 20.8 12.48" width="30" height="18" aria-label="${esc(carrier)}"><rect x="1.6" y="5.76" width="20.8" height="12.48" rx="2.1" fill="${ic.color}"/><path fill="${ic.mark}" d="${ic.path}"/></svg>`;
    }
    // A theme colour (UPS: the text colour, readable on light and dark) needs a style.
    const fill = ic.color.startsWith("var(") ? `style="fill:${ic.color}"` : `fill="${ic.color}"`;
    return `<svg viewBox="0 0 24 24" width="18" height="18" aria-label="${esc(carrier)}"><path ${fill} d="${ic.path}"/></svg>`;
  }

  // `s` is the parcel's state; without one (undefined) the parcel counts as not delivered.
  // With { received: false } (an order in a parcel row) no "Erhalten": the row has one for
  // the whole parcel.
  _actionsHtml(a, s, { received: withReceived = true } = {}) {
    const n = esc(a.number);
    if (!withReceived) this._receiving.delete(a.number);
    // A gift for someone who may not see it: no rename field (it could hold the real name)
    // and no delete question.
    if (isGift(a) && !this._seesGift(a)) {
      this._renaming.delete(a.number);
      this._confirming.delete(a.number);
    }
    if (this._renaming.has(a.number)) {
      return `<div class="actions">
        <input type="text" data-a="rename-input" data-number="${n}" aria-label="Neuer Name" value="${esc(this._renaming.get(a.number))}" autocomplete="off">
        <button type="button" data-a="rename-save" data-number="${n}">Speichern</button>
        <button type="button" data-a="rename-cancel" data-number="${n}">Abbrechen</button></div>`;
    }
    if (this._confirming.has(a.number)) {
      return `<div class="actions" role="group" aria-label="Löschen bestätigen">
        <button type="button" class="danger" data-a="remove-confirm" data-number="${n}">Wirklich löschen?</button>
        <button type="button" data-a="remove-cancel" data-number="${n}">Abbrechen</button></div>`;
    }
    // Delivered between the two taps: nothing is left to confirm.
    if (this._receiving.has(a.number) && !canMarkReceived(a, s)) this._receiving.delete(a.number);
    // One mis-tap would be final (nothing takes the mark back): asked twice, like deleting.
    // "Abbrechen" stands exactly where "Erhalten" was tapped (first in the row) and gets the
    // focus, so a double tap or Enter never confirms by itself.
    if (this._receiving.has(a.number)) {
      return `<div class="actions" role="group" aria-label="Erhalten bestätigen">
        <button type="button" data-a="received-cancel" data-number="${n}">Abbrechen</button>
        <button type="button" data-a="received-confirm" data-number="${n}">Wirklich erhalten?</button></div>`;
    }
    // "Geschenk": everybody may mark (set_gift), not a sent parcel, and only with an
    // integration that has the Geschenkmodus. Only a gift viewer can take the mark back, so
    // everybody else is asked twice (like "Erhalten").
    const markable = !isGift(a) && !isOutgoing(a) && giftMode(this._hass) !== null;
    if (!markable) this._giftMarking.delete(a.number);
    if (this._giftMarking.has(a.number)) {
      return `<div class="actions" role="group" aria-label="Geschenk bestätigen">
        <button type="button" data-a="gift-mark-cancel" data-number="${n}">Abbrechen</button>
        <button type="button" data-a="gift-mark-confirm" data-number="${n}">Wirklich als Geschenk verbergen?</button></div>`;
    }
    const received = withReceived && canMarkReceived(a, s)
      ? `<button type="button" data-a="received" data-number="${n}">Erhalten</button>` : "";
    // A gift is renamed or deleted only by a gift viewer (the integration refuses it anyway).
    if (isGift(a) && !this._seesGift(a)) return received ? `<div class="actions">${received}</div>` : "";
    const mark = markable
      ? `<button type="button" data-a="gift-mark" data-number="${n}" title="${GIFT_MARK_TITLE}">${GIFT_MARK}</button>` : "";
    const turn = canTurn(a)
      ? `<button type="button" data-a="direction" data-number="${n}">${isOutgoing(a) ? IN_MARK : OUT_MARK}</button>` : "";
    return `<div class="actions">${received}<button type="button" data-a="rename" data-number="${n}">Umbenennen</button>${mark}${turn}<button type="button" data-a="remove" data-number="${n}">Löschen</button></div>`;
  }

  // "Sendungsnummer: eintragen" below an order's numbers; a tap turns the line into a field
  // like "Umbenennen". A number typed in that no mail named yet (tracking_manual) gets
  // "ändern" at the end of its line instead: the field takes the place of the line, with
  // "Entfernen" as well. Not for a gift someone may not see (its row says nothing about it).
  // [more, change] for numbersHtml.
  _refHtml(a, s) {
    // (a field that is open stays open: the parcel that made the line show up may change
    // while typing)
    const open = this._refAdding.has(a.number) || this._refMerging.has(a.number);
    const typed = canChangeRef(a, s);
    if ((!typed && !canAddRef(a, s, open || this._amazonWaits()))
      || (isGift(a) && !this._seesGift(a))) {
      this._refAdding.delete(a.number);
      this._refMerging.delete(a.number);
      return ["", ""];
    }
    const n = esc(a.number);
    const line = typed ? null : ""; // (the line of the number typed in gives way to the field)
    // A parcel of that number is in the list: it becomes part of the order, asked first.
    // "Abbrechen" first and focused (like "Erhalten"): a double tap never joins them.
    if (this._refMerging.has(a.number)) {
      return [`<div class="actions" role="group" aria-label="Zusammenführen bestätigen">
        <span>Das Paket mit dieser Nummer wird mit der Bestellung zusammengeführt.</span>
        <button type="button" data-a="ref-merge-cancel" data-number="${n}">Abbrechen</button>
        <button type="button" data-a="ref-merge" data-number="${n}">Zusammenführen</button></div>`, line];
    }
    if (this._refAdding.has(a.number)) {
      return [`<div class="actions">
        <input type="text" data-a="ref-input" data-number="${n}" aria-label="Sendungsnummer des Paketdienstes" placeholder="Sendungsnummer von DHL, DPD …" value="${esc(this._refAdding.get(a.number))}" autocomplete="off" spellcheck="false">
        <button type="button" data-a="ref-save" data-number="${n}">Speichern</button>
        ${typed ? `<button type="button" data-a="ref-remove" data-number="${n}">Entfernen</button>` : ""}
        <button type="button" data-a="ref-cancel" data-number="${n}">Abbrechen</button></div>`, line];
    }
    if (typed) return ["", `<button type="button" class="add" data-a="ref" data-number="${n}">ändern</button>`];
    return [`<div>Sendungsnummer: <button type="button" class="add" data-a="ref" data-number="${n}">eintragen</button></div>`, ""];
  }

  // A carrier's parcel naming Amazon ("Amazon-Sendung (DHL)") waits alone, not delivered:
  // a box Amazon handed to a carrier whose mail found no order. Only among the parcels the
  // card shows (option `person`, hidden gifts): another person's box says nothing here.
  _amazonWaits() {
    return this._shown().some((st) => !SHOPS.includes(st.attributes.carrier)
      && !st.attributes.tracking_ref && st.state !== "delivered" && !isOutgoing(st.attributes)
      && /amazon/i.test(String(st.attributes.name || "")));
  }

  // The carrier's parcel already tracked under a number typed in, if any: one the service
  // folds in (not a shop order, not a sent parcel, none that is part of an order). A GLS
  // parcel also under the other form of its number, with or without the check digit
  // (as the integration finds it, see _gls_other_form). Only one the card shows: another
  // person's parcel or a hidden gift is not asked about (the service refuses it).
  _parcelOf(typed) {
    const number = normNumber(typed);
    const short = (n) => (/^\d{12}$/.test(n) ? n.slice(0, 11) : n);
    return this._shown().find((st) => {
      const own = normNumber(st.attributes.number);
      return (own === number || (st.attributes.carrier === "gls" && short(own) === short(number)))
        && !SHOPS.includes(st.attributes.carrier) && !isOutgoing(st.attributes)
        && !st.attributes.tracking_ref;
    });
  }

  _codeHtml(a) {
    if (a.has_delivery_code !== true || isOutgoing(a)) return "";
    const n = esc(a.number);
    const mode = this._code.get(a.number);
    if (mode === "show" && this._codes.has(a.number)) {
      return `<div class="actions code" role="group" aria-label="Zustell-Code">
        <span>Zustell-Code <strong>${esc(this._codes.get(a.number))}</strong></span>
        <button type="button" data-a="code-hide" data-number="${n}">Verbergen</button></div>`;
    }
    if (mode === "ask") {
      return `<div class="actions code" role="group" aria-label="Zustell-Code anzeigen?">
        <span>Zustell-Code anzeigen?</span>
        <button type="button" data-a="code-confirm" data-number="${n}">Anzeigen</button>
        <button type="button" data-a="code-cancel" data-number="${n}">Abbrechen</button></div>`;
    }
    return `<div class="actions code"><button type="button" data-a="code" data-number="${n}">Code anzeigen</button></div>`;
  }

  _track17Html(a, s, t17) {
    if (!canTrack17(a, s, t17)) return "";
    const n = esc(a.number);
    if (this._t17ask.has(a.number)) {
      return `<div class="actions" role="group" aria-label="17track bestätigen">
        <span>${esc(track17Question(t17.rest))}</span>
        <button type="button" data-a="t17-confirm" data-number="${n}">Fortfahren</button>
        <button type="button" data-a="t17-cancel" data-number="${n}">Abbrechen</button></div>`;
    }
    return `<div class="actions"><button type="button" data-a="t17" data-number="${n}">Details über 17track holen</button></div>`;
  }

  // "Andere (über 17track)" only while a 17track key is configured and a number is left.
  _syncOther(t17) {
    const on = canSpend17(t17);
    const sel = this._root.getElementById("car");
    const opt = sel.querySelector('option[value="other"]');
    if (on && !opt) {
      sel.insertAdjacentHTML("beforeend", '<option value="other">Andere (über 17track)</option>');
    } else if (!on && opt) {
      if (sel.value === "other") sel.value = "auto";
      opt.remove();
    }
  }

  _dismissAddAsk() {
    if (!this._addAsk) return;
    this._addAsk = false;
    this._renderAddAsk(track17State(this._hass));
  }

  _renderAddAsk(t17) {
    const box = this._root.getElementById("addask");
    if (!this._addAsk || !canSpend17(t17)) {
      this._addAsk = false;
      if (!box.hidden || this._addAskText !== null) {
        this._addAskText = null;
        box.hidden = true;
        box.innerHTML = "";
      }
      return;
    }
    const text = track17Question(t17.rest);
    // Same question as shown: keep the buttons, so the keyboard focus stays on them.
    if (!box.hidden && this._addAskText === text) return;
    this._addAskText = text;
    box.hidden = false;
    box.innerHTML = `<span>${esc(text)}</span>
      <button type="button" id="addask-yes">Fortfahren</button>
      <button type="button" id="addask-no">Abbrechen</button>`;
    // Either button removes both: put the keyboard focus back on the number field.
    const toNumber = () => this._root.getElementById("num").focus();
    box.querySelector("#addask-yes").addEventListener("click", () => { this._add(true); toNumber(); });
    box.querySelector("#addask-no").addEventListener("click", () => { this._dismissAddAsk(); toNumber(); });
  }

  // `rows`: where the focus goes once the parcel is a gift (data-number of a row's button):
  // the parcel's own row, in a parcel row first the row and its other orders.
  _wireActions(item, a, rows = [String(a.number)]) {
    const on = (act, fn) => {
      const el = item.querySelector(`[data-a="${act}"]`);
      if (el) el.addEventListener("click", fn);
    };
    const num = a.number;
    on("rename", () => { this._confirming.delete(num); this._receiving.delete(num); this._renaming.set(num, isGift(a) ? (this._revealed.get(num) || {}).name || "" : a.name || ""); this._renderList(); });
    on("rename-cancel", () => { this._renaming.delete(num); this._renderList(); });
    const save = async () => {
      const name = this._renaming.get(num);
      if (name === undefined) return;
      if (await this._call("rename_parcel", { number: num, name: name.trim() })) {
        this._renaming.delete(num);
        this._renderList();
      }
    };
    on("rename-save", save);
    const input = item.querySelector('[data-a="rename-input"]');
    if (input) {
      input.addEventListener("input", () => this._renaming.set(num, input.value));
      input.addEventListener("keydown", (e) => {
        if (e.key === "Enter") { e.preventDefault(); save(); }
        else if (e.key === "Escape") { e.preventDefault(); this._renaming.delete(num); this._renderList(); }
      });
    }
    const ref = (adding, focus) => {
      // (changing a number typed in starts from that number)
      adding ? this._refAdding.set(num, a.tracking_manual === true ? a.tracking_ref || "" : "")
        : this._refAdding.delete(num);
      this._pendingFocus = { number: num, a: focus };
      this._renderList();
    };
    on("ref", () => ref(true, "ref-input"));
    on("ref-cancel", () => ref(false, "ref"));
    // `typed` "": the number typed in is taken away again ("Entfernen").
    const sendRef = async (typed = (this._refAdding.get(num) || "").trim()) => {
      // (Enter twice in a row: the second would be refused, the order has the number then)
      if (this._refSending.has(num)) return;
      this._refSending.add(num);
      let done;
      try {
        done = await this._call("set_tracking_number", { number: num, tracking_number: typed });
      } finally {
        this._refSending.delete(num);
      }
      if (done) {
        this._refAdding.delete(num);
        this._refMerging.delete(num);
        // The field is gone (the order shows the number, or "eintragen" again): put the
        // focus on the row.
        this._pendingFocus = { number: num, a: "toggle" };
        this._renderList();
      }
    };
    on("ref-remove", () => sendRef(""));
    const saveRef = async () => {
      const typed = (this._refAdding.get(num) || "").trim();
      if (!typed) { this._setError(SERVICE_ERRORS.empty); return; }
      if (a.tracking_ref && normNumber(typed) === normNumber(a.tracking_ref)) {
        ref(false, "ref"); // (unchanged)
        return;
      }
      if (this._parcelOf(typed)) {
        this._refMerging.add(num);
        this._pendingFocus = { number: num, a: "ref-merge-cancel" };
        this._renderList();
        return;
      }
      await sendRef();
    };
    on("ref-save", saveRef);
    on("ref-merge", () => sendRef()); // (not the click event as the number)
    on("ref-merge-cancel", () => {
      this._refMerging.delete(num); // back to the field, with what was typed
      this._pendingFocus = { number: num, a: "ref-input" };
      this._renderList();
    });
    const refInput = item.querySelector('[data-a="ref-input"]');
    if (refInput) {
      refInput.addEventListener("input", () => this._refAdding.set(num, refInput.value));
      refInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") { e.preventDefault(); saveRef(); }
        else if (e.key === "Escape") { e.preventDefault(); ref(false, "ref"); }
      });
    }
    const code = (mode, focus) => {
      mode ? this._code.set(num, mode) : this._code.delete(num);
      this._pendingFocus = { number: num, a: focus };
      this._renderList();
    };
    on("code", () => code("ask", "code-confirm"));
    on("code-cancel", () => code(null, "code"));
    on("code-confirm", async () => {
      if (this._codes.has(num)) { code("show", "code-hide"); return; }
      const user = this._viewerUser;
      let answer;
      try {
        answer = await this._hass.callWS({ type: "parcel_tracker/delivery_code", number: num });
      } catch (e) {
        if (this._viewerUser !== user) return;
        this._setError(errorText(e));
        code(null, "code");
        return;
      }
      // Another user took over the card meanwhile: the answer is not theirs.
      if (this._viewerUser !== user) return;
      const value = answer && answer.code;
      if (typeof value !== "string" || value === "") {
        this._setError(CODE_NONE);
        code(null, "code");
        return;
      }
      this._codes.set(num, value);
      this._setError("");
      code("show", "code-hide");
    });
    on("code-hide", () => code(null, "code"));
    const ask17 = (asking, focus) => {
      asking ? this._t17ask.add(num) : this._t17ask.delete(num);
      this._pendingFocus = { number: num, a: focus };
      this._renderList();
    };
    on("t17", () => ask17(true, "t17-confirm"));
    on("t17-cancel", () => ask17(false, "t17"));
    on("t17-confirm", async () => {
      if (await this._call("track_17track", { number: num })) {
        this._t17ask.delete(num);
        // The confirm button is gone now: put the focus on the parcel's row.
        this._pendingFocus = { number: num, a: "toggle" };
        this._renderList();
      }
    });
    const askReceived = (asking, focus) => {
      asking ? this._receiving.add(num) : this._receiving.delete(num);
      this._pendingFocus = { number: num, a: focus };
      this._renderList();
    };
    on("received", () => { this._renaming.delete(num); this._confirming.delete(num); askReceived(true, "received-cancel"); });
    on("received-cancel", () => askReceived(false, "received"));
    on("received-confirm", async () => {
      if (await this._call("mark_delivered", { number: num })) {
        // The buttons are gone now: put the focus on the parcel's row.
        askReceived(false, "toggle");
      }
    });
    // One tap, nothing to confirm: the other button takes it back. Nothing is told by it.
    on("direction", async () => {
      this._renaming.delete(num); this._confirming.delete(num);
      this._receiving.delete(num); this._giftMarking.delete(num);
      if (await this._call("set_outgoing", { number: num, outgoing: !isOutgoing(a) })) {
        this._pendingFocus = { number: num, a: "direction" };
        this._renderList();
      }
    });
    on("gift", async () => {
      if (this._revealed.has(num)) {
        this._revealed.delete(num);
        this._renaming.delete(num); // the field may hold the real name
        this._pendingFocus = { number: num, a: "gift" };
        this._renderList();
        return;
      }
      const user = this._viewerUser;
      try {
        const info = await this._hass.callWS({ type: "parcel_tracker/gift_name", number: num });
        if (this._viewerUser !== user) return;
        this._revealed.set(num, info || {});
        this._setError("");
      } catch (e) {
        this._setError(giftErrorText(e));
        const code = e && (e.code || (e.error && e.error.code));
        if (code === "not_allowed" && this._viewerUser === user) this._dropViewer();
      }
      this._pendingFocus = { number: num, a: "gift" };
      this._renderList();
    });
    // Marked: every question and the rename field of the parcel are gone, its row closes (a
    // gift for someone who may not see it must not stay open with its name), the focus goes
    // to the row (see _giftFocus).
    const mark = async () => {
      if (!(await this._call("set_gift", { number: num, gift: true }))) return;
      for (const kept of [this._giftMarking, this._renaming, this._confirming, this._receiving,
        this._code, this._t17ask, this._open]) kept.delete(num);
      this._giftFocus = { number: String(num), toggles: rows };
      this._renderList();
    };
    const askMark = (asking, focus) => {
      asking ? this._giftMarking.add(num) : this._giftMarking.delete(num);
      this._pendingFocus = { number: num, a: focus };
      this._renderList();
    };
    on("gift-mark", () => {
      this._renaming.delete(num); this._confirming.delete(num); this._receiving.delete(num);
      if (this._viewer === true) return mark();
      askMark(true, "gift-mark-cancel");
      return undefined;
    });
    on("gift-mark-cancel", () => askMark(false, "gift-mark"));
    on("gift-mark-confirm", mark);
    on("gift-unhide", async () => {
      if (await this._call("set_gift", { number: num, gift: false })) {
        this._revealed.delete(num);
        this._pendingFocus = { number: num, a: "toggle" };
        this._renderList();
      }
    });
    const owner = item.querySelector('[data-a="owner"]');
    if (owner) {
      owner.addEventListener("change", async () => {
        // „Standard (…)“ is only there while it is the state: nothing to store.
        if (owner.value === OWNER_STANDARD) return;
        // Done: the parcel's sensor brings the new owner. Refused: back to the one it has.
        if (await this._call("set_owner", { number: num, person: owner.value })) return;
        this._pendingFocus = { number: num, a: "owner" };
        this._renderList();
      });
    }
    on("remove", () => { this._renaming.delete(num); this._receiving.delete(num); this._giftMarking.delete(num); this._confirming.add(num); this._renderList(); });
    on("remove-cancel", () => { this._confirming.delete(num); this._renderList(); });
    on("remove-confirm", async () => {
      if (await this._call("remove_parcel", { number: num })) {
        this._confirming.delete(num);
        this._receiving.delete(num);
        this._open.delete(num);
        this._code.delete(num);
        this._codes.delete(num);
        this._renderList();
      }
    });
  }

  _receiptHtml(members, state) {
    if (state !== DONE || members.some((m) => isOutgoing(m) || m.assumed_delivered
      || typeof m.receipt_confirmed !== "boolean")) return "";
    const checked = members.every((m) => m.receipt_confirmed);
    const label = checked ? "Erhalten – Bestätigung zurücknehmen" : "Empfang bestätigen";
    return `<button type="button" class="receipt" aria-pressed="${checked}" aria-label="${label}" title="${label}">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        ${checked ? '<circle cx="12" cy="12" r="10" stroke-width="1.5"/>' : ""}
        <path d="M6.5 12.5l3.5 3.5 7.5-8"/></svg></button>`;
  }

  _wireReceipt(item, members) {
    const button = item.querySelector(".receipt");
    if (!button) return;
    button.addEventListener("click", async () => {
      const confirmed = !members.every((m) => m.receipt_confirmed);
      button.disabled = true;
      try {
        for (const m of members) {
          if (m.receipt_confirmed !== confirmed &&
              !(await this._call("confirm_parcel", { number: m.number, confirmed }))) break;
        }
      } finally {
        button.disabled = false;
      }
    });
  }

  // One parcel's row: the head (name, day), the line below and, opened, its details.
  _parcelItem(st, t17, today) {
    const a = st.attributes;
    const s = st.state;
    const label = stateLabel(st);
    const item = document.createElement("div");
    item.className = "item" + (isClosed(s) ? " done" : "");
    const bar = a.progress
      ? `<div class="bar">${Array.from({ length: STEPS }, (_, i) => `<i class="${i < a.progress ? "on" : ""}"></i>`).join("")}</div>`
      : "";
    const right = s === PICKUP
      ? `<span class="pickup">Abholbereit</span>`
      : `<span class="eta ${sureToday(today, a.number) ? "today" : ""}">${esc(etaText(s, a))}</span>`;
    const sub = subText(label, a, s);
    const staleMsg = staleLine(a, s);
    const stale = staleMsg ? `<div class="stale">${esc(staleMsg)}</div>` : "";
    const open = this._open.has(a.number);
    const noteMsg = open ? keyNote(a, s) : null;
    const note = noteMsg ? `<div class="detail note">${esc(noteMsg)}</div>` : "";
    // One block per event: a long text wraps indented, so each event's start stands out.
    const events = (a.events || []).map((e) => `<div class="ev">${fmtDateTime(e.timestamp)} · ${esc(e.text)}${e.location ? " · " + esc(e.location) : ""}</div>`).join("");
    // Not a gift any more (made visible elsewhere): nothing left to reveal.
    if (!isGift(a)) this._revealed.delete(a.number);
    // No code any more (used, expired, option off): the one fetched is forgotten.
    if (a.has_delivery_code !== true) { this._codes.delete(a.number); this._code.delete(a.number); }
    const toggle = `<button type="button" class="row-toggle" aria-expanded="${open ? "true" : "false"}" data-number="${esc(a.number)}" data-a="toggle">
        <span class="top"><span class="name">${this._icon(a.carrier)}${nameHtml(a.name || a.number, a.name ? a.more_items : 0)}</span>${right}<span class="chev" aria-hidden="true"></span></span>
      </button>`;
    const receipt = this._receiptHtml([a], s);
    // The gift box stands beside the row's button, not in it (no button in a button).
    item.innerHTML = `
      ${isGift(a) || receipt ? `<div class="gline">${isGift(a) ? this._giftBoxHtml(a) : ""}${toggle}${receipt}</div>` : toggle}
      <div class="sub">${sub}${outgoingBadge(a)}${customsBadge(a)}</div>${this._giftInfoHtml(a)}${bar}${stale}
      ${open ? `<div class="detail">${events || "Noch keine Ereignisse"}</div>${customsDetail(a)}${numbersHtml(a, ...this._refHtml(a, s))}${note}${this._ownerHtml(a)}${this._codeHtml(a)}${this._track17Html(a, s, t17)}${this._actionsHtml(a, s)}` : ""}`;
    item.querySelector(".row-toggle").addEventListener("click", () => {
      if (open) {
        this._open.delete(a.number);
        this._code.delete(a.number); // hide the code again on collapse
        this._t17ask.delete(a.number);
        this._receiving.delete(a.number); // a question left open is not asked again later
        this._giftMarking.delete(a.number);
      } else {
        this._open.add(a.number);
      }
      this._renderList();
    });
    if (receipt) this._wireReceipt(item, [a]);
    this._wireActions(item, a);
    return item;
  }

  // Shop orders in one parcel (groupRows): one row "<Shop> · N Bestellungen". The first
  // order stands for the parcel (day, state, events, bar); opened, the parcel's events and
  // tracking number come once, then each order with its name, order number, person and its
  // own "Umbenennen" and "Löschen". "Erhalten" marks every order of the parcel.
  _boxItem(row, t17, today) {
    const key = row.key;
    const lead = row.states[0];
    const a = lead.attributes;
    const s = lead.state;
    const members = row.states.map((st) => st.attributes);
    const item = document.createElement("div");
    item.className = "item box" + (isClosed(s) ? " done" : "");
    const bar = a.progress
      ? `<div class="bar">${Array.from({ length: STEPS }, (_, i) => `<i class="${i < a.progress ? "on" : ""}"></i>`).join("")}</div>`
      : "";
    const right = s === PICKUP
      ? `<span class="pickup">Abholbereit</span>`
      : `<span class="eta ${members.some((m) => sureToday(today, m.number)) ? "today" : ""}">${esc(etaText(s, a))}</span>`;
    const staleMsg = staleLine(a, s);
    const stale = staleMsg ? `<div class="stale">${esc(staleMsg)}</div>` : "";
    const open = this._open.has(key);
    for (const m of members) {
      this._revealed.delete(m.number); // never a gift in a parcel row
      if (m.has_delivery_code !== true) { this._codes.delete(m.number); this._code.delete(m.number); }
    }
    const name = `${carrierLabel(a.carrier)} · ${members.length} Bestellungen`;
    let detail = "";
    if (open) {
      const noteMsg = keyNote(a, s);
      const events = (a.events || []).map((e) => `<div class="ev">${fmtDateTime(e.timestamp)} · ${esc(e.text)}${e.location ? " · " + esc(e.location) : ""}</div>`).join("");
      const ref = `<div class="detail ids"><div>Sendungsnummer: <span class="num">${esc(a.tracking_ref)}</span>${pageLink([trackingUrl(a), TRACK_LINK])}</div></div>`;
      const orders = members.map((m) => `<div class="member">
          <div class="mname">${nameHtml(m.name || m.number, m.name ? m.more_items : 0)}</div>
          <div class="detail ids"><div>Bestellnummer: <span class="num">${esc(orderNumber(m.number) || m.number)}</span>${pageLink([orderUrl(m.number), ORDER_LINK])}</div></div>
          ${this._ownerHtml(m)}${this._codeHtml(m)}${this._actionsHtml(m, s, { received: false })}</div>`).join("");
      // 17track once for the parcel (by its first order): one number, not one per order.
      const t17Html = this._track17Html(a, s, t17);
      detail = `<div class="detail">${events || "Noch keine Ereignisse"}</div>${customsDetail(a)}${ref}${noteMsg ? `<div class="detail note">${esc(noteMsg)}</div>` : ""}${t17Html ? `<div class="boxt17">${t17Html}</div>` : ""}${orders}${this._boxReceivedHtml(key, members, s)}`;
    } else {
      this._receiving.delete(key);
    }
    const receipt = this._receiptHtml(members, s);
    item.innerHTML = `
      ${receipt ? '<div class="gline">' : ""}
      <button type="button" class="row-toggle" aria-expanded="${open ? "true" : "false"}" data-number="${esc(key)}" data-a="toggle">
        <span class="top"><span class="name">${this._icon(a.carrier)}<span>${esc(name)}</span></span>${right}<span class="chev" aria-hidden="true"></span></span>
      </button>
      ${receipt ? receipt + "</div>" : ""}
      <div class="sub">${subText(stateLabel(lead), a, s)}${outgoingBadge(a)}${customsBadge(a)}</div>${bar}${stale}
      ${detail}`;
    if (receipt) this._wireReceipt(item, members);
    this._wireBox(item, row, open);
    return item;
  }

  // The parcel row's "Erhalten", asked twice like a single parcel's. Gone once no order of
  // the parcel can be marked any more.
  _boxReceivedHtml(key, members, s) {
    if (!members.some((m) => canMarkReceived(m, s))) {
      this._receiving.delete(key);
      return "";
    }
    const n = esc(key);
    if (this._receiving.has(key)) {
      return `<div class="actions" role="group" aria-label="Erhalten bestätigen">
        <button type="button" data-a="received-cancel" data-number="${n}">Abbrechen</button>
        <button type="button" data-a="received-confirm" data-number="${n}">Wirklich erhalten?</button></div>`;
    }
    return `<div class="actions"><button type="button" data-a="received" data-number="${n}">Erhalten</button></div>`;
  }

  _wireBox(item, row, open) {
    const key = row.key;
    const s = row.states[0].state;
    const members = row.states.map((st) => st.attributes);
    item.querySelector(".row-toggle").addEventListener("click", () => {
      if (open) {
        this._open.delete(key);
        this._receiving.delete(key);
        for (const m of members) {
          this._code.delete(m.number);
          this._t17ask.delete(m.number);
          this._giftMarking.delete(m.number);
        }
      } else {
        this._open.add(key);
      }
      this._renderList();
    });
    if (!open) return;
    const on = (act, fn) => {
      const el = item.querySelector(`[data-a="${act}"]`);
      if (el) el.addEventListener("click", fn);
    };
    const ask = (asking, focus) => {
      asking ? this._receiving.add(key) : this._receiving.delete(key);
      this._pendingFocus = { number: key, a: focus };
      this._renderList();
    };
    on("received", () => {
      for (const m of members) { this._renaming.delete(m.number); this._confirming.delete(m.number); }
      ask(true, "received-cancel");
    });
    on("received-cancel", () => ask(false, "received"));
    on("received-confirm", async () => {
      // Once at a time: each marked order leaves the row and redraws it, with the question
      // still there for the others. A second tap meanwhile would mark them twice.
      this._boxBusy ||= new Set();
      if (this._boxBusy.has(key)) return;
      this._boxBusy.add(key);
      try {
        // One after the other; a refused one stops (its error is shown), the question stays.
        for (const m of members) {
          if (canMarkReceived(m, s) && !(await this._call("mark_delivered", { number: m.number }))) return;
        }
        ask(false, "toggle");
      } finally {
        this._boxBusy.delete(key);
      }
    });
    // The parcel's 17track button (its first order's), then each order's own buttons
    // (rename, delete, person, code).
    const t17 = item.querySelector(".boxt17");
    if (t17) this._wireActions(t17, members[0]);
    const blocks = item.querySelectorAll(".member");
    // Marking one order as a gift takes it out of the row (a gift never joins one): the
    // focus stays on the row, or on the order left alone in a row of its own.
    const rows = [key, ...members.map((m) => String(m.number))];
    members.forEach((m, i) => {
      if (blocks[i]) this._wireActions(blocks[i], m, rows.filter((r) => r !== String(m.number)).concat(String(m.number)));
    });
  }

  _renderList() {
    const list = this._root.getElementById("list");
    const focused = this._root.activeElement;
    const focusKey = this._pendingFocus || (
      focused && list.contains(focused) && focused.dataset && focused.dataset.number != null
        ? { number: focused.dataset.number, a: focused.dataset.a,
            selStart: focused.selectionStart, selEnd: focused.selectionEnd }
        : null);
    this._pendingFocus = null;
    const t17 = track17State(this._hass);
    this._syncOther(t17);
    this._renderAddAsk(t17);
    this._syncOwnerSelect();
    const parcels = this._shown();
    const today = this._hass.states[TODAY_ENTITY];
    const badges = todayBadges(today, this._keep());
    const badgesEl = this._root.getElementById("today");
    badgesEl.innerHTML = badgesHtml(badges);
    // No badge: no empty box in the head either.
    badgesEl.hidden = !badges.length;
    this._root.getElementById("reload").hidden = !needsReload(today);
    this._renderGiftHead();
    list.innerHTML = "";
    for (const row of groupRows(parcels)) {
      list.appendChild(row.states.length > 1
        ? this._boxItem(row, t17, today) : this._parcelItem(row.states[0], t17, today));
    }
    if (!parcels.length) {
      const filter = resolveFilter(this._filter, this._hass);
      const empty = filter && filter.person != null
        ? `Keine Pakete für ${esc(personName(personsOf(this._hass), filter.person))}.`
        : emptyText(this._mode, this._header);
      list.innerHTML = `<div class="sub">${empty}</div>`;
    }
    if (focusKey) {
      for (const el of list.querySelectorAll("[data-a]")) {
        if (el.dataset.number === focusKey.number && el.dataset.a === focusKey.a) {
          el.focus();
          if (focusKey.selStart != null && el.setSelectionRange) {
            try { el.setSelectionRange(focusKey.selStart, focusKey.selEnd); } catch (_) { /* not a text input */ }
          }
          break;
        }
      }
    }
    this._focusMarkedGift(list);
    this._lastSig = this._signature();
  }

  // After "Geschenk": the focus on the first row of _giftFocus there is, again with each
  // render until the parcel's sensor says it is a gift (rows are regrouped then). Not when
  // the user went elsewhere in the meantime.
  _focusMarkedGift(list) {
    const gf = this._giftFocus;
    if (!gf) return;
    const st = this._parcels().find((x) => String(x.attributes.number) === gf.number);
    if (!st || isGift(st.attributes)) this._giftFocus = null;
    const active = this._root.activeElement;
    if (active && !list.contains(active)) { this._giftFocus = null; return; }
    const toggles = Array.from(list.querySelectorAll('[data-a="toggle"]'));
    for (const want of gf.toggles) {
      const el = toggles.find((t) => t.dataset.number === want);
      if (el) { if (active !== el) el.focus(); return; }
    }
    // A gift the option `gifts` leaves out: no row any more, the focus goes to the head.
    if (!this._giftFocus) this._focusGiftSwitch();
  }

  static getStubConfig() { return {}; }
}

if (!customElements.get("parcel-tracker-card")) {
  customElements.define("parcel-tracker-card", ParcelTrackerCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "parcel-tracker-card", name: "Paket Tracker", description: "Pakete verfolgen und eintragen" });
}
