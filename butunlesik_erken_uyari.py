import csv
import json
import math
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

BASE = Path(__file__).resolve().parent
NOW = datetime.now(ZoneInfo("Europe/Istanbul"))

def oku(ad):
    with (BASE / ad).open(encoding="utf-8-sig") as f:
        return json.load(f)

def tablo(ad):
    with (BASE / ad).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def sayi(v):
    try:
        n = float(str(v).replace(",", "."))
        return n if math.isfinite(n) else None
    except (ValueError, TypeError):
        return None

def mahalle(v):
    return str(v or "").strip().replace(
        "İ", "i"
    ).replace("I", "ı").lower()

def tarih(v):
    for bicim in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(
                str(v)[:10], bicim
            ).date()
        except ValueError:
            pass
    return None

def guncel(v, gun):
    t = tarih(v)
    return t is not None and 0 <= (NOW.date() - t).days <= gun

risk = oku("tekkekoy_gunluk_harita.geojson")
ndvi = oku("tekkekoy_ndvi_harita.geojson")
feromon = oku("feromon.geojson")
parazit = tablo("parazit = oku("saha_ozet.json")["parazitlenme_mahalle"]")

noktalar = risk["features"]

if len(noktalar) != 50:
    raise SystemExit("50 izleme noktasi bulunamadi.")

ndvi_index = {
    str(f["properties"]["Nokta_ID"]): f["properties"]
    for f in ndvi["features"]
    if f.get("properties", {}).get("Nokta_ID")
}

tuzaklar = {}

for f in feromon["features"]:
    p = f.get("properties", {})

    if p.get("Test_Kaydi") is not False:
        continue

    if not guncel(p.get("Tarih"), 7):
        continue

    e = sayi(p.get("Ergin"))
    n = sayi(p.get("Nimf"))
    g = sayi(p.get("Kontrol_Gunu"))

    if None in (e, n, g):
        continue

    if min(e, n) < 0 or not 1 <= g <= 30:
        continue

    kimlik = p.get("Tuzak_ID")

    if not kimlik:
        continue

    eski = tuzaklar.get(kimlik)

    if eski is None or tarih(p["Tarih"]) > tarih(eski["Tarih"]):
        tuzaklar[kimlik] = p

sonuclar = []

for f in noktalar:
    p = dict(f["properties"])
    kimlik = str(p["Nokta_ID"])
    yer = mahalle(p.get("Yerlesim"))

    uydu = ndvi_index.get(kimlik, {})
    ndvi_deger = sayi(uydu.get("NDVI"))

    if ndvi_deger is not None:
        if not -1 <= ndvi_deger <= 1:
            ndvi_deger = None

    yerel = [
        t for t in tuzaklar.values()
        if yer and mahalle(t.get("Yerlesim")) == yer
    ]

    toplam = sum(
        sayi(t["Ergin"]) + sayi(t["Nimf"])
        for t in yerel
    )

    tuzak_gunu = sum(
        sayi(t["Kontrol_Gunu"])
        for t in yerel
    )

    gunluk = (
        round(toplam / tuzak_gunu, 3)
        if tuzak_gunu > 0 else None
    )

    yumurta = 0
    parazitli = 0
    belirsiz = 0

    for r in parazit:
        if not yer or mahalle(r.get("Mahalle")) != yer:
            continue

        if not guncel(r.get("Gozlem Tarihi"), 14):
            continue

        a = sayi(r.get("Toplam Yumurta"))
        b = sayi(r.get("Parazitlenmis"))
        c = sayi(r.get("Belirsiz"))
        d = sayi(r.get("Parazitlenmemis"))

        if None in (a, b, c, d):
            continue

        if min(a, b, c, d) < 0 or b + c + d != a:
            continue

        yumurta += a
        parazitli += b
        belirsiz += c

    oran = (
        round(100 * parazitli / yumurta, 2)
        if yumurta > 0 else None
    )

    biyolojik = sayi(p.get("Biyolojik_Puan"))

    if biyolojik is not None:
        if not 0 <= biyolojik <= 100:
            biyolojik = None

    if not guncel(p.get("Tarih"), 1):
        biyolojik = None

    p.update({
        "NDVI": ndvi_deger,
        "NDVI_Tarih": uydu.get("Tarih"),
        "NDVI_Kalite": uydu.get("Kalite"),
        "Feromon_Tuzak_Sayisi": len(yerel),
        "Feromon_Gunluk_Ortalama": gunluk,
        "Toplam_Yumurta": yumurta if yumurta else None,
        "Parazitlenme_Yuzde": oran,
        "Belirsiz_Yumurta": belirsiz if yumurta else None,
        "Biyolojik_Puan": biyolojik,
        "Butunlesik_Puan": None,
        "Butunlesik_Risk": "Degerlendirilmedi",
        "Butunlesik_Renk": "#9E9E9E",
        "Saha_Durumu": (
            "Kokarca yakalandi; saha kontrolu yapiniz"
            if gunluk is not None and gunluk > 0
            else "Yakalama yok; zararli yoklugu kanitlanmadi"
            if gunluk == 0
            else "Guncel feromon gozlemi yok"
        ),
        "Eslesme_Yontemi": "Mahalle bazli on eslestirme",
        "Model_Durumu": "Kalibrasyon bekleniyor"
    })

    sonuclar.append({
        "type": "Feature",
        "geometry": f["geometry"],
        "properties": p
    })

output = {
    "type": "FeatureCollection",
    "Guncelleme_Zamani": NOW.isoformat(),
    "Model": "Butunlesik erken uyari v0.1",
    "features": sonuclar
}

hedef = BASE / "butunlesik_erken_uyari.geojson"
gecici = hedef.with_suffix(".tmp")

gecici.write_text(
    json.dumps(
        output,
        ensure_ascii=False,
        indent=2,
        allow_nan=False
    ),
    encoding="utf-8"
)

gecici.replace(hedef)

print("BUTUNLESIK VERI BIRLESTIRME TAMAMLANDI")
print("Izleme noktasi:", len(sonuclar))
print("Guncel tuzak:", len(tuzaklar))
print("Olusturulan dosya:", hedef.name)
