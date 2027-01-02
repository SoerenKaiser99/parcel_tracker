# E-Mail-Import

Mit dem E-Mail-Import tauchen Pakete von selbst auf. Die Integration liest die Versandmails aus einem Postfach und legt die Pakete an: Bestellt, Versendet, In Zustellung, Zugestellt – samt Liefertag und Zeitfenster.

Für Amazon ist das der einzige Weg: Amazon liefert viele Pakete selbst aus und bietet dafür keine öffentliche Sendungsverfolgung.

!!! danger "Nur ein eigenes Paket-Postfach eintragen, nie das Hauptpostfach"
    Das IMAP-Passwort gibt Vollzugriff auf das Postfach. Leg bei deinem Mailanbieter ein zusätzliches Postfach an (z. B. `pakete@…`), das ausschließlich Paketmails bekommt, und trag nur dieses ein.

## So hängt es zusammen

1. Paketmails kommen wie immer in deinem Hauptpostfach an.
2. Eine Filterregel im Hauptpostfach schickt eine Kopie an das Paket-Postfach.
3. Die Integration liest nur das Paket-Postfach, und darin nur einen Ordner: den Posteingang oder den [Ordner, den du einträgst](#eigener-ordner).

Dein Hauptpostfach sieht die Integration so nie.

## Einrichten

1. Paket-Postfach anlegen (z. B. bei mailbox.org).
2. Im Hauptpostfach eine [Filterregel anlegen](#filterregel-anlegen), die Paketmails an das Paket-Postfach weiterleitet.
3. In Home Assistant **Einstellungen → Geräte & Dienste → Paket Tracker → Konfigurieren → E-Mail-Import** öffnen und ausfüllen:

    | Feld | Bedeutung |
    |---|---|
    | **E-Mail-Import aktiv** | Schaltet den Import ein. |
    | **IMAP-Server** | Pflicht, wenn der Import aktiv ist, ohne Vorgabe. Trag den Servernamen deines Paket-Postfachs ein (bei mailbox.org `imap.mailbox.org`). Ein früher still gespeichertes `imap.mailbox.org` ohne eingerichteten Mail-Import wird beim Update zu v0.3.42 entfernt. |
    | **Port** | Standard `993`. Üblich sind 993 (verschlüsselt) und 143 (unverschlüsselt). Bei einem Mailanbieter bleibt 993 stehen. |
    | **Verbindung** | Standard „Verschlüsselt (TLS, Standard)“ – das passt für jeden Mailanbieter. Die beiden anderen sind für einen eigenen Server im Heimnetz, siehe [Port und Verbindung](#port-und-verbindung). |
    | **Benutzername** und **Passwort** | Die des Paket-Postfachs. Leere Felder behalten die gespeicherten Werte. |
    | **Ordner** | Standard `INBOX` (der Posteingang). Der eine Ordner, den der Import liest. Für das eigene Paket-Postfach bleibt `INBOX` stehen. Ein leeres Feld behält den gespeicherten Ordner. Siehe [Eigener Ordner](#eigener-ordner). |
    | **Verarbeitete Mails in Ordner verschieben** | Standard: an. |
    | **Erkannte Mails löschen nach (Tagen)** | 0–365, Standard: 0 (aus). Löscht alte Mails im Ordner `Paket-Tracker-Verarbeitet`, siehe [Erkannte Mails löschen](#erkannte-mails-loschen). |
    | **Postfach abfragen alle (Minuten)** | 1–1440 (bis zu einmal am Tag), Standard: 5. |

    Die Schalter für [Zustell-Codes](datenschutz.md#zustell-codes) und [Absendernamen aus DHL-Mails](datenschutz.md#absendernamen-aus-dhl-mails-ubernehmen) stehen im Bereich **Datenschutz**: Sie gelten für jede Mail, nicht nur für die aus dem Postfach.

4. Speichern. Die Anmeldung wird sofort geprüft, ein geänderter Ordner dabei einmal geöffnet. Auch ein geänderter Port oder eine andere Verbindung wird erst gespeichert, wenn die Anmeldung damit klappt.

Ausschalten geht nur über den Schalter **E-Mail-Import aktiv**: Ausgeschaltet gespeichert, entfernt er Benutzername und Passwort.

### Port und Verbindung

Bei einem Mailanbieter im Internet musst du hier nichts ändern: Port 993 und „Verschlüsselt (TLS, Standard)“. Die beiden Felder gibt es für einen Mailserver, den du selbst im Heimnetz betreibst.

| Verbindung | Was passiert | Üblicher Port |
|---|---|---|
| **Verschlüsselt (TLS, Standard)** | Verschlüsselt, und das Zertifikat des Servers wird geprüft. | 993 |
| **Verschlüsselt, Zertifikat nicht prüfen** | Verschlüsselt, aber ohne Prüfung des Zertifikats. Für einen eigenen Server mit selbstsigniertem Zertifikat. | 993 |
| **Unverschlüsselt** | Ohne Verschlüsselung. Nur, wenn der Server gar kein TLS anbietet. | 143 |

- Der Port ändert sich nicht von selbst, wenn du eine andere Verbindung wählst. Steht nach dem Wechsel auf „Unverschlüsselt“ noch 993 im Feld, trag den Port deines Servers ein (meist 143).
- STARTTLS (erst unverschlüsselt verbinden, dann auf TLS umschalten) wird nicht versucht. Die Verbindung ist entweder von Anfang an verschlüsselt oder gar nicht.
- Meldet das Formular „Der Mailserver nimmt ohne Verschlüsselung keine Anmeldung an.“, lehnt der Server Anmeldungen über eine unverschlüsselte Verbindung ab (dovecot macht das von Haus aus). Das Passwort wurde dann gar nicht erst gesendet. Wähl „Verschlüsselt, Zertifikat nicht prüfen“ (meist Port 993) oder erlaub die Klartext-Anmeldung am Server.
- Meldet das Formular „Das Zertifikat des Mailservers wurde nicht akzeptiert.“, ist das Zertifikat selbstsigniert, abgelaufen oder auf einen anderen Namen ausgestellt. Bei einem eigenen Server im Heimnetz wählst du „Verschlüsselt, Zertifikat nicht prüfen“. Bei einem Mailanbieter stimmt meist der Servername nicht.

!!! warning "Nur im eigenen Netz"
    „Verschlüsselt, Zertifikat nicht prüfen“ und „Unverschlüsselt“ sind nur für einen Mailserver im eigenen Netz gedacht. Bei einem Anbieter im Internet könnte jemand unterwegs das Passwort mitlesen oder sich als der Server ausgeben. Sieht der eingetragene Server nicht nach einem im eigenen Netz aus (keine private Adresse, kein Name wie `nas`, `mail.fritz.box`, `mail.lan` oder ein Tailscale-Name auf `.ts.net`), erscheint unter **Einstellungen → Reparaturen** ein Hinweis. Steht der Server doch bei dir zu Hause, kannst du ihn ignorieren.

### Eigener Ordner

Gelesen wird je Postfach genau ein Ordner, von Haus aus der Posteingang (`INBOX`). Mit dem Feld **Ordner** liest der Import stattdessen einen anderen.

- Schreib den Ordner so, wie der Mailserver ihn führt: `Pakete`, `Bestellungen & Pakete`, einen Unterordner als `Pakete/DHL`, bei manchen Anbietern als `INBOX.Pakete`. Steht der Ordner im Mailprogramm unter dem Posteingang, heißt er auf manchen Servern `INBOX.Pakete` oder `INBOX/Pakete`. Umlaute und Leerzeichen sind erlaubt.
- Alle anderen Ordner fasst der Import nicht an.
- Gibt es den Ordner nicht, meldet das Formular „Diesen Ordner gibt es im Postfach nicht.“ und speichert nichts. Angelegt wird der Ordner nie.
- Die beiden Ablage-Ordner `Paket-Tracker-Verarbeitet` und `Paket-Tracker-Nicht-erkannt` lassen sich nicht als Ordner zum Lesen eintragen.

!!! warning "Ordner im Hauptpostfach"
    Es geht auch mit einem Ordner deines Hauptpostfachs, in den eine Filterregel die Paketmails verschiebt. Dann kennt Home Assistant aber das Passwort des ganzen Postfachs. Sicherer bleibt das eigene Paket-Postfach.

### Mehrere Postfächer

Bekommt jede Person im Haushalt ihre Paketmails in einem eigenen Postfach, liest die Integration alle davon. Alle Pakete stehen zusammen in einer Liste.

1. **Einstellungen → Geräte & Dienste → Paket Tracker → Konfigurieren** öffnen und **Postfächer** wählen.
2. **Neues Postfach** wählen (oder ein eingetragenes, um es zu ändern oder zu entfernen) und absenden.
3. Server, Benutzername, Passwort und Ordner eintragen, wie oben beschrieben. Die Anmeldung wird vor dem Speichern geprüft.
4. Bei **Unklare Pakete aus diesem Postfach gehören** wählst du auf Wunsch die Person, der das Postfach gehört. Zur Auswahl stehen die unter **Personen** eingerichteten, siehe [Pakete Personen zuordnen](#pakete-personen-zuordnen). Fehlt die eingetragene Person gerade in Home Assistant, bleibt sie gespeichert, bis du eine andere Auswahl triffst.

Das Postfach, das du unter **Einstellungen** eingetragen hast, steht als erstes in derselben Liste. Hast du nur eins, musst du nichts umstellen: Es läuft nach dem Update unverändert weiter.

- Das Intervall, das Verschieben und das Löschen erkannter Mails stellst du unter **Einstellungen** ein. Sie gelten für alle Postfächer.
- Die Postfächer werden nacheinander gelesen. Klappt eins nicht, laufen die anderen normal weiter.
- Liegt dieselbe Mail in zwei Postfächern, zählt sie einmal. Ist nur bei einem davon eine Person eingetragen, gehört das Paket ihr. Die erste Meldung zu einem neuen Paket kann trotzdem noch an die Person bei **Unklare Pakete gehören** gehen, wenn das Postfach ohne Person zuerst gelesen wird. Auch eine Amazon-Bestellung, die eine solche Mail nur mit ihren Artikeln zeigt, kann bei dieser Person bleiben; Status und Zustellung stimmen trotzdem.
- Aus einem Postfach lassen sich auch zwei Ordner lesen: Trag es ein zweites Mal mit dem anderen Ordner ein. Denselben Ordner zweimal nimmt das Formular nicht an.
- Entfernst du ein Postfach, löscht die Integration Anmeldung und Passwort. Mails und Pakete bleiben.
- Gehst du auf eine Version vor den mehreren Postfächern zurück, liest sie nur das erste Postfach. Speicherst du dort die Einstellungen, gehen die weiteren Postfächer verloren und müssen nach dem nächsten Update neu eingetragen werden.

!!! warning "Auch hier: nur Postfächer für Paketmails"
    Für jedes Postfach liegt ein Passwort in Home Assistant, das Vollzugriff darauf gibt. Trag nur Postfächer ein, die ausschließlich Paketmails bekommen. Willst du keine weiteren Passwörter eintragen, leitet jede Person ihre Paketmails an ein gemeinsames Paket-Postfach weiter, siehe [Filterregel anlegen](#filterregel-anlegen).

### App-Passwörter

Lehnt der Mailserver die Anmeldung ab? Viele Anbieter verlangen für IMAP nicht das normale Passwort, sondern ein eigenes **App-Passwort** (auch „Anwendungspasswort“ genannt). Du erzeugst es in den Einstellungen des Mail-Kontos und trägst es hier als Passwort ein.

- **mailbox.org:** je nach Kontoeinstellung (z. B. mit Zwei-Faktor-Anmeldung) ein Anwendungspasswort für IMAP anlegen.
- **Gmail** und **iCloud:** immer ein App-Passwort. Das normale Passwort funktioniert für IMAP nicht.
- **GMX** und **web.de:** den Zugriff per IMAP in den Einstellungen des Postfachs erst erlauben.
- **T-Online:** ein eigenes „E-Mail-Passwort“ im Kundencenter unter den E-Mail-Einstellungen anlegen, das Login-Passwort geht für IMAP nicht. IMAP-Server `secureimap.t-online.de`, Port 993, verschlüsselt.

### Wie oft wird das Postfach gelesen?

- Im eingestellten Intervall (1–1440 Minuten, Standard 5) schaut der Import nach ungelesenen Mails im eingestellten Ordner (Standard: Posteingang).
- Der Dienst `parcel_tracker.refresh` (auf der Karte „Aktualisieren“) fragt zusätzlich das Postfach sofort ab.
- Ist das Postfach nicht erreichbar, versucht der Import es unabhängig vom eingestellten Intervall nach 5, 10, 20, 40 und höchstens 60 Minuten erneut, auch bei einem Intervall von mehr als 60 Minuten.
- Lehnt der Server die Anmeldung ab, erscheint unter **Einstellungen → Reparaturen** ein Hinweis. Bei [mehreren Postfächern](#mehrere-postfacher) hat jedes seine eigene Wartezeit und seinen eigenen Hinweis.
- Wird das Zertifikat des Servers später nicht mehr akzeptiert (abgelaufen, ausgetauscht), pausiert der Import genauso und schreibt einmal eine Warnung ins Protokoll von Home Assistant.
- Gibt es den eingestellten Ordner später nicht mehr (umbenannt oder gelöscht), pausiert der Import genauso und schreibt einmal eine Warnung ins Protokoll von Home Assistant, ohne den Namen des Ordners. Trag dann unter **Konfigurieren** den richtigen Ordner ein.

## Pakete Personen zuordnen

Mehrere Personen im Haushalt, ein oder mehrere Paket-Postfächer: Die Integration kann ein Paket der Person zuordnen, für die es bestellt wurde. Das ist optional. Ohne eingerichtete Personen bleibt alles wie bisher.

### Einrichten

1. **Einstellungen → Geräte & Dienste → Paket Tracker → Konfigurieren** öffnen und **Personen** wählen. (**Postfächer** führt zu [mehreren Postfächern](#mehrere-postfacher), **Einstellungen** zu allen anderen Optionen.)
2. Unter **Person** eine neue Person aus Home Assistant wählen. Eine schon eingerichtete Person wählst du unter **Eingerichtete Person**, auch um sie zu ändern oder zu entfernen. Mit **Absenden** folgt ein Formular für diese Person:
    - **Adressen (eine pro Zeile):** die Adressen, an denen die Person ihre Pakete erkennt, siehe unten.
    - **Benachrichtigungen an:** wohin die Meldungen zu ihren Paketen gehen, siehe [Benachrichtigungen](benachrichtigungen.md#an-wen-geht-die-meldung). Das Handy, das in Home Assistant als Geräte-Tracker der Person eingetragen ist, wird vorgeschlagen, wenn es ein Ziel dafür gibt.
3. Bei **Unklare Pakete gehören** wählst du, wem ein Paket gehört, wenn die Mail keine eindeutige Person nennt. Standard: **allen**.
4. Bei **Gemeinsame Adressen (gehören allen)** trägst du Adressen ein, die mehreren Personen gehören, z. B. `familie@example.org`. Steht eine davon in einer Mail, ist das Paket unklar und gehört der Person bei **Unklare Pakete gehören**.

### Woran die Integration die Person erkennt

Sie liest die Kopfzeilen der Mail: `Delivered-To`, `X-Original-To`, `To`, `Cc`, `X-Forwarded-To`, `X-Forwarded-For`, `Resent-From` und `Resent-To`. Steht dort mehrmals dieselbe Kopfzeile, zählt jede. Bei einer von Hand weitergeleiteten Mail zählt zusätzlich die Adresse, von der die Weiterleitung kommt. Das gilt bei einem Betreff mit „WG:“, „Fwd:“ oder „FW:“ (nicht „AW:“ oder „Re:“) oder bei einer weitergeleiteten Original-Mail, und nur, wenn der Absender kein bekannter Shop oder Paketdienst ist.

- Steht genau die Adresse **einer** Person darin, gehört das Paket ihr.
- Steht keine, stehen die Adressen mehrerer Personen darin oder steht eine gemeinsame Adresse darin, ist das Paket **unklar**. Es gehört dann der Person, die beim [Postfach](#mehrere-postfacher) der Mail eingetragen ist, sonst der bei **Unklare Pakete gehören**, standardmäßig allen. Haben mehrere Postfächer das Paket gemeldet, zählt das erste mit einer Person.
- Adressen werden ohne Beachtung der Groß- und Kleinschreibung verglichen, sonst aber genau: `pakete+anna@example.org` ist nicht `pakete@example.org`.

Gespeichert wird nur ein erkannter oder von Hand gesetzter Besitzer. Die Person des Postfachs und die bei **Unklare Pakete gehören** gelten erst beim Lesen. Änderst du sie, ändert sich das auch für offene Pakete, und eine spätere eindeutige Mail kann dem Paket weiter seinen echten Besitzer geben. Einen von Hand gesetzten Besitzer (auch „allen“) überschreibt keine Mail. Weitere Pakete derselben Bestellung übernehmen den Besitzer samt dieser Markierung. Entfernst du eine Person hier (oder benennst ihre Entität um), gelten ihre Pakete als unklar und gehören der Person bei **Unklare Pakete gehören**. Gespeichert bleibt der alte Besitzer trotzdem: Richtest du die Person wieder ein, gehören ihr die Pakete wieder. Eine spätere Mail ändert solche Pakete nicht; ordne sie bei Bedarf von Hand neu zu. Zu einer Mail werden die Adressen nur verglichen, nie gespeichert oder ins Log geschrieben.

Von Hand ändern geht auf der [Karte](karte.md#gehort-pro-paket-und-filter) oder mit dem Dienst [`parcel_tracker.set_owner`](sensoren.md#parcel_trackerset_owner).

### Welche Adresse bekommt jede Person?

Am sichersten ist eine eigene Adresse pro Person, die im Paket-Postfach ankommt. Die Weiterleitung jeder Person geht dann an ihre Adresse.

| Anbieter des Paket-Postfachs | Weg | Beispiel |
|---|---|---|
| Gmail | Plus-Adresse | `pakete+anna@example.org` |
| Outlook | Plus-Adresse | `pakete+anna@example.org` |
| Posteo | Plus-Adresse | `pakete+anna@example.org` |
| mailbox.org | Plus-Adresse | `pakete+anna@example.org` |
| GMX, web.de | Alias-Adresse (in den Einstellungen des Postfachs anlegen) | `anna-pakete@example.org` |
| Eigener Server | Alias oder Plus-Adresse, je nach Server | `anna@example.org` |

Die Angaben können sich beim Anbieter ändern. Prüf bei deinem Anbieter, ob er Plus-Adressen oder Aliase anbietet.

!!! tip "Oft reicht die eigene Adresse"
    Eine Weiterleitung behält meistens die ursprüngliche Zieladresse in `Delivered-To` oder `X-Original-To`. Dann erkennt die Integration die Person schon an ihrer eigenen Mailadresse, ohne Plus-Adresse oder Alias. Ob das bei deinem Anbieter so ist, hängt von seiner Weiterleitung ab. Sieh in einer Mail im Paket-Postfach nach („Quelltext anzeigen“) oder schick eine anonymisierte Beispielmail, siehe [Wie ihr helfen könnt](mithelfen.md).

!!! warning "Eine Grenze"
    Eine Weiterleitungsregel, die keine der genannten Kopfzeilen setzt und an die gemeinsame Adresse geht, ist nicht erkennbar. Das Paket ist dann unklar. Dafür gibt es die eigene Plus-Adresse oder den Alias.

## Filterregel anlegen

Nimm diese Absender in die Filterregel auf:

| Absender | Dienst |
|---|---|
| `bestellbestaetigung@amazon.de` | Amazon |
| `versandbestaetigung@amazon.de` | Amazon |
| `shipment-tracking@amazon.de` | Amazon |
| `order-update@amazon.de` | Amazon |
| `pickup-point@amazon.de` | Amazon (Paket liegt zur Abholung bereit oder wurde abgeholt: Hermes PaketShop, Amazon Locker oder Counter) |
| `noreply@dhl.de` | DHL |
| `paketankuendigung@dhl.de` | DHL |
| `zustellung@dhl.de` | DHL |
| `sendungsupdate@dhl.de` | DHL (meldet einen verschobenen Zustelltag; der neue Tag wird übernommen) |
| `abholung@dhl.de` | DHL (Paket liegt in der Filiale zur Abholung bereit) |
| `noreply.odd@dhl.com` | DHL Express („On Demand Delivery“) |
| `noreply@dhlecommerce.nl` | DHL eCommerce (Sendungen aus den Niederlanden) |
| `noreply@service.dpd.de` | DPD |
| `no_reply@dpd.at` | DPD Österreich (Ankündigung, „kommt zwischen … Uhr“ mit Zeitfenster, Zustellung) |
| `pkginfo@ups.com` | UPS |
| `mcinfo@ups.com` | UPS My Choice („Ihr Paket ist unterwegs!“, „Paket ist morgen für die Zustellung terminiert“: Versendet, mit geschätztem Tag und Zeitfenster; „Paket ist heute für die Zustellung terminiert“: In Zustellung; „Ihr UPS Paket wurde zugestellt“: Zugestellt mit Uhrzeit) |
| `noreply@paketankuendigung.myhermes.de` | Hermes |
| `ebay@ebay.com` | eBay |
| `transaction@notice.aliexpress.com` | AliExpress |
| `bestellstatus@eventim.de` | Eventim (Bestellbestätigung und Versandbenachrichtigung; nur Tickets mit Postversand) |
| `noreply@notifications.galaxus.de` | Galaxus („Dein Paket ist auf dem Weg zu dir“: die Sendungsnummer des Paketdienstes, das Paket heißt nach dem Artikel, bei mehreren Artikeln „Galaxus“; Bestellbestätigung und Verzögerungsmail liest der Import nicht) |
| `no-reply@gls-pakete.de` | GLS |
| `noreply@gls-group.eu` und `noreply@gls-rtt.com` | GLS Österreich |
| `meinesendung@post.at` (älter: `meinepost@post.at`) | Österreichische Post (in Verteilung, in Zustellung, umgeleitet, abholbereit), siehe [Österreich und Schweiz](dienste.md#osterreich-und-schweiz) |

!!! tip "DHL: am einfachsten die ganze Domain"
    DHL schreibt von mehreren Adressen. Am einfachsten ist eine Regel auf die ganze Domain `dhl.de`, wenn dein Mail-Anbieter das kann: Der Import liest jeden Absender unter `dhl.de`.

### Beispiel als Sieve-Regel

Bei mailbox.org unter Einstellungen → Filter → Sieve. Die Regel schickt eine Kopie ins Paket-Postfach:

```sieve
require ["copy"];
if address :is "from" [
  "bestellbestaetigung@amazon.de", "versandbestaetigung@amazon.de",
  "shipment-tracking@amazon.de", "order-update@amazon.de",
  "pickup-point@amazon.de",
  "noreply@dhl.de", "paketankuendigung@dhl.de", "zustellung@dhl.de",
  "sendungsupdate@dhl.de", "abholung@dhl.de", "noreply.odd@dhl.com",
  "noreply@dhlecommerce.nl",
  "noreply@service.dpd.de", "pkginfo@ups.com", "mcinfo@ups.com",
  "noreply@paketankuendigung.myhermes.de", "ebay@ebay.com",
  "no_reply@dpd.at", "noreply@gls-group.eu", "noreply@gls-rtt.com",
  "meinesendung@post.at", "meinepost@post.at",
  "transaction@notice.aliexpress.com",
  "bestellstatus@eventim.de", "noreply@notifications.galaxus.de",
  "no-reply@gls-pakete.de"
] {
  redirect :copy "pakete@example.org";
}
```

Ersetz `pakete@example.org` durch die Adresse deines Paket-Postfachs.

In Outlook & Co. heißt das „Regel“ oder „Filter“: Bedingung „Absender ist …“, Aktion „Weiterleiten an pakete@…“.

### Beispiel für Gmail

Gmail leitet nur an Adressen weiter, die du vorher bestätigt hast. Deshalb sind es zwei Schritte.

**1. Das Paket-Postfach als Weiterleitungsadresse eintragen**

1. Gmail im Browser öffnen → Zahnrad → **Alle Einstellungen aufrufen** → Reiter **Weiterleitung und POP/IMAP**.
2. **Weiterleitungsadresse hinzufügen** und die Adresse deines Paket-Postfachs eintragen.
3. Gmail schickt einen Bestätigungslink an das Paket-Postfach. Dort öffnen und bestätigen.

**2. Den Filter anlegen**

1. In den Einstellungen den Reiter **Filter und blockierte Adressen** öffnen → **Neuen Filter erstellen**.
2. In das Feld **Von** alle Absender eintragen. Gmail trennt sie mit `OR`:

    ```text
    bestellbestaetigung@amazon.de OR versandbestaetigung@amazon.de OR shipment-tracking@amazon.de OR order-update@amazon.de OR pickup-point@amazon.de OR noreply@dhl.de OR paketankuendigung@dhl.de OR zustellung@dhl.de OR sendungsupdate@dhl.de OR abholung@dhl.de OR noreply.odd@dhl.com OR noreply@dhlecommerce.nl OR noreply@service.dpd.de OR pkginfo@ups.com OR mcinfo@ups.com OR noreply@paketankuendigung.myhermes.de OR ebay@ebay.com OR no_reply@dpd.at OR noreply@gls-group.eu OR noreply@gls-rtt.com OR meinesendung@post.at OR meinepost@post.at OR transaction@notice.aliexpress.com OR bestellstatus@eventim.de OR noreply@notifications.galaxus.de OR no-reply@gls-pakete.de
    ```

3. **Filter erstellen** anklicken, dann den Haken bei **Weiterleiten an** setzen und dein Paket-Postfach auswählen.
4. Mit **Filter erstellen** abschließen.

Die Mails bleiben dabei in deinem Gmail-Posteingang, das Paket-Postfach bekommt eine Kopie.

!!! note "Von einem Nutzer beigesteuert"
    Diese Anleitung stammt aus [Issue #22](https://github.com/SoerenKaiser99/parcel_tracker/issues/22). Die Menünamen können sich bei Google ändern. Stimmt ein Schritt nicht mehr, gern dort melden.

### Apple „E-Mail-Adresse verbergen“

Hast du dich bei einem Shop mit einer verborgenen Adresse angemeldet, kommen dessen Mails über Apples Relay. Als Absender steht dann z. B. `transaction_at_notice_aliexpress_com_…@privaterelay.appleid.com`. Bei iCloud+ kommt derselbe Aufbau auch mit `@icloud.com`, z. B. `no-reply_at_gls-pakete_de_…@icloud.com`.

- Der Import erkennt solche Mails wie die des ursprünglichen Absenders, bei allen Shops und Paketdiensten aus der Liste oben. Normale `@icloud.com`-Absender bleiben, wie sie sind.
- In der Filterregel brauchst du dafür die Relay-Adresse, so wie sie in der Mail steht (sie ist bei jedem anders), oder eine Regel auf den Betreff.

## Von Hand weiterleiten

Statt einer Filterregel kannst du einzelne Mails auch von Hand an das Paket-Postfach weiterleiten.

Der Import erkennt eine Weiterleitung wie die Original-Mail, wenn im weitergeleiteten Block der ursprüngliche Absender steht – also die Kopfzeilen „Von: … / Gesendet: … / An: … / Betreff: …“ über dem Mailtext.

- Alle gängigen Mailprogramme setzen diesen Block von selbst (Outlook, Apple Mail, Gmail, Thunderbird; deutsch und englisch). Lass ihn beim Weiterleiten einfach stehen.
- Auch „Als Anhang weiterleiten“ funktioniert.
- Manche Mailprogramme (z. B. Web.de, vor allem am Handy) setzen statt des Blocks nur eine Zeile wie „Am 14.11.26, 15:50 schrieb DHL <…@dhl.de>:“. Auch diese Form „Am … schrieb …:“ (englisch „On … wrote:“) erkennt der Import, aber nur, wenn der Betreff mit „WG:“ oder „Fwd:“ beginnt. Bei „AW:“ oder „Re:“ ist es eine Antwort, keine Weiterleitung. Den Betreff übernimmt er dann aus der Weiterleitung.
- Kennt der Import den ursprünglichen Absender, liest er die Mail so, als wäre sie direkt gekommen: mit Status, Zustelltag und Namen.
- „Heute“ und „morgen“ rechnet er ab dem Datum der Original-Mail, das im Block steht. Lässt sich dieses Datum nicht sicher lesen, zählt der Zeitpunkt der Weiterleitung.
- Was du selbst über den Block schreibst (ein Gruß, deine Signatur), liest er nie mit. Dein eigener Name wird nie zum Paketnamen.

Am zuverlässigsten bleibt die automatische Filterregel: Sie leitet die Mail unverändert um.

??? note "Wenn der Block fehlt oder der Absender unbekannt ist"
    - Amazon- und GLS-Mails erkennt der Import am Betreff (mit „WG:“ oder „Fwd:“), ohne den Versender einer GLS-Mail als Namen zu übernehmen. „Heute“ und „morgen“ rechnet er ab dem Zeitpunkt der Weiterleitung.
    - Aus allen anderen Mails übernimmt er nur eindeutige Sendungsnummern: DHL `00340…` und `JJD…`, UPS `1Z…`, Hermes `H…`. DPD-Nummern nur, wenn „DPD“ in der Mail steht und die Nummer direkt nach „Paketnummer“, „Sendungsnummer“, „Trackingnummer“ o. Ä. folgt (so z. B. in der Versandmail vieler Shopify-Shops: „dpd Trackingnummer: …“, seit v0.3.67), oder die Mail direkt von DPD kommt. Eine Rücksende-Nummer („Retouren-Trackingnummer“) zählt nicht. Steht im Textteil einer solchen Mail keine Nummer (manche Shops schreiben sie nur in den HTML-Teil), liest der Import seit v0.3.68 auch den HTML-Teil.
    - Solche Pakete tragen keinen Namen aus dem Absender, sondern heißen `<Carrier> <Nummer>`. Umbenennen geht auf der Karte.

Mails, die älter als 14 Tage sind, markiert der Import nur als gelesen.

## Was mit den Mails im Postfach passiert

- Erkannte Mails landen im Ordner `Paket-Tracker-Verarbeitet`, nicht erkannte im Ordner `Paket-Tracker-Nicht-erkannt`. Beide Ordner legt der Import bei Bedarf an.
- Mit ausgeschalteter Option „Verarbeitete Mails in Ordner verschieben“ bleiben die Mails im gelesenen Ordner und werden nur als gelesen markiert.
- Wo die beiden Ordner liegen, bestimmt der Mailserver. Bei den meisten Anbietern liegen sie auf der obersten Ebene des Postfachs. Manche Server (oft Hosting-Postfächer, z. B. mit Courier oder dovecot mit Präfix) erlauben eigene Ordner nur unterhalb des Posteingangs. Dort heißen sie intern `INBOX.Paket-Tracker-Verarbeitet` oder `INBOX/Paket-Tracker-Verarbeitet`, im Mailprogramm stehen sie unter dem Posteingang. Seit v0.3.33 fragt der Import den Server, wo eigene Ordner hingehören, und legt sie dort an.
- Hast du die Ordner selbst im Mailprogramm angelegt, nimmt der Import sie: dort, wo der Server eigene Ordner anlegt, oder auf der obersten Ebene. Lehnt der Server die oberste Ebene ab, sucht und legt der Import sie direkt unter dem Posteingang an.
- In einem eigenen Ordner, der gelesen wird, liegen die beiden Ordner nie.
- Kann der Import einen der Ordner weder finden noch anlegen, oder lehnt der Server das Verschieben ab, bleiben die Mails im gelesenen Ordner und sind als gelesen markiert. Dann steht je Ordner einmal eine Warnung im Protokoll von Home Assistant. Eine neue Warnung zu diesem Ordner kommt erst, wenn das Ablegen in ihn wieder geklappt hat und danach erneut scheitert. Was genau scheitert, steht in der [Diagnose](sensoren.md#diagnose) im Abschnitt `filing`. Abhilfe: die beiden Ordner im Mailprogramm anlegen oder „Verarbeitete Mails in Ordner verschieben“ ausschalten.
- Werbung und Konto-Mails von Amazon (`promotion…@amazon.de`, `no-reply@amazon.de` (außer der Stornomail „Artikel für deine Amazon.de Bestellung #… wurde storniert“), `account-update@amazon.de`, `rueckgabe@amazon.de` (außer der Erstattung für einen Karton, den der Paketdienst zurückbringt), `no-reply@primevideo.com`) markiert der Import nur als gelesen, ebenso die Angebote von AliExpress (`…@deals.aliexpress.com`) und alle Mails von Eventim, die keine Bestellung mit Postversand sind (Newsletter, Ticketalarm, Kundenservice, die Ticketshops der Vereine).
- Jede erkannte Mail zählt nur einmal (erkannt an ihrer Message-ID). Eine Mail, die nicht erkannt wurde, liest der Import noch einmal, sobald sie wieder ungelesen in dem Ordner liegt, den er liest, z. B. nach einem Update. Das gilt für Mails, die ab v0.3.34 gelesen wurden: Bis v0.3.33 hat sich der Import jede Mail gemerkt, auch eine nicht erkannte.
- Erkennt der Import fünf Amazon-Mails in Folge nicht, erscheint ein Reparatur-Hinweis. Meist hat Amazon dann das Mail-Format geändert.

### Erkannte Mails löschen

Mit **Erkannte Mails löschen nach (Tagen)** räumt der Import den Ordner `Paket-Tracker-Verarbeitet` selbst auf. Standard ist 0, also aus. Erlaubt sind 1 bis 365 Tage.

!!! warning "Endgültig gelöscht"
    Die Mails werden endgültig gelöscht, nicht verschoben. Ob dein Mailserver sie vorher noch in einen Papierkorb legt, hängt vom Mailserver ab, meist tut er es nicht. Brauchst du eine Mail später noch (Rechnung, Rückgabe), lass die Option aus oder kopier die Mail vorher weg.

- Gelöscht wird **nur** im Ordner `Paket-Tracker-Verarbeitet`, so wie er auf dem Server heißt, auch mit Präfix wie `INBOX.Paket-Tracker-Verarbeitet`. Nie im gelesenen Ordner, nie in `Paket-Tracker-Nicht-erkannt`.
- Nur Mails, deren Eingangsdatum auf dem Server älter ist als die eingestellten Tage. Mit 30 Tagen bleiben alle Mails der letzten 30 Tage liegen. Weil der Server nur nach Kalendertagen sucht, rechnet der Import einen Tag Sicherheit dazu: Eine Mail liegt eher einen Tag länger, nie kürzer.
- Höchstens einmal am Tag, nach einem Abruf, der geklappt hat. Nach einem Neustart von Home Assistant kann das Aufräumen am selben Tag noch einmal laufen. Es löscht dabei nur Mails, die alt genug sind.
- Nur mit eingeschaltetem „Verarbeitete Mails in Ordner verschieben“. Ist das aus, löscht der Import nichts.
- Der Import merkt sich die Message-ID einer gelöschten Mail weiter. Taucht sie noch einmal auf, zählt sie nicht doppelt.
- Kann der Server UIDPLUS, entfernt der Import genau die Mails, die er selbst als gelöscht markiert hat. Ohne UIDPLUS entfernt er im Ordner `Paket-Tracker-Verarbeitet` alle als gelöscht markierten Mails, auch solche, die ein Mailprogramm dort markiert hat.
- Klappt das Löschen nicht, steht einmal eine Warnung im Protokoll, ohne Ordner- oder Benutzernamen. Der Import läuft weiter, der nächste Versuch kommt am nächsten Tag.
- In der [Diagnose](sensoren.md#diagnose) steht unter `delete_processed` nur, ob es eingeschaltet ist, und wie viele Mails zuletzt gelöscht wurden.

## Was aus welcher Mail wird

Eine Mail, die die Zustellung verschiebt (Zustellversuch, Verspätung, neuer Zustelltag), darf ein Paket von „In Zustellung“ zurücknehmen, aber nur, wenn sie nicht älter ist als die neueste Zeile im Verlauf. Wird sie erst nach einer neueren Mail oder einem neueren Stand des Paketdienstes gelesen, ändert sie nichts.

=== "Amazon"

    - Pro Bestellung entsteht ein Paket mit der Nummer `AMZ` + Bestellnummer, benannt nach dem Artikel. Kommt eine Bestellung in mehreren Sendungen, bekommt das nächste Paket die Nummer `…P2`. Die erste Sendung behält die Bestellnummer. Was sie laut Amazons Mail nicht enthält (verglichen über Artikelnummer und Menge), bleibt als `…P2` auf „Bestellt“; die nächste Sendung übernimmt es, und was dann noch fehlt, wird `…P3`. Ohne Artikelnummern (Mail ohne HTML-Teil) bleibt es bei einem Paket wie bisher. Jedes Paket heißt nach dem ersten Artikel, den es laut Amazons Mail enthält, mit vollem Namen (der Betreff kürzt ihn), weitere Artikel stehen als „(+2)“ dahinter. Ohne Artikelliste in der Mail (älteres Layout, Mail ohne HTML-Teil) heißt es wie bisher nach dem Betreff. Ein selbst vergebener Name bleibt.
    - Die Mails ab „Versendet“ verlinken Amazons Sendungsverfolgung. Jedes Paket merkt sich seine Sendung daraus, und „Sendung verfolgen“ führt dorthin, solange keine Mail die Nummer eines Paketdienstes genannt hat.
    - Welche Mail zu welchem Paket einer Bestellung gehört, entscheidet die Sendung, nicht der Artikel: Zwei Sendungen desselben Artikels bleiben zwei Pakete, und eine Mail, die keinen Artikel nennt, findet ihr Paket trotzdem. Die erste Sendung übernimmt das Paket aus der Bestellbestätigung samt dem Namen ihres Artikels, auch wenn es inzwischen ohne Zustellbestätigung abgeschlossen wurde. Nennt die Mail einer weiteren Sendung keinen Artikel, heißt das Paket „Amazon-Sendung“, bis eine Mail den Artikel nennt. Ist die erste Mail einer weiteren Sendung schon „Zugestellt“, wird die Zustellung trotzdem gemeldet. Mails ohne diesen Link (ältere Mails, vor allem im schlichten Layout) gehen nach den Artikelnummern, sobald eine Bestellung mehrere Pakete hat („Versendet“ zum noch nicht versandten Rest, alle anderen Mails zur Sendung mit denselben Artikeln), sonst wie bisher nach dem Artikel. Eine Mail mit einer neuen Sendung kann deshalb auch zu einem Paket gehören, dessen Mails ohne Link kamen, nie aber zu einem Paket mit einer anderen Sendung. Eine Mail ohne Link mit derselben Zeit, demselben Status und denselben Artikeln wie die Mail, mit der eine Sendung schon kam, ist eine Kopie (etwa von Hand weitergeleitet): Sie geht an diese Sendung und legt keine neue an. Verglichen wird auf die Sekunde, nur auf die Minute, wenn eine der beiden Mails keine Sekunden trägt (wie eine Weiterleitung); zwei echte Sendungen derselben Artikel, so gemeldet, hält die Integration für eine. Ist von einer Bestellung nur noch der Rest auf „Bestellt“ übrig (die Sendungen schon aufgeräumt oder gelöscht), ändert eine Mail zu einer Sendung nichts, die keinen seiner Artikel nennt oder ohne Artikelnummern kommt und kein „Versendet“ ist: Sie gehört zu einer Sendung, die nicht mehr da ist. Grenze: Kommt eine Mail ohne Link für das zweite Stück eines Artikels, bevor das „Versendet“ dazu gelesen wurde (etwa die Zustellmail), geht sie an die Sendung mit dem ersten Stück.
    - Legt Amazon Artikel mehrerer Bestellungen in ein Paket, nennt die Mail dazu eine Bestellung im Text und eine andere im Link zur Sendungsverfolgung. Beide bekommen die Mail, die aus dem Link über ihre Sendung. Die Benachrichtigung kommt für das Paket einmal, über die Bestellung aus dem Text; die aus dem Link feuert nur ihr Event. Sie meldet selbst nur, wenn die aus dem Text nichts gemeldet hat (etwa weil sie bis dahin unbekannt war) oder einer anderen Person gehört. Ein weiteres Paket (`…P2`) legt die Mail für die Bestellung aus dem Link nie an: Hat ihr Paket eine andere Sendung, bleibt es, wie es ist.
    - Weitere Bestellungen, die die Mail nur mit ihren Artikeln zeigt (weder im Text noch im Link), bekommen „In Zustellung“ und „Zugestellt“ ebenfalls, wie die Bestellung aus dem Link: eine Benachrichtigung für das Paket, die mitgenommene Bestellung feuert nur ihr Event. Das gilt nur, wenn alles sicher ist: Die Mail nennt genau eine Bestellung im Text, und die ist mit ihren Artikelnummern bekannt. Auch der Karton gehört zu einer schon bekannten Sendung dieser Bestellung (gleiche Sendung im Link; fehlt sie, liegen alle Artikel des Pakets darin). Wurde zu diesem Karton noch keine Mail gelesen, ändert sich an anderen Bestellungen nichts. Die andere Bestellung ist schon versendet, hat genau ein offenes Paket, und alle ihre Artikel (Artikelnummer und Menge, aus einer Mail, die nicht nach der Zustellmail kam) liegen in dem Teil des Kartons, der nicht der Bestellung aus dem Text gehört. Ihre eigene Sendung darf eine andere sein. Passen mehrere Bestellungen mit demselben Artikel, und der Karton hat nicht genug davon für alle, bleibt jede auf dem alten Stand. Ohne Artikelnummern (Mail ohne HTML-Teil, Artikel nur mit Namen) ändert sich nichts. Die Bestellung aus dem Text behält dann nur ihre eigenen Artikel.
    - Der Status geht nur vorwärts: Eine ältere Mail setzt ein Paket nie zurück.
    - Eine Ausnahme ist die Mail „Versuchte Zustellung“ (niemand wurde angetroffen): Sie nimmt eine Bestellung von „In Zustellung“ zurück auf „Versendet“, mit dem Text „Zustellung versucht“ und ohne Liefertag. Die Bestellung zählt dann nicht mehr als heute. Was schon zugestellt oder abholbereit ist, bleibt, wie es ist.
    - Gelesen werden auch die Mails im schlichten Layout mit „Bestellung #…“: „Ihr Paket mit … wird zugestellt“ (der Betreff nennt dort nur den Artikel) setzt „In Zustellung“, „Lieferungsaktualisierung: …“ lässt die Bestellung auf „Versendet“ und übernimmt den neuen Tag aus „Jetzt erwartet bis zum …“; nennt die Mail eine Verspätung, steht dazu der Text „Lieferung verspätet“. Seit November 2026 kommt diese Mail im üblichen Layout als „Aktualisierung der Lieferung: „…““ mit dem Tag aus „Voraussichtliche Zustellung bis zum …“ und wird ebenso gelesen. Den Namen nimmt die Bestellung aus der Zeile unter „Bestellung #…“, die so beginnt wie der Artikel im Betreff; nennt der Betreff keinen Artikel, kommt der Name aus den anderen Mails der Bestellung. Die Betreffs „Unterwegs zur Zustellung: …“ und „Zur Auslieferung: …“ zählen wie „In Zustellung“, „Zustellversuch: …“ wie „Versuchte Zustellung“. Die Versandmail „Deine Amazon.de-Bestellung mit … wurde versandt!“ setzt „Versendet“ samt Liefertag; nennt sie eine DHL-, UPS- oder Hermes-Nummer, übernimmt die Bestellung sie und wird ab dann dort abgefragt.
    - „Paket zur Abholung bereit: …“ von `pickup-point@amazon.de` (seit v0.3.36) setzt die Bestellung auf „Abholbereit“: Das Paket liegt in einem Hermes PaketShop, einem Amazon Locker oder Counter oder einem anderen Abholshop. Gibt es die Bestellung noch nicht, legt die Mail sie an, benannt nach dem ersten Artikel der Mail (nie nach dem Preis). Den Abholort übernimmt sie nur mit Namen und Straße der Abholstelle („Hermes PaketShop - Beispielkiosk Musterweg 1“), ohne die interne Nummer des Shops („HPS#…“), Postleitzahl und Ort. Er steht auf der Karte, im Attribut `pickup_point` und in der Benachrichtigung. „Abholung am 24. Oktober“ wird der letzte Abholtag (Attribut `pickup_until`), in der Benachrichtigung steht dann „… – Hermes PaketShop - Beispielkiosk Muster… bis 24.10.“ (der Ort höchstens 40 Zeichen lang). Fragt die Integration die Bestellung über eine Sendungsnummer beim Paketdienst ab, bleiben Ort und Tag, solange das Paket dort abholbereit ist und der Paketdienst keine eigenen nennt; nennt die Mail ihren eigenen Tag, gilt er nicht als letzter Abholtag. Eine spätere „Zugestellt“-Mail von Amazon oder dem Paketdienst schließt die Bestellung wie gewohnt.
    - „Abgeholt: …“ von `pickup-point@amazon.de` (du hast das Paket abgeholt, z. B. aus einem Amazon Locker) setzt die Bestellung auf „Zugestellt“. Hat eine Bestellung mehrere Pakete, entscheidet die Sendung im Link der Mail, welches gemeint ist. Fehlt sie, gilt die Mail dem einzigen Paket mit dem Artikel aus dem Betreff. Ist auch das nicht eindeutig, bleibt alles, wie es ist, und du schließt das Paket mit „Erhalten“. Ebenso bleibt eine Bestellung auf „Bestellt“, wenn sie mehr Artikel hat, als abgeholt wurden: Die Mail sagt nicht, welche noch kommen.
    - Storniert Amazon eine Bestellung, bekommt sie den Status „Storniert“ (`cancelled`): ohne Liefertag, eine [Benachrichtigung](benachrichtigungen.md#ereignisse) gibt es mit dem Ereignis „Storniert“. Sie zählt nicht zu den Paketen unterwegs und wird nach der eingestellten Zahl von Tagen aufgeräumt. „Ihre Bestellung wurde storniert.“ gilt für die ganze Bestellung. „Artikel … storniert: …“, „Stornierte Artikel: …“, „… Stornierung von Artikeln …“ und „Artikel für deine Amazon.de Bestellung #… wurde storniert“ (Amazon konnte den Artikel nicht beschaffen, kommt von `no-reply@amazon.de`) gelten für einzelne Artikel: Sie stornieren eine Bestellung nur, wenn sie genau aus diesem Artikel besteht (der Name passt, ohne „… und 1 weiterer Artikel“); sonst kommt der Rest ja noch, und die Bestellung bleibt, wie sie ist. Kennt ein Paket auf „Bestellt“ seine Artikel, fallen nur die stornierten heraus (über Artikelnummer und Menge, sonst über den Namen), und storniert ist es erst, wenn nichts übrig bleibt. Die stornierten Artikel stehen dann als eigenes Paket der Bestellung (`…P2`, `…P3`) mit „Storniert“ daneben, ohne Benachrichtigung und ohne das Event `parcel_tracker_parcel_added`; es bekommt keine Mail mehr und wird wie jede Stornierung aufgeräumt. Mehrere solche Stornierungen gelten in jeder Lesereihenfolge. Dieselbe Mail noch einmal (etwa von Hand weitergeleitet) ändert nichts: erkannt an derselben Zeit (auf die Minute, wenn eine der beiden keine Sekunden trägt, wie bei einer Weiterleitung) und denselben Artikeln wie ein schon storniertes Paket. Listet die Bestellbestätigung ihre Artikel nach Liefertagen getrennt, heißt die Bestellung wie im Betreff („… und 3 weitere Artikel“), damit sie als Bestellung mehrerer Artikel erkannt wird. Nennt eine Bestätigung mehrere Bestellungen, zählt jede ihre eigenen Artikel und heißt ebenso.
    - Storniert wird nur, was noch nicht versendet ist: eine Bestellung auf „Bestellt“ oder eine, die ohne Zustellmail abgeschlossen wurde und nie versendet war. An einer versendeten oder angekommenen Bestellung ändert die Mail nichts, auch wenn sie erst spät gelesen wird. Eine spätere Mail zur Bestellung öffnet sie wieder. Kommt die Stornierung vor der Bestellbestätigung an, findet sie keine Bestellung: Die Bestellung schließt dann wie jede [ohne Zustellmail](#bestellungen-ohne-zustellmail).
    - Ausnahme: „Erstattung veranlasst für …“ von `rueckgabe@amazon.de`, wenn der Paketdienst den Karton zu Amazon zurückbringt („… zurückgesandt wird und nicht zugestellt werden konnte“). Der schon versendete Karton, der genau die erstatteten Artikel enthält, bekommt „Storniert“ mit dem Text „Zurück an Amazon“ (ohne Push, mit dem Event `parcel_tracker_status_changed`), und danach ändert keine Mail mehr etwas an ihm. Ist das nicht eindeutig (der Karton noch unbekannt, wirklich zugestellt oder der Artikel in mehreren Einträgen), ändert die Mail nichts. Alle anderen Mails von `rueckgabe@amazon.de` (eigene Rücksendungen) bleiben ignoriert.
    - Kündigt DHL eine „Amazon Sendung“ an und passt genau ein offenes Amazon-Paket dazu (gleicher Liefertag), übernimmt das Amazon-Paket die DHL-Nummer und fragt ab dann DHL ab. Ist die Zuordnung nicht eindeutig, entsteht ein eigenes Paket „Amazon-Sendung (DHL)“.

=== "eBay"

    - Pro eBay-Bestellung entsteht ein Paket mit der Nummer `EBAY` + Bestellnummer, benannt nach dem Artikel.
    - Die Kaufbestätigung („Bestellung bestätigt: …“, „Ihre Bestellung wurde bestätigt“) legt die Bestellung als „Bestellt“ an, mit dem Lieferzeitraum („Lieferung ca.: …“). Bei mehreren Artikeln heißt sie nach dem ersten, z. B. „… und 2 weitere Artikel“. Den Artikel liest der Import aus dem Text der Bestätigungen seit Herbst 2023. Aus älteren, auch „Ihre Bestellung ist eingegangen!“ und „Kauf bestätigt: …“, nimmt er ihn nur aus dem Betreff. Nennt der Betreff keinen, bleibt die Bestellung ohne Namen, bis die Versandmail ihn bringt. Nennt die erste Versandmail einen anderen Artikel als die Kaufbestätigung, heißt die Bestellung ab dann nach diesem (ein selbst vergebener Name bleibt). Ohne Kaufbestätigung beginnt die Bestellung wie bisher mit der ersten Versandmail.
    - Nur die Mails „Update zur Bestellung“ und „Zustellversuch“ nennen eine Sendungsnummer. Die 12-stelligen Artikelnummern werden nie als Sendungsnummer gelesen.
    - „Ihre Sendung ist jetzt beim Versanddienstleister!“ setzt „Versendet“ samt Lieferzeitraum („Lieferung ca.: Mi, 28. Jan - Do, 29. Jan“), „BESTELLUNG ZUGESTELLT“ und „PAKET ZUGESTELLT“ (seit v0.3.35) setzen „Zugestellt“. Die Wörter zählen überall im Betreff, so wie eBay sie schreibt (groß und mit Doppelpunkt) – auch hinter einem Symbol, „WG:“ oder einer Markierung des Mailservers wie „[EXTERN]“. Nennt die Mail den Artikel nicht, kommt der Name aus dem Betreff; den Verkäufer übernimmt der Import nie. „Update zur Bestellung“ setzt „Versendet“ samt Lieferzeitraum und übernimmt die Sendungsnummer, wenn sie ihren Paketdienst selbst verrät (DHL `00340…` oder `JJD…`, UPS, Hermes `H…`): Die Bestellung wird dann live beim Paketdienst abgefragt. Eine Nummer aus 12 oder 14 Ziffern kann zu mehreren Paketdiensten gehören und bleibt unberührt. „Zustellversuch: …“ (niemand wurde angetroffen) nimmt die Bestellung zurück auf „Versendet“, mit dem Text „Zustellung versucht“ und ohne Liefertag (ein späterer Tag, den der Paketdienst schon genannt hat, bleibt) und übernimmt die Sendungsnummer wie „Update zur Bestellung“. Andere eBay-Mails landen in „Nicht erkannt“.
    - Nennt die Mail den Versanddienstleister, zeigt die Karte ihn an („eBay · Versendet · via Hermes“, Attribut `shipping_carrier_hint`).
    - „Kauf … wurde abgebrochen“ (der Verkäufer hat dem Abbruch zugestimmt) setzt die Bestellung auf „Storniert“, solange sie noch nicht versendet ist. Die Mail nennt den abgebrochenen Artikel, deshalb gilt dieselbe Regel wie bei Amazon: Eine Bestellung mehrerer Artikel bleibt, wie sie ist. Die Anfrage „OK - Sie möchten den Kauf abbrechen“ wird nur als gelesen markiert, denn der Verkäufer kann noch ablehnen.

=== "AliExpress"

    - Pro AliExpress-Bestellung entsteht ein Paket mit der Nummer `ALI` + Bestellnummer (z. B. `sensor.paket_ali9999999999990000`), benannt nach dem Artikel. Den Namen des Händlers übernimmt die Integration nie.
    - Eine Bestellung bleibt ein Paket, auch wenn AliExpress sie in mehreren Sendungen verschickt. Eine Mail über mehrere Bestellungen („2 Bestellungen wurden bestätigt“) legt jede Bestellung an.
    - Den Schritt liest der Import aus dem Betreff. „Bestellauftrag bestätigt“, „Bestellbestätigung“ und „versandfertig“ setzen „Bestellt“. „Bestellung versandt“, „teilweise versandt“, „Vom Kurier abgeholt“, „Paket im Transit“, „In Ihrem Land / Ihrer Region angekommen“, „Neuer Lieferstatus“ und „Wird zugestellt“ setzen „Versendet“, seit v0.3.70 auch „Lager verlassen“ und „Sortierzentrum erreicht“. Im Verlauf steht dazu der Schritt, den AliExpress nennt, z. B. „Im Zielland angekommen“.
    - Ist dein AliExpress-Konto auf Englisch, kommen die Mails englisch: „Order …: order confirmed“ legt die Bestellung mit Artikelname an, „Order …: order shipped“ setzt „Versendet“, „Order …: collected by the carrier“ setzt „Versendet“ („Vom Kurier abgeholt“), „Package … is out for delivery“ setzt „In Zustellung“ für den Tag der Mail, „Package … has been delivered“ setzt „Zugestellt“. Andere englische Schritte fehlen noch als Beispielmail und landen in „Nicht erkannt“.
    - „Wird zugestellt“ heißt bei AliExpress nur, dass das Paket dem Versandunternehmen übergeben wurde. Es zählt deshalb nicht als heute, was auch immer im Text der Mail steht.
    - Nennt die Mail eine „Voraussichtliche Zustellzeit“, wird sie der Liefertag.
    - Die „Packstück“-Mails („Packstück … hat die Abflugregion verlassen“, „Packstück …: Vom Kurier abgeholt“, „Packstück …: In Ihrem Land / Ihrer Region“, „Packstück … hat eine Aktualisierung“), die gleichen Schritte mit „Paket …:“ statt „Packstück …:“ (dazu „Importverzollung gestartet“ und „im Versandzentrum“, seit v0.3.70 auch „Exportverzollung gestartet“, „Exportverzollung abgeschlossen“, „an Fluggesellschaft übergeben“, „Importverzollung abgeschlossen“ und „beim Zoll“) und „Zollabfertigung für … wurde beendet“ nennen die Sendungsnummer des Paketdienstes. „Hat eine Aktualisierung“ nennt keinen Schritt: Der Text im Verlauf bleibt, wie er war. Ist es eine DHL- oder Hermes-Nummer, übernimmt die Bestellung sie und wird ab dann live abgefragt (DHL mit API-Key). Es entsteht kein zweites Paket. Eine Nummer in einem anderen Format (z. B. `AP…`) lässt sich bei keinem Paketdienst abfragen: Dann zählt nur der Schritt aus der Mail.
    - Zu welcher Bestellung ein Packstück gehört, steht nur in den Links der Mail (sie werden gelesen, nie aufgerufen; es zählen nur Links zu aliexpress.com). Fehlen sie – etwa in einer von Hand weitergeleiteten Mail –, gilt dasselbe wie bei einer Carrier-Mail: Passt genau eine offene AliExpress-Bestellung, übernimmt sie die Nummer, sonst entsteht ein eigenes Paket „AliExpress-Sendung“ (siehe [Zusammenführen](#zusammenfuhren-carrier-mail-und-bestellung)).
    - Liegen mehrere Bestellungen im selben Paket, bekommt jede die Nummer. Der Paketdienst wird für dieses Paket nur einmal gefragt, es gibt eine Benachrichtigung für das Paket (sie nennt die erste Bestellung), und bei `sensor.pakete_heute`, `sensor.pakete_moeglich` und `sensor.pakete_zugestellt_heute` zählt es einmal. Das Event `parcel_tracker_status_changed` feuert für jede Bestellung. Die Karte zeigt sie als eine Zeile, siehe [Karte](karte.md#mehrere-bestellungen-in-einem-paket).
    - Oft kennt der Paketdienst die Nummer schon, während das Paket noch aus dem Ausland unterwegs ist, und meldet nur „angekündigt“. Seit v0.3.70 nimmt das eine AliExpress-Bestellung mit Sendungsnummer, die schon unterwegs ist (laut Mail oder laut Paketdienst), nicht mehr auf „Bestellt“ zurück: Du siehst „Versendet“ mit dem letzten bekannten Schritt, bis der Paketdienst etwas Neues meldet. Liegen mehrere Bestellungen in einem Paket, gilt das für alle, auch wenn eine Mail nur eine davon nennt. So fällt keine mehr aus der gemeinsamen Zeile. Ausnahme: Wenn du die Nummer von Hand einträgst und sie schon als eigenes Paket mit „angekündigt“ in der Liste steht, übernimmt die Bestellung beim Zusammenführen dessen Stand und zeigt „Bestellt“.
    - Nennt eine spätere Mail zu einer Bestellung eine zweite, andere Nummer, entsteht dafür ein eigenes Paket „AliExpress-Sendung“.
    - Steht die Nummer schon als eigenes Paket in der Liste? Ist es aus einer Mail entstanden, geht es in der Bestellung auf. Hast du es von Hand eingetragen oder als erhalten markiert, bleibt es, und die Bestellung übernimmt die Nummer nicht.
    - Gelesen werden auch „Packstück …: mit lokalem Kurier“ und „Packstück …: im Zielland / in der Zielregion“ (beide „Versendet“ mit dem Schritt als Text) und „Bestellung …: zugestellt“ („Zugestellt“). Aus den Mails vom Herbst 2024 kennt der Import außerdem „verzollt“, „im Lieferzentrum“ und „Zur Auslieferung bereit“ (alle „Versendet“). Mails ohne Neuigkeit zu einem Paket (Lieferneuigkeiten ohne Nummer, Coupon nach einer Verspätung, Rücksendung und Rückerstattung) werden nur als gelesen markiert.
    - Auch die Mails der letzten Meile werden gelesen: „Paket … ist versandbereit“ setzt „Bestellt“, „Paket … wird zugestellt“ setzt „In Zustellung“ für den Tag der Mail (anders als „Bestellung …: wird zugestellt“), „Paket … wurde zugestellt“ setzt „Zugestellt“. Die Mail kommt zwei bis drei Stunden nach der des Paketdienstes: Hat der die Zustellung schon gemeldet, bleibt seine Uhrzeit. „Lieferprobleme für Packstück …“ setzt die Bestellung (auch aus „In Zustellung“ zurück) auf „Versendet“ mit dem Text „Lieferprobleme“, bis die nächste Mail kommt. Nennt eine solche Mail keine Bestellung und eine Nummer, die kein Paketdienst kennt, setzt sie nichts.
    - „wie ist es gelaufen?“ mit dem Satz „Wir haben die Lieferung Ihrer Bestellung … bestätigt“ (mit der Bestellnummer aus dem Betreff) schließt die Bestellung mit dem Text „Lieferung bestätigt (laut AliExpress)“ – so wie eine [Bestellung ohne Zustellmail](#bestellungen-ohne-zustellmail): `assumed_delivered` ist `true`, keine Benachrichtigung, nicht „heute zugestellt“. Die Mail kommt oft erst Tage später und beweist keine Ankunft, sie fragt selbst, ob der Artikel schon da ist. Hat der Paketdienst die Zustellung schon gemeldet, ändert die Mail nichts: Dessen Zeitpunkt bleibt stehen. Dasselbe gilt, solange die Bestellung bei ihm abgefragt wird und sich dort in den letzten 3 Tagen etwas getan hat; steht sie länger unverändert, schließt die Mail sie.
    - „Stornierte Bestellung wegen überfälligem Versand“ (der Händler hat nicht rechtzeitig verschickt) setzt eine Bestellung, die noch nicht versendet ist, auf „Storniert“, wie bei Amazon.
    - Nur als gelesen markiert werden die Aufforderung zur Bewertung („Wie war Ihr Einkaufserlebnis?“), die Erinnerung „auf Bestätigung wird gewartet“ und „Your order … is closed“ (die Mail sagt nicht, ob die Bestellung abgeschlossen oder storniert wurde; sie kommt auch nach einem Streitfall oder einer Erstattung). Andere AliExpress-Mails landen in „Nicht erkannt“.
    - Bestellungen ohne Sendungsnummer, für die keine Bestätigung kommt, schließt die Integration von selbst: 3 Tage nach dem letzten Liefertag, ohne Liefertag nach 14 Tagen (siehe [Bestellungen ohne Zustellmail](#bestellungen-ohne-zustellmail)).

    Die AliExpress-Mails sind nach Beispielmails umgesetzt und im Alltag noch nicht bestätigt, siehe [Roadmap & Status](stand.md).

=== "Eventim"

    Eventim-Tickets, die per Post kommen, tauchen wie ein Paket in der Liste auf.

    - Gelesen werden nur die beiden Mails von `bestellstatus@eventim.de`: die Bestellbestätigung („Deine EVENTIM-Bestellung: … - Bestellnummer …“) und die Versandbenachrichtigung („eventim.de - Versandbenachrichtigung - Deine Bestellung Nr. …“).
    - Pro Bestellung entsteht ein Eintrag mit der Nummer `EVT` + Bestellnummer (z. B. `sensor.paket_evt999999901`), benannt nach der Veranstaltung. Bei mehreren Veranstaltungen in einer Bestellung steht „… und 1 mehr“ dahinter. Eine Bestellung bleibt ein Eintrag, auch wenn die Tickets in zwei Briefen kommen.
    - **Nur Postversand.** Eine Bestellung entsteht nur, wenn hinter „Liefermethode:“ ein Versand per Post steht (z. B. „Standardversand (Deutschland)“, Einschreiben, Wertbrief, Express). Tickets zum Selbstausdrucken oder fürs Handy (ticketdirect, print@home, Mobile Ticket) landen nie im Briefkasten, ebenso wenig ein Versand per E-Mail, ein Download, ein PDF oder eine Abholung oder Hinterlegung an der Abendkasse: Solche Bestellmails markiert der Import nur als gelesen.
    - Die Bestellbestätigung setzt „Bestellt“, ohne Liefertag. Eventim verschickt Tickets oft erst Wochen oder Monate nach der Bestellung.
    - Die Versandbenachrichtigung setzt „Versendet“ und rechnet den Lieferzeitraum aus „innerhalb von 2 bis 4 Werktagen“ ab dem Tag der Mail. Werktage sind Montag bis Samstag; Feiertage kennt der Import nicht.
    - **Keine Sendungsverfolgung.** Eventim nennt weder Paketdienst noch Sendungsnummer. Es gibt keine Abfrage, kein „Sendung verfolgen“ und kein „Bestellung öffnen“ (die Mails nennen keine Bestellseite, die ohne Anmeldung funktioniert).
    - **So endet die Bestellung:** Eine „Zugestellt“-Mail gibt es nie. Tipp auf der Karte auf [„Erhalten“](karte.md#erhalten), wenn die Tickets da sind. Sonst schließt die Integration die Bestellung von selbst, 3 Tage nach dem letzten Tag des Lieferzeitraums (siehe [Bestellungen ohne Zustellmail](#bestellungen-ohne-zustellmail)).
    - Solange nur „Bestellt“ dasteht, schließt die Integration die Bestellung nie von selbst. Ändert sich 30 Tage lang nichts, verschwindet sie wie jedes Paket aus der Liste; die Versandbenachrichtigung legt sie dann wieder an.
    - Käufer, Adresse, Veranstaltungsort, Plätze und Preise liest der Import nicht; Links in den Mails werden nie aufgerufen.

    Die Eventim-Mails sind nach Beispielmails umgesetzt und im Alltag noch nicht bestätigt, siehe [Roadmap & Status](stand.md). Gesehen wurde bisher nur „Standardversand (Deutschland)“.

=== "DHL"

    - Den Status liest der Import nur aus dem Betreff, siehe die Tabelle unter [Kein Key? Dann die DHL-Mails](dienste.md#kein-key-dann-die-dhl-mails).
    - Liegt das Paket zur Abholung bereit („… ist in der Filiale abholbereit“, „Ihr DHL Paket ist ab sofort abholbereit“, auch die Erinnerung „liegt seit 2 Tagen in der Filiale“), übernimmt der Import aus dem Block „Adresse“ bzw. „Adresse der Filiale“ die Filiale oder Packstation mit Straße als Abholort („Postfiliale 999, Beispielweg 12“), ohne Postleitzahl und Ort. Gebaut ist das nach Abholmails aus Filialen; für Packstation, Poststation und Paketshop gab es noch kein Beispiel, dort gilt dieselbe Form des Blocks als Annahme. Er steht auf der Karte, im Attribut `pickup_point` und in der Benachrichtigung. Beginnt der Block nicht mit einer Filiale, Packstation, Poststation oder einem Paketshop, bleibt der Abholort leer, so wird nie eine Empfängeradresse zum Abholort. Mit DHL-Key bleibt dieser Abholort, solange das Paket abholbereit ist: DHL selbst nennt nur den Ort. Einen letzten Abholtag übernimmt der Import nicht, weil die Mail nur „7 Werktage“ nennt.
    - Internationale Nummern liest er nicht nur mit „DE“ am Ende (`CQ…DE`), sondern auch Nummern aus anderen Ländern (z. B. `…BE`, `…NL`, seit v0.3.37), wie DHL sie bei Sendungen aus dem Ausland nennt (`LE…BE`, `LW…NL`). Das Paket wird ein DHL-Paket, und die Integration fragt es mit dem DHL-Key bei DHL ab. Solche Nummern zählen nur in Mails von DHL.
    - Neben den langen DHL-Nummern (`00340…`, `JJD…`, `CQ…DE`) liest er aus DHL-Mails auch Nummern mit 12 Ziffern – nur direkt nach „Ihre Sendungsnummer“ bzw. „Sendungsnummer“, weil 12 Ziffern allein auch eine eBay-Artikelnummer sein können. Mit DHL-Key fragt die Integration auch diese Nummern bei DHL ab.
    - **DHL eCommerce (Niederlande, seit v0.3.42):** Mails von `noreply@dhlecommerce.nl` legen ein DHL-Paket an. Die Nummer hat 20 Ziffern und beginnt mit `00` (SSCC). „Shipment on its way“ und „We will deliver soon“ setzen „Unterwegs“; andere Mails von diesem Absender legen die Nummer ohne Status an. Der Shop (aus „from … to you“) wird der Name des Pakets, wenn er eine Rechtsform trägt.
    - Solche 20-stelligen Nummern liest der Import auch aus Shop-Mails, aber nur direkt hinter einem Etikett („Sendungsnummer“, „Trackingnummer“, „DHL Trackingnummer“, „Shipment number“, „Tracking number“) und mit gültiger Prüfziffer. Steht direkt davor ein Wort, das mit „Rück“, „Retoure“ oder „Return“ beginnt (etwa „Rücksendung Sendungsnummer“, „Rückversand-Sendungsnummer“, „Retouren-Trackingnummer“ oder „Return label – Tracking number“), ist es ein Rücksendeetikett und die Nummer zählt nicht. In DHL-Mails genügt das Etikett „Sendungsnummer“. Jede so gefundene Nummer gilt als DHL-Nummer. Gehört sie einem anderen Paketdienst, meldet DHL „nicht gefunden“.
    - Steht im Textteil der Mail keine Nummer (er ist leer oder nennt sie nur in einem Link), liest der Import den HTML-Teil: dort auch die Nummer direkt unter „Sendungsstatus einsehen“ bzw. „Sendungsverlauf einsehen“, mit 12 Ziffern oder als Nummer aus dem Ausland (z. B. `LR…NL`, `JJATA…`). Pakete aus Österreich (`JJATA…`, 5 Buchstaben und 16 Ziffern, übergeben von der Österreichischen Post) liest er auch direkt hinter „Ihre Sendungsnummer“.
    - Bei einer Sendung aus dem Ausland nennt die DHL-Mail am Zustelltag („Ihre DHL Sendung kommt heute“) die Einfuhrabgaben: „Die Einfuhrabgaben i.H.v. 12,34€ (inkl. 7,50€ Auslagepauschale …) sind bei Zustellung, möglichst passend, in bar zu bezahlen.“ Der Import liest daraus den Betrag (den ersten, nicht die Gebühren in der Klammer), die Währung und ob „in bar“ dasteht. Sie stehen in den Attributen `customs_amount`, `customs_currency` und `customs_cash`, auf der Karte und in der Benachrichtigung „In Zustellung“ – bis das Paket zugestellt ist. Eine spätere Mail ohne den Satz ändert daran nichts.
    - DHL-Mails nennen im Betreff den Shop („Ihre Beispiel GmbH Sendung ist unterwegs“). Er wird der Name des Pakets, wenn er ein bekannter Shop ist oder eine Rechtsform trägt (GmbH, AG, OHG …) – nie der Name einer Privatperson. Der Name endet an der Rechtsform; was dahinter steht (ein Kürzel, eine Ansprechperson), wird nicht übernommen. Nur mit der Option **Absendernamen aus DHL-Mails ohne Firmenprüfung übernehmen** (Standard: aus) entfällt diese Prüfung, siehe [Datenschutz](datenschutz.md#absendernamen-aus-dhl-mails-ubernehmen).
    - Der Anzeigename eines Paketdienstes („DHL Paketankündigung“, „DHL Zustell-Update“) wird nie zum Namen: Ohne Shop heißt das Paket `DHL <Nummer>`. Nennt der Betreff eine Firma des Paketdienstes selbst („Ihre DHL Paket (Austria) GmbH c/o … Sendung“), gibt es ebenfalls keinen Namen.
    - Trägt ein Paket aus einer älteren Version noch so einen Namen, ersetzt ihn die nächste Mail, die einen Shop nennt – aber nur, wenn der Name aus einem Paketdienst (DHL, DPD, GLS, Hermes, UPS, Deutsche Post) und Wörtern einer Benachrichtigung besteht und sonst nichts enthält („DHL Paketankündigung“, „DHL Zustell-Update“, „DPD Versandinfo“, „DHL Paket“). Jeder andere Name bleibt, auch „Hermes“, „DHL Express“ oder „Paket“: Er kann selbst vergeben sein.
    - Eine „Amazon Sendung“ landet beim passenden Amazon-Paket, siehe [Zusammenführen](#zusammenfuhren-carrier-mail-und-bestellung).
    - Einlieferungsbelege („Einlieferungsbeleg“ im Betreff) legen ein versendetes Paket an, siehe [Versendete Pakete](#versendete-pakete-einlieferungsbelege).
    - Abholcodes liest der Import nie.

=== "DPD"

    - DPD Deutschland (`noreply@service.dpd.de`): Die Ankündigung „Bald ist Ihr DPD Paket da“ liefert neben der Paketnummer den Versender als Namen des Pakets – nur eine Firma mit Rechtsform oder einen bekannten Shop, nie eine Privatperson – und die Lieferschätzung.
    - Aus „Ihre Sendung stellen wir in 1-2 Werktagen zu“ wird eine Lieferspanne, gerechnet ab dem Tag der Mail. Werktage sind Montag bis Samstag; Feiertage kennt der Import nicht.
    - „Ihre Sendung stellen wir am nächsten Werktag zu“ zählt als ein Werktag.
    - Das Paket steht damit auf „Angekündigt“, bis die DPD-Abfrage den Status liefert. Die Schätzung bleibt, bis die DPD-Abfrage selbst einen Tag nennt oder das Paket zugestellt bzw. abholbereit ist.
    - Die Mails danach setzen den Status aus dem Betreff: „Zwischen 14:06 und 15:06 Uhr kommt Ihr DPD Paket“ setzt „In Zustellung“ für den Tag der Mail mit diesem Zeitfenster, „Ihr Paket ist da!“ setzt „Zugestellt“, „Im Pickup Paketshop wartet Ihr DPD Paket auf Sie“ setzt „Abholbereit“.
    - Der Empfänger und der Paketshop aus der Mail werden nie gelesen.
    - Alle anderen Mails von DPD Deutschland legen nur das Paket an.
    - DPD Österreich (`no_reply@dpd.at`): „Ein DPD Paket für dich“ legt das Paket an, „Ihr DPD Paket kommt zwischen 13:00 und 14:00 Uhr“ setzt „In Zustellung“ für den Tag der Mail mit diesem Zeitfenster (seit v0.3.35), „Neuigkeiten zu deinem Paket“ meldet die Zustellung. Mehr unter [Österreich und Schweiz](dienste.md#osterreich-und-schweiz).

=== "GLS"

    - „Dein Paket wird in wenigen Tagen zugestellt“ setzt „Unterwegs“ samt Liefertag und Zeitfenster, „Dein Paket hat Deutschland erreicht“ setzt „Unterwegs“.
    - „Dein GLS Paket kommt heute!“ setzt „In Zustellung“ für den Tag der Mail.
    - „Dein Paket wurde … zugestellt“ setzt „Zugestellt“ – liegt das Paket im PaketShop zur Abholung bereit, „Abholbereit“.
    - „Dein Paket wird an dem gewünschten Ort abgestellt“ legt das Paket nur an („Angekündigt“) und setzt nie einen Status zurück.
    - Die Paketnummer liest der Import nur direkt nach „Paketnummer“ bzw. „Sendungsnummer“ (11 Ziffern). In Mails, die GLS selbst geschickt hat, darf eine Prüfziffer als zwölfte Ziffer folgen; gespeichert wird die Nummer ohne sie. Nennt eine solche Mail keine Nummer, zählt die aus dem Link `gls-group.eu/track/…`.
    - Der Versender wird nur dann zum Namen, wenn es ein bekannter Shop ist oder der Name eine Rechtsform trägt (z. B. GmbH, AG, KG, e.K.) – Namen privater Absender übernimmt die Integration nie. Der Name endet an der Rechtsform: Aus „Beispiel Handels OHG (AT-B2C) Erika Musterfrau“ wird „Beispiel Handels OHG“.
    - Abstellort, Zustelladresse, Empfängername, Telefonnummer und Referenzen übernimmt die Integration nie – weder in Attribute noch ins Log.
    - Versandmails von Shops ohne Paketnummer (z. B. „Versand Ihrer Bestellung“) landen in „Nicht erkannt“.

=== "Hermes"

    - „Information zur Zustellung an den gebuchten WunschAblageort“ (die Sendung wurde gerade angekündigt) setzt „Angekündigt“.
    - „Ihre Hermes Sendung ist auf dem Weg“ setzt „Unterwegs“ samt Liefertag und Zeitfenster.
    - „Deine Sendung kommt heute.“ setzt „In Zustellung“ mit dem Zeitfenster, „… Haustürzustellung“ setzt „Zugestellt“.
    - Nennt eine Mail einen neuen Tag („Neuer Zustelltermin am …“, „Neuer Zustellversuch am …“), steht das Paket wieder auf „Unterwegs“ mit diesem Tag und, wenn genannt, dem Zeitfenster. Sagt der Betreff „zugestellt“ oder „kommt heute“, gilt der Betreff.
    - „… wurde an deinen WunschAblageort zugestellt“ setzt „Zugestellt“.
    - Mails über einen gescheiterten Zustellversuch („… konnte nicht zugestellt werden“, „nicht zugestellt“, „Zustellversuch“) setzen keinen Status, solange sie keinen neuen Tag nennen (siehe oben). Den liefert dann die Hermes-Abfrage.
    - Der Shop aus der Mail wird nur dann zum Namen, wenn es ein bekannter Shop ist (z. B. Amazon, eBay, Otto, Zalando) und das Paket noch keinen Namen hat – Namen privater Absender übernimmt die Integration nie.
    - Den Text des Wunsch-Ablageorts übernimmt die Integration nie – weder in Attribute noch ins Log.
    - Alte Amazon-Versandmails mit Hermes-Nummer hängen die Nummer an das Amazon-Paket; ab dann fragt es Hermes ab.

=== "Hermes Einrichtungs Service"

    - Mails von `hes.de` legen ein Paket „Hermes Einrichtungs Service“ an; danach fragt die Integration die Sendungsverfolgung von myhes.de ab. Die Nummer (21 Ziffern) kommt aus dem Link zu myhes.de, aus „Sendungsnummer:“ oder aus dem Betreff; die Leerzeichen darin fallen weg.
    - „Auftragseingang deiner Sendung …“ setzt „Angekündigt“. Jede andere HES-Mail setzt keinen Status, keinen Liefertag und kein Zeitfenster: Sie legt das Paket nur an bzw. lässt es gleich neu abfragen. Status, Liefertag, Zeitfenster und Zustellung kommen von myhes.de – ein aus einem unbekannten Betreff geratenes „Zugestellt“ würde die Abfrage für immer beenden.
    - „Deine Sendung von:“ wird zum Namen, solange das Paket noch keinen hat (bei einer Firma bis zur Rechtsform: „Beispiel Matratzen GmbH (Hammer)“ wird „Beispiel Matratzen GmbH“).
    - „Sendung verfolgen“ führt zu myhes.de.

## Versendete Pakete (Einlieferungsbelege)

Verschickst du selbst ein Paket, schickt dir DHL einen Einlieferungsbeleg. Auch den kann der Import lesen. Das Paket steht dann als **versendet** in der Liste und wird wie jedes andere verfolgt, nur dass es nicht zu dem zählt, was bei dir ankommt.

**Was erkannt wird**

- Mails von `dhl.de`, in deren Betreff „Einlieferungsbeleg“ steht, auch weitergeleitet („WG:“, „Fwd:“).
- Der Beleg der **Zustellkraft** (an der Haustür abgegeben) ist mit einer echten Mail geprüft. Belege aus der **Filiale oder dem Shop** und von der **Packstation** erkennt der Import am selben Muster, mit echten Mails geprüft ist das noch nicht.
- Das Paket bekommt den Status „unterwegs“, als Zeit gilt der Abgabezeitpunkt aus dem Beleg.
- Kennt die Integration die Nummer schon (etwa aus der Abfrage bei DHL), wird dieses Paket zu einem versendeten. Keine Mail macht es wieder zu einem erwarteten. Hast du die Richtung von Hand festgelegt (siehe unten), ändert auch der Beleg sie nicht.
- Wie bei jeder Mail bestimmt die Zuordnung der Mail, wem das Paket gehört, siehe [Pakete Personen zuordnen](#pakete-personen-zuordnen).

**Von Hand, bei jedem Paketdienst**

Für Pakete ohne Beleg (Hermes, DPD, GLS, UPS …) oder ohne Mail-Import trägst du ein versendetes Paket selbst ein:

- Auf der Karte beim [Hinzufügen](karte.md#paket-hinzufugen) unter **Richtung** „Habe ich verschickt“ wählen, oder über den Dienst `parcel_tracker.add_parcel` mit `outgoing: true` (siehe [Dienste](sensoren.md#parcel_trackeradd_parcel)).
- Ein Paket, das schon in der Liste steht, machst du in der aufgeklappten Zeile mit „Als versendet markieren“ zu einem versendeten, mit „Als erwartet markieren“ wieder zu einem erwarteten (Dienst `parcel_tracker.set_outgoing`). Das löst keine Meldung aus. Diese Wahl gilt: Keine spätere Mail, auch kein Einlieferungsbeleg, dreht sie wieder um.
- Bestellungen (Amazon, eBay, AliExpress, Eventim) und Geschenke lassen sich nicht als versendet markieren.

Ein so eingetragenes Paket verhält sich genau wie eins aus einem Beleg.

**Wie ein versendetes Paket sich verhält**

- Es steht auf der Karte mit dem Schild „Versendet“ in der normalen Liste, ohne Knopf „Erhalten“, ohne Code, ohne Geschenkbox, ohne Abholort und Abholfrist und ohne Zoll.
- Es zählt in keinem Zählsensor (heute, unterwegs, möglich, zugestellt heute, abholbereit) und steht in keiner `parcels`-Liste. Einen Kalendereintrag gibt es nicht.
- Es ist nie ein Geschenk.
- Eine Meldung bekommst du **einmal**: wenn das Paket beim Empfänger zugestellt ist oder dort zur Abholung bereitliegt. Voraussetzung ist, dass bei den [Benachrichtigungen](benachrichtigungen.md#ereignisse) „Zugestellt“ gewählt ist. Alle anderen Meldungen entfallen.
- Dass es angekommen ist, erfährt die Integration nur mit [DHL-API-Key](dienste.md#dhl-api-key-anlegen) oder wenn du auf der Karte „Details über 17track holen“ antippst. Ohne Key und ohne 17track bleibt das Paket auf „unterwegs“, bis du es löschst oder es nach 30 Tagen ohne Änderung aus der Liste fällt.

**Filterregel:** Die Belege kommen von `noreply@dhl.de`. Steht diese Adresse oder die ganze Domain `dhl.de` in deiner [Filterregel](#filterregel-anlegen), kommen sie ohne Änderung an.

!!! question "Belege anderer Paketdienste gesucht"
    Gebaut ist bisher nur der DHL-Beleg. Mit einer echten Mail geprüft ist nur der Beleg der Zustellkraft. Für **Hermes, DPD, GLS und UPS** sowie für die **DHL Packstation** und die **DHL Filiale** fehlen noch echte Belege. Wenn du so einen hast, reich ihn anonymisiert ein: [Beispielmails einreichen](hilfe.md#beispielmails-einreichen).

## Bestellungen ohne Zustellmail

Verschickt ein Marketplace-Händler selbst, kommt vom Shop oft keine „Zugestellt“-Mail. Damit so eine Bestellung nicht für immer als „Versendet“ mit überschrittenem Termin stehen bleibt, schließt die Integration sie von selbst.

**Wann?**

- Der letzte Liefertag liegt mehr als 3 volle Tage zurück, und seitdem hat keine Mail die Bestellung verändert.
- Ohne jeden Liefertag: 14 Tage nach der letzten Änderung.
- Nur bei Bestellungen, zu denen niemand gefragt werden kann: ohne Sendungsnummer – oder mit einer Nummer, für die es mit den aktuellen Einstellungen gar keine Abfrage gibt (UPS ohne eingerichtete API, DHL ohne API-Key) und die auch nicht über 17track verfolgt wird.
- Lässt sich der Paketdienst fragen, bleibt die Bestellung offen – auch wenn er die Nummer noch nicht kennt oder gerade nicht erreichbar ist. Sie endet dann mit seiner Antwort, einer Mail, „Erhalten“ oder nach 30 Tagen ohne Änderung.

**Was passiert dann?**

- Die Bestellung bekommt den Status „Zugestellt“ mit dem Text „Abgeschlossen ohne Zustellbestätigung“ und dem Attribut `assumed_delivered` (dann `true`, sonst `false`).
- Die Karte zeigt „Abgeschlossen (ohne Zustellbestätigung)“.
- Wie jedes zugestellte Paket verschwindet die Bestellung nach der eingestellten Zahl von Tagen.
- Es gibt keine Benachrichtigung.
- Die Bestellung zählt nicht bei `sensor.pakete_zugestellt_heute` und `delivered_today` mit. Wann sie wirklich ankam, weiß niemand; `delivered_at` bleibt leer.

**Kommt später doch eine Mail,** gilt die Mail, wenn sie neuer ist als das Letzte, was die Bestellung beim Abschließen wusste: Eine Mail mit einem anderen Status – etwa einem neuen Liefertag – öffnet die Bestellung wieder, auch wenn sie nach einer Pause erst nach dem Abschließen gelesen wird. Eine noch ältere Mail ändert nichts. Versendet Amazon von einer abgeschlossenen Bestellung nur einen Teil, öffnet die Mail nur diese Sendung wieder: Der Rest (`…P2`) erscheint gleich als „Abgeschlossen (ohne Zustellbestätigung)“, bis die nächste Sendung ihn übernimmt.

**Hat die Bestellung eine Sendungsnummer,** wird sie weiter abgefragt, sobald das möglich ist (etwa nach dem Eintragen des DHL-Keys). Meldet der Paketdienst etwas, gilt seine Antwort statt der Annahme. Eine „Zugestellt“-Mail trägt den echten Zeitpunkt in jedem Fall nach (ohne nachträgliche Benachrichtigung).

Das gilt für Amazon, eBay, AliExpress und Eventim. Eine Eventim-Bestellung, die nur „Bestellt“ ist, schließt sich nie von selbst: Ihre Tickets werden oft erst viel später verschickt.

Weißt du selbst, dass das Paket da ist? Dann tipp auf der Karte auf [„Erhalten“](karte.md#erhalten). Eine offene Bestellung zählt dann als heute zugestellt und wartet nicht mehr. Eine schon abgeschlossene Bestellung wird nur bestätigt: Sie zählt nicht als heute zugestellt.

## Zusammenführen: Carrier-Mail und Bestellung

Oft kommen zu einem Paket zwei Mails: eine vom Shop, eine vom Paketdienst. Die Integration macht daraus ein Paket, wenn die Zuordnung eindeutig ist.

Eine Carrier-Mail (DHL „Amazon Sendung“, GLS, Hermes, UPS) gehört zu **genau einem** offenen Amazon-, eBay- oder AliExpress-Paket ohne Sendungsnummer, wenn

- die Mail den Shop nennt (Amazon, eBay, AliExpress) oder die Shop-Mail diesen Versanddienstleister genannt hat, **und**
- der Liefertag passt (gleicher Tag oder innerhalb des Lieferzeitraums; ohne Tag: genau ein Paket unterwegs). Passt bei keinem Paket der Tag genau und nennt die Mail Amazon, genügt bei einem schon versendeten Amazon-Paket auch ein Tag bis zu 2 Tage davor oder 1 Tag danach: Amazon nennt vorsichtshalber eher einen späten Tag, der Paketdienst kündigt meist einen Tag früher an. Das gilt nicht, wenn Amazons Mail einen anderen Versanddienstleister genannt hat, und nicht für eBay und AliExpress.

Das Shop-Paket übernimmt dann die Sendungsnummer und fragt ab da den Paketdienst ab (Attribute `tracking_ref` und `tracking_carrier`). Passt es nicht eindeutig, entsteht ein eigenes Paket.

Eine Carrier-Mail, die Amazon nennt, kommt nie zu einer Amazon-Bestellung, deren Sendungen alle der Verkäufer selbst verschickt („Versand durch Verkäufer“, erkennbar an Amazons Sendungs-ID mit „D“ am Anfang): Dessen Paketdienst nennt den Verkäufer, nie Amazon. Bleibt nach diesem Ausschluss genau eine andere passende Bestellung übrig, bekommt sie die Mail. Den noch nicht versandten Rest einer aufgeteilten Bestellung bekommt sie erst, wenn Amazon ihn als Sendung meldet. Die Mail vom Paketdienst des Verkäufers findet eine solche Bestellung weiter über den Versanddienstleister, den die Shop-Mail genannt hat, oder über die Marke; Letzteres nur, wenn sie eine Firma nennt und der Artikeltitel mit deren Namen beginnt oder die Firma der Händler ist, den Amazons Mails nennen (Bedingungen im Kasten darunter).

??? note "Carrier-Mail nennt die Marke oder den Händler statt des Shops"
    Nennt die Carrier-Mail statt des Shops die Marke oder den Händler („Ihre Beispielhandel e.K. Sendung kommt heute“), gehört sie nur zu einem offenen **Amazon-Paket** ohne Sendungsnummer – nie zu einem eBay-Paket –, und nur, wenn

    - genau ein offenes Amazon-Paket dazu passt: sein Titel beginnt mit allen Wörtern der Marke, oder Amazons Mails nennen für alle seine Artikel genau diesen Händler, als Firma mit Rechtsform („Verkauf durch Beispielhandel e.K.“). Eine Bestellung oder Sendung mit Artikeln mehrerer Händler (oder von Amazon und einem Händler) wird nie über den Händler gefunden, denn welches Paket von wem kommt, sagen die Mails nicht. Über den Händler gefunden wird außerdem nur ein Paket, das der Händler laut Amazon selbst verschickt (alle Sendungs-IDs mit „D“ am Anfang). Über die Marke gefunden wird nur ein Paket ohne Sendungs-ID oder mit lauter „D“-IDs: Einen Karton, den Amazon selbst verschickt, kündigt der Paketdienst als Amazon-Sendung an, auch wenn ein anderer Händler den Artikel verkauft. „Verkauf durch …“ steht auch bei „Versand durch Amazon“, und so ein Paket kommt nie mit dem Paketdienst des Händlers; dessen Mail gehört dann zu einer anderen Bestellung, etwa aus seinem eigenen Shop. Kommt die Mail des Paketdienstes vor Amazons „Versendet“, ist sie zunächst ein eigenes Paket und wird bei der Zustellung zusammengeführt. Grenze: Verschickt derselbe Händler am selben Tag auch ein Paket aus seinem eigenen Webshop, kann dessen Mail der Amazon-Bestellung zugeordnet werden.
    - dieses Paket keinen anderen Versanddienstleister nennt und
    - der Tag der Mail im Liefertag oder Lieferzeitraum des Pakets liegt, bei einem schon versendeten Paket auch bis zu 2 Tage davor oder 1 Tag danach (fehlt ein Tag, muss das Paket schon „Versendet“ sein).

    Die Marke ist der Firmenname ohne Rechtsform: ein Wort ab 4 Buchstaben oder mehrere Wörter, ganze Wörter, Groß- und Kleinschreibung egal. Ein einzelnes Wort aus genau 4 Buchstaben ist oft ein gewöhnliches Wort („Glas GmbH“, „Koch GmbH“), mit dem auch fremde Titel beginnen; darüber wird deshalb nur ein Paket mit lauter „D“-IDs gefunden. Beim Händler muss sein Name ohne Rechtsform genau die Marke sein („BEISPIELHANDEL UG“ passt zu „Beispielhandel GmbH“, „Beispielhandel Nord GmbH“ nicht). Allerweltswörter allein („Neu GmbH“, „Smart Home GmbH“) und bekannte Shops (IKEA, Otto, Zalando …) zählen nicht. Für „In Zustellung“ und „Zugestellt“ gilt der Tag, an dem die Mail kam; eine Zustellmail macht aus einem nur bestellten Paket nie ein zugestelltes. Passt etwas davon nicht, entsteht ein eigenes Paket.

??? note "Das Carrier-Paket gibt es schon als eigenes Paket"
    Kam die Shop-Mail erst später, bleiben es zunächst zwei Einträge. Wird ein Carrier-Paket zugestellt, das aus einer Mail entstanden ist, prüft die Integration noch einmal nach denselben Regeln, ob es zu genau einem offenen Amazon-, eBay- oder AliExpress-Paket ohne Sendungsnummer gehört – so, als käme seine „Zugestellt“-Mail jetzt: mit dem Paketdienst, dem Firmennamen aus der Carrier-Mail und dem Tag der Zustellung.

    - Nennt die Bestellung einen Liefertag oder Lieferzeitraum, muss der Tag der Zustellung darin liegen oder höchstens 3 Tage davor oder danach – auch dann, wenn die Bestellung den Paketdienst oder die Carrier-Mail den Shop genannt hat.

    - Passt es eindeutig, übernimmt das Shop-Paket Sendungsnummer, Verlauf und Zustellzeitpunkt und gilt als zugestellt. Das eigene Carrier-Paket samt Sensor verschwindet.
    - Gemeldet wird die Zustellung nur einmal: mit dem Carrier-Paket; stand dessen Meldung noch aus oder gab es keine, weil das Carrier-Paket vorher keinen Status hatte, mit dem Shop-Paket.
    - Einen Namen, den du dem Carrier-Paket selbst gegeben hast, übernimmt das Shop-Paket.
    - Bei mehreren passenden Bestellungen passiert nichts.
    - Pakete, die von Hand eingetragen oder von Hand als [erhalten](karte.md#erhalten) markiert wurden, fasst die Integration nie zusammen.
    - Geprüft wird genau einmal, mit dem Stand zum Zeitpunkt der Zustellung: Eine Bestellung, die eine Mail erst nach der Zustellung verändert hat (später bestellt oder versendet), kommt nicht infrage, und was beim ersten Mal nicht eindeutig war, wird später nicht doch noch zusammengeführt. Das gilt auch für Pakete, die beim Update schon zugestellt in der Liste stehen.

## Ohne Postfach: Mail per HTTP übergeben

Für Fortgeschrittene. Hast du Paketmails schon in einem eigenen Werkzeug (n8n, Node-RED, ein Skript), kannst du sie einzeln an Home Assistant übergeben. Ein Paket-Postfach brauchst du dafür nicht.

Der Import liest die Mail genau wie eine aus dem Postfach: Eine erkannte Mail zählt nur einmal (Message-ID), und eine Mail, die älter als 14 Tage ist, wird nicht gelesen. Eine nicht erkannte Mail kannst du nach einem Update noch einmal übergeben, wenn sie ab v0.3.34 übergeben wurde.

1. In Home Assistant unter **Profil → Sicherheit** ein **langlebiges Zugriffstoken** anlegen.
2. Die komplette Mail als Quelltext (RFC 822, `.eml`) per `POST` an `/api/parcel_tracker/import_mail` schicken – unverändert als Inhalt der Anfrage und mit dem Token in der Kopfzeile `Authorization`.

```sh
curl -H "Authorization: Bearer <Token>" --data-binary @mail.eml \
  http://homeassistant.local:8123/api/parcel_tracker/import_mail
```

Wie das in n8n aussieht, steht im Rezept [Mail aus n8n übergeben](rezepte.md#9-mail-aus-n8n-ubergeben).

### Was zurückkommt

Die Antwort ist JSON, z. B.:

```json
{"result": "recognized", "parcels": ["00340999999999999911"]}
```

`parcels` nennt die Pakete, die die Mail angelegt oder geändert hat (bei einem Paket, das in einer Bestellung aufging, die Bestellung). `result` sagt, was aus der Mail wurde:

| `result` | Bedeutung |
|---|---|
| `recognized` | gelesen und angewendet |
| `unrecognized` | keine Sendung erkannt |
| `ignored` | Werbung oder Konto-Mail |
| `stale` | älter als 14 Tage |
| `duplicate` | diese Mail wurde schon gelesen und angewendet |

Fehler erkennst du am Statuscode:

| Code | Wann |
|---|---|
| 401 | ohne gültiges Token |
| 400 | leere Anfrage |
| 415 | Formular-Upload (`curl -F`) statt der Mail als Inhalt |
| 413 | Mail über 16 MB |
| 503 | Paket Tracker ist nicht geladen |

??? question "Warum gibt es dafür keinen Dienst?"
    Home Assistant gibt jeden Dienstaufruf samt Daten als Ereignis weiter. Die Mail stünde dann in der Recorder-Datenbank. Der Inhalt einer HTTP-Anfrage geht dagegen nur an den Import und wird nicht gespeichert.

## Was aus den Mails übernommen wird

Der Import übernimmt nur:

- Bestell- bzw. Sendungsnummer,
- einen auf 60 Zeichen gekürzten Artikeltitel,
- den Namen eines Shops oder einer Firma (nur bis zur Rechtsform, nie den einer Privatperson und nie den Anzeigenamen eines Paketdienstes; das gilt auch für die Absenderzeile „Von:“ einer UPS-Mail und den Versender in der Ankündigung von DPD). Einzige Ausnahme: die Option [Absendernamen aus DHL-Mails übernehmen](datenschutz.md#absendernamen-aus-dhl-mails-ubernehmen),
- Status, Liefertag und Zeitfenster,
- bei einer DHL-Sendung aus dem Ausland den Betrag der Einfuhrabgaben, seine Währung und ob bar gezahlt werden soll (nicht den Satz selbst),
- den Versanddienstleister,
- nur mit eingeschalteter Option und nur im Arbeitsspeicher: den Zustell-Code.

Adresse, Name, Telefonnummer, eBay-Käufer- und Verkäufernamen, Wunsch-Ablageort bzw. Abstellort, Referenzen, Preise und Mail-Inhalte landen weder in Attributen noch im Log.

Mehr dazu unter [Datenschutz](datenschutz.md).

## Für Fortgeschrittene: eigenes Postfach im Heimnetz

Statt eines zusätzlichen Postfachs beim Mailanbieter kannst du das Paket-Postfach auch selbst betreiben.

**Die Idee:** Bei dir zu Hause läuft ein kleiner Mailserver, z. B. dovecot in einem Container. Ein Werkzeug wie imapfilter holt nur die Paketmails aus deinen echten Postfächern und legt sie dort ab. Home Assistant kennt nur den lokalen Server.

**Was es bringt:** Home Assistant kennt kein Passwort eines echten Postfachs, und du brauchst weder ein weiteres Konto noch Weiterleitungsregeln beim Anbieter.

**Was es kostet:** Die echten Zugangsdaten liegen weiterhin in deinem Netz – auf dem Rechner mit dem Werkzeug statt in Home Assistant. Dazu kommt ein Dienst mehr, den du pflegst und aktuell hältst. Es lohnt sich, wenn dein Anbieter keine Weiterleitungsregeln kennt oder du kein weiteres Konto anlegen willst. Sonst ist das [eigene Paket-Postfach beim Anbieter](#einrichten) der einfachere Weg.

**Einstellungen in Paket Tracker:**

| Feld | Wert |
|---|---|
| **IMAP-Server** | lokaler Name oder IP-Adresse des Servers, z. B. `nas` oder `192.168.178.20` |
| **Port** | der Port deines Servers, meist 993 |
| **Verbindung** | „Verschlüsselt, Zertifikat nicht prüfen“ bei einem selbstsignierten Zertifikat. „Unverschlüsselt“ nur, wenn der Server kein TLS anbietet. |
| **Benutzername**, **Passwort**, **Ordner** | die des lokalen Postfachs |

Ein NAS mit einem Mailserver-Paket oder ein Docker-Host kann dasselbe. Von uns getestet ist bisher kein solcher Aufbau. Ein Beispiel aus der Community mit Einrichtungsskript steht [weiter unten](#beispiel-aus-der-community-dovecot-und-imapfilter-im-container). Läuft ein anderer Aufbau bei dir, ist deine Konfiguration als [GitHub-Issue](https://github.com/SoerenKaiser99/parcel_tracker/issues) willkommen.

**Einfacher mit n8n oder Node-RED:** Läuft eines der beiden schon bei dir, brauchst du gar keinen Mailserver. Übergib die Mails per `POST /api/parcel_tracker/import_mail`, siehe [Ohne Postfach: Mail per HTTP übergeben](#ohne-postfach-mail-per-http-ubergeben).

### Beispiel aus der Community: dovecot und imapfilter im Container

!!! note "Von einem Nutzer beigesteuert"
    Beitrag von Hanutawii ([Issue #26](https://github.com/SoerenKaiser99/parcel_tracker/issues/26)). Der Aufbau läuft bei ihm, von uns getestet ist er nicht. Fragen und Verbesserungen gern im Issue.

**Die Idee:** Ein kleiner LXC-Container (bei ihm Debian 13 auf Proxmox) mit dovecot als lokalem Postfach. imapfilter schaut alle 5 Minuten in die echten Postfächer (bei ihm Posteo und iCloud) und kopiert nur die Paketmails hinein. Home Assistant kennt nur das lokale Postfach.

```text
Posteo-Posteingang ─┐
iCloud-Posteingang ─┼─ imapfilter (alle 5 Min) ──► Dovecot "pakete" (nur LAN) ──► Paket Tracker
weitere ...        ─┘
```

- Home Assistant kennt keine Zugangsdaten eines echten Postfachs.
- Nach außen ist kein Port offen, alle Verbindungen gehen nur hinaus.
- Doppelte erkennt das Skript an der Message-ID. Die Quellpostfächer bleiben unverändert.
- Paket Tracker verschiebt verarbeitete Mails in `Paket-Tracker-Verarbeitet`. Die Prüfung auf Doppelte schaut deshalb in beide Ordner.
- Im lokalen Postfach werden Mails nach 30 Tagen gelöscht, in beiden Ordnern.

**Voraussetzungen:**

- ein Host für LXC-Container, z. B. Proxmox,
- ein Container mit Debian 12 oder 13; 1 Kern, 256 MB RAM und 2 GB Platte reichen,
- am besten eine feste IP-Adresse für den Container,
- für iCloud und Gmail je ein [App-Passwort](#app-passworter).

**Einrichtung:**

1. Den LXC-Container anlegen (Debian 12 oder 13) und ihm eine feste IP-Adresse geben.
2. Das Skript (unten) in den Container kopieren und als root ausführen: `bash paket-postfach-setup.sh`.
3. Das Skript fragt nach den Quellpostfächern (Server, Benutzer, Passwort) und nach einem neuen Passwort für das lokale Postfach `pakete`. Bei iCloud und Gmail braucht es ein App-Passwort.
4. In Paket Tracker unter **Konfigurieren → E-Mail-Import** eintragen:

    | Feld | Wert |
    |---|---|
    | **IMAP-Server** | die IP-Adresse des Containers |
    | **Port** | `993` |
    | **Verbindung** | „Verschlüsselt, Zertifikat nicht prüfen“ |
    | **Benutzername** | `pakete` |
    | **Passwort** | das eben vergebene lokale Passwort |
    | **Ordner** | `INBOX` |

**Stolperfallen, auf die er gestoßen ist:**

- **imapfilter → lokales dovecot:** imapfilter schaltet von selbst auf STARTTLS und lehnt dann das selbstsignierte Zertifikat ab (`certificate verify failed`). Abhilfe im Skript: `options.starttls = false`. Die Quellpostfächer laufen trotzdem über SSL auf Port 993.
- **Home Assistant → dovecot:** Mit Zertifikatsprüfung bricht die Verbindung mit `unknown ca` ab. Dafür gibt es die Verbindung „Verschlüsselt, Zertifikat nicht prüfen“.
- **Nur der Posteingang:** Das Skript durchsucht in den Quellpostfächern nur den Posteingang. Wer Paketmails per Regel in andere Ordner verschiebt, ergänzt diese Ordner in der `config.lua`.
- **Schlagwörter bei iCloud:** Eine frühere Version markierte kopierte Mails im Quellpostfach mit einem Schlagwort. iCloud speichert das, findet es bei der Suche aber nicht wieder, dadurch wurde dieselbe Mail alle 5 Minuten neu kopiert. Jetzt prüft das Skript lokal per Message-ID.
- **Gelesene Mails:** Paket Tracker liest nur ungelesene Mails. imapfilter übernimmt beim Kopieren aber „gelesen“ aus dem Quellpostfach. Deshalb markiert das Skript kopierte Mails lokal wieder als ungelesen.
- **Ordner `Paket-Tracker-Verarbeitet`:** Prüft man Doppelte nur im Posteingang, wird jede verarbeitete Mail bei jedem Lauf neu kopiert. Deshalb prüft das Skript in beiden Ordnern.
- **`Mailbox doesn't exist` im Log** (Hinweis eines weiteren Nutzers): Bis Paket Tracker die erste Mail abgelegt hat, gibt es den Ordner `Paket-Tracker-Verarbeitet` noch nicht, und imapfilter meldet bei jedem Lauf `NO [NONEXISTENT] Mailbox doesn't exist: Paket-Tracker-Verarbeitet`. Das ist harmlos und verschwindet von selbst. Wer die Meldung gar nicht erst sehen will, legt den Ordner einmal im Container an: `doveadm mailbox create -u pakete Paket-Tracker-Verarbeitet`.
- **Absendersuche bei iCloud:** Die IMAP-Suche von iCloud findet nur Wortanfänge, `myhermes.de` in `noreply@paketankuendigung.myhermes.de` also nicht. Das Skript holt deshalb die Absender der letzten Tage selbst und vergleicht lokal. Die Einträge der Absenderliste stehen ohne `@` davor, damit auch Subdomains passen.
- **Absender fehlt?** In `/etc/imapfilter/config.lua` in der Liste `absender` ergänzen.

Nützlich: die Logs mit `journalctl -u paket-mail.service -n 50`, sofort abholen mit `systemctl start paket-mail.service`.

**Drei Hinweise von uns:**

- Die Absenderliste des Skripts enthält nicht jeden Absender, den Paket Tracker liest (es fehlt z. B. `pickup-point@amazon.de`): Ergänze die Liste `absender` in `/etc/imapfilter/config.lua` um alle Absender aus der Tabelle unter [Filterregel anlegen](#filterregel-anlegen).
- Im Container spricht imapfilter mit dovecot unverschlüsselt über Port 143. Das ist in Ordnung, solange es dabei bleibt: Die Verbindung geht nur an `127.0.0.1` und verlässt den Container nicht. dovecot lauscht aber auf allen Netzwerkschnittstellen (`listen = *`) und nimmt nach diesem Skript auch Anmeldungen ohne Verschlüsselung an. Home Assistant deshalb immer über Port 993 mit „Verschlüsselt, Zertifikat nicht prüfen“ verbinden, nie über Port 143 „Unverschlüsselt“.
- Der Container hält die Passwörter deiner echten Postfächer (Dateien unter `/etc/imapfilter/`, nur für root lesbar, Modus 600). Home Assistant kennt nur das lokale Passwort. Schütze den Container entsprechend: keine weiteren Dienste darin, Updates einspielen, Zugang und Sicherungen so behandeln wie die Zugangsdaten selbst.

??? example "paket-postfach-setup.sh"
    ```bash
    #!/usr/bin/env bash
    # =============================================================================
    # Paket-Postfach im Heimnetz für die HA-Integration "Paket Tracker"
    #
    # Echte Postfächer (Posteo, iCloud, GMX, ...) --imapfilter--> lokales Dovecot
    # --> Home Assistant liest nur dieses lokale Postfach.
    #
    # - kopiert nur Paketmails (Absenderliste unten), alles andere bleibt, wo es ist
    # - Doppelte werden über die Message-ID erkannt, die Quellpostfächer bleiben
    #   unverändert (Schlagwörter funktionieren z. B. bei iCloud nicht zuverlässig)
    # - kopierte Mails werden lokal als ungelesen markiert, damit Paket Tracker
    #   sie verarbeitet, auch wenn sie im Quellpostfach schon gelesen sind
    # - nur ausgehende Verbindungen, kein Port nach außen nötig
    #
    # Getestet auf Debian 13 (Dovecot 2.4) im Proxmox-LXC, läuft auch mit Dovecot 2.3.
    # Als root im frischen Container ausführen: bash paket-postfach-setup.sh
    # =============================================================================
    set -euo pipefail
    export LC_ALL=C.UTF-8 DEBIAN_FRONTEND=noninteractive

    # ---- Einstellungen ----------------------------------------------------------
    INTERVALL="5min"      # wie oft abgeholt wird
    TAGE=3                # nur Mails der letzten X Tage berücksichtigen
    AUFBEWAHRUNG=30       # Mails im lokalen Postfach nach X Tagen löschen
    ABSENDER=(              # Teil der Absenderadresse, ohne @ davor (dann passen auch Subdomains)
      'shipment-tracking@amazon.de'
      'versandbestaetigung@amazon.de'
      'order-update@amazon.de'
      'dhl.de'
      'dhlecommerce.nl'
      'myhermes.de'
      'hermesworld.com'
      'dpd.de'
      'gls-pakete.de'
      'ups.com'
    )
    # -----------------------------------------------------------------------------

    [ "$(id -u)" -eq 0 ] || { echo "Bitte als root ausführen."; exit 1; }

    echo ">> Pakete installieren"
    apt-get update -qq
    apt-get install -y -qq dovecot-imapd imapfilter >/dev/null

    install -d -m 700 /etc/imapfilter

    echo
    echo "Quellpostfächer angeben, aus denen Paketmails geholt werden sollen."
    echo "Beispiele: posteo.de, imap.mail.me.com (iCloud, App-Passwort nötig),"
    echo "           imap.gmx.net, imap.web.de, imap.gmail.com (App-Passwort nötig)"
    QUELLEN_LUA=""
    N=0
    while true; do
      read -rp "IMAP-Server von Postfach $((N+1)) (leer = fertig): " SRV
      [ -z "$SRV" ] && break
      N=$((N+1))
      read -rp  "  Benutzername / Adresse: " USR
      read -rsp "  Passwort (bzw. App-Passwort): " PW; echo
      printf '%s\n' "$PW" > "/etc/imapfilter/quelle${N}.pass"
      QUELLEN_LUA+="  IMAP { server = '${SRV}', port = 993, username = '${USR}',
             password = pw('/etc/imapfilter/quelle${N}.pass'), ssl = 'auto' },
    "
    done
    [ "$N" -ge 1 ] || { echo "Kein Quellpostfach angegeben, Abbruch."; exit 1; }

    read -rsp "Neues Passwort für das lokale Postfach 'pakete' (kommt in HA): " LOCAL_PASS; echo
    printf '%s\n' "$LOCAL_PASS" > /etc/imapfilter/lokal.pass
    chmod 600 /etc/imapfilter/*.pass

    echo ">> Lokalen Mailnutzer 'pakete' anlegen"
    id pakete &>/dev/null || useradd -m -s /usr/sbin/nologin pakete
    echo "pakete:${LOCAL_PASS}" | chpasswd

    echo ">> Dovecot konfigurieren"
    DV=$(dovecot --version | awk '{print $1}')
    if dpkg --compare-versions "$DV" ge 2.4; then
      cat > /etc/dovecot/local.conf <<'EOF'
    # Dovecot 2.4 – nur IMAP, Maildir im Home, Login per Linux-User
    protocols = imap
    listen = *
    mail_driver = maildir
    mail_path = ~/Maildir
    mail_inbox_path =
    auth_allow_cleartext = yes
    EOF
    else
      cat > /etc/dovecot/local.conf <<'EOF'
    # Dovecot 2.3 – nur IMAP, Maildir im Home, Login per Linux-User
    protocols = imap
    listen = *
    mail_location = maildir:~/Maildir
    disable_plaintext_auth = no
    EOF
    fi
    systemctl restart dovecot

    echo ">> imapfilter konfigurieren"
    ABSENDER_LUA=$(printf "  '%s',\n" "${ABSENDER[@]}")

    cat > /etc/imapfilter/config.lua <<EOF
    options.timeout   = 120
    options.subscribe = true
    -- Lokale Verbindung ohne STARTTLS, sonst scheitert sie am selbstsignierten
    -- Zertifikat. Die Quellpostfächer laufen trotzdem über SSL (Port 993).
    options.starttls  = false
    options.info      = false   -- keine "Fetched field"-Zeilen im Log

    local function pw(datei)
      local h = assert(io.open(datei))
      local p = h:read('*l')
      h:close()
      return p
    end

    local quellen = {
    ${QUELLEN_LUA}}

    local lokal = IMAP {
      server   = '127.0.0.1',
      port     = 143,
      username = 'pakete',
      password = pw('/etc/imapfilter/lokal.pass'),
    }

    -- Teil des Absenders, hier ergänzen wenn etwas fehlt
    local absender = {
    ${ABSENDER_LUA}
    }

    -- Paket Tracker verschiebt verarbeitete Mails in diesen Ordner
    local VERARBEITET = 'Paket-Tracker-Verarbeitet'

    local function passt(from)
      from = from:lower()
      for _, a in ipairs(absender) do
        if from:find(a:lower(), 1, true) then return true end
      end
      return false
    end

    -- Doppelte über die Message-ID erkennen, in beiden lokalen Ordnern
    local function schon_da(mid)
      if #lokal.INBOX:contain_field('Message-ID', mid) > 0 then return true end
      local ok, n = pcall(function()
        return #lokal[VERARBEITET]:contain_field('Message-ID', mid)
      end)
      return ok and n > 0
    end

    -- Absender selbst vergleichen statt per Server-Suche: iCloud findet z. B.
    -- "myhermes.de" in "noreply@paketankuendigung.myhermes.de" nicht
    local function abholen(konto)
      for _, msg in ipairs(konto.INBOX:is_newer(${TAGE})) do
        local mbox, uid = table.unpack(msg)
        local from = mbox[uid]:fetch_field('From') or ''
        if passt(from) then
          local mid = (mbox[uid]:fetch_field('Message-ID') or ''):match('<[^>]+>')
          if mid and not schon_da(mid) then
            Set({ msg }):copy_messages(lokal.INBOX)
            -- lokal als ungelesen markieren, damit Paket Tracker sie verarbeitet
            lokal.INBOX:contain_field('Message-ID', mid):unmark_seen()
            print('kopiert: ' .. from:gsub('^From:%s*', ''))
          end
        end
      end
    end

    for _, konto in ipairs(quellen) do
      abholen(konto)
    end

    lokal.INBOX:is_older(${AUFBEWAHRUNG}):delete_messages()
    pcall(function() lokal[VERARBEITET]:is_older(${AUFBEWAHRUNG}):delete_messages() end)
    EOF
    chmod 600 /etc/imapfilter/config.lua

    echo ">> systemd-Timer einrichten (alle ${INTERVALL})"
    cat > /etc/systemd/system/paket-mail.service <<'EOF'
    [Unit]
    Description=Paketmails ins lokale Postfach kopieren
    After=network-online.target dovecot.service
    Wants=network-online.target

    [Service]
    Type=oneshot
    Environment=HOME=/root
    ExecStart=/usr/bin/imapfilter -c /etc/imapfilter/config.lua
    EOF

    cat > /etc/systemd/system/paket-mail.timer <<EOF
    [Unit]
    Description=Paketmails regelmäßig abholen

    [Timer]
    OnBootSec=2min
    OnUnitActiveSec=${INTERVALL}
    Persistent=true

    [Install]
    WantedBy=timers.target
    EOF

    systemctl daemon-reload
    systemctl enable --now paket-mail.timer >/dev/null

    echo ">> Erster Lauf"
    if systemctl start paket-mail.service; then
      journalctl -u paket-mail.service -n 20 --no-pager -o cat
      echo
      echo "Fertig."
    else
      echo "Erster Lauf fehlgeschlagen. Details mit:"
      echo "  imapfilter -v -c /etc/imapfilter/config.lua"
      exit 1
    fi

    IP=$(hostname -I | awk '{print $1}')
    cat <<EOF

    In Home Assistant (Paket Tracker) eintragen:
      IMAP-Server:  ${IP}
      Benutzer:     pakete
      Passwort:     das eben vergebene lokale Passwort
      Ordner:       INBOX
      Verbindung:   verschlüsselt ohne Zertifikatsprüfung (Port 993)

    Nützlich:
      Logs:           journalctl -u paket-mail.service -n 50
      Sofort abholen: systemctl start paket-mail.service
      Absender:       /etc/imapfilter/config.lua
    EOF
    ```
