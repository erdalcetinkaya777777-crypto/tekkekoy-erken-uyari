import json
import math
import unicodedata
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

BASE = Path(__file__).resolve().parent
NOW = datetime.now(ZoneInfo("Europe/Istanbul"))

def oku(ad):
    return json.loads((BASE / ad).read_text(encoding="utf-8-sig"))

def sayi(v):
    try:
        n = float(str(v).replace(",", "."))
        return n if math.isfinite(n) else None
    except (ValueError, TypeError):
        return None

def norm(v):
    s = str(v or "").strip().lower().replace("ı", "i")
    return "".join(c for c in unicodedata.normalize("NFKD", s)
                   if not unicodedata.combining(c))

def tarih(v):
    for b in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(str(v)[:10], b).date()
        except ValueError:
            pass
    return None

def guncel(v, gun):
    t = tarih(v)
    return t is not None and 0 <= (NOW.date() - t).days <= gun

def sinif(p):
    if p is None:
        return "Degerlendirilmedi", "#9E9E9E"
    if p < 10:
        return "Cok dusuk", "#16803C"
    if p < 30:
        return "Dusuk", "#8BC34A"
    if p < 70:
        return "Orta", "#FDD835"
    if p < 85:
        return "Yuksek", "#FB8C00"
    return "Cok yuksek", "#D32F2F"

risk = oku("tekkekoy_gunluk_harita.geojson")
ndvi = oku("tekkekoy_ndvi_harita.geojson")
feromon = oku("feromon.geojson")
parazit = oku("saha_ozet.json")["parazitlenme_mahalle"]

if len(risk["features"]) != 50:
    raise ValueError("50 nokta gerekli")

uydular = {
    str(f["properties"]["Nokta_ID"]): f["properties"]
    for f in ndvi["features"]
    if f["properties"].get("Nokta_ID")
}

tuzaklar = {}

for f in feromon["features"]:
    p = f["properties"]

    if p.get("Test_Kaydi") is not False:
        continue

    nit = next(
        (v for k, v in p.items()
         if norm(k).replace("_", " ") == "kayit niteligi"),
        ""
    )

    if norm(nit) != "gercek saha gozlemi":
        continue

    if not guncel(p.get("Tarih"), 7):
        continue

    e, n, g = [
        sayi(p.get(k))
        for k in ("Ergin", "Nimf", "Kontrol_Gunu")
    ]

    if None in (e, n, g):
        continue

    if min(e, n) < 0 or not 1 <= g <= 30:
        continue

    k = p.get("Tuzak_ID")

    if not k:
        continue

    if k not in tuzaklar or tarih(p["Tarih"]) > tarih(tuzaklar[k]["Tarih"]):
        tuzaklar[k] = p

renklenen = 0

for f in risk["features"]:
    p = f["properties"]
    yer = norm(p.get("Yerlesim"))

    u = uydular.get(str(p["Nokta_ID"]), {})
    nd = sayi(u.get("NDVI"))

    if nd is not None and not -1 <= nd <= 1:
        nd = None

    yerel = [
        t for t in tuzaklar.values()
        if yer and norm(t.get("Yerlesim") or t.get("Mahalle")) == yer
    ]

    e = sum(sayi(t["Ergin"]) for t in yerel)
    n = sum(sayi(t["Nimf"]) for t in yerel)
    g = sum(sayi(t["Kontrol_Gunu"]) for t in yerel)

    gunluk = (e + n) / g if g else None

    fp = min(100, gunluk * 10) if gunluk is not None else None

    b = sayi(p.get("Biyolojik_Puan"))

    if b is not None and not 0 <= b <= 100:
        b = None

    if not guncel(p.get("Tarih"), 1):
        b = None

    puan = (
        round(b * 0.70 + fp * 0.30, 2)
        if b is not None and fp is not None
        else None
    )

    s, renk = sinif(puan)
    renklenen += int(puan is not None)

    yumurta = parazitli = belirsiz = 0

    for r in parazit:
        if not yer or norm(r.get("Mahalle")) != yer:
            continue

        if not guncel(r.get("Gozlem Tarihi"), 14):
            continue

        a, c, d, h = [
            sayi(r.get(k))
            for k in (
                "Toplam Yumurta",
                "Parazitlenmis",
                "Belirsiz",
                "Parazitlenmemis"
            )
        ]

        if None in (a, c, d, h):
            continue

        if min(a, c, d, h) < 0 or c + d + h != a:
            continue

        yumurta += a
        parazitli += c
        belirsiz += d

    p.update({
        "NDVI": nd,
        "NDVI_Tarih": u.get("Tarih"),
        "NDVI_Kalite": u.get("Kalite"),
        "Feromon_Tuzak_Sayisi": len(yerel),
        "Feromon_Ergin": e if yerel else None,
        "Feromon_Nimf": n if yerel else None,
        "Feromon_Gunluk_Ortalama": gunluk,
        "Feromon_Puan": fp,
        "Biyolojik_Puan": b,
        "Biyolojik_Agirlik_Yuzde": 70,
        "Feromon_Agirlik_Yuzde": 30,
        "Biyolojik_Katki": round(b * 0.70, 2) if puan is not None else None,
        "Feromon_Katki": round(fp * 0.30, 2) if puan is not None else None,
        "Butunlesik_Puan": puan,
        "Butunlesik_Risk": s,
        "Butunlesik_Renk": renk,
        "Toplam_Yumurta": yumurta or None,
        "Parazitlenme_Yuzde": round(100 * parazitli / yumurta, 2) if yumurta else None,
        "Belirsiz_Yumurta": belirsiz if yumurta else None,
        "Saha_Durumu": (
            "Guncel gercek feromon gozlemi yok"
            if gunluk is None else
            "Yakalama yok; zararli yoklugu kanitlanmadi"
            if gunluk == 0 else
            "Kokarca yakalandi; saha kontrolu yapiniz"
        ),
        "Eslesme_Yontemi": "Mahalle bazli on eslestirme",
        "Model_Durumu": "Deneysel v0.3 - Kalibrasyon bekleniyor"
    })

risk["Guncelleme_Zamani"] = NOW.isoformat()
risk["Model"] = "Butunlesik erken uyari v0.3 - Deneysel"

hedef = BASE / "butunlesik_erken_uyari.geojson"
gecici = hedef.with_suffix(".tmp")

gecici.write_text(
    json.dumps(
        risk,
        ensure_ascii=False,
        indent=2,
        allow_nan=False
    ),
    encoding="utf-8"
)

gecici.replace(hedef)

print("BUTUNLESIK ERKEN UYARI V0.3")
print("Izleme noktasi: 50")
print("Guncel gercek tuzak:", len(tuzaklar))
print("Renklendirilen nokta:", renklenen)
print("Gri nokta:", 50 - renklenen)
