import json

def sinirla(x):
    return max(0, min(1, x))

def aktivite(t):
    if t < 10:
        return 0
    if t < 15:
        return 0.03
    if t < 20:
        return 0.61
    if t < 25:
        return 0.84
    if t < 30:
        return 0.87
    return None

def risk_sinifi(p):
    if p is None:
        return "Degerlendirilmedi"
    if p < 30:
        return "Dusuk"
    if p < 70:
        return "Orta"
    if p < 85:
        return "Yuksek"
    return "Cok yuksek"

def hesapla(s):
    a = aktivite(s["sicaklik"])
    gelisim = sinirla(s["derece_gun"] / 600)
    nem = sinirla(1 - abs(s["nem"] - 70) / 70)
    yagis = sinirla(1 - s["yagis"] / 5)
    ruzgar = sinirla(1 - s["ruzgar"] / 30)

    puan = None if a is None else round(
        100 * a * s["fenoloji"] * (
            0.50 * gelisim +
            0.20 * nem +
            0.15 * yagis +
            0.15 * ruzgar
        ), 2
    )

    gunluk = s["ergin"] / s["kontrol_gunu"]
    parazit = 100 * s["parazitli"] / s["yumurta"]

    return {
        "Senaryo": s["ad"],
        "Yerlesim": "Sariyurt",
        "Veri_Turu": "SIMULASYON",
        "Biyolojik_Puan": puan,
        "Biyolojik_Risk": risk_sinifi(puan),
        "Feromon_Gunluk_Ortalama": round(gunluk, 3),
        "NDVI": s["ndvi"],
        "Parazitlenme_Yuzde": round(parazit, 2),
        "Butunlesik_Puan": None,
        "Saha_Durumu": (
            "Yakalama var; saha kontrolu gerekli"
            if gunluk > 0
            else "Yakalama yok"
        ),
        "Model_Durumu": "Kalibrasyon bekleniyor"
    }

senaryolar = [
    {
        "ad": "Dusuk",
        "sicaklik": 14,
        "derece_gun": 200,
        "nem": 70,
        "yagis": 4,
        "ruzgar": 12,
        "fenoloji": 1,
        "ergin": 2,
        "kontrol_gunu": 7,
        "ndvi": 0.45,
        "yumurta": 100,
        "parazitli": 60
    },
    {
        "ad": "Orta",
        "sicaklik": 22,
        "derece_gun": 300,
        "nem": 70,
        "yagis": 0,
        "ruzgar": 6,
        "fenoloji": 1,
        "ergin": 10,
        "kontrol_gunu": 7,
        "ndvi": 0.55,
        "yumurta": 100,
        "parazitli": 40
    },
    {
        "ad": "Yuksek",
        "sicaklik": 27,
        "derece_gun": 650,
        "nem": 70,
        "yagis": 0,
        "ruzgar": 6,
        "fenoloji": 1,
        "ergin": 45,
        "kontrol_gunu": 7,
        "ndvi": 0.65,
        "yumurta": 100,
        "parazitli": 30
    }
]

sonuclar = [hesapla(s) for s in senaryolar]

print("BUTUNLESIK SENARYO TESTI")
print("=" * 50)

for sonuc in sonuclar:
    print(json.dumps(
        sonuc,
        ensure_ascii=False,
        indent=2
    ))

assert len(sonuclar) == 3

assert (
    sonuclar[0]["Biyolojik_Puan"]
    < sonuclar[1]["Biyolojik_Puan"]
    < sonuclar[2]["Biyolojik_Puan"]
)

print("UC SENARYO TESTI BASARILI")
