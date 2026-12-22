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
THEN coalesce("Yerlesim","Nokta_ID") || char(10)
ELSE '' END ||
coalesce(format_number("NDVI",3),'Veri yok')
"""

labels.placement = (
    Qgis.LabelPlacement.OrderedPositionsAroundPoint
)

labels.dist = 4
labels.isExpression = True

fmt = QgsTextFormat()
fmt.setFont(QFont("Arial"))
fmt.setSize(9)
fmt.setColor(QColor("white"))

buffer = QgsTextBufferSettings()
buffer.setEnabled(True)
buffer.setSize(0.6)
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
    "A3",
    QgsLayoutItemPage.Landscape
)

# BASLIK
title = QgsLayoutItemLabel(layout)
title.setText(
    "TEKKEKÖY SENTINEL-2 NDVI HARİTASI"
)
title.setFont(QFont("Arial", 20))
layout.addLayoutItem(title)
title.attemptMove(QgsLayoutPoint(10, 3))
title.attemptResize(QgsLayoutSize(400, 12))

# OTOMATIK TARIH
date_label = QgsLayoutItemLabel(layout)
date_label.setText(
    "Harita üretim zamanı: " + tarih
)
date_label.setFont(QFont("Arial", 12))
layout.addLayoutItem(date_label)
date_label.attemptMove(QgsLayoutPoint(10, 15))
date_label.attemptResize(QgsLayoutSize(400, 8))

# GENISLETILMIS ANA HARITA
m = QgsLayoutItemMap(layout)
layout.addLayoutItem(m)
m.attemptMove(QgsLayoutPoint(10, 26))
m.attemptResize(QgsLayoutSize(400, 220))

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

extent.scale(1.10)
m.zoomToExtent(extent)
m.setFrameEnabled(True)

# ALT BOLUM LEJANT
legend = QgsLayoutItemLegend(layout)
legend.setTitle("NDVI")
legend.setAutoUpdateModel(False)
legend.model().rootGroup().removeAllChildren()
legend.model().rootGroup().addLayer(layer)
legend.setColumnCount(3)

layout.addLayoutItem(legend)
legend.attemptMove(
    QgsLayoutPoint(10, 250)
)

# KUZEY OKU
north = QgsLayoutItemLabel(layout)
north.setText("▲\nK")
north.setFont(QFont("Arial", 18))
layout.addLayoutItem(north)
north.attemptMove(
    QgsLayoutPoint(390, 30)
)
north.attemptResize(
    QgsLayoutSize(18, 25)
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
    QgsLayoutPoint(335, 250)
)

# VERI KAYNAGI
source = QgsLayoutItemLabel(layout)
source.setText(
    "Kaynak: Sentinel-2 | Copernicus\n"
    "NDVI: Bitki örtüsü indeksi\n"
    "Doğrudan zararlı yoğunluğu değildir."
)

source.setFont(QFont("Arial", 9))
layout.addLayoutItem(source)
source.attemptMove(
    QgsLayoutPoint(310, 265)
)
source.attemptResize(
    QgsLayoutSize(100, 25)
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
        QgsLayoutPoint(10, 289)
    )
    attribution.attemptResize(
        QgsLayoutSize(290, 6)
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

pdf_path = out / "NDVI_Guncel.pdf"
png_path = out / "NDVI_Guncel.png"

for path in (pdf_path, png_path):
    if path.exists():
        path.unlink()

exporter = QgsLayoutExporter(layout)

assert exporter.exportToPdf(
    str(pdf_path),
    QgsLayoutExporter.PdfExportSettings()
) == 0

assert exporter.exportToImage(
    str(png_path),
    QgsLayoutExporter.ImageExportSettings()
) == 0

print("NDVI PDF ve PNG olusturuldu.")
print("Harita zamani:", tarih)
print("Nokta sayisi:", layer.featureCount())
print(out)
