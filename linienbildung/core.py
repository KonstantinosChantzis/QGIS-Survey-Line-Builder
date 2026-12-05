# -*- coding: utf-8 -*-
"""Logik der Linienbildung in reinem Python (ohne QGIS testbar).

Aus Vermessungspunkten (Code + Punktnummer) werden Linien und Flächen gebildet.
Codeformat: <CODE><Liniennummer>[.<Steuercode>], z. B. BK1, BK1.S, GB2.C
Steuercodes: S = neue Linie beginnen, E = Linie beenden, C = Linie schließen.
"""

import math
import re

from .i18n import tr

LINE = "line"
POLYGON = "polygon"
POINT = "point"
TYPES = (LINE, POLYGON, POINT)

# Standard-Codetabelle: Code, Typ, Bezeichnung (deutsch, wird über tr übersetzt)
DEFAULT_CODES = [
    ("BK", LINE, "Bordkante"),
    ("FR", LINE, "Fahrbahnrand"),
    ("ZA", LINE, "Zaun"),
    ("GB", POLYGON, "Gebäude"),
    ("GF", POLYGON, "Grünfläche"),
    ("SC", POINT, "Schacht"),
    ("BA", POINT, "Baum"),
]

_CODE_RE = re.compile(r"^([A-Za-z]+)(\d*)(?:[.\-_]([SECsec]))?$")
_NUM_RE = re.compile(r"(\d+)")
DUPLICATE_TOLERANCE = 0.01


def parse_code(raw):
    """Code zerlegen → (Basiscode, Liniennummer, Steuercode) oder None."""
    text = str(raw if raw is not None else "").strip()
    match = _CODE_RE.match(text)
    if not match:
        return None
    base = match.group(1).upper()
    line_no = match.group(2) or "1"
    control = (match.group(3) or "").upper()
    return base, str(int(line_no)), control


def natural_key(value):
    """Sortierschlüssel für Punktnummern (P2 vor P10)."""
    parts = _NUM_RE.split(str(value if value is not None else ""))
    key = []
    for part in parts:
        if part.isdigit():
            key.append((0, int(part), ""))
        elif part:
            key.append((1, 0, part.lower()))
    return key


def code_table_dict(code_table):
    """Liste (Code, Typ, Bezeichnung) → Wörterbuch {CODE: (Typ, Bezeichnung)}."""
    out = {}
    for code, kind, label in code_table:
        code = str(code).strip().upper()
        if code and kind in TYPES:
            out[code] = (kind, str(label).strip() or code)
    return out


