import csv
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
source = BASE / "tekkekoy_saha_verileri.csv"
output = BASE / "tekkekoy_parazitlenme_analiz.csv"
summary = BASE / "tekkekoy_parazitlenme_ozeti.csv"

def tam_sayi(value):
    value = str(value or "").strip()

    if re.fullmatch(r"\d{1,3}(\.\d{3})+", value):
        value = value.replace(".", "")

    if not value.isdigit():
        raise ValueError("Gecersiz sayisal veri")

    return int(value)

def oran(a, b):
    return round(100 * a / b, 2) if b > 0 else ""

alanlar = [
    "Gozlem Tarihi",
    "Mahalle",
    "Konukcu Bitki",
    "Yumurta Paketi",
    "Toplam Yumurta",
    "Parazitlenmis",
    "Parazitlenmemis",
    "Belirsiz",
    "Dogrulanmis Parazitlenme Yuzde",
    "Belirlenenlerde Parazitlenme Yuzde",
    "Belirsizlik Yuzde",
    "Parazitoit Turu",
    "Tespit Yontemi"
]

sonuclar = []
gecersiz = 0
test_kaydi = 0

with source.open(encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)

    for row in reader:

        if row.get("Gözlem Türü") != "Yumurta Parazitlenme Gözlemi":
            continue

        notlar = row.get(
            "Yumurta Parazitlenme Gözlem Notları"
        ) or ""

        if notlar.strip().upper().startswith("TEST"):
            test_kaydi += 1
            continue

        try:
            paket = tam_sayi(row.get("Tespit Edilen Yumurta Paketi Sayısı"))
            toplam = tam_sayi(row.get("Toplam Yumurta Sayısı"))
            p = tam_sayi(row.get("Parazitlendiği Doğrulanan Yumurta Sayısı"))
            n = tam_sayi(row.get("Parazitlenmemiş Yumurta Sayısı"))
            b = tam_sayi(row.get("Parazitlenme Durumu Belirlenemeyen Yumurta Sayısı"))

            yontem = row.get("Parazitlenme Tespit Yöntemi")

            if p + n + b != toplam:
                raise ValueError("Yumurta sayilari uyumsuz")

            if p > 0 and yontem not in [
                "Laboratuvarda parazitoit çıkışı",
                "Laboratuvarda yumurta diseksiyonu"
            ]:
                raise ValueError("Parazitlenme dogrulanmamis")

        except ValueError:
            gecersiz += 1
            continue

        sonuclar.append({
            "Gozlem Tarihi": row.get("Gözlem Tarihi"),
            "Mahalle": row.get("Mahalle Adı"),
            "Konukcu Bitki": row.get("Konukçu Bitki Türü"),
            "Yumurta Paketi": paket,
            "Toplam Yumurta": toplam,
            "Parazitlenmis": p,
            "Parazitlenmemis": n,
            "Belirsiz": b,
            "Dogrulanmis Parazitlenme Yuzde": oran(p, toplam),
            "Belirlenenlerde Parazitlenme Yuzde": oran(p, p + n),
            "Belirsizlik Yuzde": oran(b, toplam),
            "Parazitoit Turu": row.get("Tespit Edilen Parazitoit Türü"),
            "Tespit Yontemi": yontem
        })

with output.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=alanlar)
    writer.writeheader()
    writer.writerows(sonuclar)

t = sum(r["Toplam Yumurta"] for r in sonuclar)
p = sum(r["Parazitlenmis"] for r in sonuclar)
n = sum(r["Parazitlenmemis"] for r in sonuclar)
b = sum(r["Belirsiz"] for r in sonuclar)

with summary.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["Gosterge", "Deger"])
    writer.writerow(["Gecerli gozlem", len(sonuclar)])
    writer.writerow(["Toplam yumurta", t])
    writer.writerow(["Parazitlenmis yumurta", p])
    writer.writerow(["Parazitlenmemis yumurta", n])
    writer.writerow(["Belirsiz yumurta", b])
    writer.writerow(["Dogrulanmis parazitlenme yuzde", oran(p, t)])
    writer.writerow(["Belirlenenlerde parazitlenme yuzde", oran(p, p + n)])
    writer.writerow(["Belirsizlik yuzde", oran(b, t)])

print("PARAZITLENME ANALIZI TAMAMLANDI")
print("Gecerli gozlem sayisi:", len(sonuclar))
print("Gecersiz kayit sayisi:", gecersiz)
print("Haric tutulan test kaydi:", test_kaydi)

