# QGIS Linienbildung aus Aufmaß – Lines and polygons from survey points

[English](#english) | [Deutsch](#deutsch)

<a id="english"></a>

**Linienbildung aus Aufmaß** (Survey Line Builder) is a QGIS plugin (Python / PyQGIS), published in the [official QGIS Plugin Repository](https://plugins.qgis.org/plugins/linienbildung/), that turns **surveyed points** into **lines and polygons**. Points are grouped by **code and line number** (e.g. BK1, BK2, GB1) and connected in **point number order**. **Control codes** S (start), E (end) and C (close) split or close lines. The plugin **checks** the survey (unknown codes, single points, self-intersections, gaps, duplicates) and exports the result to **GeoPackage** and **DXF**.

![Test result](images/00_testergebnis_vorschau.png)

## Functions

| Function | What it does |
|---|---|
| **Code table** | Editable table: code → type (line, polygon, point) and label. Default: BK curb edge, FR road edge, ZA fence, GB building, GF green area, SC manhole, BA tree |
| **Line building** | Groups points by code + line number (BK1, BK2 …) and connects them in point number order (natural sort: 2 before 10) |
| **Control codes** | `BK1.S` starts a new line, `BK1.E` ends the line, `BK1.C` closes it (separator `.`, `-` or `_`) |
| **Polygons** | Polygon codes (e.g. GB) are closed automatically; area and perimeter are calculated |
| **Point objects** | Point codes (e.g. SC, BA) are counted and written to the DXF as points |
| **Checks** | Unknown or unreadable code, line with only 1 point, polygon with fewer than 3 points, self-intersecting polygon, duplicate point, duplicate point number, gap above the set distance (line is split) |
| **Result layers** | Lines, polygons and notes as memory layers, categorised by code, with length, area, status and point numbers |

**Filter and selection:** Optionally only the selected points are processed. A height field is optional; without it the Z value of the point geometry is used.

**Settings and language:** Code table, maximum distance and field names are saved. The interface is shown in German when QGIS runs in German, otherwise in English.

**Export:** GeoPackage with the three layers `linien`, `flaechen`, `hinweise`, and DXF (R12) with 3D polylines and one layer per code – ready for CAD.

## Test result

Test data: `testdata/aufmass_punkte.gpkg` – **72 fictitious survey points** of a street section in the Essen area (EPSG:25832), stored in mixed order, with fields `punktnr`, `code`, `hoehe`. Built-in cases: two curb edges with 13 points each, a traffic island closed with `BK3.C`, a fence with a 40 m gap, three buildings (one self-intersecting), a green area, 3 manholes, 4 trees and six error cases.

Result with default code table and maximum distance 30 m:

| Result | Value |
|---|---|
| Lines | **5** (curb edges 143.69 m, fence 40.01 m in 2 parts) – total **183.70 m** |
| Polygons | **4** – building 1: 120.00 m², building 2: 156.00 m², green area: 585.00 m², building 3: status *Check* (self-intersecting) |
| Point objects | **7** (3 manholes, 4 trees) |
| Notes | **7** – unknown code XX1, unreadable code 1BK, duplicate point 1021 skipped, line with only 1 point (FR1), polygon with 2 points (GB4), self-intersection (GB3), gap 40.00 m > 30 m (ZA1 split) |
| Export | GeoPackage: linien 5, flaechen 4, hinweise 7 · DXF: 9 3D polylines + 7 points |

## Installation

**From the QGIS Plugin Repository (recommended):** QGIS → Plugins → Manage and Install Plugins → All → search for **Linienbildung aus Aufmaß** → Install Plugin

**From ZIP:**

1. Download this repository as ZIP (Code → Download ZIP) and unpack it
2. Zip only the folder `linienbildung` (so that the ZIP contains `linienbildung/…`)
3. QGIS → Plugins → Manage and Install Plugins → Install from ZIP → select the ZIP

A Linienbildung aus Aufmaß icon appears in the toolbar and under Vector → Linienbildung aus Aufmaß.

Requirements: QGIS 3.28 or newer (prepared for QGIS 4 / Qt6).

## Usage

1. Load the survey point layer (e.g. `testdata/aufmass_punkte.gpkg`)
2. Open **Linienbildung aus Aufmaß** (toolbar or Vector menu)
3. Select the point layer, the code field, the order field (point number) and optionally the height field
4. Check the code table and the maximum point distance (default 30 m)
5. Click **Build lines** – the result table and the layers lines, polygons and notes are created
6. Double-click a row to zoom to the object
7. **Export GeoPackage …** or **Export DXF …**

## Technical details

- **PyQGIS**: memory layers (LineStringZ, PolygonZ, Point) with categorised renderer, own result layers excluded from the layer selection
- **Logic**: `core.py` in pure Python without additional libraries (grouping, natural sort, control codes, gap and duplicate check, self-intersection test, shoelace area) – testable without QGIS
- **User interface**: dialog without .ui file (QgsMapLayerComboBox, QgsFieldComboBox, editable code table, result table with zoom)
- **Export**: GeoPackage via `QgsVectorFileWriter.writeAsVectorFormatV3`, DXF R12 written directly (3D polylines, layers per code)
- **Settings / translation**: QgsSettings; German texts in the code, English dictionary in `i18n.py`, also for messages from `core.py`
- Compatible with QGIS 3.x and 4.x

## Roadmap

- Curves (arc codes) and offset lines (e.g. curb top/bottom from one line)
- Import of the code table from CSV and export as a code catalogue

## Repository structure

```
QGIS-Survey-Line-Builder/
├── linienbildung/                  # QGIS plugin
│   ├── __init__.py                 # classFactory
│   ├── linienbildung.py            # menu, toolbar, result layers, zoom, export
│   ├── core.py                     # logic in pure Python (lines, polygons, checks, DXF)
│   ├── dialog.py                   # dialog without .ui file
│   ├── i18n.py                     # German/English texts
│   ├── metadata.txt                # plugin metadata
│   ├── icon.png                    # icon
│   └── LICENSE                     # MIT
├── testdata/aufmass_punkte.gpkg    # 72 fictitious survey points (EPSG:25832)
├── tests/test_core.py              # pytest tests of core.py
├── images/00_testergebnis_vorschau.png
├── README.md
└── LICENSE
```

## Tools

QGIS 3.44 · Python · PyQGIS · Qt (PyQt) · GDAL/OGR · GeoPackage · DXF

## License

MIT License – see [LICENSE](LICENSE)

---
---

<a id="deutsch"></a>

# Deutsch

**Linienbildung aus Aufmaß** ist ein QGIS-Plugin (Python / PyQGIS), veröffentlicht im [offiziellen QGIS Plugin Repository](https://plugins.qgis.org/plugins/linienbildung/), das aus **Vermessungspunkten** **Linien und Flächen** bildet. Die Punkte werden nach **Code und Liniennummer** gruppiert (z. B. BK1, BK2, GB1) und in der **Reihenfolge der Punktnummern** verbunden. **Steuercodes** S (Start), E (Ende) und C (schließen) trennen oder schließen Linien. Das Plugin **prüft** das Aufmaß (unbekannte Codes, Einzelpunkte, Selbstüberschneidungen, Lücken, doppelte Punkte) und exportiert das Ergebnis als **GeoPackage** und **DXF**.

![Testergebnis](images/00_testergebnis_vorschau.png)

## Funktionen

| Funktion | Was sie macht |
|---|---|
| **Codetabelle** | Bearbeitbare Tabelle: Code → Typ (Linie, Fläche, Punkt) und Bezeichnung. Standard: BK Bordkante, FR Fahrbahnrand, ZA Zaun, GB Gebäude, GF Grünfläche, SC Schacht, BA Baum |
| **Linienbildung** | Gruppiert Punkte nach Code + Liniennummer (BK1, BK2 …) und verbindet sie in der Reihenfolge der Punktnummern (natürliche Sortierung: 2 vor 10) |
| **Steuercodes** | `BK1.S` beginnt eine neue Linie, `BK1.E` beendet die Linie, `BK1.C` schließt sie (Trennzeichen `.`, `-` oder `_`) |
| **Flächen** | Flächencodes (z. B. GB) werden automatisch geschlossen; Fläche und Umfang werden berechnet |
| **Punktobjekte** | Punktcodes (z. B. SC, BA) werden gezählt und im DXF als Punkte ausgegeben |
| **Prüfungen** | Unbekannter oder nicht lesbarer Code, Linie mit nur 1 Punkt, Fläche mit weniger als 3 Punkten, sich selbst schneidende Fläche, doppelter Punkt, doppelte Punktnummer, Lücke über dem eingestellten Abstand (Linie wird getrennt) |
| **Ergebnislayer** | Linien, Flächen und Hinweise als Memory-Layer, kategorisiert nach Code, mit Länge, Fläche, Status und Punktnummern |

**Filter und Auswahl:** Auf Wunsch werden nur die ausgewählten Punkte verarbeitet. Ein Höhenfeld ist optional; ohne Höhenfeld wird der Z-Wert der Punktgeometrie verwendet.

**Einstellungen und Sprache:** Codetabelle, maximaler Abstand und Feldnamen werden gespeichert. Die Oberfläche erscheint auf Deutsch, wenn QGIS auf Deutsch läuft, sonst auf Englisch.

**Export:** GeoPackage mit den drei Layern `linien`, `flaechen`, `hinweise` und DXF (R12) mit 3D-Polylinien und einem Layer je Code – bereit für CAD.

## Testergebnis

Testdaten: `testdata/aufmass_punkte.gpkg` – **72 fiktive Vermessungspunkte** eines Straßenabschnitts im Raum Essen (EPSG:25832), in gemischter Reihenfolge gespeichert, mit den Feldern `punktnr`, `code`, `hoehe`. Eingebaute Fälle: zwei Bordkanten mit je 13 Punkten, eine mit `BK3.C` geschlossene Verkehrsinsel, ein Zaun mit 40 m Lücke, drei Gebäude (eines überschneidet sich selbst), eine Grünfläche, 3 Schächte, 4 Bäume und sechs Fehlerfälle.

Ergebnis mit Standard-Codetabelle und maximalem Abstand 30 m:

| Ergebnis | Wert |
|---|---|
| Linien | **5** (Bordkanten 143,69 m, Zaun 40,01 m in 2 Teilen) – zusammen **183,70 m** |
| Flächen | **4** – Gebäude 1: 120,00 m², Gebäude 2: 156,00 m², Grünfläche: 585,00 m², Gebäude 3: Status *Prüfen* (Selbstüberschneidung) |
| Punktobjekte | **7** (3 Schächte, 4 Bäume) |
| Hinweise | **7** – unbekannter Code XX1, nicht lesbarer Code 1BK, doppelter Punkt 1021 übersprungen, Linie mit nur 1 Punkt (FR1), Fläche mit 2 Punkten (GB4), Selbstüberschneidung (GB3), Lücke 40,00 m > 30 m (ZA1 getrennt) |
| Export | GeoPackage: linien 5, flaechen 4, hinweise 7 · DXF: 9 3D-Polylinien + 7 Punkte |

## Installation

**Aus dem QGIS Plugin Repository (empfohlen):** QGIS → Erweiterungen → Erweiterungen verwalten und installieren → Alle → nach **Linienbildung aus Aufmaß** suchen → Erweiterung installieren

**Aus ZIP:**

1. Dieses Repository als ZIP herunterladen (Code → Download ZIP) und entpacken
2. Nur den Ordner `linienbildung` zippen (die ZIP enthält dann `linienbildung/…`)
3. QGIS → Erweiterungen → Erweiterungen verwalten und installieren → Aus ZIP installieren → ZIP wählen

In der Werkzeugleiste und unter Vektor → Linienbildung aus Aufmaß erscheint das Symbol von Linienbildung aus Aufmaß.

Voraussetzungen: QGIS 3.28 oder neuer (vorbereitet für QGIS 4 / Qt6).

## Bedienung

1. Punktlayer des Aufmaßes laden (z. B. `testdata/aufmass_punkte.gpkg`)
2. **Linienbildung aus Aufmaß** öffnen (Werkzeugleiste oder Menü Vektor)
3. Punktlayer, Codefeld, Reihenfolge (Punktnummer) und optional das Höhenfeld wählen
4. Codetabelle und maximalen Punktabstand prüfen (Standard 30 m)
5. **Linien bilden** klicken – Ergebnistabelle und die Layer Linien, Flächen und Hinweise entstehen
6. Doppelklick auf eine Zeile zoomt zum Objekt
7. **Export GeoPackage …** oder **Export DXF …**

## Technische Details

- **PyQGIS**: Memory-Layer (LineStringZ, PolygonZ, Point) mit kategorisierter Darstellung, eigene Ergebnislayer sind im Auswahlfeld ausgeschlossen
- **Logik**: `core.py` in reinem Python ohne Zusatzbibliotheken (Gruppierung, natürliche Sortierung, Steuercodes, Lücken- und Doppelpunktprüfung, Test auf Selbstüberschneidung, Fläche nach Gauß) – ohne QGIS testbar
- **Oberfläche**: Dialog ohne .ui-Datei (QgsMapLayerComboBox, QgsFieldComboBox, bearbeitbare Codetabelle, Ergebnistabelle mit Zoom)
- **Export**: GeoPackage über `QgsVectorFileWriter.writeAsVectorFormatV3`, DXF R12 direkt geschrieben (3D-Polylinien, Layer je Code)
- **Einstellungen / Übersetzung**: QgsSettings; deutsche Texte im Code, englisches Wörterbuch in `i18n.py`, auch für Meldungen aus `core.py`
- Kompatibel mit QGIS 3.x und 4.x

## Roadmap

- Bögen (Bogencodes) und Parallellinien (z. B. Bordstein oben/unten aus einer Linie)
- Import der Codetabelle aus CSV und Export als Codekatalog

## Werkzeuge

QGIS 3.44 · Python · PyQGIS · Qt (PyQt) · GDAL/OGR · GeoPackage · DXF

## Lizenz

MIT-Lizenz – siehe [LICENSE](LICENSE)
