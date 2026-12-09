# Gebrauchtwagen-Statistik: Kilometerstand vs. Preis

Lokales, offline nutzbares Dashboard für gebrauchte **VW Touran**, **VW Sharan** und
**Seat Alhambra**. Es zeigt den Zusammenhang zwischen Kilometerstand, Preis und
Erstzulassung – gesamt und pro Modell – und listet alle Inserate mit Link zum
Originalangebot.

Die Daten stammen aus gespeicherten Ergebnis-Listenseiten von **AutoScout24**,
**mobile.de** und **Kleinanzeigen**. Alles läuft mit der
Python-Standardbibliothek; das Ergebnis ist eine
einzige, in sich geschlossene `index.html` (Plotly ist eingebettet, funktioniert
per Doppelklick ohne Server und ohne Internet).

## Schnellstart

```powershell
# 1. Neue Seiten in snapshots\<datum>\ ablegen (MHTML oder HTML)
# 2. Einlesen (bildet die CSV-Datenbank)
py -m fahrzeug import
# 3. Dashboard bauen
py -m fahrzeug build
# 4. index.html doppelklicken
```

Weitere Befehle:

```powershell
py -m fahrzeug stats                 # Kennzahlen pro Modell in der Konsole
py -m fahrzeug check datei.html      # eine einzelne Seite parsen und Probezeilen zeigen
py -m fahrzeug import --dir snapshots\20261207 --data data\listings.csv
```

## Projektstruktur

| Pfad | Inhalt |
| --- | --- |
| `fahrzeug/snapshots.py` | Parser für AutoScout24-, mobile.de- und Kleinanzeigen-Listenseiten (MHTML/HTML) |
| `fahrzeug/normalize.py` | Deutsche Zahlen/Daten, Modell-Zuordnung, Zustand (Unfall) |
| `fahrzeug/store.py` | CSV-Speicher, Upsert, Dubletten-Erkennung |
| `fahrzeug/dashboard.py` | HTML-Vorlage und JavaScript des Dashboards |
| `fahrzeug/ingest_server.py` | lokaler Server, der Seiten aus dem Browser entgegennimmt |
| `config.json` | Modelle und Voreinstellungen für Filter |
| `snapshots/<datum>/` | gespeicherte Listenseiten (Rohdaten) |
| `data/listings.csv` | normalisierte Inserate (wird aus den Snapshots erzeugt) |
| `index.html` | erzeugtes Dashboard (eine Datei, ~5 MB) |
| `tools/capture_kleinanzeigen.py` | lädt die gefilterten Kleinanzeigen-Seiten als HTML |
| `tools/probe_mhtml.py` | Debug-Hilfe zum Inspizieren von MHTML-Dateien |

## Filter und Datenstand

Die Suche wurde mit folgenden Kriterien gespeichert (siehe `config.json`):

- Erstzulassung ab **2019**
- maximal **125.000 km**
- maximal **25.000 €**
- Standort **40878 Ratingen**, **150 km** Radius (AutoScout24 und mobile.de; bei
  mobile.de nur mit Koordinaten-Parameter `ll=51.29686,6.84708` zusammen mit
  `zip=40878&rd=150` wirksam)
- keine beschädigten Fahrzeuge (bei AutoScout24 über `damaged_listing=exclude`)
- Kleinanzeigen akzeptiert Kilometer- und Erstzulassungsfilter nur über doppelte
  `attributeMap[...]`-Parameter der Suchanfrage (`...&attributeMap[autos.km_i]=&attributeMap[autos.km_i]=125000`);
  die Seiten werden daher mit `tools/capture_kleinanzeigen.py` eingesammelt.

Das Dashboard startet mit denselben Grenzen. Über die Filterleiste lassen sich
Modell, Portal, Kraftstoff, Sitzanzahl, Verkäufertyp, Baujahr, Preis und
Kilometerstand frei einstellen. Voreingestellt sind **7-Sitzer** und **Benzin**.
Angezeigt werden ausschließlich die automatisch abgerufenen Online-Seiten;
lokal gespeicherte MHTML-Seiten werden zwar weiterhin importiert, aber nicht
mehr in der Ansicht verwendet.

Der Datenstand steht in der Kopfzeile („Datenbank: …“) und im Fußbereich
(„Datenbank zuletzt aktualisiert“ plus Erzeugungszeitpunkt der Ansicht). Beim
Öffnen der Datei werden keine neuen Daten geladen – dafür `import` und `build`
erneut ausführen.

## Dubletten

