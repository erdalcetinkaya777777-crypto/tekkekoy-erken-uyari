
import csv
import json
import math
from pathlib import Path
from collections import Counter
from datetime import datetime, timedelta

BASE = Path(__file__).resolve().parent

with (BASE / "tekkekoy_saha_risk_eslestirme.csv").open(
    encoding="utf-8-sig", newline=""
) as f:
    kayitlar = list(csv.DictReader(f))

durumlar = Counter(
    r["Eslesme Durumu"] for r in kayitlar
)

tam = []
for r in kayitlar:
    if r["Eslesme Durumu"] != "Tam eslesme":
        continue

    try:
        risk = float(r["Ortalama Biyolojik Risk"])
        yakalanma = float(r["Gunluk Yakalanma"])
        tarih = datetime.fromisoformat(r["Gozlem Zamani"])
        gun = int(r["Kontrol Gunu"])

        if (
            math.isfinite(risk)
            and math.isfinite(yakalanma)
            and 0 <= risk <= 100
            and yakalanma >= 0
            and gun > 0
        ):
            tam.append((r["Tuzak"], tarih, gun, risk, yakalanma))

    except (ValueError, KeyError):
        continue

riskler = [r[3] for r in tam]
yakalanmalar = [r[4] for r in tam]
tarihler = [r[1] for r in tam]

siniflar = Counter()

for risk in riskler:
    i = min(4, max(0, math.ceil(risk / 20) - 1))
    siniflar[
        ["Cok dusuk", "Dusuk", "Orta",
         "Yuksek", "Cok yuksek"][i]
    ] += 1

cakisma = 0
son_bitis = {}

for tuzak, bitis, gun, risk, yakalanma in sorted(
    tam, key=lambda r: (r[0], r[1])
):
    baslangic = bitis - timedelta(days=gun)
    if tuzak in son_bitis and baslangic < son_bitis[tuzak]:
        cakisma += 1
    son_bitis[tuzak] = bitis

rapor = {
    "toplam_islenen_gozlem": len(kayitlar),
    "tam_eslesen_gozlem": len(tam),
    "eslesme_durumlari": dict(durumlar),
    "verili_tuzak_sayisi": len(set(r[0] for r in tam)),
    "izleme_suresi_gun": (
        (max(tarihler) - min(tarihler)).days
        if tarihler else None
    ),
    "risk_siniflari": dict(siniflar),
    "minimum_risk": min(riskler) if riskler else None,
    "maksimum_risk": max(riskler) if riskler else None,
    "ortalama_gunluk_yakalanma": (
        round(sum(yakalanmalar) / len(yakalanmalar), 3)
        if yakalanmalar else None
    ),
    "cakisan_kontrol_araligi": cakisma,
    "kalibrasyon_durumu": (
        "Gercek eslesen veri bekleniyor"
        if not tam else
        "Bilimsel degerlendirme gerekli"
    )
}

(BASE / "kalibrasyon_hazirlik.json").write_text(
    json.dumps(rapor, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("KALIBRASYON HAZIRLIK KONTROLU TAMAMLANDI")
print("Islenen gozlem:", len(kayitlar))
print("Tam eslesme:", len(tam))
print("Cakisan kontrol araligi:", cakisma)
print("Durum:", rapor["kalibrasyon_durumu"])

