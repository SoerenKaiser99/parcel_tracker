# Was brauche ich für welchen Dienst?

Die kurze Antwort: DPD, GLS und Hermes funktionieren sofort. DHL und UPS brauchen für den Live-Status eigene Zugangsdaten, kommen aber auch ohne sie aus Mails. Amazon, eBay, AliExpress und Eventim-Tickets kommen nur aus Mails.

| Dienst | Live-Status direkt | Aus Mails (Mail-Import) | Voraussetzung |
|---|---|---|---|
| DHL | nur mit DHL-API-Key | ja, aus den DHL-Mails | kostenloser [DHL-API-Key](#dhl-api-key-anlegen); ohne Key kommt der Status nur aus den DHL-Mails |
| DPD | ja, ohne Key (nur Status, kein Ort) | optional: eine DPD-Mail legt das Paket an, den Status liefert die Abfrage | keine |
| GLS | ja, ohne Key (mit PLZ auch der Verlauf) | ja, aus den GLS-Mails | keine; die PLZ für den Verlauf |
| Hermes | ja, ohne Key | ja, aus den Hermes-Mails (sie nennen den Liefertag) | keine |
| Hermes Einrichtungs Service | ja, ohne Key (Sendungsverfolgung von myhes.de) | ja, aus der Mail „Auftragseingang“ (sie legt das Paket an) | keine |
| UPS | nur mit eigenem UPS-Entwicklerzugang | ja, aus den UPS-Mails | ohne Zugang nur aus den UPS-Mails; für den Live-Status [Client-ID und Secret](#ups) |
| Amazon | nein (keine Anmeldung bei Amazon) | ja, nur aus Mails | [E-Mail-Import](mail-import.md) |
| eBay | nein | ja, nur aus Mails | [E-Mail-Import](mail-import.md) |
| AliExpress | nein (über die Sendungsnummer des Paketdienstes, sobald eine Mail sie nennt) | ja, nur aus Mails | [E-Mail-Import](mail-import.md) |
| Eventim | nein (die Tickets kommen als Brief, ohne Sendungsnummer) | ja, nur aus Mails; nur Bestellungen mit Postversand | [E-Mail-Import](mail-import.md) |
| andere Paketdienste | über „Andere (über 17track)“ | nein | eigener [17track-Key](#17track-optional), 200 Nummern einmalig |

„Aus Mails“ setzt den [E-Mail-Import](mail-import.md) mit einem eigenen Paket-Postfach voraus.

**Briefe?** Der Paket Tracker verfolgt nur Pakete. Für die Briefankündigung der Deutschen Post (über WEB.DE oder GMX) gibt es eine eigene Integration: [briefankuendigung](https://github.com/fumagallis4ever/briefankuendigung). Sie ist ein fremdes Projekt, das wir nicht prüfen; Hinweis aus dem Forum, danke an mondface.

!!! warning "DHL oder UPS ohne Zugangsdaten und ohne Mail-Import"
    Ein von Hand eingetragenes DHL-Paket bleibt dann ohne Status. Die Karte zeigt „Kein Live-Status“ und sagt das gleich beim Hinzufügen. Für UPS ohne Zugangsdaten gilt dasselbe.

## DHL

Abgefragt wird über die offizielle API „Shipment Tracking – Unified“. Die Schnittstelle kennt alle DHL-Sendungen: DHL Paket in Deutschland, aber auch Express und eCommerce. Mit Key und hinterlegter PLZ liefert DHL zusätzliche Details, z. B. den Standort. Die Integration fragt DHL selbst ab. Meldungen, die DHL von sich aus schickt, müsste laut DHL jeder Nutzer selbst bei DHL beantragen. Deshalb bleibt es beim Abfragen.

**Der Key ist optional – nicht darauf versteifen.** DHL prüft jeden Antrag selbst. Ohne passende Angaben wird er manchmal abgelehnt. Wer keinen Key bekommt, verliert wenig: siehe [Kein Key? Dann die DHL-Mails](#kein-key-dann-die-dhl-mails).

### Neue Keys: Stand Dezember 2026

DHL vergibt derzeit kaum neue Keys. Nutzer haben im Dezember 2026 gemeldet ([Issue #108](https://github.com/SoerenKaiser99/parcel_tracker/issues/108)):

- Der DHL-Support lehnt neue Anträge ab, wegen des hohen Anfragevolumens und wegen Missbrauchs der Schnittstelle. Wer einen geschäftlichen Grund hat, soll im Help Center des Entwicklerportals ein Ticket stellen.
- Bei manchen zeigt die Auswahl die API „Shipment Tracking – Unified“ nicht mehr an.
- developer.dhl.com antwortete zeitweise mit „403 Forbidden“.

Die Integration fragt DHL weiter über „Shipment Tracking – Unified“ ab. Dass DHL diese Schnittstelle abschaltet, ist uns nicht bekannt. Eine andere API (z. B. „Parcel DE …“) bringt nichts, die Integration kann sie nicht nutzen.

Ohne neuen Key kommt der Status aus den DHL-Mails: [Kein Key? Dann die DHL-Mails](#kein-key-dann-die-dhl-mails). Pakete ohne passende Mail kannst du zusätzlich über 17track holen: [17track](#17track-optional).

### DHL-API-Key anlegen

1. Auf [developer.dhl.com](https://developer.dhl.com) ein Konto anlegen oder anmelden – am besten mit einer E-Mail-Adresse unter eigener Domain (siehe unten).
2. Zu **Meine Apps** wechseln und eine neue App anlegen.
3. Das Feld **Firma / Company** ausfüllen. Es ist ein **Pflichtfeld**: Bleibt es leer, lehnt DHL den Key ab. Trag auch als Privatperson etwas ein, das zur E-Mail-Adresse des Kontos passt, z. B. die eigene Domain.
4. Als API **„Shipment Tracking – Unified“** auswählen (nicht „Parcel DE …“).
5. Als Environment **„Production (Europe)“** wählen.
6. Du brauchst nur den **API Key**, das Secret nicht.
7. Die Freischaltung dauert bis zu 24 Stunden.

Den Key trägst du bei der Einrichtung ein oder später unter **Einstellungen → Geräte & Dienste → Paket Tracker → Konfigurieren**. Willst du ihn wieder löschen, setz dort das Häkchen **DHL-API-Key entfernen** und speichere; ein leeres Key-Feld allein behält den Key. Das Häkchen gewinnt, auch wenn im Feld ein neuer Key steht.

!!! tip "Wichtig beim Antrag"
    Gib als Zweck an, dass du deine eigenen Sendungen verfolgen möchtest – am besten wörtlich **„I want to track my own shipments“**. Laut einem Hinweis aus dem DHL-API-Team bekommt grundsätzlich jeder Zugriff, der seine eigenen Sendungen verfolgen will. Dafür ist die Tracking-API gedacht.

### Welche E-Mail-Adresse?

Laut DHL werden die Anträge von Hand geprüft, weil Bots die Schnittstelle missbrauchen.

- Am zuverlässigsten klappt es bisher mit einer Adresse unter eigener Domain, die zum angegebenen Firmennamen passt.
- Freemail-Adressen wie Gmail, Outlook, GMX oder web.de sperrt DHL laut DHL nicht grundsätzlich. Weil sie aber oft missbraucht werden, prüft DHL sie strenger.
- Wegwerf-Adressen (Adressen für den einmaligen Gebrauch) lehnt DHL ab. Nimm eine Adresse, die du dauerhaft nutzt.
- Eine Garantie gibt es bei Freemail-Adressen nicht.

Klappt es nicht: Der Key ist kein Muss, die DHL-Mails reichen.

### Key abgelehnt?

DHL nennt in der Ablehnungsmail als Bedingung einen gültigen Firmennamen **und eine dazu passende Domain-E-Mail-Adresse**. Es reicht also nicht, nur das Feld **Firma / Company** auszufüllen: Das DHL-Konto selbst sollte auf eine Adresse unter eigener Domain laufen (eigene Domain oder Arbeitsadresse), und der Firmenname sollte dazu passen. Ohne eigene Domain helfen die Hinweise unter [Welche E-Mail-Adresse?](#welche-e-mail-adresse). Danach beantragst du den Key erneut.

### Zeitfenster

Liefertag und Zeitfenster zeigt die Integration, wenn DHL eines nennt. DHL berechnet beides laufend neu. Ein Zeitfenster kann deshalb im Lauf des Tages erscheinen und wieder verschwinden. Nimmt DHL die Angabe zwischendurch zurück, bleibt die zuletzt genannte stehen, solange das Paket unterwegs und der Tag nicht vorbei ist.

### Kein Key? Dann die DHL-Mails

Ohne DHL-Key läuft die Integration trotzdem: DPD, GLS und Hermes brauchen keine Zugangsdaten, DHL-Pakete kommen aus den DHL-Mails, und „Details über 17track holen“ liefert Status und Verlauf über [17track](#17track-optional).

So kommen DHL-Pakete ohne Key von selbst in die Übersicht:

1. Im (kostenlosen) DHL-Kundenkonto die E-Mail-Benachrichtigungen zu Sendungen einschalten.
2. Die DHL-Absender `noreply@dhl.de`, `paketankuendigung@dhl.de`, `zustellung@dhl.de`, `sendungsupdate@dhl.de` und `abholung@dhl.de` (oder gleich die ganze Domain `dhl.de`) in die Filterregel zum Paket-Postfach aufnehmen. Kommen Sendungen aus den Niederlanden, kommt `noreply@dhlecommerce.nl` (DHL eCommerce) dazu. Siehe [E-Mail-Import](mail-import.md#filterregel-anlegen).
3. Fertig: Die Integration legt die Pakete aus den Mails an und führt den Status mit – samt Liefertag, wenn die Mail ihn nennt. Mit Key kämen nur Ort und Verlauf dazu.

Den Status liest der Import nur aus dem Betreff der DHL-Mail:

| Betreff enthält | Status |
|---|---|
| „ist unterwegs“ | „Unterwegs“, samt Liefertag, wenn die Mail ihn nennt |
| „kommt morgen“ | „Unterwegs“ mit dem Tag nach der Mail |
| „kommt heute“, „wird heute zugestellt“, „kommt früher als geplant“ | „In Zustellung“ für den Tag der Mail, mit dem Zeitfenster, wenn die Mail eines nennt |
| „wird gleich zugestellt“ | „In Zustellung“ für den Tag der Mail, mit der eigenen Zeile „Wird gleich zugestellt“ im Verlauf und dem Zeitfenster aus der Mail („innerhalb der nächsten 15 Minuten“: ab der Uhrzeit der Mail). Das Fenster gilt, bis es abgelaufen ist, auch gegen die DHL-Abfrage. Dazu die Benachrichtigung [„Kommt gleich“](benachrichtigungen.md#ereignisse) |
| „wurde zugestellt“, auch „wurde an den gewünschten Ablageort zugestellt“, „liegt im Briefkasten“, „liegt nebenan“ | „Zugestellt“ |
| „Liegt zur Abholung bereit“, „liegt seit … Tagen in der Filiale“, „wurde an Packstation … / in die Filiale … zugestellt“ | „Abholbereit“, mit Filiale bzw. Packstation und Straße als Abholort, wenn die Mail sie nennt |
| „wurde leider auf dem Transportweg beschädigt“ | „Unterwegs“, mit der eigenen Zeile „Verpackung beschädigt“ im Verlauf |
| jede andere Mail, deren Betreff von einer „Sendung“ spricht (Zustellfoto, gescheiterter Zustellversuch, Neuigkeiten) | nur „Unterwegs“ ohne Tag; nie einen Status zurück |
| Umfrage (Betreff mit Fragezeichen) oder Betreff ohne „Sendung“ | legt das Paket nur an |

Abholcodes liest der Import nie. Steht im Textteil der Mail keine Sendungsnummer (er ist leer oder nennt sie nur in einem Link), liest der Import den HTML-Teil.

Mails von DHL Express („DHL On Demand Delivery“, `noreply.odd@dhl.com`) setzen „Unterwegs“, „In Zustellung“ für den Tag der Mail und „Zugestellt“ mit der Uhrzeit aus dem Satz im Text.

Ein DHL-Paket, zu dem es weder eine Mail noch 17track-Daten gibt, zeigt ohne Key auf der Karte „Kein Live-Status“ statt eines Termins. Aufgeklappt steht dort „Kein Live-Status: DHL-API-Key fehlt (unter „Konfigurieren“ eintragen).“ Die Integration kann eine solche Nummer nicht prüfen: Ob sie stimmt, vertippt oder längst zugestellt ist, erfährt sie ohne Key nicht. Erst mit Key meldet DHL bei einer unbekannten Nummer „Noch keine Daten vom Carrier“.

??? note "Warum es keinen anderen Weg gibt"
    - **Nutzungsbedingungen:** DHL erlaubt automatische Abfragen nur über die offizielle Schnittstelle. Die Sendungsverfolgung der Webseite ist laut DHL ausdrücklich nur für Menschen gedacht. Automatisches Auslesen ist untersagt und wird technisch geblockt. Das umgeht diese Integration nicht.
    - **Kein Login mit dem DHL-Kundenkonto:** Dafür gibt es keine offizielle Schnittstelle. Eine Integration müsste sich als DHL-App ausgeben, würde bei jeder Änderung von DHL ausfallen, und in Home Assistant läge ein Zugang zum ganzen Konto (Adresse, Packstation, Sendungen). Das ist bewusst nicht eingebaut.

## DPD

- Abgefragt wird die öffentliche DPD-Sendungsverfolgung, nur mit der Sendungsnummer. Zugangsdaten brauchst du nicht.
- DPD liefert den Status und die fünf Meilenstein-Termine, aber keinen Standort und kein Zeitfenster. Mit Land Österreich kommen Verlauf und Depot von mydpd.at, dazu ein Zustellzeitfenster, falls mydpd.at eines nennt (siehe [Österreich und Schweiz](#osterreich-und-schweiz)).
- Die detailliertere DPD-Seite braucht eine Postleitzahl und ist durch ein Captcha geschützt. Deshalb nutzt die Integration sie nicht.
- Mails von DPD sind optional: Eine DPD-Mail legt das Paket an, den Status liefert die Abfrage. Die Ankündigung „Bald ist Ihr DPD Paket da“ nennt dazu den Versender und eine Lieferschätzung. Die Mails danach setzen den Status selbst: „Zwischen … und … Uhr kommt Ihr DPD Paket“ („In Zustellung“ mit Zeitfenster; das Fenster bleibt bis zum Ende dieses Tages, solange die Abfrage denselben Tag nennt), „Ihr Paket ist da!“ („Zugestellt“) und „Im Pickup Paketshop wartet Ihr DPD Paket auf Sie“ („Abholbereit“).

## GLS

GLS-Pakete fragt die Integration über die offene Sendungsverfolgung von gls-group.com ab – ohne Zugangsdaten und ohne Anmeldung.

**Nummern:**

- **11 Ziffern** erkennt „Automatisch“ als GLS.
- **12 Ziffern** (so steht die Nummer in den GLS-Mails und im Link zur Sendungsverfolgung) funktionieren mit der Carrier-Wahl „GLS“ und beim Import der GLS-Mails. Die letzte Ziffer ist eine Prüfziffer, GLS wird mit den ersten 11 Ziffern gefragt.
- **12 Ziffern mit „Automatisch“:** So sehen auch DHL-Nummern und eBay-Artikelnummern aus. Die Integration fragt die Nummer einmal mit allen 12 Ziffern bei GLS an; GLS findet ein Paket nur mit der richtigen Prüfziffer. Bei einem Treffer wird sie ein GLS-Paket. Mit DHL-Key wird zuerst DHL gefragt und GLS nur, wenn DHL die Nummer nicht kennt. Kennt GLS die Nummer nicht, bleibt alles wie zuvor, und GLS wird für dieses Paket nicht noch einmal gefragt. Ist GLS nicht erreichbar, gibt es höchstens drei Versuche.
- **Achtstellige Track-IDs** aus Buchstaben und Ziffern trägst du mit der Carrier-Wahl „GLS“ ein.

**PLZ:** Ist in den Einstellungen eine PLZ hinterlegt, schickt die Integration sie mit, und GLS liefert zusätzlich den Verlauf (bis zu 20 Ereignisse). Ohne PLZ – oder wenn die PLZ nicht zur Sendung passt – gibt es nur den Status.

**Liefertag:** Nennt die Abfrage keinen eindeutigen Tag, bleiben Liefertag und Zeitfenster aus der GLS-Mail erhalten.

**Abfragen:** höchstens alle 30 Minuten, nachts (22–6 Uhr) stündlich, nach der Zustellung nie mehr.

!!! warning "Kein offizieller Zugang"
    Die offene Abfrage ist keine dokumentierte API. GLS kann sie jederzeit ändern oder schließen. Nach 24 Stunden ohne Antwort erscheint ein Hinweis unter **Einstellungen → Reparaturen**. GLS-Pakete kommen dann weiter aus den GLS-Mails, und „Details über 17track holen“ ergänzt Status und Verlauf über 17track.

## Hermes

- Abgefragt wird die öffentliche Hermes-Sendungsverfolgung, nur mit der Sendungsnummer (`H…` mit 19 Ziffern oder 14 Ziffern). Zugangsdaten und PLZ brauchst du nicht.
- Hermes liefert Status und Verlauf, aber keinen Liefertag. Den übernimmt die Integration aus den Hermes-Mails.
- Schafft Hermes die Zustellung an einem Tag nicht mehr, steht das Paket auf „Problem“, und der alte Liefertag entfällt. Nennt eine Hermes-Mail einen neuen Liefertag, steht es wieder auf „Unterwegs“, mit diesem Tag. Mit der nächsten Tour steht es wieder auf „In Zustellung“.

## Hermes Einrichtungs Service

- Möbel und Großgeräte liefert der Hermes Einrichtungs Service (HES). Seine Sendungsnummern haben 21 Ziffern (in den Mails mit Leerzeichen: „9999999999999 99999901“); „Automatisch“ erkennt sie, beim Hinzufügen lässt sich auch „Hermes Einrichtungs Service“ wählen (im Dienst `add_parcel`: `hes`).
- Abgefragt wird die öffentliche Sendungsverfolgung von myhes.de, nur mit der Sendungsnummer. Zugangsdaten und PLZ brauchst du nicht. Sie liefert Status, Verlauf, Liefertag und Zeitfenster, sobald das Depot den Termin geplant hat, und die Zeit der Zustellung. Ist der Liefertag schon vorbei, gilt der Wunschtermin, sonst der Tag, den das Depot zuletzt genannt hat; ist auch der vorbei, steht kein Tag da. Zeigt die Seite einen Schritt, den die Integration noch nicht kennt, bleibt der bisherige Status stehen und im Log steht eine Warnung.
- HES schickt kaum Mails: Die Mail „Auftragseingang“ legt das Paket an und gibt ihm den Namen aus „Deine Sendung von:“ (z. B. „Beispiel Matratzen GmbH“). Alles Weitere kommt aus der Abfrage.

## UPS

Ohne Zugangsdaten kommen UPS-Pakete nur aus den UPS-Mails. Eine von Hand eingetragene `1Z…`-Nummer zeigt dann „Kein Live-Status“, aufgeklappt „Kein Live-Status: UPS-Zugangsdaten fehlen (unter „Konfigurieren“ eintragen).“, bis eine UPS-Mail zu ihr kommt.

Mit einer eigenen UPS-App fragt die Integration zusätzlich die offizielle UPS Track API ab – auch für von Hand eingetragene `1Z…`-Nummern.

!!! note "Nur mit UPS-Konto mit Abrechnung"
    Eine App auf developer.ups.com braucht immer ein UPS-Konto mit Abrechnung (Versenderkonto). Ohne dieses Konto gibt es keine App. UPS-Pakete kommen dann über die [UPS-Mails](mail-import.md) oder über [17track](#17track-optional).

1. Auf [developer.ups.com](https://developer.ups.com) ein Konto anlegen oder anmelden.
2. Eine App anlegen und als Produkt **Tracking** wählen (nicht „Track Alert“).
3. Warten, bis UPS die App freischaltet. Solange steht sie auf „Pending“.
4. **Client-ID** und **Client-Secret** nur in Home Assistant eintragen: **Einstellungen → Geräte & Dienste → Paket Tracker → Konfigurieren → UPS-Live-Status**. Speichern holt testweise einen Token (zählt nicht aufs Budget).

Leere Felder für Client-ID und Secret behalten die gespeicherten Werte. Ausschalten geht nur über den Schalter **UPS-API aktiv**: Ausgeschaltet gespeichert, entfernt er Client-ID und Secret.

**Monatsbudget** (Standard 100, Bereich 0–10000): So viele UPS-Abfragen macht die Integration höchstens pro Kalendermonat, damit nie Kosten entstehen.

- Token-Abrufe zählen nicht. Jede Sendungsabfrage zählt – auch die über „Aktualisieren“.
- Ist das Budget verbraucht, kommen UPS-Pakete bis Monatsende nur aus Mails. Unter **Einstellungen → Reparaturen** erscheint ein Hinweis, der am Monatsanfang von selbst verschwindet.
- 0 schaltet die API aus.

**Abfragen:** beim Anlegen einmal, danach alle 4 Stunden, am Zustelltag („In Zustellung“) alle 30 Minuten, nach der Zustellung nie mehr; nachts (22–6 Uhr) höchstens stündlich. Lehnt UPS die Zugangsdaten ab, erscheint ebenfalls ein Reparatur-Hinweis.

!!! note "Stand"
    Die UPS-Abfrage ist umgesetzt, aber noch nicht mit echten Zugangsdaten getestet (UPS-Freischaltung ausstehend). Siehe [Roadmap & Status](stand.md).

## 17track (optional)

17track ergänzt Pakete um Ort, Zeitfenster und Verlauf und verfolgt Paketdienste ohne eigene Anbindung (z. B. FedEx). Angemeldet wird nur auf ausdrücklichen Wunsch, nie automatisch.

1. Auf [api.17track.net](https://api.17track.net) ein kostenloses Konto anlegen und den API-Key kopieren.
2. Den Key nur in Home Assistant eintragen: **Einstellungen → Geräte & Dienste → Paket Tracker → Konfigurieren → 17track-API-Key**. Speichern prüft den Key über das Kontingent (verbraucht nichts). Ein leeres Feld behält den gespeicherten Key.

### Kontingent

- Das kostenlose Konto hat **einmalig 200 Nummern**.
- Jede Anmeldung einer neuen Nummer verbraucht eine. Abfragen danach sind kostenlos.
- Die Integration löscht Nummern bei 17track nie, denn neu anmelden würde erneut kosten.
- `sensor.paket_tracker_17track_kontingent` zeigt die verbleibenden Nummern (Attribute `total` und `used`). Er wird beim Start, nach jeder Anmeldung und einmal täglich aktualisiert.
- Bei höchstens 10 übrigen Nummern und bei leerem Kontingent erscheint ein Hinweis unter **Einstellungen → Reparaturen**.

### Ein Paket anmelden

Auf der Karte das Paket aufklappen und „Details über 17track holen“ antippen. Die Rückfrage „Verbraucht 1 von … verbleibenden 17track-Nummern. Fortfahren?“ bestätigen.

Für Automationen gibt es den Dienst `parcel_tracker.track_17track` mit dem Feld `number`.

Nicht möglich ist das bei zugestellten Paketen und bei Amazon-, eBay- und AliExpress-Bestellungen, solange keine Sendungsnummer des Paketdienstes bekannt ist. Angemeldet wird die Sendungsnummer des Paketdienstes samt Carrier-Code. Ist der Paketdienst unbekannt, erkennt 17track ihn selbst.

### Andere (über 17track)

Für Paketdienste ohne eigene Anbindung wählst du in der Karte „Andere (über 17track)“ (oder rufst `parcel_tracker.add_parcel` mit `carrier: other` auf).

- Hinzufügen meldet die Nummer sofort an, mit derselben Rückfrage.
- Erkennt 17track den Paketdienst nicht, wird das Paket nicht angelegt.
- Status, Text, Ort und Verlauf kommen dann nur von 17track. Der erkannte Paketdienst (z. B. FedEx) erscheint im Namen.

### Ergänzen statt ersetzen

Bei DHL, DPD, GLS, Hermes und UPS bleibt der Paketdienst maßgeblich. 17track füllt nur Lücken: Ort, Liefertag und Zeitfenster sowie den Verlauf (nur wenn der Paketdienst keinen liefert).

Liefert der Paketdienst gar nichts (z. B. DHL ohne API-Key, UPS ohne API-Zugang), zeigt das Paket den Status von 17track, bis der Paketdienst selbst antwortet. Stammt der Ort von 17track, zeigt die Karte „· Ort via 17track“ (Attribut `location_source: 17track`).

### Wie oft wird abgefragt?

- Die erste Abfrage kommt 2 Minuten nach der Anmeldung, danach alle 6 Stunden (17track aktualisiert selbst nur alle 6–12 Stunden).
- Gebündelt werden höchstens 40 Nummern pro Aufruf.
- Schluss ist bei Zustellung oder wenn 17track die Sendung als abgelaufen meldet.
- Ist 17track nicht erreichbar, wartet die Integration länger und meldet nie neu an.
- Lehnt 17track den Key ab, fragt die Integration bis zum Neuladen nicht mehr ab und zeigt einen Reparatur-Hinweis.

## Amazon, eBay, AliExpress und Eventim

Diese vier kennt die Integration **nur aus Mails**. Eine Anmeldung beim Shop gibt es nicht. Abgefragt wird nur die Sendungsnummer des Paketdienstes, sobald eine Mail sie verrät.

- **Amazon:** Pro Bestellung entsteht ein Paket mit der Nummer `AMZ` + Bestellnummer, benannt nach dem Artikel. Amazon-Nummern (`TBA…`) lassen sich nicht direkt verfolgen.
- **eBay:** Pro Bestellung entsteht ein Paket mit der Nummer `EBAY` + Bestellnummer, ab der Kaufbestätigung als „Bestellt“. Nur die Mails „Update zur Bestellung“ und „Zustellversuch“ nennen eine Sendungsnummer. Die 12-stelligen Artikelnummern werden nie als Sendungsnummer gelesen.
- **AliExpress:** Pro Bestellung entsteht ein Paket mit der Nummer `ALI` + Bestellnummer. Nennt eine „Packstück“-Mail eine DHL- oder Hermes-Nummer, übernimmt die Bestellung sie und wird ab dann live beim Paketdienst abgefragt (DHL mit API-Key).

- **Eventim:** Pro Ticketbestellung mit Postversand entsteht ein Eintrag mit der Nummer `EVT` + Bestellnummer, benannt nach der Veranstaltung. Die Versandbenachrichtigung setzt „Versendet“ und den Lieferzeitraum. Eventim nennt keine Sendungsnummer und schickt keine „Zugestellt“-Mail: Die Bestellung endet mit [„Erhalten“](karte.md#erhalten) auf der Karte oder von selbst nach dem Lieferzeitraum. Tickets zum Selbstausdrucken oder fürs Handy werden nicht angelegt.

Die Einzelheiten stehen unter [E-Mail-Import](mail-import.md#was-aus-welcher-mail-wird).

## Österreich und Schweiz

Die Integration ist für Deutschland gebaut. Die Einstellung **Land** ist die Grundlage für die Nutzung in Österreich und der Schweiz. Stand heute:

**Funktioniert mit der Einstellung:**

- PLZ mit 4 Ziffern,
- DHL mit API-Key über die offizielle API (die PLZ geht so an DHL, wie sie eingetragen ist),
- UPS über die offizielle API,
- jeder Paketdienst über 17track.

**GLS:**

- Für Österreich fragt die Integration die österreichische Variante der offenen GLS-Abfrage. Eine Probe mit einer ungültigen Nummer hat gezeigt, dass sie genauso antwortet wie die deutsche. **Mit echten Paketen ist das noch nicht getestet.**
- Für die Schweiz bleibt die GLS-Abfrage auf der deutschen Variante, weil die Schweizer Variante ihre Texte auf Englisch liefert.
- Der Mail-Import liest die Mails von `noreply@gls-group.eu` und `noreply@gls-rtt.com`, egal welches Land eingestellt ist. Zustelladresse, Empfängername und Referenz übernimmt er nie.
- `noreply@gls-group.eu`: „Ihr Paket von … ist unterwegs“ legt das Paket an; „… wurde durch GLS am gewünschten Ort abgestellt“ oder „zugestellt“ meldet die Zustellung mit der Uhrzeit. Das gilt auch für mehrere Pakete in einer Mail: Nennt eine Mail mehrere Paketnummern, legt der Import für jede Nummer ein eigenes Paket an.
- `noreply@gls-rtt.com`: „Ihr Paket ist auf dem Weg!“ bedeutet: heute in Zustellung.

**DPD Österreich:**

- Mails von `no_reply@dpd.at` legen das Paket an („Ein DPD Paket für dich“) und melden die Zustellung mit Uhrzeit („Neuigkeiten zu deinem Paket“).
- „Ihr DPD Paket kommt zwischen 13:00 und 14:00 Uhr“ setzt „In Zustellung“ für den Tag der Mail mit dem Zeitfenster aus dem Betreff (seit v0.3.35). Der Versender aus „Ihr Paket … von … wird voraussichtlich …“ wird nur zum Namen, wenn es ein bekannter Shop ist oder der Name eine Rechtsform trägt – nie eine Privatperson. Die Zustelladresse aus der Mail liest der Import nie.
- Als zugestellt gilt ein Paket nur, wenn es laut Mail „zugestellt“, „abgestellt“ oder am gewünschten Abstellort bzw. Wunschort „hinterlegt“ wurde. Auch „beim Nachbarn abgegeben“ gilt als zugestellt (wer der Nachbar ist, wird nicht gelesen).
- „Abholbereit“ zeigt es nur, wenn die Mail einen Pickup Paketshop bzw. eine Abholstation nennt und das Paket dort liegt („hinterlegt“, „zugestellt“, „abholbereit“, „bereit“). „Auf dem Weg in den Paketshop“ oder „umgeleitet“ reicht nicht.
- Jede andere Meldung (an DPD übergeben, im Depot, „wird morgen zugestellt“ ohne Zeitfenster im Betreff, nicht zugestellt) setzt keinen Status.
- Gelesen werden nur die Sätze von `no_reply@dpd.at`. Mails anderer Absender bei dpd.at legen das Paket nur an.
- Live-Status über die öffentliche Paketsuche von mydpd.at: Mit Land Österreich fragt die DPD-Abfrage zuerst dort; kennt mydpd.at die Nummer nicht, fragt sie die deutsche Seite. Leitet die deutsche Seite ein Paket nach Österreich weiter, fragt die Abfrage ebenfalls mydpd.at. Hin geht nur die Paketnummer, kein Konto. Gelesen werden nur Status, Verlauf, Depot und ein Zustellzeitfenster, falls mydpd.at eines nennt (mit einem echten Paket noch nicht bestätigt). Absender- und Empfängerfelder liest die Integration nie; die Texte des Verlaufs übernimmt sie aber wörtlich, so wie DPD sie schreibt.
- Die Abfrage ist eine einfache Anfrage mit der Kennung der Integration, ohne Sitzung und ohne Browser-Nachbau.
- Lehnt mydpd.at sie ab (der Dienst hat einen Bot-Schutz), fällt der Dienst aus oder antwortet er in unbekannter Form, fragt die Abfrage trotzdem die deutsche Seite. Leitet auch die nach Österreich weiter, gilt DPD als „nicht erreichbar“, nicht als „nicht gefunden“; der Status kommt dann weiter aus den Mails. Danach fragt die Abfrage mydpd.at 15 Minuten lang nicht; in dieser Zeit gilt sie als gedrosselt und wird danach wiederholt. Hält die Ablehnung an, kann nach 24 Stunden ein Hinweis unter **Einstellungen → Reparaturen** erscheinen.
- Drosselt mydpd.at (429), wartet die Abfrage so lange, wie mydpd.at verlangt (mindestens eine Minute, höchstens einen Tag), und fragt mydpd.at in dieser Zeit nicht. Kennt die deutsche Seite ein Paket währenddessen nicht, fragt die Abfrage nach spätestens einer Stunde wieder.
- Ohne Land Österreich gilt ein weitergeleitetes Paket, das mydpd.at ablehnt, wie früher als „nicht gefunden“ und wird später wieder gefragt. Während der Pause oder einer Drosselung wartet die Abfrage wie oben, ohne mydpd.at zu fragen.
- Als zugestellt gilt ein Paket nur nach dem DPD-Status „Zugestellt“ (ohne widersprechenden Text) oder wenn die Meldung genau die Abholung durch den Empfänger ist: „Paket durch Empfänger abgeholt“ (Pickup Paketshop oder Paketstation), auch „Paket wurde durch den Empfänger abgeholt“. Ein Statusname allein, eine verneinte Meldung („nicht abgeholt“, „nie abgeholt“), eine angekündigte („wird am … abgeholt“, „muss bis … abgeholt sein“) oder eine Abholung beim Versender schließt ein Paket nie. Eine längere Meldung wird lieber nicht erkannt als falsch gelesen.
- „Paket kann (ab sofort) im Paketshop durch Empfänger abgeholt werden“ gilt als abholbereit, ebenso der DPD-Status „Zugestellt“ mit einem Text, der einen Pickup Paketshop oder eine Paketstation nennt („im Pickup Paketshop zugestellt“). „Auf dem Weg in den Paketshop“ reicht dafür nicht.
- Nicht zugestellt, Rücksendung an den Absender, retourniert, Annahme verweigert oder eine abgelaufene Abholfrist ergibt „Problem“.
- Eine unbekannte Meldung setzt keinen Status; dann zählt die letzte bekannte Meldung im Verlauf von mydpd.at. Kennt die Integration keine einzige Meldung des Verlaufs, ist der Status unbekannt.
- Ein per Mail als zugestellt gemeldetes Paket wird nicht mehr abgefragt und bleibt zugestellt.
- Den Abstellort übernimmt der Import nie.

**Österreichische Post:**

- Live-Status über die öffentliche Sendungsabfrage der Post (die Abfrage, die auch post.at nutzt): nur die Sendungsnummer geht hin, kein Konto, kein Schlüssel. Von der Antwort werden Empfänger- und Absenderadresse nie gelesen.
- „Automatisch“: Inlandsnummern mit 22 Ziffern, die mit `10` beginnen, gehören sicher der Post. Nummern mit 24 Ziffern und internationale Nummern im Format `XX123456789AT` sind nur eine Vermutung: Die Integration fragt einmal bei der Post, kennt die Post sie nicht, mit DHL-Key danach bei DHL (wie bei jeder unbekannten Nummer). Kennt sie keiner, wird nicht weiter gefragt. Weißt du den Paketdienst, wähle ihn von Hand.
- Der Mail-Import liest die Benachrichtigungen von `meinesendung@post.at` (älter: `meinepost@post.at`): „Ihre Sendung ist in Verteilung“, „… ist in Zustellung“, „So stellen wir Ihre Sendung … zu“ (umgeleitet an eine Abholstation) und „Ihr Paket ist da!“ (abholbereit, mit Abholort und letztem Abholtag; den Abholcode nur mit eingeschalteter Option für Codes). Name, Kundennummer und Gewicht übernimmt der Import nie. Andere Post-Mails (Belege, Rechnungen, Versandlabels) legen kein Paket an.
- „Ihre AMAZON-Sendung …“ nennt Amazon als Shop: Die Post-Sendung wird mit der passenden Amazon-Bestellung zusammengeführt, wie bei anderen Paketdiensten.

**DHL international:** Nummern internationaler DHL-Sendungen (zwei Buchstaben, neun Ziffern, „DE“, z. B. `CQ…DE`) erkennt „Automatisch“ als DHL (Live-Status mit DHL-API-Key), und der Mail-Import liest sie aus den DHL-Mails. Bei Sendungen aus dem Ausland nennt die DHL-Mail oft die Nummer des Absenderlands, z. B. `LE…BE` (Belgien) oder `LW…NL` (Niederlande): Auch diese Nummern liest der Import aus den DHL-Mails (seit v0.3.37) und fragt sie mit dem DHL-API-Key bei DHL ab. Von Hand mit „Automatisch“ eingegeben, erkennt die Integration solche Nummern dagegen nicht als DHL, weil sie meist zur Post des jeweiligen Landes gehören (z. B. `…AT`, `…CH`, `…NL`, `…BE`): Mit DHL-Key fragt sie wie bei jeder unbekannten Nummer einmal bei DHL nach, eine `…AT`-Nummer vorher einmal bei der Österreichischen Post. Weißt du, dass DHL das Paket bringt, wähle „DHL“ von Hand. Die Mail „… in den nächsten 2 Werktagen von der Österreichischen Post zugestellt“ ergibt „Unterwegs“ ohne Liefertag, weil sie keinen festen Tag nennt.

**Noch nicht:**

- DPD Schweiz,
- Schweizerische Post als eigener Paketdienst (bis dahin über „Andere (über 17track)“),
- „Automatisch“ erkennt andere ausländische Nummernformate nicht automatisch,
- Mails aus der Schweiz kennt der Mail-Import noch nicht.

Damit daraus mehr wird, helfen anonymisierte Beispielmails der Paketdienste und Shops aus Österreich und der Schweiz (siehe [Beispielmails einreichen](hilfe.md#beispielmails-einreichen)) und bei Fehlern die Diagnose-Datei (siehe [Fehler melden](hilfe.md#fehler-melden)).
