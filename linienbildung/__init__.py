# -*- coding: utf-8 -*-
"""QGIS-Plugin Linienbildung aus Aufmaß."""


def classFactory(iface):  # noqa: N802 (Name von QGIS vorgegeben)
    from .linienbildung import LinienbildungPlugin
    return LinienbildungPlugin(iface)