Viele Fahrzeuge stehen gleichzeitig auf beiden Portalen (oder bei großen
Händlergruppen wie Autohero mehrfach unter verschiedenen Abholfilialen).
`store.flag_duplicates` erkennt sie über Modell + Baujahr + Erstzulassungsmonat +
Leistung und:

- **gleicher Kilometerstand (±100 km) und ähnlicher Preis (±1 %)** oder
- **gleicher Händler bzw. gleiche PLZ** und etwas größere Toleranz (±500 km, ±2 %)

Das Inserat mit der höheren Portal-Priorität (AutoScout24 vor mobile.de vor
Kleinanzeigen) bleibt sichtbar; die übrigen bekommen `dup_of`/`dup_portals`.
Im Dashboard sind Dubletten standardmäßig ausgeblendet (Schalter oben), die
Tabelle markiert sie mit „auch: …“ bzw. „Doppel-Inserat“.

## Unfallfahrzeuge

mobile.de liefert in den Trefferkarten den Zustand mit („Unfallfrei“,
„Beschädigt“/„Unfallfahrzeug“). Dieser Wert landet im Feld `condition`. Das
Dashboard blendet beschädigte Fahrzeuge standardmäßig aus; über den Schalter
**„Unfallwagen ausblenden“** lassen sie sich einblenden und sind dann in der
Spalte **Zustand** rot markiert. AutoScout24-Seiten enthalten keine beschädigten
Fahrzeuge, weil der Suchfilter sie bereits ausschließt.

## Kleinanzeigen automatisch einsammeln

Kleinanzeigen lässt sich per einfachem HTTP-Abruf lesen; der Cookie-Dialog
blockiert nur die Browser-Automatisierung. Das Skript lädt für alle drei Modelle
die gefilterten Trefferlisten (Kilometer, Erstzulassung, Preis, 150 km um 40878)
und legt sie samt Quell-URL unter `snapshots/<datum>/` ab:

```powershell
py tools/capture_kleinanzeigen.py
# optional: py tools/capture_kleinanzeigen.py --dir snapshots\20261209
```

Wichtig ist die Sortierung `sortierung:preis` in der URL: Bei der
Standard-Sortierung rendert der Server nur einen Teil der Trefferliste, mit
Preissortierung erscheinen alle Karten der Seite. Die Listenseiten enthalten
Preis, Kilometer, Erstzulassung und Ort; Kraftstoff wird notfalls aus den
Motorkürzeln (TSI/FSI = Benzin, TDI = Diesel) abgeleitet. Verkäufertyp und
Leistung stehen dort meist nicht, bleiben also leer.

## Seiten aus dem Browser einsammeln

Direkte HTTP-Aufrufe der Portale werden blockiert (mobile.de antwortet mit 403).
Deshalb gibt es einen kleinen Ingest-Server, der im Browserkontext geholte Seiten
annimmt:

```powershell
py fahrzeug/ingest_server.py --port 8765
```

- `GET  /health` – Status
- `POST /snapshot` – `{"name": "...", "html": "<!doctype html>...", "url": "..."}`
  speichert die Seite unter `snapshots/<YYYYMMDD>/<name>.html` und legt die
  Quell-URL als `<name>.url.txt` daneben.
- `POST /ingest` – rohe Inserats-JSONs (älterer Weg, wird nicht mehr benötigt).

Zum Ansehen des gebauten Dashboards reicht ein statischer Server, z. B.
`py -m http.server 8777` im Projektordner, oder einfach ein Doppelklick auf
`index.html`.

## Hinweise zur Aussagekraft

- Der Preisdeckel von 25.000 € schneidet die rechte Flanke der Verteilung ab.
  Einzelne AutoScout24-Snapshots (Sharan/Alhambra) wurden ohne Deckel gespeichert;
  Ausreißer über 25.000 € sind im Dashboard per Voreinstellung ausgefiltert.
- AutoScout24 ist auf 150 km um Ratingen begrenzt, mobile.de bundesweit. Die
  Portale sind daher nicht deckungsgleich; das Portal-Filter zeigt die Unterschiede.
- Die Trendlinie ist eine einfache OLS-Regression je Modell. Sie beschreibt den
  beobachteten Markt, keine Wertprognose. Der KPI „Preisabschlag je 10.000 km“
  ist die gemeinsame Steigung dieser Regressionen (ein Achsenabschnitt je
  Modell); dadurch dominieren modelstarke Daten den Wert, und die Spanne der
  Einzelsteigungen steht als Hinweis darunter.
