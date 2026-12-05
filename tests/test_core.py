# -*- coding: utf-8 -*-
"""Tests der Linienbildung mit den synthetischen Testdaten (ohne QGIS)."""

import os
import sqlite3
import struct
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from linienbildung import core, i18n  # noqa: E402

GPKG = os.path.join(os.path.dirname(__file__), "..", "testdata", "aufmass_punkte.gpkg")


def read_gpkg_points(path):
    """Punkte aus dem GeoPackage lesen (GPKG-Header + WKB Point Z, ohne GDAL)."""
    con = sqlite3.connect(path)
    rows = con.execute("SELECT fid, punktnr, code, hoehe, geom FROM aufmass_punkte").fetchall()
    con.close()
    points = []
    for fid, pid, code, height, blob in rows:
        flags = blob[3]
        env = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(flags >> 1) & 7]
        wkb = blob[8 + env:]
        order = "<" if wkb[0] == 1 else ">"
        x, y = struct.unpack(order + "dd", wkb[5:21])
        points.append({"fid": fid, "pid": pid, "x": x, "y": y, "z": height, "code": code})
    return points


@pytest.fixture(scope="module")
def result():
    i18n.set_language("de")
    return core.build(read_gpkg_points(GPKG), core.DEFAULT_CODES, 30.0)


def test_parse_code():
    assert core.parse_code("BK1") == ("BK", "1", "")
    assert core.parse_code("gb12.c") == ("GB", "12", "C")
    assert core.parse_code("SC") == ("SC", "1", "")
    assert core.parse_code("1BK") is None


def test_counts(result):
    assert result.total_points == 72
    assert result.count(core.LINE) == 5
    assert result.count(core.POLYGON) == 4
    assert len(result.point_objects) == 7
    assert len(result.issues) == 7


def test_lengths_and_areas(result):
    totals = result.totals_by_code()
    assert totals["BK"]["length"] == pytest.approx(143.687, abs=0.01)
    assert totals["ZA"]["length"] == pytest.approx(40.008, abs=0.01)
    areas = {(f["code"], f["line_no"]): f["area"] for f in result.features if f["kind"] == core.POLYGON}
    assert areas[("GB", 1)] == pytest.approx(120.0)
    assert areas[("GB", 2)] == pytest.approx(156.0)
    assert areas[("GF", 1)] == pytest.approx(585.0)


def test_sorted_by_point_number(result):
    bk1 = [f for f in result.features if f["code"] == "BK" and f["line_no"] == 1][0]
    numbers = [int(p) for p in bk1["point_ids"]]
    assert numbers == sorted(numbers)


def test_checks(result):
    text = " | ".join(i["message"] for i in result.issues)
    for part in ("Unbekannter Code", "Code nicht lesbar", "Doppelter Punkt", "nur 1 Punkt",
                 "überschneidet sich selbst", "weniger als 3 Punkten", "Lücke 40.00 m"):
        assert part in text
    status = {(f["code"], f["line_no"], f["part"]): f["status"] for f in result.features}
    assert status[("GB", 3, 1)] == "Prüfen"
    assert status[("ZA", 1, 2)] == "Prüfen"
    closed = [f for f in result.features if f["code"] == "BK" and f["line_no"] == 3][0]
    assert closed["coords"][0] == closed["coords"][-1]


def test_control_codes():
    pts = [{"pid": i, "x": float(i), "y": 0.0, "code": c}
           for i, c in enumerate(["ZA1", "ZA1", "ZA1.E", "ZA1", "ZA1", "ZA1.S", "ZA1"], start=1)]
    res = core.build(pts, core.DEFAULT_CODES, 0)
    assert [f["n_points"] for f in res.features] == [3, 2, 2]


def test_english_messages():
    i18n.set_language("en")
    res = core.build([{"pid": 1, "x": 0.0, "y": 0.0, "code": "QQ1"}])
    assert res.issues[0]["message"] == 'Unknown code "QQ1"'
    i18n.set_language("de")


def test_dxf(result, tmp_path):
    path = tmp_path / "linien.dxf"
    assert core.write_dxf(str(path), result) == 16
    text = path.read_text(encoding="ascii")
    assert text.count("POLYLINE") == 9
    assert text.count("\nPOINT\n") == 7
    assert text.strip().endswith("EOF")
