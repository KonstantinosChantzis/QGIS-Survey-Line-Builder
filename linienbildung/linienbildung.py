# -*- coding: utf-8 -*-
"""QGIS-Plugin Linienbildung aus Aufmaß: Menü, Werkzeugleiste, Ergebnislayer und Export."""

import math
import os

from qgis.core import (NULL, QgsCategorizedSymbolRenderer, QgsCoordinateTransform, QgsFeature,
                       QgsGeometry, QgsLineString, QgsPoint, QgsPolygon, QgsProject, QgsRectangle,
                       QgsRendererCategory, QgsSettings, QgsSymbol, QgsVectorFileWriter, QgsVectorLayer)
from qgis.PyQt.QtCore import QLocale
from qgis.PyQt.QtGui import QColor, QIcon
from qgis.PyQt.QtWidgets import QAction, QFileDialog, QMessageBox

from . import core
from .dialog import LinienbildungDialog, qt_enum
from .i18n import set_language, tr

OUTPUT_PROP = "linienbildung/output"
COLORS = {"BK": "#C0392B", "FR": "#7F8C8D", "ZA": "#27AE60", "GB": "#2E5C8A", "GF": "#7DBE5C",
          "SC": "#16A085", "BA": "#1E8449"}
FALLBACK_COLORS = ["#8E44AD", "#D35400", "#2C3E50", "#B7950B", "#117A65"]
MIN_ZOOM = 100.0


