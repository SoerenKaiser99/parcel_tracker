# Installation

Die Installation hat drei Teile: Integration herunterladen, Integration einrichten, Karte hinzufügen.

## Mit HACS (empfohlen)

Voraussetzung: [HACS](https://hacs.xyz/docs/use/) ist in Home Assistant installiert. Paket Tracker steht seit November 2026 im Standardkatalog von HACS, du musst kein Repository mehr eintragen.

HACS lädt die Integration nur herunter. Eingerichtet wird sie danach in Home Assistant selbst (Schritt 3). Ohne diesen Schritt passiert nichts.

1. In HACS nach „Paket Tracker“ suchen, öffnen und **Herunterladen** wählen. Der Knopf öffnet die Seite in deinem Home Assistant direkt:

    [![Paket Tracker in HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=SoerenKaiser99&repository=parcel_tracker&category=integration)

2. Home Assistant neu starten.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen** → „Paket Tracker“ suchen und einrichten (siehe [Integration einrichten](#integration-einrichten)).
4. Seite einmal neu laden, dann im Dashboard die Karte „Paket Tracker“ hinzufügen (siehe [Karte hinzufügen](#karte-hinzufugen)).

!!! question "„Paket Tracker“ taucht in Schritt 3 nicht auf?"
    Prüf in HACS, ob die Integration unter den heruntergeladenen steht, und starte Home Assistant noch einmal neu.

??? note "Findet HACS „Paket Tracker“ nicht?"
    Das kann bei einer älteren HACS-Version oder kurz nach einer Neuinstallation von HACS passieren. Dann trägst du das Repository von Hand ein: HACS → Menü (⋮) oben rechts → **Benutzerdefinierte Repositories** → `https://github.com/SoerenKaiser99/parcel_tracker`, Typ **Integration**. Danach weiter bei Schritt 1.

    Wer Paket Tracker früher so eingetragen hat, muss nichts ändern: Updates kommen weiter wie gewohnt.

## Ohne HACS (ZIP von Hand)

1. Auf der [Release-Seite](https://github.com/SoerenKaiser99/parcel_tracker/releases/latest) die Datei `parcel_tracker.zip` herunterladen.
2. Im Konfigurationsordner von Home Assistant den Ordner `custom_components/parcel_tracker` anlegen und den Inhalt der ZIP-Datei dort hinein entpacken. Die Datei `manifest.json` liegt dann direkt in diesem Ordner.
3. Home Assistant neu starten.
4. Weiter wie oben ab Schritt 3.

Updates kommen auf diesem Weg nicht von selbst: Für eine neue Version lädst du die ZIP-Datei erneut herunter, ersetzt den Ordnerinhalt und startest Home Assistant neu.

## Integration einrichten

**Einstellungen → Geräte & Dienste → Integration hinzufügen** → „Paket Tracker“. Das Formular hat vier Felder:

| Feld | Bedeutung |
|---|---|
| **DHL-API-Key** (optional) | Wird beim Speichern geprüft. Das Feld darf leer bleiben: DPD, GLS und Hermes brauchen keinen Key, DHL-Pakete kommen ohne Key aus den DHL-Mails. Mit Key gibt es für DHL den Live-Status (Ort, Verlauf, Zeitfenster). Der Key lässt sich später ergänzen. DHL vergibt derzeit kaum neue Keys: [Stand Dezember 2026](dienste.md#neue-keys-stand-dezember-2026). Siehe [DHL](dienste.md#dhl). |
| **Land** | Deutschland, Österreich oder Schweiz. Vorbelegt mit dem Land aus den Home-Assistant-Einstellungen, sonst Deutschland. Bestimmt, wie viele Ziffern die PLZ hat und welche GLS-Abfrage gefragt wird. |
| **PLZ** (optional) | Deutschland 5 Ziffern (z. B. 10115), Österreich und Schweiz 4 Ziffern (z. B. 1010). Mit PLZ liefert DHL zusätzliche Details und GLS den Verlauf. |
| **Zugestellte Pakete ausblenden nach (Tagen)** | Standard 3, Bereich 0–30. Gezählt wird ab der Zustellung: Mit 1 bleibt ein Paket 24 Stunden in der Übersicht. Mit **0** steht es nur am Tag der Zustellung da und verschwindet um Mitternacht. |

Alle vier Felder änderst du später über **Konfigurieren** an der Integration. Dort gibt es zusätzlich:

- das Feld **17track-API-Key** (siehe [17track](dienste.md#17track-optional)),
- den Bereich **Datenschutz** mit **Namen ausblenden**, den Zustell-Codes und den Absendernamen aus DHL-Mails (siehe [Datenschutz](datenschutz.md#namen-ausblenden)),
- die Bereiche **E-Mail-Import**, **UPS-Live-Status** und **Benachrichtigungen**.

Gut zu wissen:

- Lässt du das Key-Feld beim Ändern leer, bleibt der vorhandene Key erhalten.
- Einen gespeicherten Key löschst du mit dem Häkchen **DHL-API-Key entfernen** bzw. **17track-API-Key entfernen**. Die Häkchen erscheinen nur, wenn ein Key gespeichert ist. Das Häkchen gewinnt, auch wenn du im Feld darüber einen neuen Key tippst.
- Bestehende Einrichtungen bleiben ohne Zutun auf Deutschland.
- Wechselst du das Land, trag die PLZ im selben Formular neu ein. Passt die gespeicherte PLZ nicht zur Länge des neuen Landes, meldet das Formular das, statt sie zu verwerfen.

## Karte hinzufügen

1. Seite im Browser einmal neu laden. Erst dann kennt ein schon geöffnetes Home Assistant die neue Karte.
2. Dashboard bearbeiten → **Karte hinzufügen** → „Paket Tracker“ auswählen.

Oder per YAML:

```yaml
type: custom:parcel-tracker-card
```

Was die Karte kann und welche Optionen sie hat, steht unter [Die Karte](karte.md).

### Hinweis zur Ressource

Du musst die Karte nicht als Ressource eintragen. Die Integration liefert die Karte selbst aus (`/parcel_tracker/parcel-tracker-card.js`) und trägt sie beim Start als Dashboard-Ressource ein. Sie legt keine Kopie in deinen Ordner `www` und braucht ihn nicht.

Kommst du von einer älteren Version: Dort stand die Karte unter `/local/parcel_tracker/parcel-tracker-card.js`. Die Integration stellt diese Ressource beim Start selbst auf die neue Adresse um. Erst danach löscht sie die alte Kopie `www/parcel_tracker/parcel-tracker-card.js` (und den Ordner, wenn er dann leer ist). Andere Dateien in `www` bleiben unberührt.

Verwaltest du die Dashboard-Ressourcen per YAML, kann die Integration die Karte nicht selbst eintragen und die alte Kopie bleibt, bis du die Ressource umgestellt hast. Was dann zu tun ist, steht unter [Karte wird nicht gefunden?](hilfe.md#karte-wird-nicht-gefunden).

### Karte wird nicht gefunden?

Meldet das Dashboard „Custom element doesn't exist: parcel-tracker-card“ oder fehlt „Paket Tracker“ in der Kartenauswahl: Die Schritte dazu stehen unter [Hilfe → Karte wird nicht gefunden?](hilfe.md#karte-wird-nicht-gefunden).

## Nach jedem Update

1. Das Update in HACS installieren.
2. Home Assistant neu starten.
3. Die Seite im Browser neu laden oder die Home-Assistant-App schließen und wieder öffnen.

Die Integration zu entfernen und neu hinzuzufügen ist dafür nie nötig. Dabei gingen nur die Pakete und Einstellungen verloren.
