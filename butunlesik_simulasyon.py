
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent

# Yalnizca simulasyon verileri
yerlesim = "Sarıyurt"
ay = 7
sicaklik = 27.0
nem = 70.0
yagis = 0.0
ruzgar = 6.0
birikimli_dd = 600
ndvi = 0.65

ergin = 20
kontrol_gunu = 7

toplam_yumurta = 100
parazitlenen_yumurta = 30

def sinirla(deger):
    return max(0, min(1, deger))

# Temmuz senaryosu
fenoloji = 1.0
aktivite = 0.87

gelisim = sinirla(birikimli_dd / 600)
nem_etkisi = sinirla(1 - abs(nem - 70) / 70)
yagis_etkisi = sinirla(1 - yagis / 5)
ruzgar_etkisi = sinirla(1 - ruzgar / 30)

biyolojik_puan = round(
    100 * fenoloji * aktivite * (
        0.50 * gelisim
        + 0.20 * nem_etkisi
        + 0.15 * yagis_etkisi
        + 0.15 * ruzgar_etkisi
    ), 2
)

gunluk_yakalanma = round(
    ergin / kontrol_gunu, 2
)

parazitlenme = round(
    100 * parazitlenen_yumurta / toplam_yumurta, 2
)

sonuc = {
    "Veri_Turu": "SIMULASYON",
    "Yerlesim": yerlesim,
    "Ay": ay,
    "Meteoroloji": {
        "Sicaklik_C": sicaklik,
        "Nem": nem,
        "Yagis_mm": yagis,
        "Ruzgar_kmh": ruzgar,
        "Birikimli_DD": birikimli_dd,
        "Biyolojik_Puan": biyolojik_puan
    },
    "NDVI": ndvi,
    "Feromon": {
        "Ergin": ergin,
        "Kontrol_Gunu": kontrol_gunu,
        "Gunluk_Yakalanma": gunluk_yakalanma
    },
    "Parazitlenme_Yuzde": parazitlenme,
    "Butunlesik_Risk_Puani": None,
    "Durum": "Bilimsel kalibrasyon bekleniyor"
}

hedef = BASE / "butunlesik_simulasyon.json"

hedef.write_text(
    json.dumps(
        sonuc,
        ensure_ascii=False,
        indent=2,
        allow_nan=False
    ),
    encoding="utf-8"
)

print("BUTUNLESIK SIMULASYON TAMAMLANDI")
print(json.dumps(sonuc, ensure_ascii=False, indent=2))
