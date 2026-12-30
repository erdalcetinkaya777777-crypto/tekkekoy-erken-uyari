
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

haftalar = [
    {
        "hafta": 1,
        "sicaklik": 18,
        "nem": 75,
        "yagis": 3,
        "ruzgar": 12,
        "derece_gun": 250,
        "ergin": 2,
        "ndvi": 0.50,
        "yumurta": 100,
        "parazitli": 60
    },
    {
        "hafta": 2,
        "sicaklik": 22,
        "nem": 72,
        "yagis": 1,
        "ruzgar": 9,
        "derece_gun": 320,
        "ergin": 10,
        "ndvi": 0.55,
        "yumurta": 100,
        "parazitli": 50
    },
    {
        "hafta": 3,
        "sicaklik": 25,
        "nem": 70,
        "yagis": 0,
        "ruzgar": 6,
        "derece_gun": 410,
        "ergin": 25,
        "ndvi": 0.60,
        "yumurta": 100,
        "parazitli": 40
    },
    {
        "hafta": 4,
        "sicaklik": 27,
        "nem": 70,
        "yagis": 0,
        "ruzgar": 6,
        "derece_gun": 520,
        "ergin": 45,
        "ndvi": 0.65,
        "yumurta": 100,
        "parazitli": 30
    }
]

sonuclar = []
onceki_puan = None
onceki_yakalanma = None

print("DORT HAFTALIK SIMULASYON")
print("=" * 50)

for h in haftalar:
    a = aktivite(h["sicaklik"])
    gelisim = sinirla(h["derece_gun"] / 600)
    nem = sinirla(1 - abs(h["nem"] - 70) / 70)
    yagis = sinirla(1 - h["yagis"] / 5)
    ruzgar = sinirla(1 - h["ruzgar"] / 30)

    fenoloji = 1.0

    puan = None if a is None else round(
        100 * a * fenoloji * (
            0.50 * gelisim +
            0.20 * nem +
            0.15 * yagis +
            0.15 * ruzgar
        ), 2
    )

    gunluk = h["ergin"] / 7

    parazitlenme = (
        100 * h["parazitli"] / h["yumurta"]
    )

    risk_degisim = (
        round(puan - onceki_puan, 2)
        if puan is not None
        and onceki_puan is not None
        else None
    )

    feromon_degisim = (
        round(
            100 * (gunluk - onceki_yakalanma)
            / onceki_yakalanma, 2
        )
        if onceki_yakalanma is not None
        and onceki_yakalanma > 0
        else None
    )

    sonuc = {
        "Hafta": h["hafta"],
        "Yerlesim": "Sariyurt",
        "Veri_Turu": "SIMULASYON",
        "Sicaklik_C": h["sicaklik"],
        "Nem_Yuzde": h["nem"],
        "Yagis_mm": h["yagis"],
        "Ruzgar_kmh": h["ruzgar"],
        "Birikimli_DD": h["derece_gun"],
        "Biyolojik_Puan": puan,
        "Biyolojik_Risk": risk_sinifi(puan),
        "Haftalik_Risk_Degisimi_Puan": risk_degisim,
        "Haftalik_Ergin": h["ergin"],
        "Gunluk_Yakalanma": round(gunluk, 3),
        "Feromon_Degisim_Yuzde": feromon_degisim,
        "NDVI": h["ndvi"],
        "Parazitlenme_Yuzde": round(parazitlenme, 2),
        "Butunlesik_Puan": None,
        "Model_Durumu": "Kalibrasyon bekleniyor"
    }

    sonuclar.append(sonuc)

    print(json.dumps(
        sonuc,
        ensure_ascii=False,
        indent=2
    ))

    onceki_puan = puan
    onceki_yakalanma = gunluk

assert len(sonuclar) == 4

assert all(
    sonuclar[i]["Biyolojik_Puan"]
    < sonuclar[i + 1]["Biyolojik_Puan"]
    for i in range(3)
)

assert all(
    sonuclar[i]["Gunluk_Yakalanma"]
    < sonuclar[i + 1]["Gunluk_Yakalanma"]
    for i in range(3)
)

assert all(
    sonuclar[i]["Parazitlenme_Yuzde"]
    > sonuclar[i + 1]["Parazitlenme_Yuzde"]
    for i in range(3)
)

print("=" * 50)
print("DORT HAFTALIK SIMULASYON BASARILI")
print("Gercek saha verileri degistirilmedi.")
print("Butunlesik puan kalibrasyon bekliyor.")
