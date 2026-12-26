# Wie ihr helfen könnt

Paket Tracker ist eine öffentliche Beta. Vieles ist gebaut und automatisch getestet, aber längst nicht alles ist mit echten Paketen und echten Mails bestätigt. Diese Seite sagt, **was gerade am meisten hilft**.

*Stand: 27. Dezember 2026, Version 0.3.71. Die Liste wird mit jeder Version aktualisiert.*

!!! tip "Die schnellste Hilfe"
    Du nutzt eine der Funktionen unten und sie läuft? Dann reicht ein Satz: **Was** du genutzt hast, **mit welcher Version**, und **ob es gepasst hat**. Auch „läuft einfach“ ist eine Rückmeldung, die zählt.

## 1. Bestätigen: Läuft das bei dir?

Diese Funktionen sind fertig, aber im Alltag noch von niemandem oder nur von einer Person bestätigt.

### Paketdienste

| Was | Was wir wissen wollen | Wohin |
|---|---|---|
| **UPS mit eigenem Entwicklerzugang** | Kommt der Live-Status? Stimmt das Monatsbudget? Bisher hatte niemand echte Zugangsdaten. | [Fehler melden](hilfe.md#fehler-melden) oder im Forum |
| **DHL mit API-Key: Zeitfenster** | Zeigt die Karte „Heute 14:00–16:00 Uhr“, wenn DHL ein Zeitfenster nennt? | im Forum |
| **DHL mit API-Key: Verlauf ohne HTML** | Liegt ein Paket in der Packstation, schickte DHL den Text mit einem Link, und die Karte zeigte ihn roh. Steht jetzt nur noch „Die Sendung liegt in der Packstation … zur Abholung bereit.“ da, auch bei einem Paket, das schon vor dem Update so in der Liste stand? Neu seit v0.3.34. | [Issue #18](https://github.com/SoerenKaiser99/parcel_tracker/issues/18) |
| **Hermes: Paket im PaketShop** | Wechselt das Paket auf „Abholbereit“, sobald es im PaketShop liegt, und kommt die Benachrichtigung? Springt es nach dem Abholen auf „Zugestellt“? Neu seit v0.3.29, ohne echtes Paket gebaut. | [Issue #18](https://github.com/SoerenKaiser99/parcel_tracker/issues/18) |
| **GLS in Österreich** | Liefert die Abfrage mit Land „Österreich“ Status und Verlauf? | [Issue #3](https://github.com/SoerenKaiser99/parcel_tracker/issues/3) |
| **GLS: 12-stellige Nummer mit „Automatisch“** | Wird die Nummer aus der GLS-Mail erkannt, ohne dass du „GLS“ auswählst? | im Forum |
| **17track bei DPD und GLS** | Füllt „Details über 17track holen“ Ort und Verlauf nach? Bisher nur bei DHL gesehen. | im Forum |
| **Symbol „Sendung verfolgen“** | Führt es bei GLS, Hermes und UPS direkt zu deinem Paket? Bei DHL ist das bestätigt. | im Forum |
| **DHL aus Österreich (`JJATA…`)** | Entsteht aus der DHL-Paketankündigung für ein Paket, das die Österreichische Post zustellt, ein Paket mit der `JJATA…`-Nummer? Neu seit v0.3.71. | [Issue #103](https://github.com/SoerenKaiser99/parcel_tracker/issues/103) |
| **iCloud+ „E-Mail-Adresse verbergen“** | Werden Mails von Paketdiensten an eine verborgene Adresse mit `@icloud.com`-Absender erkannt? Neu seit v0.3.71. | [Issue #116](https://github.com/SoerenKaiser99/parcel_tracker/issues/116) |
| **DPD Österreich (mydpd.at)** | Zeigt ein DPD-Paket mit Land „Österreich“ Status und Verlauf von mydpd.at? Springt es im Paketshop auf „Abholbereit“ und nach dem Abholen auf „Zugestellt“? Nennt mydpd.at ein Zeitfenster? Neu seit v0.3.70 (Beitrag von blizzard7987). | [PR #102](https://github.com/SoerenKaiser99/parcel_tracker/pull/102) |
| **Zugestellte Pakete „0“ Tage** | Verschwindet ein zugestelltes Paket mit der Einstellung 0 um Mitternacht, und bleibt es bis dahin in der Liste? Neu seit v0.3.56. | [simon42](https://community.simon42.com/t/93418) |

### E-Mail-Import

| Was | Was wir wissen wollen | Wohin |
|---|---|---|
| **AliExpress** | Erscheint die Bestellung mit Artikelname und Zustelltag? Wird nach der „Packstück“-Mail live beim Paketdienst abgefragt? Werden die Mails „Vom Kurier abgeholt“ und „Packstück … hat eine Aktualisierung“ erkannt? Landet eine Mail bei den nicht erkannten? |
| **UPS My Choice (`mcinfo@ups.com`)** | Steht das Paket nach „Ihr Paket ist unterwegs!“ und „Paket ist morgen für die Zustellung terminiert“ auf „Versendet“, mit Tag, Zeitfenster und Absender? Springt es mit „heute für die Zustellung terminiert“ auf „In Zustellung“ und mit „wurde zugestellt“ auf „Zugestellt“ mit Uhrzeit (neu seit v0.3.61)? Gebaut nach vier Beispielmails. Eine Mail zu einem neuen Zustelldatum fehlt noch. | [Issue #37](https://github.com/SoerenKaiser99/parcel_tracker/issues/37) |
| **Amazon: Karton geht an Amazon zurück** | Steht ein versendeter Karton nach der Mail „Erstattung veranlasst für …“ von `rueckgabe@amazon.de` auf „Storniert“ mit „Zurück an Amazon“, wenn der Paketdienst ihn nicht zustellen konnte? Bleiben alle anderen Erstattungsmails ohne Wirkung? Neu seit v0.3.64 (Beitrag von benep). | [PR #90](https://github.com/SoerenKaiser99/parcel_tracker/pull/90) |
| **Amazon: eine Bestellung in mehreren Kartons** | Bekommt jeder Karton einen eigenen Eintrag mit seinen Artikeln, und bleibt der Rest als „…P2“ auf „Bestellt“, bis er versendet wird? Steht ein Teilstorno als eigener Eintrag „Storniert“, ohne Push? Neu seit v0.3.63 (Beitrag von benep). | [PR #87](https://github.com/SoerenKaiser99/parcel_tracker/pull/87) |
| **Amazon: Artikelname als Paketname** | Heißt eine Amazon-Bestellung nach dem vollen Titel des ersten Artikels, mit „(+N)“ für weitere Artikel? Stimmt der Name auch bei Teillieferungen? Neu seit v0.3.57. | [PR #80](https://github.com/SoerenKaiser99/parcel_tracker/pull/80) |
| **Galaxus** | Heißt das Paket nach der Mail „Dein Paket ist auf dem Weg zu dir“ wie der Artikel? Wie sieht die Mail aus, wenn mehrere Artikel in einem Paket sind? Kommen Mails aus Österreich oder der Schweiz genauso? Gebaut nach einer Beispielmail aus Deutschland, neu seit v0.3.60. | [Issue #83](https://github.com/SoerenKaiser99/parcel_tracker/issues/83) |
| **Eventim** | Erscheint eine Ticketbestellung mit Postversand als „Bestellt“ mit dem Namen der Veranstaltung? Setzt die Versandbenachrichtigung „Versendet“ und den Lieferzeitraum? Bleiben Bestellungen mit print@home, ticketdirect oder Mobile Ticket draußen? Neu seit v0.3.30. | im Forum |
| **Erkannte Mails löschen** | Verschwinden alte Mails aus `Paket-Tracker-Verarbeitet` nach der eingestellten Zeit, und bleiben alle anderen Ordner unberührt? Welcher Mailanbieter? Neu seit v0.3.46, ohne echten Mailserver gebaut. | im Forum |
| **Eigener Mailserver im Heimnetz (Port, ohne Zertifikatsprüfung)** | Klappt die Verbindung mit eigenem Port und „Verschlüsselt, Zertifikat nicht prüfen“ oder „Unverschlüsselt“? Welcher Server läuft bei dir (dovecot, ein NAS, …)? Neu seit v0.3.32, ohne echten Mailserver gebaut. | im Forum |
| **Apple „E-Mail-Adresse verbergen“** | Werden so weitergereichte Mails von Amazon, DHL, DPD, GLS, Hermes, UPS oder eBay erkannt? Mit echten Mails geprüft ist bisher nur AliExpress. | im Forum |
| **DHL: „liegt am gewünschten Ablageort“** | Springt das Paket mit dieser Mail auf „Zugestellt“? | [Issue #9](https://github.com/SoerenKaiser99/parcel_tracker/issues/9) |
| **DHL: „wird gleich zugestellt“** | Zählt das Paket mit dieser Mail als heute, und steht „Wird gleich zugestellt“ als eigene Zeile im Verlauf? | im Forum |
| **DHL: „Sendungs-Update“ nach einer Verzögerung** | Übernimmt das Paket den neuen Zustelltag? | [Issue #11](https://github.com/SoerenKaiser99/parcel_tracker/issues/11) |
| **DPD: „Bald ist Ihr DPD Paket da“** | Stimmen Name und Liefertage? | [Issue #6](https://github.com/SoerenKaiser99/parcel_tracker/issues/6) |
| **Amazon: „Versuchte Zustellung“** | Verschwindet die Bestellung danach aus „heute“? | im Forum |
| **Bestellungen ohne Zustellmail** | Schließt sich eine überfällige Bestellung nach drei Tagen als „Abgeschlossen (ohne Zustellbestätigung)“? Verschwindet ein Doppel, wenn das Paket des Paketdienstes zugestellt wird? | im Forum |
| **Mail per HTTP übergeben** (n8n, Node-RED) | Kommt die Mail an, und stimmt die Antwort? | im Forum |
| **DPD: die Mails nach der Ankündigung** | Setzen „Zwischen … und … Uhr kommt Ihr DPD Paket“, „Ihr Paket ist da!“ und „Im Pickup Paketshop wartet Ihr DPD Paket auf Sie“ „In Zustellung“ mit Zeitfenster, „Zugestellt“ und „Abholbereit“? Neu seit v0.3.34 (Beitrag von benep). | im Forum |
| **eBay: „Update zur Bestellung“ und „Zustellversuch“** | Übernimmt die Bestellung die Sendungsnummer aus der Mail und wird danach live beim Paketdienst abgefragt? Neu seit v0.3.34 (Beitrag von benep). | im Forum |
| **Hermes: „Deine Sendung kommt heute.“ und neuer Zustelltermin** | Steht das Paket mit Zeitfenster auf „In Zustellung“? Übernimmt es nach einem gescheiterten Zustellversuch den neuen Tag? Neu seit v0.3.34 (Beitrag von benep). | im Forum |
| **Nicht erkannte Mails erneut einlesen** | Liest der Import eine Mail aus `Paket-Tracker-Nicht-erkannt` nach einem Update noch einmal, wenn du sie ungelesen zurück in den gelesenen Ordner schiebst ([so geht's](hilfe.md#eine-mail-wird-nicht-erkannt))? Gilt für Mails, die ab v0.3.34 gelesen wurden. Neu seit v0.3.34 (Beitrag von benep). | im Forum |
| **eBay: „Paket zugestellt“** | Steht die Bestellung nach der Mail „📦PAKET ZUGESTELLT: …“ auf „Zugestellt“, mit dem Artikel aus dem Betreff als Namen? Neu seit v0.3.35. | [Issue #32](https://github.com/SoerenKaiser99/parcel_tracker/issues/32) |
| **DPD Österreich: „Ihr DPD Paket kommt zwischen … Uhr“** | Steht das Paket mit dieser Mail auf „In Zustellung“, heute mit dem Zeitfenster aus dem Betreff? Neu seit v0.3.35. | [Issue #31](https://github.com/SoerenKaiser99/parcel_tracker/issues/31) |
| **Amazon: „Paket zur Abholung bereit“** | Steht die Bestellung nach der Mail von `pickup-point@amazon.de` auf „Abholbereit“, mit Abholort und letztem Abholtag auf der Karte und in der Benachrichtigung? Ist „Abholung am …“ in deiner Mail wirklich der letzte Abholtag? Gilt das auch für Amazon Locker und Counter? Neu seit v0.3.36. | [Issue #33](https://github.com/SoerenKaiser99/parcel_tracker/issues/33) |
| **DHL: Sendungsnummern aus anderen Ländern** | Entsteht aus einer DHL-Mail mit einer Nummer des Absenderlands (z. B. `LE…BE`, `LW…NL`) ein Paket, und zeigt es mit DHL-Key den Live-Status? Neu seit v0.3.37. | [Issue #34](https://github.com/SoerenKaiser99/parcel_tracker/issues/34) |
| **DHL eCommerce (Niederlande)** | Legen Mails von `noreply@dhlecommerce.nl` ein DHL-Paket mit der 20-stelligen Nummer an und setzen „Unterwegs“? Zeigt es mit DHL-Key den Live-Status? Neu seit v0.3.42 ([Issue #62](https://github.com/SoerenKaiser99/parcel_tracker/issues/62)). | [Issue #62](https://github.com/SoerenKaiser99/parcel_tracker/issues/62) |
| **Versendete Pakete (DHL-Einlieferungsbeleg)** | Steht ein Paket, das du in der Filiale, im Shop oder an der Packstation abgegeben hast, nach dem Einlieferungsbeleg mit dem Schild „Versendet“ in der Liste? Kommt genau eine Meldung, wenn es beim Empfänger ankommt? Geprüft ist bisher nur der Beleg der Zustellkraft. Neu seit v0.3.48. Belege anderer Paketdienste: [Beispielmails einreichen](hilfe.md#beispielmails-einreichen). | im Forum |
| **DHL Express („DHL On Demand Delivery“)** | Setzen die Mails von `noreply.odd@dhl.com` „Unterwegs“, „In Zustellung“ für heute und „Zugestellt“ mit der Uhrzeit aus der Mail? Bekommt das Paket den Namen des Absenders (bei Amazon „Amazon-Sendung (DHL)“)? Neu seit v0.3.38 (Beitrag von benep). | im Forum |
| **Sendungsnummer aus Tracking-Links** | Entsteht aus der Versandmail eines Shops, die die Nummer nur im Link „Sendung verfolgen“ nennt, ein Paket? Bleiben Rücksende-, Erstattungs- und Verkaufsmails ohne Paket? Neu seit v0.3.70 (Beitrag von Totenhose). | [PR #105](https://github.com/SoerenKaiser99/parcel_tracker/pull/105) |
| **AliExpress: Zoll- und Flugmails** | Werden „Lager verlassen“, „Sortierzentrum erreicht“, „Exportverzollung“, „an Fluggesellschaft übergeben“ und „beim Zoll“ erkannt? Bleibt die Bestellung auf „Versendet“, wenn der Paketdienst nur „angekündigt“ meldet? Neu seit v0.3.70. | [Issue #76](https://github.com/SoerenKaiser99/parcel_tracker/issues/76) |
| **Weiterleitung mit „Am … schrieb …:“** | Leitest du Paketmails von Hand mit einem Programm weiter, das nur die Zeile „Am … schrieb …:“ über die Original-Mail setzt (z. B. Web.de)? Bekommen DHL-, DPD- und andere Mails damit Status und Liefertag wie direkt empfangene? Neu seit v0.3.52. | [Issue #71](https://github.com/SoerenKaiser99/parcel_tracker/issues/71) |
| **Amazon: Verspätungsmail „Aktualisierung der Lieferung:“** | Bleibt die Bestellung nach der Mail auf „Versendet“, mit dem neuen Tag und „Lieferung verspätet“? Neu seit v0.3.54 (Beitrag von benep). | im Forum |
| **Amazon-Händler mit eigenem Versand („Verkauf durch …“)** | Landet die DHL-, DPD- oder GLS-Mail eines Händlers, der selbst verschickt, in seiner Amazon-Bestellung statt als eigenes Paket? Neu seit v0.3.54 (Beitrag von benep). | im Forum |
| **Amazon: „Artikel für deine Amazon.de Bestellung #… wurde storniert“** | Steht eine Bestellung aus genau diesem Artikel nach der Mail auf „Storniert“? Neu seit v0.3.53. | [Issue #77](https://github.com/SoerenKaiser99/parcel_tracker/issues/77) |
| **AliExpress auf Englisch** | Legt „Order …: order confirmed“ die Bestellung mit Artikelname an, und setzen „order shipped“ und „collected by the carrier“ sie auf „Versendet“, „Package … is out for delivery“ auf „In Zustellung“? Gesucht: die englischen Mails zu „versandbereit“ und „zugestellt“. Neu seit v0.3.53, „order confirmed“ und „order shipped“ seit v0.3.62. | [Issue #76](https://github.com/SoerenKaiser99/parcel_tracker/issues/76), [Issue #89](https://github.com/SoerenKaiser99/parcel_tracker/issues/89) |
| **AliExpress: „Paket …: Importverzollung gestartet“ / „im Versandzentrum“** | Landen diese Mails nicht mehr in „Nicht erkannt“, und rückt die Bestellung im Verlauf weiter? Neu seit v0.3.52. | [Issue #74](https://github.com/SoerenKaiser99/parcel_tracker/issues/74) |
| **AliExpress: Zoll, Lager und Flug; mehrere Bestellungen in einem Paket** | Landen „Lager verlassen“, „Sortierzentrum erreicht“, „Export-/Importverzollung …“, „an Fluggesellschaft übergeben“ und „beim Zoll“ nicht mehr in „Nicht erkannt“? Bleibt die Bestellung auf „Versendet“, solange DHL das Paket nur ankündigt, und bleiben alle Bestellungen eines Pakets in einer Zeile? Neu seit v0.3.70. | [Issue #76](https://github.com/SoerenKaiser99/parcel_tracker/issues/76) |
| **AliExpress: Mails der letzten Meile** | Setzt „Paket … wird zugestellt“ die Bestellung heute auf „In Zustellung“ und „Paket … wurde zugestellt“ auf „Zugestellt“? Steht nach „Lieferprobleme für Packstück …“ „Versendet“ mit dem Text „Lieferprobleme“? Neu seit v0.3.38 (Beitrag von benep). | im Forum |
| **Amazon: mehrere Bestellungen in einem Karton** | Nennt die Versandmail eine Bestellung im Text und eine andere nur im Link „Sendung verfolgen“, steht danach auch die zweite auf „Versendet“ und später „Zugestellt“? Kommt pro Karton und Person genau eine Meldung? Neu seit v0.3.50 (Beitrag von benep). | [Issue #55](https://github.com/SoerenKaiser99/parcel_tracker/issues/55) |
| **DHL: Zeitfenster in anderen Schreibweisen** | Zeigt die Karte das Zeitfenster auch bei Mails mit „zwischen 14:45 bis 16:15“ oder „zwischen 14:55 und 16:25 Uhr“? Setzt „Ihr DHL Paket kommt früher als geplant“ das Paket für den Tag auf „In Zustellung“? Neu seit v0.3.51 (Beitrag von benep). | im Forum |
| **DPD: Zeitfenster bleibt nach der Abfrage** | Bleibt das Zeitfenster aus „Zwischen … und … Uhr kommt Ihr DPD Paket“ auf der Karte stehen, auch nachdem die DPD-Abfrage „In Zustellung“ meldet? Neu seit v0.3.51 (Beitrag von benep). | im Forum |
| **Amazon: „Sendung verfolgen“ führt zu Amazon** | Öffnet das Symbol bei einer Amazon-Bestellung ohne Nummer eines Paketdienstes Amazons Sendungsverfolgung mit der richtigen Sendung? Steht dort „Amazon-Sendung: …“? Neu seit v0.3.38 (Beitrag von benep). | im Forum |

### Karte, Benachrichtigungen, Automationen

| Was | Was wir wissen wollen | Wohin |
|---|---|---|
| **Versendete Pakete von Hand** | Lässt sich ein Paket auf der Karte als versendet anlegen oder umstellen, und kommt genau eine Meldung, wenn es beim Empfänger ankommt? Hält `show_outgoing` die Karte sichtbar? Neu seit v0.3.70. | [Issue #101](https://github.com/SoerenKaiser99/parcel_tracker/issues/101) |
| **Karte `show: soon`** | Erscheint die Karte erst, wenn ein Paket in den nächsten zwei Tagen kommen kann, unterwegs ohne Termin, in Zustellung oder abholbereit ist? Bleibt sie bei einer Bestellung, die erst in Wochen kommt, ausgeblendet? Neu seit v0.3.70. | [simon42](https://community.simon42.com/t/93418) |
| **Knopf „Erhalten“** | Steht er im aufgeklappten Paket, kommt die Rückfrage „Wirklich erhalten?“, und zählt das Paket danach als heute zugestellt? Bleibt es dabei, auch wenn später noch eine Mail oder eine Antwort des Paketdienstes kommt? Neu seit v0.3.30. | im Forum |
| **„Namen ausblenden“** | Taucht irgendwo doch noch ein echter Name auf – Karte, Kalender, Benachrichtigung, Sprachassistent? | [Fehler melden](hilfe.md#fehler-melden) |
| **Einfuhrabgaben (Zoll) bei DHL** | Zeigt die Karte bei einer DHL-Sendung aus dem Ausland den Betrag („Einfuhrabgaben: … € in bar bei Zustellung“), kommt er in die Benachrichtigung „In Zustellung“, und verschwindet er nach der Zustellung? Stimmt der Betrag mit der Mail überein, auch bei Beträgen ab 1.000 €? | [Fehler melden](hilfe.md#fehler-melden) |
| **„Absendernamen aus DHL-Mails übernehmen“** | Heißt ein Paket nach dem Namen aus dem DHL-Betreff „Ihre <Name> Sendung …“, auch bei einem kleinen Shop oder einer Privatperson? Fehlt das „..“ am Ende? Blendet „Namen ausblenden“ den Namen weiterhin aus? | [Fehler melden](hilfe.md#fehler-melden) |
| **Benachrichtigung „Abholbereit“** | Kommt die Meldung, wenn ein Paket in Packstation, Filiale oder PaketShop liegt? | im Forum |
| **Shopify-Shops: „dpd Trackingnummer: …“** | Wird die Versandmail eines Shopify-Shops („Eine Sendung aus der Bestellung #… ist unterwegs“) mit DPD-Nummer als DPD-Paket erkannt? Gesucht: dieselbe Mail mit „DHL Trackingnummer“ oder „GLS Trackingnummer“. Neu seit v0.3.67, Nummer nur im HTML-Teil seit v0.3.68. | [Issue #92](https://github.com/SoerenKaiser99/parcel_tracker/issues/92) |
| **Österreichische Post** | Zeigt eine Sendung der Post (22 Ziffern mit „10“ am Anfang, oder „…AT“) den Stand der Post? Legen Mails von `meinesendung@post.at` das Paket an, und bleibt der Abholcode bis zum letzten Abholtag stehen? Neu seit v0.3.69 (Beitrag von blizzard7987). | [PR #100](https://github.com/SoerenKaiser99/parcel_tracker/pull/100) |
| **DHL: JJD-Nummern mit 24 Ziffern** | Wird eine DHL-Mail zu einem Paket aus dem Ausland mit „JJD“ und 24 Ziffern erkannt? Neu seit v0.3.69. | [Issue #98](https://github.com/SoerenKaiser99/parcel_tracker/issues/98) |
| **Amazon: Paketdienst nennt einen anderen Tag** | Landet die DHL-, DPD- oder Hermes-Mail bei der richtigen Amazon-Bestellung, wenn ihr Tag bis zu zwei Tage vor oder einen Tag nach Amazons Tag liegt? Neu seit v0.3.69 (Beitrag von benep). | [PR #93](https://github.com/SoerenKaiser99/parcel_tracker/pull/93) |
| **„Kommt gleich“ bei DHL** | Kommt nach der Mail „wird gleich zugestellt“ eine Meldung mit Uhrzeit, höchstens einmal am Tag? Neu seit v0.3.69 (Beitrag von benep). | [PR #94](https://github.com/SoerenKaiser99/parcel_tracker/pull/94) |
| **Sendungsnummer von Hand eintragen** | Führt „Sendungsnummer: eintragen“ in einer Bestellung das vorhandene Paket nach der Rückfrage zusammen, und lässt sich eine falsche Nummer ändern oder entfernen? Neu seit v0.3.69 (Beitrag von benep). | [PR #95](https://github.com/SoerenKaiser99/parcel_tracker/pull/95) |
| **Hermes Einrichtungs Service (HES)** | Wird eine HES-Sendung (21 Ziffern) mit dem Stand von myhes.de angezeigt, und rückt sie bis „Zugestellt“ vor? Legt die Mail „Auftragseingang“ das Paket auf „Angekündigt“ an? Gesucht: weitere HES-Mails. Neu seit v0.3.66 (Beitrag von danuvius92). | [PR #70](https://github.com/SoerenKaiser99/parcel_tracker/pull/70) |
| **Geschenk einzeln kennzeichnen** | Markiert der Knopf „Geschenk“ im aufgeklappten Paket genau dieses Paket, auch bei ausgeschaltetem Geschenkmodus? Zeigt „Einzeln auswählen“ beim Einschalten die offenen Pakete zum Ankreuzen, und werden nur die angekreuzten zu Geschenken? Neu seit v0.3.65. | im Forum |
| **Auslöser im Automations-Editor** | Findest du die elf Auslöser unter dem Gerät „Paket Tracker“, und lösen sie aus? | im Forum |
| **Benachrichtigung bei „Bestellt“, „Angekündigt“, „Unterwegs“, „Im Zustelldepot“ und „Storniert“** | Kommt die Meldung schon bei der Bestell- oder Ankündigungsmail, wenn du den Status in den Optionen oder im Blueprint ankreuzt? Kommt eine Meldung pro Paket, nicht doppelt, wenn die Bestellung später das Paket übernimmt? Neu seit v0.3.64 (Beitrag von benep). | [PR #91](https://github.com/SoerenKaiser99/parcel_tracker/pull/91) |
| **eBay: Kaufbestätigung** | Legt „Bestellung bestätigt: …“ bzw. „Ihre Bestellung wurde bestätigt“ die Bestellung als „Bestellt“ an, mit Artikel und Lieferzeitraum? Übernimmt die spätere Versandmail dieselbe Bestellung, ohne dass ein zweiter Eintrag entsteht? Neu seit v0.3.39 (Beitrag von benep). | im Forum |
| **DHL: Abholort aus der Abholmail** | Steht bei „… ist in der Filiale abholbereit“ bzw. „Ihr DHL Paket ist ab sofort abholbereit“ die Filiale oder Packstation mit Straße als Abholort auf der Karte, aber nie deine eigene Adresse? Neu seit v0.3.39 (Beitrag von benep). | [Fehler melden](hilfe.md#fehler-melden) |
| **Amazon: Versand durch Verkäufer** | Landet eine DHL- oder Hermes-Mail „von Amazon“ bei der richtigen Bestellung, wenn eine andere Bestellung vom Verkäufer selbst verschickt wird? Neu seit v0.3.39 (Beitrag von benep). | im Forum |
| **Symbole hinter den Nummern** | Öffnet der Lieferwagen hinter der Sendungsnummer die Sendungsverfolgung und der Beleg hinter der Bestellnummer die Bestellseite? Lassen sich die kleinen Symbole am Handy gut treffen? Neu seit v0.3.38 (Beitrag von benep). | im Forum |
| **Symbol „Bestellung öffnen“ bei eBay** | Öffnet es die richtige Bestellseite? Bei Amazon ist das bestätigt. | im Forum |
| **Sendungs- und Bestellnummer im aufgeklappten Paket** | Steht unter dem Verlauf „Sendungsnummer: …“, bei einer Bestellung „Bestellnummer: …“ so wie beim Shop? Lässt sich die Nummer am Handy markieren und kopieren? Neu seit v0.3.34. | im Forum |
| **Personen zuordnen: Erkennung** | Landet ein Paket bei der richtigen Person, wenn die Weiterleitung an eine Plus-Adresse, einen Alias oder die eigene Adresse geht? Bei welchem Anbieter und welcher Weiterleitung? Neu seit v0.3.41. | im Forum |
| **Personen zuordnen: Karte und Meldungen** | Zeigt die Karte mit `person: person.…` nur die Pakete dieser Person? Wirkt die Auswahl „Gehört“, und geht die Meldung nur an die Ziele des Besitzers? Neu seit v0.3.41. | im Forum |
| **Geschenkmodus: Karte** | Fragt der Schalter neben „Pakete“ beim Einschalten, ob die offenen Pakete auch verborgen werden sollen? Heißen neue Pakete danach „Geschenk · …“, ohne Links, und zeigt ein Tipp auf die Geschenkbox (nur für Geschenk-Seher) den echten Namen? Neu seit v0.3.40. | im Forum |
| **Geschenkmodus: Schalter** | Wird `switch.paket_tracker_geschenkmodus` angelegt und bleibt nach einem Neustart in seinem Zustand? Neu seit v0.3.40. | im Forum |
| **Geschenkmodus: wer darf ausschalten** | Kann mit der Option „Wer darf Geschenke sehen?“ nur eine gewählte Person den Modus ausschalten, auch mit `switch.toggle`, und ein Wandtablet mit eigenem Benutzer nicht? Klappt es per Automation? Neu seit v0.3.40. | im Forum |
| **Geschenkmodus: Sprachassistent** | Lässt sich der Modus mit Assist, Alexa oder Google nicht schalten, solange du den Schalter nicht freigegeben hast? Taucht ein Geschenk-Name in einer Antwort auf? Neu seit v0.3.40. | im Forum |
| **Storniert (Bestellung vom Shop abgebrochen)** | Steht eine von Amazon, eBay oder AliExpress stornierte Bestellung auf „Storniert“, ohne als zugestellt zu zählen? Neu seit v0.3.40 ([PR #23](https://github.com/SoerenKaiser99/parcel_tracker/pull/23)). | im Forum |
| **Mail-Abfrage bis 1440 Minuten** | Nimmt die Option „Postfach abfragen alle (Minuten)“ jetzt Werte bis 1440 an, und holt der Import die Mails danach im neuen Abstand? Neu seit v0.3.40. | im Forum |
| **Die [Rezepte](rezepte.md)** | Läuft ein Rezept bei dir so, wie es dasteht? Was musstest du ändern? | im Forum |

## 2. Beispielmails: Diese fehlen uns

Der Mail-Import kann nur lesen, was er schon einmal als Beispiel gesehen hat. Von diesen Mails haben wir keine oder zu wenige:

| Absender | Welche Mail |
|---|---|
| **DHL** | Paket liegt in der Packstation (aus Filialen gibt es Beispiele); Zustellung nicht möglich; beim Nachbarn abgegeben |
| **DHL Express** | „ist unterwegs“ und „wird voraussichtlich … ausgeliefert“ (bisher nur „zugestellt“ als Beispiel); Zustellung nicht möglich; Service Point |
| **DPD Österreich** | laufende Sendung mit Zustelltag, aber ohne Zeitfenster; zugestellt; im Pickup Paketshop abholbereit; Zustellung nicht möglich |
| **GLS** | im PaketShop abholbereit; Zustellung verschoben |
| **Hermes** | im PaketShop abholbereit |
| **UPS** | jede Mail hilft, bisher gibt es nur wenige Beispiele |
| **Amazon** | Mails von Amazon in Österreich |
| **AliExpress** | englische Mails; „Paket … wird zugestellt“ und „Lieferprobleme für Packstück …“ (bisher nur „Paket … wurde zugestellt“ als Beispiel); Mails, die bei dir unter „Nicht erkannt“ landen |
| **Eventim** | Versandbenachrichtigungen und Bestellbestätigungen mit einer anderen Liefermethode als „Standardversand (Deutschland)“, z. B. Einschreiben oder Express; Mails von `bestellstatus@eventim.de`, die bei dir unter „Nicht erkannt“ landen |
| **Österreichische Post, Schweizer Post** | Ankündigung, in Zustellung, zugestellt – damit diese Dienste überhaupt dazukommen können |

**Für die Personen-Zuordnung:** Gesucht ist je Anbieter (Gmail, Outlook, Posteo, mailbox.org, GMX, web.de, eigener Server) eine anonymisierte, weitergeleitete Mail. Gemeint ist die Kopie, die im Paket-Postfach ankommt, nicht die Mail aus dem Hauptpostfach. Nur daran sehen wir, welche Kopfzeilen die Weiterleitung setzt (`Delivered-To`, `X-Original-To`, `X-Forwarded-For` …). Das Skript behält diese Kopfzeilen, ersetzt aber jede Adresse durch eine erfundene (`adresse1@example.org`, ein Plus-Teil bleibt als `+person1`). Dazu im Issue kurz schreiben: Anbieter, Weiterleitung per Regel oder von Hand, und ob du eine Plus-Adresse, einen Alias oder deine eigene Adresse genutzt hast.

!!! danger "Nie eine rohe Mail hochladen"
    In jeder Paketmail stehen dein Name, deine Adresse und Nummern. Dafür gibt es ein kleines Skript, das alles ersetzt. Die fünf Schritte stehen unter [Beispielmails einreichen](hilfe.md#beispielmails-einreichen). Lies die fertigen Dateien einmal selbst durch, bevor du sie anhängst.

Hat eine Mail gar keine Sendungsnummer und keinen Status, sondern nur einen Knopf „Sendung verfolgen“? Dann kann die Integration nichts daraus lesen. Solche Mails brauchen wir nicht.

## 3. Fehler melden

Etwas läuft anders als beschrieben? Dann hilft am meisten:

1. **Erst aktualisieren.** Viele Meldungen betreffen Dinge, die in der neuesten Version schon behoben sind.
2. **Die Diagnose-Datei anhängen.** Sendungsnummern sind darin unkenntlich, Namen und Mail-Inhalte stehen nicht drin.
3. **Sagen, was auf der Karte stand** und was du erwartet hast. Bei Mails: den Betreff der Mail, ohne Nummern.

Der genaue Weg steht unter [Fehler melden](hilfe.md#fehler-melden).

Eine Meldung ist noch ohne Antwort des Einsenders: Bei jemandem öffnen sich die Einstellungen der Integration nicht ([Issue #5](https://github.com/SoerenKaiser99/parcel_tracker/issues/5)). Passiert dir das auch, hilft ein Eintrag aus dem Protokoll von Home Assistant.

## 4. Für später: Barcode-Scan

Geplant ist, die Sendungsnummer mit der Handykamera vom Paketlabel zu erfassen ([Issue #2](https://github.com/SoerenKaiser99/parcel_tracker/issues/2)). Auf den Labels steht aber meist mehr als die Sendungsnummer. Was dafür hilft: je Paketdienst die Information, **welche Zeichenfolge** der Barcode oder QR-Code liefert und **wie viele Stellen** davon die Sendungsnummer sind. Die Nummer selbst brauchen wir nicht – ersetze die Ziffern durch `9`.

## 5. Mitentwickeln

Pull Requests sind willkommen; fünf Beiträge von außen sind schon eingeflossen. Was es leichter macht:

- Eine Änderung pro Pull Request, mit Test.
- Beispielmails nur anonymisiert, erzeugt mit dem Skript des Projekts.
- Kurz beschreiben, was du selbst ausprobiert hast und was nicht.

## 6. Danke sagen

Der Paket Tracker ist kostenlos und bleibt es. Wer Danke sagen möchte, kann mir [einen Kaffee spendieren](https://buymeacoffee.com/soerenkaiser99) ☕. Genauso viel helfen ein Stern auf GitHub, eine Bestätigung oder eine Beispielmail.

## Wo du dich meldest

- **GitHub:** [Issues](https://github.com/SoerenKaiser99/parcel_tracker/issues) – für Fehler, Beispielmails und die oben verlinkten Themen.
- **Forum:** die Threads in der [simon42-Community](https://community.simon42.com/t/93418) und bei [community-smarthome.com](https://community-smarthome.com/t/11806) – für kurze Bestätigungen und Fragen.

Was schon bestätigt ist und was noch offen ist, steht unter [Roadmap & Status](stand.md).
