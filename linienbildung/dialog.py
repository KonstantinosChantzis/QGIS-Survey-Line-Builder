# -*- coding: utf-8 -*-
"""Dialog der Linienbildung (ohne .ui-Datei)."""

import json

from qgis.core import QgsMapLayerProxyModel, QgsSettings
from qgis.gui import QgsFieldComboBox, QgsMapLayerComboBox
from qgis.PyQt.QtCore import pyqtSignal
from qgis.PyQt.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                                 QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel,
                                 QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

from . import core
from .i18n import tr

SETTINGS = "linienbildung/"


def qt_enum(scope, group, name):
    """Voll qualifiziertes Enum (Qt6/QGIS 4) mit Rückfall auf die kurze Form (Qt5)."""
    holder = getattr(scope, group, None)
    if holder is not None and hasattr(holder, name):
        return getattr(holder, name)
    return getattr(scope, name)


class LinienbildungDialog(QDialog):
    """Eingaben, Codetabelle und Ergebnistabelle."""

    run_requested = pyqtSignal()
    export_gpkg_requested = pyqtSignal()
    export_dxf_requested = pyqtSignal()
    zoom_requested = pyqtSignal(int)

    def __init__(self, parent=None, excepted_layers=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Linienbildung aus Aufmaß"))
        self.resize(860, 720)
        self.settings = QgsSettings()

        self.layer_combo = QgsMapLayerComboBox()
        self.layer_combo.setFilters(qt_enum(QgsMapLayerProxyModel, "Filter", "PointLayer"))
        if excepted_layers:
            self.layer_combo.setExceptedLayerList(excepted_layers)
        self.code_field = QgsFieldComboBox()
        self.order_field = QgsFieldComboBox()
        self.order_field.setAllowEmptyFieldName(True)
        self.height_field = QgsFieldComboBox()
        self.height_field.setAllowEmptyFieldName(True)
        self.layer_combo.layerChanged.connect(self._layer_changed)

        self.max_gap = QDoubleSpinBox()
        self.max_gap.setRange(0.0, 10000.0)
        self.max_gap.setDecimals(1)
        self.max_gap.setValue(float(self.settings.value(SETTINGS + "max_gap", 30.0)))
        self.selected_only = QCheckBox(tr("Nur ausgewählte Punkte"))

        form = QFormLayout()
        form.addRow(tr("Punktlayer (Aufmaß):"), self.layer_combo)
        form.addRow(tr("Codefeld:"), self.code_field)
        form.addRow(tr("Reihenfolge (Punktnummer):"), self.order_field)
        form.addRow(tr("Höhenfeld (optional):"), self.height_field)
        form.addRow(tr("Max. Punktabstand in einer Linie (m):"), self.max_gap)
        form.addRow("", self.selected_only)

        # Codetabelle
        self.code_table = QTableWidget(0, 3)
        self.code_table.setHorizontalHeaderLabels([tr("Code"), tr("Typ"), tr("Bezeichnung")])
        self.code_table.horizontalHeader().setSectionResizeMode(
            2, qt_enum(QHeaderView, "ResizeMode", "Stretch"))
        self.code_table.setMaximumHeight(180)
        btn_add = QPushButton(tr("Zeile hinzufügen"))
        btn_del = QPushButton(tr("Zeile löschen"))
        btn_default = QPushButton(tr("Standard"))
        btn_add.clicked.connect(lambda: self._add_code_row("", core.LINE, ""))
        btn_del.clicked.connect(self._delete_code_row)
        btn_default.clicked.connect(lambda: self._fill_codes(core.DEFAULT_CODES))
        code_buttons = QHBoxLayout()
        for btn in (btn_add, btn_del, btn_default):
            code_buttons.addWidget(btn)
        code_buttons.addStretch()
        code_box = QGroupBox(tr("Codetabelle"))
        code_layout = QVBoxLayout(code_box)
        code_layout.addWidget(self.code_table)
        code_layout.addLayout(code_buttons)
        self._fill_codes(self._stored_codes())

        # Ergebnis
        self.summary = QLabel("")
        self.summary.setWordWrap(True)
        self.result_table = QTableWidget(0, 8)
        self.result_table.setHorizontalHeaderLabels([
            tr("Objekt"), tr("Code"), tr("Linien-Nr."), tr("Punkte"), tr("Länge (m)"), tr("Fläche (m²)"),
            tr("Status"), tr("Hinweis")])
        self.result_table.setEditTriggers(qt_enum(QAbstractItemView, "EditTrigger", "NoEditTriggers"))
        self.result_table.setSelectionBehavior(qt_enum(QAbstractItemView, "SelectionBehavior", "SelectRows"))
        self.result_table.horizontalHeader().setSectionResizeMode(
            7, qt_enum(QHeaderView, "ResizeMode", "Stretch"))
        self.result_table.cellDoubleClicked.connect(lambda row, _col: self.zoom_requested.emit(row))
        hint = QLabel(tr("Doppelklick auf eine Zeile zoomt zum Objekt."))

        self.btn_run = QPushButton(tr("Linien bilden"))
        self.btn_gpkg = QPushButton(tr("Export GeoPackage …"))
        self.btn_dxf = QPushButton(tr("Export DXF …"))
        self.btn_run.clicked.connect(self._run_clicked)
        self.btn_gpkg.clicked.connect(self.export_gpkg_requested.emit)
        self.btn_dxf.clicked.connect(self.export_dxf_requested.emit)
        buttons = QDialogButtonBox(qt_enum(QDialogButtonBox, "StandardButton", "Close"))
        buttons.rejected.connect(self.reject)
        actions = QHBoxLayout()
        for btn in (self.btn_run, self.btn_gpkg, self.btn_dxf):
            actions.addWidget(btn)
        actions.addStretch()
        actions.addWidget(buttons)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(code_box)
        layout.addWidget(self.summary)
        layout.addWidget(self.result_table)
        layout.addWidget(hint)
        layout.addLayout(actions)
        self._layer_changed(self.layer_combo.currentLayer())

    # ------------------------------------------------------------ Felder
    def _layer_changed(self, layer):
        for combo in (self.code_field, self.order_field, self.height_field):
            combo.setLayer(layer)
        if layer is None:
            return
        names = [f.name() for f in layer.fields()]
        lower = {n.lower(): n for n in names}
        stored = {
            self.code_field: self.settings.value(SETTINGS + "code_field", ""),
            self.order_field: self.settings.value(SETTINGS + "order_field", ""),
            self.height_field: self.settings.value(SETTINGS + "height_field", ""),
        }
        guesses = {
            self.code_field: ("code", "punktcode", "pcode", "objektcode"),
            self.order_field: ("punktnr", "punktnummer", "pnr", "nr", "point_no", "id"),
            self.height_field: ("hoehe", "höhe", "z", "height", "elevation"),
        }
        for combo, candidates in guesses.items():
            if stored[combo] in names:
                combo.setField(stored[combo])
                continue
            for cand in candidates:
                if cand in lower:
                    combo.setField(lower[cand])
                    break

    # ------------------------------------------------------------ Codetabelle
    def _stored_codes(self):
        text = self.settings.value(SETTINGS + "codes", "")
        if not text:
            return core.DEFAULT_CODES
        rows = json.loads(text)
        return [tuple(r) for r in rows if isinstance(r, list) and len(r) == 3] or core.DEFAULT_CODES

    def _fill_codes(self, rows):
        self.code_table.setRowCount(0)
        for code, kind, label in rows:
            self._add_code_row(code, kind, tr(label))

    def _add_code_row(self, code, kind, label):
        row = self.code_table.rowCount()
        self.code_table.insertRow(row)
        self.code_table.setItem(row, 0, QTableWidgetItem(code))
        combo = QComboBox()
        for value, text in ((core.LINE, tr("Linie")), (core.POLYGON, tr("Fläche")), (core.POINT, tr("Punkt"))):
            combo.addItem(text, value)
        combo.setCurrentIndex(max(0, combo.findData(kind)))
        self.code_table.setCellWidget(row, 1, combo)
        self.code_table.setItem(row, 2, QTableWidgetItem(label))

    def _delete_code_row(self):
        row = self.code_table.currentRow()
        if row >= 0:
            self.code_table.removeRow(row)

    def code_rows(self):
        rows = []
        for row in range(self.code_table.rowCount()):
            code_item = self.code_table.item(row, 0)
            label_item = self.code_table.item(row, 2)
            combo = self.code_table.cellWidget(row, 1)
            code = code_item.text().strip().upper() if code_item else ""
            if code:
                rows.append((code, combo.currentData(), label_item.text().strip() if label_item else code))
        return rows

    # ------------------------------------------------------------ Ablauf
    def _run_clicked(self):
        self.settings.setValue(SETTINGS + "codes", json.dumps([list(r) for r in self.code_rows()]))
        self.settings.setValue(SETTINGS + "max_gap", self.max_gap.value())
        self.settings.setValue(SETTINGS + "code_field", self.code_field.currentField())
        self.settings.setValue(SETTINGS + "order_field", self.order_field.currentField())
        self.settings.setValue(SETTINGS + "height_field", self.height_field.currentField())
        self.run_requested.emit()

    def show_result(self, result):
        """Ergebnis in der Tabelle zeigen: erst Linien/Flächen, dann Hinweise."""
        self.summary.setText(result.summary())
        rows = []
        for feat in result.features:
            line_no = str(feat["line_no"]) + (f".{feat['part']}" if feat["part"] > 1 else "")
            rows.append([feat["label"], feat["code"], line_no,
                         str(feat["n_points"]), f"{feat['length']:.2f}",
                         f"{feat['area']:.2f}" if feat["kind"] == core.POLYGON else "",
                         tr(feat["status"]), feat["note"]])
        for issue in result.issues:
            rows.append([tr("Hinweis"), str(issue.get("code") or ""), "", "", "", "", tr("Prüfen"),
                         f"{issue['message']} ({issue.get('pid')})"])
        self.result_table.setRowCount(len(rows))
        for r, values in enumerate(rows):
            for c, value in enumerate(values):
                self.result_table.setItem(r, c, QTableWidgetItem(value))
        self.result_table.resizeColumnsToContents()
