
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
CIKTI = BASE / "butunlesik_simulasyon.json"

# Yalnizca simulasyon icin varsayimsal agirliklar
AGIRLIKLAR = {
    "biyolojik": 0.40,
    "feromon": 0.30,
    "ndvi": 0.15,
    "parazitlenme": 0.15
}

def sinirla(x):
    return max(0, min(100, x))

def renk_belirle(puan):
    if puan < 15:
        return "Cok dusuk", "#16803C"
    if puan < 30:
        return "Dusuk", "#8BC34A"
    if puan < 70:
        return "Orta", "#FDD835"
    if puan < 85:
        return "Yuksek", "#FB8C00"
    return "Cok yuksek", "#D32F2F"

senaryolar = [
    ("Dusuk baski", 15, 2, 0.45, 70),
    ("Orta baski", 50, 10, 0.55, 50),
    ("Yuksek baski", 75, 25, 0.65, 30),
    ("Cok yuksek baski", 86, 50, 0.75, 10),
    ("Dusuk biyolojik yuksek feromon", 20, 45, 0.70, 10),
    ("Yuksek biyolojik dusuk feromon", 85, 2, 0.50, 80)
]

sonuclar = []

for i, (ad, bio, ergin, ndvi, parazit) in enumerate(
    senaryolar, start=1
):
    bilesenler = {
        "biyolojik": sinirla(bio),
        "feromon": sinirla(ergin / 50 * 100),
        "ndvi": sinirla(ndvi * 100),
        "parazitlenme": sinirla(100 - parazit)
    }

    puan = round(sum(
        bilesenler[k] * AGIRLIKLAR[k]
        for k in AGIRLIKLAR
    ), 2)

    risk, renk = renk_belirle(puan)

    sonuc = {
        "Senaryo": i,
        "Senaryo_Adi": ad,
        "Veri_Turu": "SIMULASYON",
        "Biyolojik_Puan": bio,
        "Haftalik_Ergin": ergin,
        "Gunluk_Yakalanma": round(ergin / 7, 3),
        "NDVI": ndvi,
        "Parazitlenme_Yuzde": parazit,
        "Bilesenler": bilesenler,
        "Simulasyon_Puani": puan,
        "Simulasyon_Riski": risk,
        "Renk": renk,
        "Bilimsel_Kalibrasyon": False
    }

    sonuclar.append(sonuc)

    print(
        f"Senaryo {i}: {ad} | "
        f"Puan: {puan} | Risk: {risk} | "
        f"Renk: {renk}"
    )

assert len(sonuclar) == 6
assert all(
    0 <= s["Simulasyon_Puani"] <= 100
    for s in sonuclar
)

with CIKTI.open("w", encoding="utf-8") as f:
    json.dump({
        "uyari": "Bilimsel olmayan simulasyon",
        "agirliklar": AGIRLIKLAR,
        "senaryolar": sonuclar
    }, f, ensure_ascii=False, indent=2)

print("BUTUNLESIK RENK SIMULASYONU BASARILI")
print("Gercek saha verileri degistirilmedi.")
