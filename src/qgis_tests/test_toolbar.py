"""Checks for the plugin toolbar inside QGIS Desktop."""

from qgis.PyQt.QtWidgets import QToolBar
import qgis.utils

from fhrgr.freehandrastergeoreferencer import FreehandRasterGeoreferencer


def test_toolbar_has_a_stable_object_name(qgis_application):
    # QMainWindow.saveState() identifies toolbars by objectName; without one
    # QGIS cannot restore the toolbar's position and visibility.
    iface = qgis.utils.iface
    plugin = FreehandRasterGeoreferencer(iface)
    plugin.initGui()
    try:
        name = plugin.toolbar.objectName()
        assert name
        toolbars = iface.mainWindow().findChildren(QToolBar, name)
        assert toolbars == [plugin.toolbar]
    finally:
        plugin.unload()
