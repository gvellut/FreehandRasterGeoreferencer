"""Checks for the georeferenced raster export inside QGIS Desktop."""

from types import SimpleNamespace

import pytest
from qgis.core import Qgis, QgsCoordinateReferenceSystem, QgsMapSettings, QgsRectangle
from qgis.PyQt.QtGui import QColor, QImage

from fhrgr.export import ExportGeorefRasterCommand


class Interface:
    def __init__(self):
        self.widgets = []

    def mapCanvas(self):
        settings = QgsMapSettings()
        settings.setDestinationCrs(QgsCoordinateReferenceSystem("EPSG:3857"))
        return SimpleNamespace(mapSettings=lambda: settings)

    def messageBar(self):
        return SimpleNamespace(pushWidget=lambda *args: self.widgets.append(args))


def checkerboard(size, cell):
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    for y in range(size):
        for x in range(size):
            black = (x // cell + y // cell) % 2
            image.setPixelColor(
                x, y, QColor(0, 0, 0) if black else QColor(255, 255, 255)
            )
    return image


def rotated_layer(image, rotation):
    return SimpleNamespace(
        image=image,
        rotation=rotation,
        x_scale=1.0,
        y_scale=1.0,
        center=SimpleNamespace(x=lambda: 0.0, y=lambda: 0.0),
        # The extent only feeds the world file; this test checks the pixels.
        extent=lambda: QgsRectangle(-50, -50, 50, 50),
    )


@pytest.mark.parametrize(
    ("file_name", "world_file_name"), [("out.tif", "out.tfw"), ("out.png", "out.pgw")]
)
def test_failed_image_write_is_reported(
    qgis_application, tmp_path, file_name, world_file_name
):
    # A directory in the way makes the image write fail, as a missing Qt
    # image format plugin or an unwritable file would.
    raster_path = tmp_path / file_name
    raster_path.mkdir()
    iface = Interface()
    layer = rotated_layer(checkerboard(16, 4), 0)

    ExportGeorefRasterCommand(iface).export_georef_raster(
        layer, str(raster_path), True, False
    )

    levels = [level for _widget, level, _duration in iface.widgets]
    assert levels == [Qgis.MessageLevel.Critical]
    assert not (tmp_path / world_file_name).exists()


def test_rotated_export_resamples_smoothly(qgis_application, tmp_path):
    size = 64
    layer = rotated_layer(checkerboard(size, 8), 30)
    path = tmp_path / "rotated.png"

    ExportGeorefRasterCommand(Interface()).export_georef_raster(
        layer, str(path), False, False
    )

    exported = QImage(str(path))
    assert not exported.isNull()
    # Sample the middle of the output, well inside the rotated image, so the
    # transparent corners and the antialiased outer edge are excluded.
    cx, cy = exported.width() // 2, exported.height() // 2
    half = size // 4
    greys = {
        exported.pixelColor(x, y).red()
        for y in range(cy - half, cy + half)
        for x in range(cx - half, cx + half)
    }
    # Nearest-neighbour sampling only produces the checkerboard's own black and
    # white; smooth sampling blends the cell edges into intermediate greys.
    assert greys - {0, 255}