class LinienbildungPlugin:
    """Plugin-Klasse."""

    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.dialog = None
        self.result = None
        self.layers = []
        self.rows = []
        self.source_crs = None
        locale = QgsSettings().value("locale/userLocale", "") or QLocale.system().name()
        set_language(locale)

    # ------------------------------------------------------------ GUI
    def initGui(self):
        icon = QIcon(os.path.join(os.path.dirname(__file__), "icon.png"))
        self.action = QAction(icon, tr("Linienbildung aus Aufmaß …"), self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToVectorMenu(tr("Linienbildung aus Aufmaß"), self.action)

    def unload(self):
        self.iface.removePluginVectorMenu(tr("Linienbildung aus Aufmaß"), self.action)
        self.iface.removeToolBarIcon(self.action)

    def _own_layers(self):
        return [lyr for lyr in QgsProject.instance().mapLayers().values() if lyr.customProperty(OUTPUT_PROP)]

    def run(self):
        self.dialog = LinienbildungDialog(self.iface.mainWindow(), self._own_layers())
        self.dialog.run_requested.connect(self.build)
        self.dialog.export_gpkg_requested.connect(self.export_gpkg)
        self.dialog.export_dxf_requested.connect(self.export_dxf)
        self.dialog.zoom_requested.connect(self.zoom_to_row)
        self.dialog.show()

    # ------------------------------------------------------------ Punkte lesen
    @staticmethod
    def _value(feature, field):
        if not field:
            return None
        value = feature[field]
        if value is None or value == NULL:
            return None
        return value

    def read_points(self, layer, code_field, order_field, height_field, selected_only):
        points = []
        features = layer.getSelectedFeatures() if selected_only else layer.getFeatures()
        for feat in features:
            geom = feat.geometry()
            if geom is None or geom.isEmpty():
                continue
            part = geom.constGet()
            if hasattr(part, "geometryN"):
                part = part.geometryN(0)
            z = part.z() if part.is3D() else None
            height = self._value(feat, height_field)
            if height is not None:
                z = float(height)
            if z is not None and math.isnan(z):
                z = None
            order = self._value(feat, order_field)
            points.append({"fid": feat.id(), "pid": order if order is not None else feat.id(),
                           "x": part.x(), "y": part.y(), "z": z, "code": self._value(feat, code_field)})
        return points

    # ------------------------------------------------------------ Linien bilden
    def build(self):
        dlg = self.dialog
        layer = dlg.layer_combo.currentLayer()
        if layer is None:
            QMessageBox.warning(dlg, tr("Linienbildung aus Aufmaß"), tr("Bitte einen Punktlayer wählen."))
            return
        if not dlg.code_field.currentField():
            QMessageBox.warning(dlg, tr("Linienbildung aus Aufmaß"), tr("Bitte ein Codefeld wählen."))
            return
        points = self.read_points(layer, dlg.code_field.currentField(), dlg.order_field.currentField(),
                                  dlg.height_field.currentField(), dlg.selected_only.isChecked())
        self.source_crs = layer.crs()
        self.result = core.build(points, dlg.code_rows(), dlg.max_gap.value())
        self._make_layers()
        dlg.show_result(self.result)
        self.rows = [("feature", f) for f in self.result.features] + [("issue", i) for i in self.result.issues]
        self.iface.messageBar().pushInfo(tr("Linienbildung aus Aufmaß"), self.result.summary())

    def _remove_old_layers(self):
        project = QgsProject.instance()
        for lyr in self._own_layers():
            project.removeMapLayer(lyr.id())
        self.layers = []

    def _make_layers(self):
        self._remove_old_layers()
        crs = self.source_crs.authid() or "EPSG:25832"
        fields = ("&field=id:integer&field=code:string(20)&field=bezeichnung:string(60)&field=linie_nr:integer"
                  "&field=teil:integer&field=punkte:integer&field=laenge_m:double&field=flaeche_m2:double"
                  "&field=status:string(20)&field=hinweis:string(254)&field=punktnummern:string(254)")
        lines = QgsVectorLayer(f"LineStringZ?crs={crs}{fields}", tr("Linienbildung – Linien"), "memory")
        polys = QgsVectorLayer(f"PolygonZ?crs={crs}{fields}", tr("Linienbildung – Flächen"), "memory")
        notes = QgsVectorLayer(f"Point?crs={crs}&field=punktnr:string(40)&field=code:string(40)"
                               "&field=hinweis:string(254)", tr("Linienbildung – Hinweise"), "memory")
        line_feats, poly_feats, note_feats = [], [], []
        for feat in self.result.features:
            pts = [QgsPoint(x, y, z if z is not None else 0.0) for x, y, z in feat["coords"]]
            out = QgsFeature(lines.fields() if feat["kind"] == core.LINE else polys.fields())
            if feat["kind"] == core.LINE:
                out.setGeometry(QgsGeometry(QgsLineString(pts)))
            else:
                polygon = QgsPolygon()
                polygon.setExteriorRing(QgsLineString(pts))
                out.setGeometry(QgsGeometry(polygon))
            out.setAttributes([feat["id"], feat["code"], feat["label"], int(feat["line_no"]), feat["part"],
                               feat["n_points"], feat["length"], feat["area"], tr(feat["status"]),
                               feat["note"][:254], ", ".join(str(p) for p in feat["point_ids"])[:254]])
            (line_feats if feat["kind"] == core.LINE else poly_feats).append(out)
        for issue in self.result.issues:
            out = QgsFeature(notes.fields())
            out.setGeometry(QgsGeometry(QgsPoint(issue["x"], issue["y"])))
            out.setAttributes([str(issue.get("pid")), str(issue.get("code") or ""), issue["message"][:254]])
            note_feats.append(out)
        for layer, feats in ((polys, poly_feats), (lines, line_feats), (notes, note_feats)):
            layer.dataProvider().addFeatures(feats)
            layer.updateExtents()
            layer.setCustomProperty(OUTPUT_PROP, True)
        self._style(lines, 0.8)
        self._style(polys, 0.5)
        note_symbol = QgsSymbol.defaultSymbol(notes.geometryType())
        note_symbol.setColor(QColor("#E67E22"))
        note_symbol.setSize(3.2)
        notes.renderer().setSymbol(note_symbol)
        project = QgsProject.instance()
        for layer in (polys, lines, notes):
            project.addMapLayer(layer)
        self.layers = [lines, polys, notes]
        if self.dialog is not None:
            self.dialog.layer_combo.setExceptedLayerList(self.layers)

    def _style(self, layer, width):
        categories = []
        codes = sorted({f["code"] for f in layer.getFeatures()})
        for index, code in enumerate(codes):
            symbol = QgsSymbol.defaultSymbol(layer.geometryType())
            color = QColor(COLORS.get(code, FALLBACK_COLORS[index % len(FALLBACK_COLORS)]))
            if hasattr(symbol, "setWidth"):
                symbol.setColor(color)
                symbol.setWidth(width)
            else:
                color.setAlpha(110)
                symbol.setColor(color)
            categories.append(QgsRendererCategory(code, symbol, code))
        layer.setRenderer(QgsCategorizedSymbolRenderer("code", categories))
        layer.triggerRepaint()

    # ------------------------------------------------------------ Zoom
    def zoom_to_row(self, row):
        if row < 0 or row >= len(self.rows) or self.source_crs is None:
            return
        kind, item = self.rows[row]
        if kind == "feature":
            xs = [c[0] for c in item["coords"]]
            ys = [c[1] for c in item["coords"]]
            rect = QgsRectangle(min(xs), min(ys), max(xs), max(ys))
        else:
            rect = QgsRectangle(item["x"], item["y"], item["x"], item["y"])
        center = rect.center()
        half_w = max(rect.width() * 0.6, MIN_ZOOM / 2)
        half_h = max(rect.height() * 0.6, MIN_ZOOM / 2)
        rect = QgsRectangle(center.x() - half_w, center.y() - half_h, center.x() + half_w, center.y() + half_h)
        canvas = self.iface.mapCanvas()
        transform = QgsCoordinateTransform(self.source_crs, canvas.mapSettings().destinationCrs(),
                                           QgsProject.instance())
        canvas.setExtent(transform.transformBoundingBox(rect))
        canvas.refresh()

    # ------------------------------------------------------------ Export
    def _ready(self):
        if self.result is None or not self.layers:
            QMessageBox.information(self.dialog, tr("Linienbildung aus Aufmaß"), tr("Bitte zuerst Linien bilden."))
            return False
        return True

    def export_gpkg(self):
        if not self._ready():
            return
        path, _filter = QFileDialog.getSaveFileName(self.dialog, tr("Export GeoPackage …"), "",
                                                    tr("GeoPackage (*.gpkg)"))
        if not path:
            return
        if not path.lower().endswith(".gpkg"):
            path += ".gpkg"
        ok, message = self.write_gpkg(path)
        self._report(ok, path, message)

    def write_gpkg(self, path):
        """Linien, Flächen und Hinweise als drei Layer in ein GeoPackage schreiben."""
        context = QgsProject.instance().transformContext()
        no_error = qt_enum(QgsVectorFileWriter, "WriterError", "NoError")
        for index, (layer, name) in enumerate(zip(self.layers, ("linien", "flaechen", "hinweise"))):
            options = QgsVectorFileWriter.SaveVectorOptions()
            options.driverName = "GPKG"
            options.layerName = name
            options.fileEncoding = "UTF-8"
            options.actionOnExistingFile = qt_enum(
                QgsVectorFileWriter, "ActionOnExistingFile",
                "CreateOrOverwriteFile" if index == 0 else "CreateOrOverwriteLayer")
            answer = QgsVectorFileWriter.writeAsVectorFormatV3(layer, path, context, options)
            if answer[0] != no_error:
                return False, answer[1]
        return True, ""

    def export_dxf(self):
        if not self._ready():
            return
        path, _filter = QFileDialog.getSaveFileName(self.dialog, tr("Export DXF …"), "", tr("DXF (*.dxf)"))
        if not path:
            return
        if not path.lower().endswith(".dxf"):
            path += ".dxf"
        core.write_dxf(path, self.result)
        self._report(True, path, "")

    def _report(self, ok, path, message):
        if ok:
            self.iface.messageBar().pushSuccess(tr("Linienbildung aus Aufmaß"), tr("Export gespeichert: {path}",
                                                                                   path=path))
        else:
            QMessageBox.warning(self.dialog, tr("Linienbildung aus Aufmaß"),
                                tr("Export fehlgeschlagen: {msg}", msg=message))
