from pathlib import Path
from qgis.core import *
from qgis.PyQt.QtGui import QFont, QColor

base = Path.cwd()
app = QgsApplication([], False)
app.initQgis()
p = QgsProject.instance()
assert p.read(str(base / "Tekkekoy_NDVI_Analiz.qgz"))

layer = p.mapLayersByName("Sentinel-2 NDVI")[0]
assert layer.featureCount() == 50

labels = QgsPalLayerSettings()
labels.fieldName = """CASE WHEN left("Nokta_ID",1) = 'M' THEN "Yerlesim" || char(10) ELSE '' END || coalesce(format_number("NDVI",3),'Veri yok')"""
labels.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint
labels.dist = 3
labels.isExpression = True

fmt = QgsTextFormat()
fmt.setFont(QFont("Arial"))
fmt.setSize(8)
fmt.setColor(QColor("white"))
labels.setFormat(fmt)

layer.setLabeling(QgsVectorLayerSimpleLabeling(labels))
layer.setLabelsEnabled(True)

layout = QgsPrintLayout(p)
layout.initializeDefaults()
layout.setName("NDVI Otomatik Harita")
layout.pageCollection().pages()[0].setPageSize("A4", QgsLayoutItemPage.Landscape)

title = QgsLayoutItemLabel(layout)
title.setText("TEKKEKOY SENTINEL-2 NDVI HARITASI")
title.setFont(QFont("Arial", 16))
layout.addLayoutItem(title)
title.attemptMove(QgsLayoutPoint(10, 5))
title.attemptResize(QgsLayoutSize(275, 12))

m = QgsLayoutItemMap(layout)
layout.addLayoutItem(m)
m.attemptMove(QgsLayoutPoint(10, 20))
m.attemptResize(QgsLayoutSize(220, 175))

layers = [layer] + [k for k in p.layerTreeRoot().checkedLayers() if k.id() != layer.id()]
m.setLayers(layers)
m.setKeepLayerSet(True)
m.setCrs(p.crs())

tr = QgsCoordinateTransform(layer.crs(), p.crs(), p)
extent = tr.transformBoundingBox(layer.extent())
extent.scale(1.15)
m.zoomToExtent(extent)

legend = QgsLayoutItemLegend(layout)
legend.setTitle("NDVI")
legend.setAutoUpdateModel(False)
legend.model().rootGroup().removeAllChildren()
legend.model().rootGroup().addLayer(layer)
layout.addLayoutItem(legend)
legend.attemptMove(QgsLayoutPoint(235, 25))

north = QgsLayoutItemLabel(layout)
north.setText("K\n\u2191")
north.setFont(QFont("Arial", 22))
layout.addLayoutItem(north)
north.attemptMove(QgsLayoutPoint(255, 105))
north.attemptResize(QgsLayoutSize(25, 25))

scale = QgsLayoutItemScaleBar(layout)
scale.setStyle("Single Box")
scale.setLinkedMap(m)
scale.setUnits(Qgis.DistanceUnit.Kilometers)
scale.setUnitsPerSegment(2)
scale.setNumberOfSegments(2)
scale.setNumberOfSegmentsLeft(0)
scale.setUnitLabel("km")
layout.addLayoutItem(scale)
scale.attemptMove(QgsLayoutPoint(235, 150))

from datetime import datetime, timezone, timedelta
now = datetime.now(timezone(timedelta(hours=3)))
aylar = ["Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık"]
tarih = QgsLayoutItemLabel(layout)
tarih.setText(f"{now.day} {aylar[now.month-1]} {now.year} – Saat {now:%H:%M}")
tarih.setFont(QFont("Arial", 11))
layout.addLayoutItem(tarih)
tarih.attemptMove(QgsLayoutPoint(10, 196))
tarih.attemptResize(QgsLayoutSize(220, 10))

old = p.layoutManager().layoutByName(layout.name())
if old:
    p.layoutManager().removeLayout(old)

p.layoutManager().addLayout(layout)
layout.renderContext().setDpi(300)
assert p.write()

out = base / "ndvi_arsiv"
out.mkdir(exist_ok=True)
exporter = QgsLayoutExporter(layout)

assert exporter.exportToPdf(str(out / "NDVI_Guncel.pdf"), QgsLayoutExporter.PdfExportSettings()) == 0
assert exporter.exportToImage(str(out / "NDVI_Guncel.png"), QgsLayoutExporter.ImageExportSettings()) == 0

print("NDVI PDF ve PNG olusturuldu.")
print(out)