def distance(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def length_2d(coords):
    return sum(distance(coords[i], coords[i + 1]) for i in range(len(coords) - 1))


def area_2d(ring):
    """Fläche nach Gaußscher Trapezformel (Ring geschlossen oder offen)."""
    pts = ring[:-1] if len(ring) > 1 and ring[0][:2] == ring[-1][:2] else ring
    total = 0.0
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        total += a[0] * b[1] - b[0] * a[1]
    return abs(total) / 2.0


def _orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _segments_cross(p1, p2, p3, p4):
    d1 = _orient(p3, p4, p1)
    d2 = _orient(p3, p4, p2)
    d3 = _orient(p1, p2, p3)
    d4 = _orient(p1, p2, p4)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and 0 not in (d1, d2, d3, d4)


def ring_self_intersects(ring):
    """True, wenn sich ein geschlossener Ring selbst schneidet."""
    n = len(ring) - 1
    for i in range(n):
        for j in range(i + 1, n):
            if j == i + 1 or (i == 0 and j == n - 1):
                continue
            if _segments_cross(ring[i], ring[i + 1], ring[j], ring[j + 1]):
                return True
    return False


class Result:
    """Ergebnis der Linienbildung."""

    def __init__(self):
        self.features = []       # Linien und Flächen
        self.point_objects = []  # Punktobjekte (z. B. Schacht, Baum)
        self.issues = []         # Hinweise mit Lage
        self.total_points = 0

    def count(self, kind):
        return sum(1 for f in self.features if f["kind"] == kind)

    def summary(self):
        return tr(
            "{lines} Linien, {polys} Flächen, {points} Punktobjekte aus {total} Punkten; {issues} Hinweise.",
            lines=self.count(LINE), polys=self.count(POLYGON), points=len(self.point_objects),
            total=self.total_points, issues=len(self.issues))

    def totals_by_code(self):
        """Summen je Code: Anzahl, Länge (m), Fläche (m²)."""
        out = {}
        for feat in self.features:
            row = out.setdefault(feat["code"], {"label": feat["label"], "kind": feat["kind"],
                                                "count": 0, "length": 0.0, "area": 0.0})
            row["count"] += 1
            row["length"] += feat["length"]
            row["area"] += feat["area"]
        return out


def _issue(result, point, message):
    result.issues.append({"fid": point.get("fid"), "pid": point.get("pid"), "x": point["x"],
                          "y": point["y"], "code": point.get("code"), "message": message})


def _make_feature(result, base, line_no, kind, label, segment, closed):
    coords = [(p["x"], p["y"], p.get("z")) for p in segment["points"]]
    notes = list(segment["notes"])
    status = "OK"
    if kind == POLYGON or closed:
        coords = coords + [coords[0]]
    area = area_2d(coords) if kind == POLYGON else 0.0
    if kind == POLYGON and ring_self_intersects(coords):
        notes.append(tr("Fläche überschneidet sich selbst"))
        status = "Prüfen"
        _issue(result, segment["points"][0], tr("Fläche überschneidet sich selbst"))
    if kind == LINE and closed:
        notes.append(tr("Linie durch Steuercode geschlossen"))
    if segment.get("gap"):
        status = "Prüfen"
    result.features.append({
        "id": len(result.features) + 1,
        "kind": kind,
        "code": base,
        "label": label,
        "line_no": line_no,
        "part": segment["part"],
        "n_points": len(segment["points"]),
        "length": round(length_2d(coords), 3),
        "area": round(area, 3),
        "coords": coords,
        "point_ids": [p.get("pid") for p in segment["points"]],
        "status": status,
        "note": "; ".join(notes),
    })


def _split_group(result, points, max_gap):
    """Punkte einer Linie in Abschnitte teilen (Steuercodes, Lücken, Doppelpunkte)."""
    segments = []
    current = {"points": [], "notes": [], "closed": False, "gap": False}

    def finish(closed=False):
        if current["points"]:
            current["closed"] = closed
            segments.append(dict(current))
        current["points"] = []
        current["notes"] = []
        current["closed"] = False
        current["gap"] = False

    for p in points:
        prev = current["points"][-1] if current["points"] else None
        if prev is not None and p["control"] == "S":
            finish()
            prev = None
        if prev is not None and distance((prev["x"], prev["y"]), (p["x"], p["y"])) < DUPLICATE_TOLERANCE:
            _issue(result, p, tr("Doppelter Punkt {pid} übersprungen", pid=p.get("pid")))
            continue
        if prev is not None and max_gap and max_gap > 0:
            gap = distance((prev["x"], prev["y"]), (p["x"], p["y"]))
            if gap > max_gap:
                text = tr("Lücke {dist} m > {limit} m – Linie getrennt", dist=f"{gap:.2f}", limit=f"{max_gap:g}")
                _issue(result, p, text)
                finish()
                current["notes"] = [text]
                current["gap"] = True
        current["points"].append(p)
        if p["control"] == "E":
            finish()
        elif p["control"] == "C":
            finish(closed=True)
    finish()
    for number, seg in enumerate(segments, start=1):
        seg["part"] = number
    return segments


def build(points, code_table=None, max_gap=30.0):
    """Linien und Flächen bilden.

    points: Liste von dict mit fid, pid (Punktnummer/Reihenfolge), x, y, z (optional), code.
    code_table: Liste (Code, Typ, Bezeichnung); Standard DEFAULT_CODES.
    max_gap: größter erlaubter Punktabstand innerhalb einer Linie in m (0 = aus).
    """
    table = code_table_dict(code_table if code_table is not None else DEFAULT_CODES)
    result = Result()
    result.total_points = len(points)
    groups = {}
    seen_pids = {}
    for p in points:
        pid_key = str(p.get("pid"))
        if pid_key in seen_pids:
            _issue(result, p, tr("Doppelte Punktnummer {pid}", pid=p.get("pid")))
        seen_pids[pid_key] = True
        parsed = parse_code(p.get("code"))
        if parsed is None:
            _issue(result, p, tr("Code nicht lesbar „{code}“", code=p.get("code")))
            continue
        base, line_no, control = parsed
        if base not in table:
            _issue(result, p, tr("Unbekannter Code „{code}“", code=p.get("code")))
            continue
        kind, label = table[base]
        item = dict(p)
        item["control"] = control
        if kind == POINT:
            result.point_objects.append({"fid": p.get("fid"), "pid": p.get("pid"), "x": p["x"], "y": p["y"],
                                         "z": p.get("z"), "code": base, "label": label})
            continue
        groups.setdefault((base, int(line_no)), {"kind": kind, "label": label, "points": []})["points"].append(item)

    for (base, line_no) in sorted(groups):
        group = groups[(base, line_no)]
        pts = sorted(group["points"], key=lambda q: natural_key(q.get("pid")))
        for seg in _split_group(result, pts, max_gap):
            n = len(seg["points"])
            if group["kind"] == POLYGON and n < 3:
                _issue(result, seg["points"][0], tr("Fläche mit weniger als 3 Punkten ({n})", n=n))
                continue
            if group["kind"] == LINE and n < 2:
                _issue(result, seg["points"][0], tr("Linie mit nur 1 Punkt"))
                continue
            _make_feature(result, base, line_no, group["kind"], group["label"], seg, seg["closed"])
    return result


# ---------------------------------------------------------------- DXF-Export (R12, ohne Zusatzbibliotheken)

_DXF_COLORS = {"BK": 1, "FR": 8, "ZA": 3, "GB": 5, "GF": 3, "SC": 4, "BA": 3}


def _dxf_layer_name(code):
    return re.sub(r"[^A-Za-z0-9_\-]", "_", str(code)).upper() or "0"


def dxf_text(result):
    """DXF R12 (ASCII) als Text: je Code ein Layer, 3D-Polylinien, Punktobjekte als POINT."""
    layers = sorted({_dxf_layer_name(f["code"]) for f in result.features}
                    | {_dxf_layer_name(p["code"]) for p in result.point_objects})
    out = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "0", "ENDSEC",
           "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", str(len(layers) + 1),
           "0", "LAYER", "2", "0", "70", "0", "62", "7", "6", "CONTINUOUS"]
    for name in layers:
        out += ["0", "LAYER", "2", name, "70", "0", "62", str(_DXF_COLORS.get(name, 7)), "6", "CONTINUOUS"]
    out += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    for feat in result.features:
        layer = _dxf_layer_name(feat["code"])
        coords = feat["coords"]
        closed = len(coords) > 2 and coords[0][:2] == coords[-1][:2]
        if closed:
            coords = coords[:-1]
        flag = 8 + (1 if closed else 0)
        out += ["0", "POLYLINE", "8", layer, "66", "1", "10", "0.0", "20", "0.0", "30", "0.0", "70", str(flag)]
        for x, y, z in coords:
            out += ["0", "VERTEX", "8", layer, "10", f"{x:.3f}", "20", f"{y:.3f}",
                    "30", f"{(z or 0.0):.3f}", "70", "32"]
        out += ["0", "SEQEND", "8", layer]
    for pt in result.point_objects:
        out += ["0", "POINT", "8", _dxf_layer_name(pt["code"]), "10", f"{pt['x']:.3f}",
                "20", f"{pt['y']:.3f}", "30", f"{(pt.get('z') or 0.0):.3f}"]
    out += ["0", "ENDSEC", "0", "EOF"]
    return "\n".join(out) + "\n"


def write_dxf(path, result):
    """DXF-Datei schreiben; gibt die Anzahl der Objekte zurück."""
    with open(path, "w", encoding="ascii", errors="replace", newline="\r\n") as handle:
        handle.write(dxf_text(result))
    return len(result.features) + len(result.point_objects)
