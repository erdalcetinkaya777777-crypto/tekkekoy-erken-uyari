# -*- coding: utf-8 -*-
import os
import csv
import math
from pathlib import Path
from datetime import datetime

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from qgis.core import (
    QgsApplication,
    QgsProject,
    QgsVectorLayer,
    QgsFeature,
    QgsField,
    QgsGeometry,
    QgsPointXY,
    QgsMarkerSymbol,
    QgsRendererCategory,
    QgsCategorizedSymbolRenderer,
    QgsPalLayerSettings,
    QgsVectorLayerSimpleLabeling,
    QgsTextFormat,
    QgsTextBufferSettings,
    QgsLayoutItemMap,
    QgsLayoutItemLegend,
    QgsLayoutItemLabel,
    QgsLayoutExporter
)
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QColor, QFont

klasor = Path(__file__).resolve().parent
qgs = QgsApplication([], False)
qgs.initQgis()
proje = QgsProject.instance()

try:
    with open(
        klasor / "tekkekoy_biyolojik_risk.csv",
        encoding="utf-8-sig"
    ) as dosya:
        veriler = list(csv.DictReader(dosya))

    if len(veriler) != 50 or len({
        r["Nokta_ID"] for r in veriler
    }) != 50:
        raise RuntimeError("50 nokta dogrulanamadi.")

    saat = datetime.now().strftime("%Y-%m-%dT%H:00")

    if any(r["Saat"][:16] != saat for r in veriler):
        raise RuntimeError("Saatlik veri guncel degil.")

    if not proje.read(str(
        klasor / "Tekkekoy_Gunluk_Analiz.qgz"
    )):
        raise RuntimeError("QGIS projesi acilamadi.")

    eski = proje.mapLayersByName(
        "Tekkekoy Gunluk Analiz"
    )[0]

    katman = QgsVectorLayer(
        "Point?crs=EPSG:4326",
        "Saatlik Biyolojik Risk",
        "memory"
    )

    saglayici = katman.dataProvider()
    saglayici.addAttributes([
        QgsField("Yerlesim", QVariant.String),
        QgsField("Puan", QVariant.Double),
        QgsField("Sinif", QVariant.String),
        QgsField("DD", QVariant.Double),
        QgsField("Etiket", QVariant.String)
    ])
    katman.updateFields()

    renkler = {
        "Cok dusuk": "#006400",
        "Dusuk": "#84cc16",
        "Orta": "#f4d03f",
        "Yuksek": "#f39c12",
        "Cok yuksek": "#d7191c",
        "Degerlendirilmedi": "#999999"
    }

    def sayi(deger):
        try:
            n = float(deger)
            return n if math.isfinite(n) else None
        except (ValueError, TypeError):
            return None

    for r in veriler:
        puan = sayi(r["Biyolojik_Puan"])
        dd = sayi(r["Birikimli_DD"])
        sinif = r["Saha_Kontrol_Onceligi"]
        ad = r["Yerlesim"].strip()

        if not ad or ad.lower() == "nan":
            ad = r["Nokta_ID"]

        saha_durumu = sinif
        if puan is None or not 0 <= puan <= 100:
            puan = None
            sinif = "Degerlendirilmedi"
        else:
            sinif = ["Cok dusuk", "Dusuk", "Orta", "Yuksek", "Cok yuksek"][min(int(puan // 20), 4)]

        puan_yazi = (
            f"{puan:.1f}" if puan is not None
            else "-"
        )
        dd_yazi = (
            f"{dd:.1f}" if dd is not None
            else "-"
        )

        etiket = (
            f"{ad}\n{sinif}\n{saha_durumu}\n"
            f"Puan: {puan_yazi} | DD: {dd_yazi}"
        )

        f = QgsFeature(katman.fields())
        f.setGeometry(QgsGeometry.fromPointXY(
            QgsPointXY(
                float(r["Boylam"]),
                float(r["Enlem"])
            )
        ))
        f.setAttributes([
            ad, puan, sinif, dd, etiket
        ])
        saglayici.addFeatures([f])

    katman.updateExtents()

    kategoriler = []

    for sinif, renk in renkler.items():
        sembol = QgsMarkerSymbol.createSimple({
            "name": "circle",
            "color": renk,
            "outline_color": "#333333",
            "size": "3.5"
        })
        kategoriler.append(
            QgsRendererCategory(
                sinif, sembol, sinif
            )
        )

    katman.setRenderer(
        QgsCategorizedSymbolRenderer(
            "Sinif", kategoriler
        )
    )

    etiket = QgsPalLayerSettings()
    etiket.fieldName = "Etiket"

    bicim = QgsTextFormat()
    bicim.setFont(QFont("Arial"))
    bicim.setSize(7)
    bicim.setColor(QColor("black"))

    kontur = QgsTextBufferSettings()
    kontur.setEnabled(True)
    kontur.setSize(0.8)
    kontur.setColor(QColor("white"))
    bicim.setBuffer(kontur)

    etiket.setFormat(bicim)
    katman.setLabeling(
        QgsVectorLayerSimpleLabeling(etiket)
    )
    katman.setLabelsEnabled(True)

    proje.addMapLayer(katman)

    duzen = proje.layoutManager().layoutByName(
        "Tekkekoy Gunluk Harita"
    )

    if duzen is None:
        raise RuntimeError("Harita duzeni bulunamadi.")

    for oge in duzen.items():
        if isinstance(oge, QgsLayoutItemMap):
            katmanlar = [
                katman if k.id() == eski.id() else k
                for k in oge.layers()
            ]
            if not any(
                k.id() == katman.id()
                for k in katmanlar
            ):
                katmanlar.insert(0, katman)

            oge.setKeepLayerStyles(False)
            oge.setLayers(katmanlar)
            oge.setKeepLayerSet(True)
            oge.invalidateCache()
            oge.refresh()

        elif isinstance(oge, QgsLayoutItemLegend):
            oge.setAutoUpdateModel(False)
            kok = oge.model().rootGroup()
            kok.removeAllChildren()
            kok.addLayer(katman)
            oge.setTitle("Saha kontrol onceligi")
            oge.refresh()

        elif isinstance(oge, QgsLayoutItemLabel):
            metin = oge.text()
            if "harita" in metin.lower() or "analiz" in metin.lower():
                oge.setText(
                    "TEKKEKÖY SAATLİK BİYOLOJİK RİSK\n"
                    + saat.replace("T", " ")
                    + "\nDeneysel saha kontrol modeli"
                )

    duzen.renderContext().setDpi(300)
    duzen.refresh()

    arsiv = klasor / "saatlik_arsiv"
    arsiv.mkdir(exist_ok=True)

    ad = "Tekkekoy_Saatlik_" + datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S"
    )

    exporter = QgsLayoutExporter(duzen)

    pdf = exporter.exportToPdf(
        str(arsiv / (ad + ".pdf")),
        QgsLayoutExporter.PdfExportSettings()
    )

    png = exporter.exportToImage(
        str(arsiv / (ad + ".png")),
        QgsLayoutExporter.ImageExportSettings()
    )

    if pdf != 0 or png != 0:
        raise RuntimeError("Harita cikti hatasi.")

    print("Saatlik biyolojik harita olusturuldu.")
    print("Koordinat:", katman.featureCount())
    print("PDF ve PNG:", arsiv)

finally:
    proje.clear()
