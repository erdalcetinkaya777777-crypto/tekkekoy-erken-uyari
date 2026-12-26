import csv
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent

source = BASE / "tekkekoy_saha_verileri.csv"
output = BASE / "tekkekoy_feromon_analiz.csv"
summary = BASE / "tekkekoy_tuzak_ozeti.csv"

def tam_sayi(value):
    value = str(value or "").strip()

    if re.fullmatch(r"\d{1,3}(\.\d{3})+", value):
        value = value.replace(".", "")

    if not value.isdigit():
        raise ValueError("Gecersiz sayisal veri")

    return int(value)

alanlar = [
    "Gözlem Tarihi",
    "Mahalle Adı",
    "Tuzak Numarası",
    "Ergin Sayisi",
    "Nimf Sayisi",
    "Kontrol Araligi",
    "Gunluk Ergin",
    "Gunluk Nimf",
    "Gunluk Toplam"
]

sonuclar = []
gecersiz = 0
test_kaydi = 0

with source.open(encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)

    for row in reader:

        if row.get("Gözlem Türü") != "Feromon Tuzağı Sayımı":
            continue

        if (row.get("Gözlem Notları") or "").strip().upper().startswith("TEST"):
            test_kaydi += 1
            continue

        try:
            ergin = tam_sayi(row.get("Ergin Kokarca Sayısı"))
            nimf = tam_sayi(row.get("Nimf Kokarca Sayısı"))
            gun = tam_sayi(row.get("Tuzak Kontrol Aralığı (Gün)"))
            tuzak = row.get("Tuzak Numarası")

            if gun < 1 or tuzak not in ["Tuzak 01", "Tuzak 02", "Tuzak 03"]:
                raise ValueError("Gecersiz gozlem")

        except ValueError:
            gecersiz += 1
            continue

        sonuclar.append({
            "Gözlem Tarihi": row.get("Gözlem Tarihi"),
            "Mahalle Adı": row.get("Mahalle Adı"),
            "Tuzak Numarası": tuzak,
            "Ergin Sayisi": ergin,
            "Nimf Sayisi": nimf,
            "Kontrol Araligi": gun,
            "Gunluk Ergin": round(ergin / gun, 3),
            "Gunluk Nimf": round(nimf / gun, 3),
            "Gunluk Toplam": round((ergin + nimf) / gun, 3)
        })

with output.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=alanlar)
    writer.writeheader()
    writer.writerows(sonuclar)

with summary.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.writer(f)

    writer.writerow([
        "Tuzak",
        "Gozlem Sayisi",
        "Toplam Ergin",
        "Toplam Nimf",
        "Toplam Tuzak Gunu",
        "Gunluk Ergin Ortalamasi",
        "Gunluk Nimf Ortalamasi",
        "Gunluk Toplam Ortalama"
    ])

    for tuzak in ["Tuzak 01", "Tuzak 02", "Tuzak 03"]:
        kayitlar = [
            r for r in sonuclar
            if r["Tuzak Numarası"] == tuzak
        ]

        e = sum(r["Ergin Sayisi"] for r in kayitlar)
        n = sum(r["Nimf Sayisi"] for r in kayitlar)
        g = sum(r["Kontrol Araligi"] for r in kayitlar)

        writer.writerow([
            tuzak,
            len(kayitlar),
            e,
            n,
            g,
            round(e / g, 3) if g else "",
            round(n / g, 3) if g else "",
            round((e + n) / g, 3) if g else ""
        ])

print("FEROMON ANALIZI TAMAMLANDI")
print("Gecerli gozlem sayisi:", len(sonuclar))
print("Gecersiz kayit sayisi:", gecersiz)
print("Haric tutulan test kaydi:", test_kaydi)
