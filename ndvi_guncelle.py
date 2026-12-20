from datetime import date, timedelta
import pandas as pd
import rasterio
import planetary_computer as pc
from pystac_client import Client
from rasterio.warp import transform
import requests
import xml.etree.ElementTree as ET

df = pd.read_csv("tekkekoy_50_koordinat.csv", encoding="utf-8-sig")
c = Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", timeout=30)
bugun = date.today()
baslangic = bugun - timedelta(days=30)
sonuc = []
cache = {}

for _, p in df.iterrows():
    row = p.to_dict()
    row.update(Tarih=None, NDVI=None, SCL=None, Kalite="Veri yok")
    try:
        lon, lat = float(p.Boylam), float(p.Enlem)
        items = list(c.search(
            collections=["sentinel-2-l2a"],
            intersects={"type":"Point","coordinates":[lon,lat]},
            datetime=f"{baslangic}/{bugun}"
        ).items())
        for item in sorted(items,key=lambda x:(-x.datetime.timestamp(),x.properties.get("eo:cloud_cover",100))):
            if item.id not in cache:
                i = pc.sign(item)
                r = requests.get(i.assets["product-metadata"].href,timeout=30)
                r.raise_for_status()
                root = ET.fromstring(r.content)
                offsets = {e.attrib["band_id"]:float(e.text) for e in root.iter() if e.tag.split("}")[-1]=="BOA_ADD_OFFSET"}
                cache[item.id] = (i, offsets)
            i, offsets = cache[item.id]

            def oku(b):
                with rasterio.open(i.assets[b].href) as ds:
                    x,y = transform("EPSG:4326",ds.crs,[lon],[lat])
                    return float(next(ds.sample([(x[0],y[0])],masked=True))[0])

            scl = oku("SCL")
            if scl not in (4,5,6):
                continue
            red, nir = oku("B04"), oku("B08")
            if not (red > 0 and nir > 0):
                continue
            red += offsets["3"]
            nir += offsets["7"]
            if red < 0 or nir < 0 or red+nir <= 0:
                continue
            row.update(Tarih=item.datetime.date().isoformat(), NDVI=round((nir-red)/(nir+red),4),
                       SCL=int(scl), Kalite="Gecerli",
                       Uydu_ID=item.id)
            break
    except Exception as e:
        row["Kalite"] = str(e)
    sonuc.append(row)
    print(p.Nokta_ID,p.Yerlesim,row["NDVI"],row["Kalite"],flush=True)
    pd.DataFrame(sonuc).to_csv("tekkekoy_ndvi_guncel.csv",index=False,encoding="utf-8-sig")

print("NDVI analizi tamamlandi.")
