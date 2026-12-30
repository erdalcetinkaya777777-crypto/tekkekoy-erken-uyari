"""Kalibrasyon hazirlik kontrolunu yalnizca varsayimsal kayitlarla sinar.

Gercek saha ve pilot CSV'lerine dokunmaz. Modeli kalibre etmez,
risk agirliklarini degistirmez. Her senaryo gecici dizinde calisir.
"""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
KONTROL = BASE / "kalibrasyon_hazirlik.py"
CIKTI = BASE / "kalibrasyon_simulasyon.json"

ALANLAR = [
    "Eslesme Durumu", "Tuzak", "Gozlem Zamani",
    "Kontrol Gunu", "Gunluk Yakalanma",
    "Ortalama Biyolojik Risk", "Veri Kapsama Yuzde"
]


def kayit(tuzak, gun, risk, yakalanma, aralik=7, kapsama=100,
          eslesme="Tam eslesme"):
    return dict(zip(ALANLAR, [
        eslesme, tuzak, f"2026-06-{gun:02d}T12:00:00",
        aralik, yakalanma, risk, kapsama
    ]))


SENARYOLAR = [
    (
        "Bos veri",
        [],
        {"kalibrasyon_adayi_gozlem": 0,
         "kalibrasyon_durumu": "Gercek eslesen veri bekleniyor"}
    ),
    (
        "Eksik veri kapsama",
        [kayit("Tuzak 01", 8, 45, 1, kapsama=80)],
        {"kalibrasyon_adayi_gozlem": 0,
         "gecersiz_risk_gozlemi": 1}
    ),
    (
        "Cakisan kontrol araliklari",
        [kayit("Tuzak 01", 8, 35, 1),
         kayit("Tuzak 01", 11, 65, 2)],
        {"kalibrasyon_adayi_gozlem": 0,
         "cakisan_kontrol_araligi": 1,
         "cakismadan_etkilenen_gozlem": 2}
    ),
    (
        "Sabit biyolojik risk",
        [kayit("Tuzak 01", 8, 35, 1),
         kayit("Tuzak 02", 8, 35, 2)],
        {"kalibrasyon_adayi_gozlem": 2,
         "kalibrasyon_durumu": "Risk degiskenligi yetersiz"}
    ),
    (
        "Sabit yakalanma",
        [kayit("Tuzak 01", 8, 25, 1),
         kayit("Tuzak 02", 8, 75, 1)],
        {"kalibrasyon_adayi_gozlem": 2,
         "kalibrasyon_durumu": "Yakalanma degiskenligi yetersiz"}
    ),
    (
        "Uc tuzak ve degisken gozlemler",
        [kayit("Tuzak 01", 8, 20, 0),
         kayit("Tuzak 02", 8, 45, 1),
         kayit("Tuzak 03", 8, 75, 3),
         kayit("Tuzak 01", 15, 90, 5),
         kayit("Tuzak 02", 15, 60, 2),
         kayit("Tuzak 03", 15, 85, 4)],
        {"kalibrasyon_adayi_gozlem": 6,
         "verili_tuzak_sayisi": 3,
         "cakisan_kontrol_araligi": 0,
         "kalibrasyon_durumu": "Bilimsel degerlendirme gerekli"}
    ),
    (
        "Gecersiz tuzak ve negatif yakalanma",
        [kayit("Tuzak 99", 8, 50, 1),
         kayit("Tuzak 01", 8, 50, -1)],
        {"gecersiz_gozlem": 2, "kalibrasyon_adayi_gozlem": 0}
    )
]


def main():
    if not KONTROL.is_file():
        raise SystemExit("kalibrasyon_hazirlik.py bulunamadi.")

    # Onceki simulasyon ciktisinin yanlislikla kullanilmasini onle.
    CIKTI.unlink(missing_ok=True)
    sonuclar = []
    for ad, satirlar, beklenen in SENARYOLAR:
        with tempfile.TemporaryDirectory(prefix="kokarca-simulasyon-") as tmp:
            dizin = Path(tmp)
            shutil.copy2(KONTROL, dizin / KONTROL.name)

            with (dizin / "tekkekoy_saha_risk_eslestirme.csv").open(
                "w", encoding="utf-8-sig", newline=""
            ) as f:
                writer = csv.DictWriter(f, fieldnames=ALANLAR)
                writer.writeheader()
                writer.writerows(satirlar)

            subprocess.run(
                [sys.executable, str(dizin / KONTROL.name)],
                cwd=dizin, check=True, timeout=60,
                capture_output=True, text=True
            )
            rapor = json.loads(
                (dizin / "kalibrasyon_hazirlik.json").read_text(
                    encoding="utf-8"
                )
            )

        for alan, deger in beklenen.items():
            gercek = rapor.get(alan)
            if gercek != deger:
                raise AssertionError(
                    f"{ad}: {alan}: beklenen={deger!r}, sonuc={gercek!r}"
                )

        sonuclar.append({
            "senaryo": ad,
            "veri_turu": "SIMULASYON",
            "test_basarili": True,
            "beklenen": beklenen,
            "hazirlik_raporu": rapor
        })
        print(f"BASARILI: {ad}")

    CIKTI.write_text(json.dumps({
        "veri_turu": "SIMULASYON",
        "gercek_riske_dahil": False,
        "bilimsel_kalibrasyon": False,
        "uyari": "Yapay gozlemlerle yazilim testi; bilimsel model dogrulamasi degildir.",
        "senaryo_sayisi": len(sonuclar),
        "basarili_senaryo_sayisi": len(sonuclar),
        "senaryolar": sonuclar
    }, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    print(f"KALIBRASYON SIMULASYONU: {len(sonuclar)}/{len(SENARYOLAR)} BASARILI")
    print("Gercek saha ve pilot verileri degistirilmedi.")
    print("Bilimsel kalibrasyon tamamlanmadi.")


if __name__ == "__main__":
    main()
