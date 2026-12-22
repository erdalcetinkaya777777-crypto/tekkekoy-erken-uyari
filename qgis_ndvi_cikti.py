from pathlib import Path
from datetime import datetime, timezone, timedelta
from qgis.core import *
from qgis.PyQt.QtGui import QFont, QColor

base = Path.cwd()

app = QgsApplication([], False)
app.initQgis()

p = QgsProject.instance()

assert p.read(
    str(base / "Tekkekoy_NDVI_Analiz.qgz")
)

layer = p.mapLayersByName("Sentinel-2 NDVI")[0]

assert layer.featureCount() == 50

# TURKIYE TARIH VE SAAT

aylar = [
    "Ocak", "Şubat", "Mart", "Nisan",
    "Mayıs", "Haziran", "Temmuz",
    "Ağustos", "Eylül", "Ekim",
    "Kasım", "Aralık"
]

now = datetime.now(
    timezone(timedelta(hours=3))
)

tarih = (
    f"{now.day} {aylar[now.month - 1]} "
    f"{now.year} – Saat {now:%H:%M}"
)

# NDVI ETIKETLERI

labels = QgsPalLayerSettings()

labels.fieldName = """
CASE WHEN left("Nokta_ID",1) = 'M'
THEN "Yerlesim" || char(10)
ELSE '' END ||
coalesce(format_number("NDVI",3),'Veri yok')
"""

labels.placement = (
    Qgis.LabelPlacement.OrderedPositionsAroundPoint
)

labels.dist = 3
labels.isExpression = True

fmt = QgsTextFormat()
fmt.setFont(QFont("Arial"))
fmt.setSize(8)
fmt.setColor(QColor("white"))

buffer = QgsTextBufferSettings()
buffer.setEnabled(True)
buffer.setSize(0.8)
buffer.setColor(QColor("black"))

fmt.setBuffer(buffer)

labels.setFormat(fmt)

layer.setLabeling(
    QgsVectorLayerSimpleLabeling(labels)
)

layer.setLabelsEnabled(True)

# HARITA DUZENI

layout = QgsPrintLayout(p)
layout.initializeDefaults()
layout.setName("NDVI Otomatik Harita")

layout.pageCollection().pages()[0].setPageSize(
    "A4",
    QgsLayoutItemPage.Landscape
)

# BASLIK

title = QgsLayoutItemLabel(layout)

title.setText(
    "TEKKEKÖY SENTINEL-2 NDVI HARİTASI"
)

title.setFont(QFont("Arial", 16))

layout.addLayoutItem(title)

title.attemptMove(QgsLayoutPoint(10, 3))
title.attemptResize(QgsLayoutSize(275, 10))

# OTOMATIK TARIH

date_label = QgsLayoutItemLabel(layout)

date_label.setText(
    "Harita üretim zamanı: " + tarih
)

date_label.setFont(QFont("Arial", 10))

layout.addLayoutItem(date_label)

date_label.attemptMove(
    QgsLayoutPoint(10, 13)
)

date_label.attemptResize(
    QgsLayoutSize(275, 7)
)

# ANA HARITA

m = QgsLayoutItemMap(layout)

layout.addLayoutItem(m)

m.attemptMove(QgsLayoutPoint(10, 23))
m.attemptResize(QgsLayoutSize(220, 170))

layers = [layer] + [
    k for k in p.layerTreeRoot().checkedLayers()
    if k.id() != layer.id()
]

m.setLayers(layers)
m.setKeepLayerSet(True)

# METRIK KOORDINAT SISTEMI

map_crs = QgsCoordinateReferenceSystem(
    "EPSG:32637"
)

m.setCrs(map_crs)

tr = QgsCoordinateTransform(
    layer.crs(),
    map_crs,
    p
)

extent = tr.transformBoundingBox(
    layer.extent()
)

extent.scale(1.15)

m.zoomToExtent(extent)

m.setFrameEnabled(True)

# LEJANT

legend = QgsLayoutItemLegend(layout)

legend.setTitle("NDVI")
legend.setAutoUpdateModel(False)

legend.model().rootGroup().removeAllChildren()
legend.model().rootGroup().addLayer(layer)

layout.addLayoutItem(legend)

legend.attemptMove(
    QgsLayoutPoint(235, 25)
)

# KUZEY OKU

north = QgsLayoutItemLabel(layout)

north.setText("▲\nK")
north.setFont(QFont("Arial", 18))

layout.addLayoutItem(north)

north.attemptMove(
    QgsLayoutPoint(265, 100)
)

north.attemptResize(
    QgsLayoutSize(20, 25)
)

# OLCEK 0 - 2 - 4 KM

scale = QgsLayoutItemScaleBar(layout)

scale.setStyle("Single Box")
scale.setLinkedMap(m)
scale.applyDefaultSize()

scale.setUnits(
    Qgis.DistanceUnit.Kilometers
)

scale.setUnitsPerSegment(2)
scale.setNumberOfSegments(2)
scale.setNumberOfSegmentsLeft(0)
scale.setUnitLabel("km")

scale.setFont(QFont("Arial", 10))

layout.addLayoutItem(scale)

scale.attemptMove(
    QgsLayoutPoint(235, 150)
)

# VERI KAYNAGI

source = QgsLayoutItemLabel(layout)

source.setText(
    "Kaynak: Sentinel-2 | Copernicus\n"
    "NDVI: Bitki örtüsü indeksi\n"
    "Doğrudan zararlı yoğunluğu değildir."
)

source.setFont(QFont("Arial", 8))

layout.addLayoutItem(source)

source.attemptMove(
    QgsLayoutPoint(235, 170)
)

source.attemptResize(
    QgsLayoutSize(60, 25)
)

# ALTLIK ATFI

if any(
    "openstreetmap" in k.name().lower()
    or "osm" in k.name().lower()
    for k in layers
):
    attribution = QgsLayoutItemLabel(layout)
    attribution.setText(
        "© OpenStreetMap contributors"
    )
    attribution.setFont(QFont("Arial", 8))
    layout.addLayoutItem(attribution)
    attribution.attemptMove(
        QgsLayoutPoint(10, 195)
    )
    attribution.attemptResize(
        QgsLayoutSize(220, 7)
    )

# ESKI DUZENI DEGISTIR

old = p.layoutManager().layoutByName(
    layout.name()
)

if old:
    p.layoutManager().removeLayout(old)

p.layoutManager().addLayout(layout)

layout.renderContext().setDpi(300)

assert p.write()

# PDF VE PNG CIKTILARI

out = base / "ndvi_arsiv"

out.mkdir(exist_ok=True)

exporter = QgsLayoutExporter(layout)

assert exporter.exportToPdf(
    str(out / "NDVI_Guncel.pdf"),
    QgsLayoutExporter.PdfExportSettings()
) == 0

assert exporter.exportToImage(
    str(out / "NDVI_Guncel.png"),
    QgsLayoutExporter.ImageExportSettings()
) == 0

print("NDVI PDF ve PNG olusturuldu.")
print("Harita zamani:", tarih)
print("Nokta sayisi:", layer.featureCount())
print(out)
