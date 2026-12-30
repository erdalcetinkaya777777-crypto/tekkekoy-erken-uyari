import csv
import json
import math
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime, timedelta

BASE = Path(__file__).resolve().parent

with (BASE / "tekkekoy_saha_risk_eslestirme.csv").open(
    encoding="utf-8-sig", newline=""
) as f:
    kayitlar = list(csv.DictReader(f))

durumlar = Counter(
    r["Eslesme Durumu"] for r in kayitlar
)

gecerli = []
gecersiz = 0

for i, r in enumerate(kayitlar):
    try:
        tuzak = r["Tuzak"].strip()
        tarih = datetime.fromisoformat(r["Gozlem Zamani"])
        gun = int(r["Kontrol Gunu"])
        yakalanma = float(r["Gunluk Yakalanma"])

        if not (
            tuzak in ("Tuzak 01", "Tuzak 02", "Tuzak 03")
            and 1 <= gun <= 30
            and math.isfinite(yakalanma)
            and yakalanma >= 0
        ):
            raise ValueError("Gecersiz gozlem")

        gecerli.append({
            "id": i,
            "tuzak": tuzak,
            "bitis": tarih,
            "baslangic": tarih - timedelta(days=gun),
            "yakalanma": yakalanma,
            "kayit": r
        })

    except (ValueError, KeyError, TypeError):
        gecersiz += 1

# Tum gecerli gozlemlerde cakisma kontrolu

gruplar = defaultdict(list)

for r in gecerli:
    gruplar[r["tuzak"]].append(r)

cakisan = set()
cakisma = 0

for grup in gruplar.values():
    grup.sort(key=lambda r: r["baslangic"])

    for i, a in enumerate(grup):
        for b in grup[i + 1:]:
            if b["baslangic"] >= a["bitis"]:
                break

            if (
                a["baslangic"] < b["bitis"]
                and b["baslangic"] < a["bitis"]
            ):
                cakisan.add(a["id"])
                cakisan.add(b["id"])
                cakisma += 1

# Tam eslesen gozlemleri ayir

tam = []
gecersiz_risk = 0

for g in gecerli:
    r = g["kayit"]

    if r["Eslesme Durumu"] != "Tam eslesme":
        continue

    try:
        risk = float(r["Ortalama Biyolojik Risk"])
        kapsama = float(r["Veri Kapsama Yuzde"])

        if not (
            math.isfinite(risk)
            and 0 <= risk <= 100
            and kapsama == 100
        ):
            raise ValueError("Gecersiz risk")

        tam.append({
            **g,
            "risk": risk
        })

    except (ValueError, KeyError, TypeError):
        gecersiz_risk += 1

# Cakisan gozlemleri kalibrasyondan ayir

adaylar = [
    r for r in tam
    if r["id"] not in cakisan
]

riskler = [r["risk"] for r in adaylar]

yakalanmalar = [
    r["yakalanma"] for r in adaylar
]

tarihler = [
    r["bitis"] for r in adaylar
]

# Mevcut biyolojik modelin risk esikleri

def risk_sinifi(risk):
    if risk < 30:
        return "Dusuk"
    if risk < 70:
        return "Orta"
    if risk < 85:
        return "Yuksek"
    return "Cok yuksek"

siniflar = Counter(
    risk_sinifi(risk) for risk in riskler
)

tuzak_sayisi = len(
    set(r["tuzak"] for r in adaylar)
)

if not adaylar:
    kalibrasyon_durumu = (
        "Gercek eslesen veri bekleniyor"
    )
elif len(set(riskler)) < 2:
    kalibrasyon_durumu = (
        "Risk degiskenligi yetersiz"
    )
elif len(set(yakalanmalar)) < 2:
    kalibrasyon_durumu = (
        "Yakalanma degiskenligi yetersiz"
    )
else:
    kalibrasyon_durumu = (
        "Bilimsel degerlendirme gerekli"
    )

rapor = {
    "toplam_islenen_gozlem": len(kayitlar),

    "gecerli_gozlem": len(gecerli),

    "gecersiz_gozlem": gecersiz,

    "tam_eslesen_gozlem": len(tam),

    "kalibrasyon_adayi_gozlem": len(adaylar),

    "gecersiz_risk_gozlemi": gecersiz_risk,

    "eslesme_durumlari": dict(durumlar),

    "verili_tuzak_sayisi": tuzak_sayisi,

    "izleme_suresi_gun": (
        (max(tarihler) - min(tarihler)).days
        if tarihler else None
    ),

    "risk_siniflari": dict(siniflar),

    "minimum_risk": (
        min(riskler) if riskler else None
    ),

    "maksimum_risk": (
        max(riskler) if riskler else None
    ),

    "ortalama_gunluk_yakalanma": (
        round(
            sum(yakalanmalar) / len(yakalanmalar),
            3
        )
        if yakalanmalar else None
    ),

    "cakisan_kontrol_araligi": cakisma,

    "cakismadan_etkilenen_gozlem": len(cakisan),

    "kalibrasyon_durumu": kalibrasyon_durumu
}

(BASE / "kalibrasyon_hazirlik.json").write_text(
    json.dumps(
        rapor,
        ensure_ascii=False,
        indent=2,
        allow_nan=False
    ),
    encoding="utf-8"
)

print("KALIBRASYON HAZIRLIK KONTROLU TAMAMLANDI")
print("Islenen gozlem:", len(kayitlar))
print("Gecerli gozlem:", len(gecerli))
print("Tam eslesme:", len(tam))
print("Cakisan kontrol araligi:", cakisma)
print("Cakismadan etkilenen gozlem:", len(cakisan))
print("Kalibrasyon adayi:", len(adaylar))
print("Durum:", kalibrasyon_durumu)
