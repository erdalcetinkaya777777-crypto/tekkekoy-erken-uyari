import csv
import math
import re
from pathlib import Path
from datetime import datetime, timedelta
from functools import lru_cache
from statistics import mean

BASE = Path(__file__).resolve().parent

SAHA = BASE / "tekkekoy_saha_verileri.csv"
NOKTALAR = BASE / "tekkekoy_50_koordinat.csv"
ARSIV = BASE / "risk_arsiv"
CIKTI = BASE / "tekkekoy_saha_risk_eslestirme.csv"

def sayi(value):
    return float(str(value).strip().replace(",", "."))

def tam_sayi(value):
    s = str(value).strip()

    if re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")

    if not s.isdigit():
        raise ValueError("Gecersiz tam sayi")

    return int(s)

def gozlem_zamani(tarih, saat):
    for fmt in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            d = datetime.strptime(tarih.strip(), fmt).date()
            t = datetime.strptime(
                saat.strip()[:5], "%H:%M"
            ).time()

            return datetime.combine(d, t)

        except ValueError:
            continue

    raise ValueError("Gecersiz gozlem zamani")

def mesafe(lat1, lon1, lat2, lon2):
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)

    a = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2)
        * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )

    return 6371 * 2 * math.asin(
        math.sqrt(min(1, max(0, a)))
    )

with NOKTALAR.open(encoding="utf-8-sig") as f:
    noktalar = list(csv.DictReader(f))

if len(noktalar) != 50:
    raise ValueError("50 izleme noktasi gerekli.")

@lru_cache(maxsize=16)
def gunluk_arsiv(tarih):
    dosya = ARSIV / f"{tarih}.csv"

    if not dosya.exists():
        return {}

    with dosya.open(encoding="utf-8-sig") as f:
        return {
            (r["Nokta_ID"], r["Saat"]): r
            for r in csv.DictReader(f)
        }

alanlar = [
    "Tuzak",
    "Gozlem Zamani",
    "Kontrol Gunu",
    "Ergin",
    "Nimf",
    "Gunluk Yakalanma",
    "En Yakin Nokta",
    "Mesafe Km",
    "Beklenen Saat",
    "Gecerli Risk Saati",
    "Veri Kapsama Yuzde",
    "Ortalama Biyolojik Risk",
    "Maksimum Biyolojik Risk",
    "Eslesme Durumu"
]

sonuclar = []
gecersiz = 0
gorulen = set()

with SAHA.open(encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):

        if row.get("Gözlem Türü") != "Feromon Tuzağı Sayımı":
            continue

        if (row.get("Gözlem Notları") or "").strip().upper().startswith("TEST"):
            continue

        try:
            lat = sayi(row["Enlem (Latitude)"])
            lon = sayi(row["Boylam (Longitude)"])

            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError("Gecersiz koordinat")

            bitis = gozlem_zamani(
                row["Gözlem Tarihi"],
                row["Gözlem Saati"]
            )

            gun = tam_sayi(row["Tuzak Kontrol Aralığı (Gün)"])
            ergin = tam_sayi(row["Ergin Kokarca Sayısı"])
            nimf = tam_sayi(row["Nimf Kokarca Sayısı"])
            tuzak = row["Tuzak Numarası"]

            if not 1 <= gun <= 30:
                raise ValueError("Gecersiz kontrol araligi")

            if tuzak not in ["Tuzak 01", "Tuzak 02", "Tuzak 03"]:
                raise ValueError("Gecersiz tuzak")

            anahtar = (tuzak, bitis)

            if anahtar in gorulen:
                raise ValueError("Tekrar eden gozlem")

            gorulen.add(anahtar)

        except (ValueError, KeyError, TypeError):
            gecersiz += 1
            continue

        nokta = min(
            noktalar,
            key=lambda p: mesafe(
                lat, lon,
                sayi(p["Enlem"]),
                sayi(p["Boylam"])
            )
        )

        uzaklik = mesafe(
            lat, lon,
            sayi(nokta["Enlem"]),
            sayi(nokta["Boylam"])
        )

        beklenen = gun * 24
        baslangic = bitis - timedelta(days=gun)

        ilk_saat = baslangic.replace(
            minute=0, second=0, microsecond=0
        ) + timedelta(hours=1)

        puanlar = []
        donem_disi = False

        if uzaklik <= 5:

            for i in range(beklenen):
                saat = ilk_saat + timedelta(hours=i)

                if not 4 <= saat.month <= 9:
                    donem_disi = True

                arsiv = gunluk_arsiv(
                    saat.strftime("%Y-%m-%d")
                )

                r = arsiv.get((
                    nokta["Nokta_ID"],
                    saat.strftime("%Y-%m-%dT%H:%M")
                ))

                if not r:
                    continue

                try:
                    p = sayi(r["Biyolojik_Puan"])

                    if math.isfinite(p) and 0 <= p <= 100:
                        puanlar.append(p)

                except (ValueError, KeyError):
                    continue

        kapsama = 100 * len(puanlar) / beklenen

        if uzaklik > 5:
            durum = "Nokta cok uzak"
        elif donem_disi:
            durum = "Meyve donemi disi veya gecis donemi"
        elif len(puanlar) != beklenen:
            durum = "Arsiv verisi eksik"
        else:
            durum = "Tam eslesme"

        sonuclar.append({
            "Tuzak": tuzak,
            "Gozlem Zamani": bitis.isoformat(),
            "Kontrol Gunu": gun,
            "Ergin": ergin,
            "Nimf": nimf,
            "Gunluk Yakalanma": round((ergin + nimf) / gun, 3),
            "En Yakin Nokta": nokta["Nokta_ID"],
            "Mesafe Km": round(uzaklik, 3),
            "Beklenen Saat": beklenen,
            "Gecerli Risk Saati": len(puanlar),
            "Veri Kapsama Yuzde": round(kapsama, 2),
            "Ortalama Biyolojik Risk": round(mean(puanlar), 2) if puanlar else "",
            "Maksimum Biyolojik Risk": max(puanlar) if puanlar else "",
            "Eslesme Durumu": durum
        })

with CIKTI.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=alanlar)
    writer.writeheader()
    writer.writerows(sonuclar)

print("SAHA RISK ESLESTIRME TAMAMLANDI")
print("Islenen gozlem:", len(sonuclar))
print("Gecersiz veya tekrar eden kayit:", gecersiz)
print("Tam eslesme:", sum(
    r["Eslesme Durumu"] == "Tam eslesme"
    for r in sonuclar
))
