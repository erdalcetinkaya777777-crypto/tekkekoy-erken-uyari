import csv
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timedelta

BASE = Path(__file__).resolve().parent

def yaz(dosya, alanlar, kayitlar):
    with dosya.open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=alanlar)
        w.writeheader()
        w.writerows(kayitlar)

def oku(dosya):
    with dosya.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def calistir(klasor, dosya):
    subprocess.run(
        [sys.executable, str(klasor / dosya)],
        cwd=klasor,
        check=True
    )

with TemporaryDirectory() as temp:

    t = Path(temp)

    for dosya in [
        "feromon_analiz.py",
        "parazitlenme_analiz.py",
        "saha_risk_eslestirme.py"
    ]:
        shutil.copy2(BASE / dosya, t / dosya)

    feromon = {
        "Gözlem Türü": "Feromon Tuzağı Sayımı",
        "Mahalle Adı": "Sentetik Mahalle",
        "Gözlem Tarihi": "04.06.2026",
        "Gözlem Saati": "07:45",
        "Enlem (Latitude)": "41,2200",
        "Boylam (Longitude)": "36,4600",
        "Tuzak Numarası": "Tuzak 01",
        "Ergin Kokarca Sayısı": "12",
        "Nimf Kokarca Sayısı": "6",
        "Tuzak Kontrol Aralığı (Gün)": "3",
        "Gözlem Notları": ""
    }

    parazit = {
        "Gözlem Türü": "Yumurta Parazitlenme Gözlemi",
        "Mahalle Adı": "Sentetik Mahalle",
        "Gözlem Tarihi": "04.06.2026",
        "Konukçu Bitki Türü": "Findik",
        "Tespit Edilen Yumurta Paketi Sayısı": "4",
        "Toplam Yumurta Sayısı": "100",
        "Parazitlendiği Doğrulanan Yumurta Sayısı": "35",
        "Parazitlenmemiş Yumurta Sayısı": "45",
        "Parazitlenme Durumu Belirlenemeyen Yumurta Sayısı": "20",
        "Parazitlenme Tespit Yöntemi": "Laboratuvarda parazitoit çıkışı",
        "Tespit Edilen Parazitoit Türü": "",
        "Yumurta Parazitlenme Gözlem Notları": ""
    }

    test = feromon.copy()
    test["Gözlem Notları"] = "TEST - Haric tutulacak"

    alanlar = list(dict.fromkeys(
        list(feromon) + list(parazit)
    ))

    yaz(
        t / "tekkekoy_saha_verileri.csv",
        alanlar,
        [feromon, parazit, test]
    )

    noktalar = []

    for i in range(50):
        noktalar.append({
            "Nokta_ID": f"N{i + 1}",
            "Enlem": 41.22 + i * 0.001,
            "Boylam": 36.46
        })

    yaz(
        t / "tekkekoy_50_koordinat.csv",
        ["Nokta_ID", "Enlem", "Boylam"],
        noktalar
    )

    arsiv = t / "risk_arsiv"
    arsiv.mkdir()

    gunler = {}
    ilk = datetime(2026, 6, 1, 8)

    for i in range(72):
        saat = ilk + timedelta(hours=i)
        gun = saat.strftime("%Y-%m-%d")

        gunler.setdefault(gun, []).append({
            "Nokta_ID": "N1",
            "Saat": saat.strftime("%Y-%m-%dT%H:%M"),
            "Biyolojik_Puan": 40 if i < 36 else 60
        })

    risk_alanlari = [
        "Nokta_ID",
        "Saat",
        "Biyolojik_Puan"
    ]

    for gun, kayitlar in gunler.items():
        yaz(
            arsiv / f"{gun}.csv",
            risk_alanlari,
            kayitlar
        )

    calistir(t, "feromon_analiz.py")

    f = oku(t / "tekkekoy_feromon_analiz.csv")

    assert len(f) == 1
    assert float(f[0]["Gunluk Ergin"]) == 4
    assert float(f[0]["Gunluk Nimf"]) == 2
    assert float(f[0]["Gunluk Toplam"]) == 6

    print("FEROMON TESTI BASARILI")

    calistir(t, "parazitlenme_analiz.py")

    p = oku(t / "tekkekoy_parazitlenme_analiz.csv")

    assert len(p) == 1
    assert float(p[0]["Dogrulanmis Parazitlenme Yuzde"]) == 35
    assert float(p[0]["Belirlenenlerde Parazitlenme Yuzde"]) == 43.75
    assert float(p[0]["Belirsizlik Yuzde"]) == 20

    print("PARAZITLENME TESTI BASARILI")

    calistir(t, "saha_risk_eslestirme.py")

    r = oku(t / "tekkekoy_saha_risk_eslestirme.csv")

    assert len(r) == 1
    assert r[0]["En Yakin Nokta"] == "N1"
    assert int(r[0]["Gecerli Risk Saati"]) == 72
    assert float(r[0]["Veri Kapsama Yuzde"]) == 100
    assert float(r[0]["Ortalama Biyolojik Risk"]) == 50
    assert float(r[0]["Maksimum Biyolojik Risk"]) == 60
    assert r[0]["Eslesme Durumu"] == "Tam eslesme"

    print("SAHA RISK ESLESTIRME TESTI BASARILI")

    son_gun = sorted(gunler)[-1]

    yaz(
        arsiv / f"{son_gun}.csv",
        risk_alanlari,
        gunler[son_gun][:-1]
    )

    calistir(t, "saha_risk_eslestirme.py")

    r = oku(t / "tekkekoy_saha_risk_eslestirme.csv")

    assert int(r[0]["Gecerli Risk Saati"]) == 71
    assert r[0]["Eslesme Durumu"] == "Arsiv verisi eksik"

    print("EKSIK VERI TESTI BASARILI")

print("TUM BILIMSEL HESAPLAMA TESTLERI BASARILI")
