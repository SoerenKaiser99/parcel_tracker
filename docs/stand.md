# Roadmap & Status

Was ist umgesetzt, was ist von Testern bestätigt, was ist noch ungetestet? Diese Seite sagt es offen.

Die Änderungen jeder Version stehen auf der [Release-Seite](https://github.com/SoerenKaiser99/parcel_tracker/releases).

!!! info "HACS-Standardkatalog"
    Seit dem 4. November 2026 steht Paket Tracker im Standardkatalog von HACS ([hacs/default#11781](https://github.com/hacs/default/pull/11781)). Du findest ihn in HACS über die Suche, siehe [Installation](installation.md).

## Von Testern bestätigt

| Funktion | Stand |
|---|---|
| Hermes Live-Abfrage | umgesetzt; von einem Tester mit einer aktuellen Sendung bestätigt |
| GLS-Live-Abfrage | umgesetzt; von einem Tester mit einem echten Paket bestätigt |
| 17track | umgesetzt; Abfrage von einem Tester bestätigt (das Kontingent wird einmal belastet, die Karte füllt sich) |
| Von Hand weitergeleitete Mails | umgesetzt; von einem Tester bestätigt |
| Eigener Ordner im Postfach (Mail-Import liest genau den eingetragenen Ordner) | umgesetzt (v0.3.29); von einem Tester bestätigt ([Issue #18](https://github.com/SoerenKaiser99/parcel_tracker/issues/18)) |
| Ablage-Ordner bei Postfächern mit INBOX-Präfix (Hosting-Postfächer) | umgesetzt (v0.3.33); von einem Tester bestätigt ([Issue #25](https://github.com/SoerenKaiser99/parcel_tracker/issues/25)) |

## Umgesetzt

| Funktion | Stand |
|---|---|
| DHL (offizielle API) | umgesetzt |
| DPD (öffentliche Sendungsverfolgung) | umgesetzt |
| E-Mail-Import Amazon, DHL, UPS | umgesetzt |
| Hermes-Mails | umgesetzt |
| eBay-Mails | umgesetzt |
| GLS-Mails | umgesetzt |
| DPD-Ankündigung „Bald ist Ihr DPD Paket da“ (Versender als Name, Lieferschätzung in Werktagen) | umgesetzt nach anonymisierten Beispielmails eines Testers |
| Mails von GLS Österreich und DPD Österreich, internationale DHL-Nummern (`CQ…DE`) | umgesetzt nach anonymisierten Beispielmails von Testern |
| Benachrichtigungen (Optionen und Blueprint) | umgesetzt, an Benachrichtigungs-Entitäten und klassische Dienste (z. B. Pushover) |
| Geschenkmodus (v0.3.40): Schalter, Option „Wer darf Geschenke sehen?“, Kennzeichen am Paket, Karte mit Geschenkbox, Dienst `set_gift` | umgesetzt, durch automatische Tests abgedeckt; im Alltag noch nicht bestätigt, siehe [Wie ihr helfen könnt](mithelfen.md) |
| Land (Deutschland, Österreich, Schweiz) | umgesetzt für PLZ-Länge und GLS-Abfrage |
| Bestellungen ohne Zustellmail (Amazon, eBay, AliExpress, Eventim) | umgesetzt: Ein zugestelltes Carrier-Paket schließt die passende Bestellung, überfällige Bestellungen, zu denen kein Paketdienst gefragt werden kann, werden „Abgeschlossen ohne Zustellbestätigung“ |

## Umgesetzt, aber noch nicht bestätigt

!!! warning "Hier fehlt noch die Bestätigung aus dem Alltag"
    Diese Funktionen sind gebaut und durch automatische Tests abgedeckt. Mit echten Paketen oder echten Zugangsdaten hat sie noch niemand bestätigt. Läuft dabei etwas anders als beschrieben: [Fehler melden](hilfe.md#fehler-melden).

| Funktion | Was fehlt |
|---|---|
| UPS Live-Status (offizielle API) | noch nicht mit echten Zugangsdaten getestet (UPS-Freischaltung ausstehend) |
| AliExpress-Mails (Bestellungen, Sendungsnummer des Paketdienstes aus den „Packstück“-Mails) und Mails über Apples „E-Mail-Adresse verbergen“ | umgesetzt nach Beispielmails ([Issue #15](https://github.com/SoerenKaiser99/parcel_tracker/issues/15)); im Alltag noch nicht bestätigt |
| Eventim-Tickets mit Postversand (Bestellbestätigung und Versandbenachrichtigung von `bestellstatus@eventim.de`) | umgesetzt nach Beispielmails (v0.3.30); gesehen wurde bisher nur „Standardversand (Deutschland)“, andere Liefermethoden wie Einschreiben oder Express sind ohne Beispiel gebaut |
| Knopf „Erhalten“ und Dienst `parcel_tracker.mark_delivered` (ein Paket von Hand als erhalten markieren) | umgesetzt (v0.3.30); im Alltag noch nicht bestätigt |
| 17track: Anreicherung bei DPD und GLS | noch ohne Live-Fall (bei einem DHL-Paket live gesehen) |
| Personen zuordnen (v0.3.41, [#39](https://github.com/SoerenKaiser99/parcel_tracker/issues/39)): Person aus den Kopfzeilen der Mail erkennen, Karte mit Auswahl „Gehört“ und Filter `person`, Dienst `set_owner`, Meldungen nur an den Besitzer | umgesetzt, durch automatische Tests abgedeckt; mit echten Mails verschiedener Anbieter noch nicht bestätigt, siehe [Wie ihr helfen könnt](mithelfen.md) |
| DHL eCommerce (v0.3.42): Mails von `noreply@dhlecommerce.nl`, 20-stellige Nummern (SSCC) | umgesetzt nach anonymisierten Beispielmails; im Alltag noch nicht bestätigt, siehe [Wie ihr helfen könnt](mithelfen.md) |
| Land Österreich: GLS-Abfrage | mit echten Paketen noch nicht getestet |
| Land Österreich: DPD-Abfrage über die öffentliche Paketsuche von mydpd.at | umgesetzt, durch automatische Tests abgedeckt; mit wenigen echten Paketen geprüft. mydpd.at hat einen Bot-Schutz, der Abfragen ablehnen kann; dann kommt der Status weiter aus den Mails |
| Versendete Pakete (v0.3.48): DHL-Einlieferungsbeleg aus Filiale/Shop, Packstation und Zustellkraft, Schild „Versendet“, eine Meldung bei Zustellung | umgesetzt, durch automatische Tests abgedeckt; nur der Beleg der Zustellkraft ist mit einer echten Mail geprüft, Filiale/Shop und Packstation nach demselben Muster ungeprüft; im Alltag noch nicht bestätigt, siehe [Versendete Pakete](mail-import.md#versendete-pakete-einlieferungsbelege) |

## Offen

| Vorhaben | Stand |
|---|---|
| Push-Schnittstelle von DHL (DHL meldet Statusänderungen von sich aus) | geprüft, nicht umgesetzt: Laut DHL müsste sie jeder Nutzer selbst bei DHL beantragen. Die Integration fragt deshalb weiter ab |
| **Barcode-Scan** (Wunsch aus [Issue #2](https://github.com/SoerenKaiser99/parcel_tracker/issues/2)) | Sendungsnummer mit der Handykamera vom Label erfassen – geplant über den Scanner der Home-Assistant-App bzw. die Barcode-Erkennung des Browsers, ohne Fremdbibliothek. Braucht Beispiel-Scans je Paketdienst, weil auf den Labels oft mehr als die Sendungsnummer steht |
| **International** | Karte auch auf Englisch, weitere Amazon-Länder im Mail-Import, nationale Paketdienste (Beispiele: Österreichische Post, Royal Mail, PostNL, USPS) – erst sinnvoll mit anonymisierten Beispielmails von Testern aus den jeweiligen Ländern |
| **Zielgruppe pro Geschenk (`visible_to`)** (Wunsch aus [Issue #64](https://github.com/SoerenKaiser99/parcel_tracker/issues/64)) | Teilweise erledigt: Seit v0.3.45 nennt `gift_for` die Personen, die ein Geschenk nicht sehen. Offen ist der umgekehrte Weg, ein Geschenk nur bestimmten Personen zu zeigen |
| **Mailbox per OAuth/Microsoft Graph** (Wunsch aus [Issue #65](https://github.com/SoerenKaiser99/parcel_tracker/issues/65)) | Das Paket-Postfach über OAuth und Microsoft Graph lesen statt per IMAP mit Passwort |
| **Zählsensoren ohne Geschenke** (Wunsch aus [Issue #64](https://github.com/SoerenKaiser99/parcel_tracker/issues/64)) | Zählvarianten, die Geschenke nicht mitzählen. Bis dahin lassen eigene Templates Geschenke über `gift` in den Listen weg |
| **Einlieferungsbelege weiterer Paketdienste** | Gesucht werden echte, anonymisierte Belege von Hermes, DPD, GLS, UPS sowie der DHL Packstation und der DHL Filiale: [Beispielmails einreichen](hilfe.md#beispielmails-einreichen) |
| **Absender aus der DHL-Abfrage** | Den Absender eines DHL-Pakets aus der offiziellen API übernehmen, statt ihn nur aus den Mails zu lesen |

Was in Österreich und der Schweiz heute geht und was nicht, steht unter [Österreich und Schweiz](dienste.md#osterreich-und-schweiz).

## Verworfen

| Vorhaben | Grund |
|---|---|
| Amazon per Konto-Anmeldung | verworfen zugunsten des Mail-Imports |
| DHL ohne offizielle Schnittstelle (Webseite auslesen, Login mit dem Kundenkonto) | bewusst nicht eingebaut, siehe [DHL](dienste.md#kein-key-dann-die-dhl-mails) |

## Mithelfen

Was gerade am meisten hilft – welche Funktionen eine Bestätigung brauchen und welche Beispielmails fehlen –, steht auf der Seite [Wie ihr helfen könnt](mithelfen.md).

- **Fehler gefunden?** [Fehler melden](hilfe.md#fehler-melden) – mit der Diagnose-Datei.
- **Eine Mail wird nicht erkannt?** [Beispielmails einreichen](hilfe.md#beispielmails-einreichen) – nur anonymisiert.
