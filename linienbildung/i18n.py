# -*- coding: utf-8 -*-
"""Übersetzung: Texte stehen deutsch im Code, EN-Wörterbuch für alle anderen Sprachen."""

_LANG = {"value": "en"}

EN = {
    "Linienbildung aus Aufmaß": "Survey Line Builder",
    "Linienbildung aus Aufmaß …": "Survey Line Builder …",
    "Punktlayer (Aufmaß):": "Point layer (survey):",
    "Codefeld:": "Code field:",
    "Reihenfolge (Punktnummer):": "Order (point number):",
    "Höhenfeld (optional):": "Height field (optional):",
    "Max. Punktabstand in einer Linie (m):": "Max. point distance within a line (m):",
    "Nur ausgewählte Punkte": "Selected points only",
    "Codetabelle": "Code table",
    "Code": "Code",
    "Typ": "Type",
    "Bezeichnung": "Label",
    "Linie": "Line",
    "Fläche": "Polygon",
    "Punkt": "Point",
    "Zeile hinzufügen": "Add row",
    "Zeile löschen": "Delete row",
    "Standard": "Default",
    "Linien bilden": "Build lines",
    "Export GeoPackage …": "Export GeoPackage …",
    "Export DXF …": "Export DXF …",
    "Schließen": "Close",
    "Objekt": "Object",
    "Linien-Nr.": "Line no.",
    "Punkte": "Points",
    "Länge (m)": "Length (m)",
    "Fläche (m²)": "Area (m²)",
    "Status": "Status",
    "Hinweis": "Note",
    "OK": "OK",
    "Prüfen": "Check",
    "Fehler": "Error",
    "Bitte einen Punktlayer wählen.": "Please select a point layer.",
    "Bitte ein Codefeld wählen.": "Please select a code field.",
    "Bitte zuerst Linien bilden.": "Please build lines first.",
    "Export gespeichert: {path}": "Export saved: {path}",
    "Export fehlgeschlagen: {msg}": "Export failed: {msg}",
    "{lines} Linien, {polys} Flächen, {points} Punktobjekte aus {total} Punkten; {issues} Hinweise.":
        "{lines} lines, {polys} polygons, {points} point objects from {total} points; {issues} notes.",
    "Linienbildung – Linien": "Line builder – lines",
    "Linienbildung – Flächen": "Line builder – polygons",
    "Linienbildung – Hinweise": "Line builder – notes",
    "Unbekannter Code „{code}“": "Unknown code \"{code}\"",
    "Code nicht lesbar „{code}“": "Code not readable \"{code}\"",
    "Linie mit nur 1 Punkt": "Line with only 1 point",
    "Fläche mit weniger als 3 Punkten ({n})": "Polygon with fewer than 3 points ({n})",
    "Fläche überschneidet sich selbst": "Polygon intersects itself",
    "Lücke {dist} m > {limit} m – Linie getrennt": "Gap {dist} m > {limit} m – line split",
    "Doppelter Punkt {pid} übersprungen": "Duplicate point {pid} skipped",
    "Doppelte Punktnummer {pid}": "Duplicate point number {pid}",
    "Linie durch Steuercode geschlossen": "Line closed by control code",
    "GeoPackage (*.gpkg)": "GeoPackage (*.gpkg)",
    "DXF (*.dxf)": "DXF (*.dxf)",
    "Bordkante": "Curb edge",
    "Fahrbahnrand": "Road edge",
    "Zaun": "Fence",
    "Gebäude": "Building",
    "Grünfläche": "Green area",
    "Schacht": "Manhole",
    "Baum": "Tree",
    "Doppelklick auf eine Zeile zoomt zum Objekt.": "Double-click a row to zoom to the object.",
}


def set_language(code):
    """Sprache setzen: 'de…' → Deutsch, sonst Englisch."""
    _LANG["value"] = "de" if str(code or "").lower().startswith("de") else "en"


def language():
    return _LANG["value"]


def tr(text, **kwargs):
    """Text übersetzen und Platzhalter füllen."""
    out = text if _LANG["value"] == "de" else EN.get(text, text)
    if kwargs:
        out = out.format(**kwargs)
    return out
