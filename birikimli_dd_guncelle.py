import pandas as pd
from pathlib import Path
from datetime import date

BASE = Path(__file__).resolve().parent
arsiv = BASE / "tekkekoy_birlesik_sicaklik.csv"
anahtar = ["enlem", "boylam", "time"]
sutunlar = anahtar + ["temperature_2m_mean", "kaynak"]

a = pd.read_csv(arsiv)
b = pd.read_csv(BASE / "open_meteo_50_nokta_7gunluk.csv")

b = b.rename(columns={
    "Enlem": "enlem",
    "Boylam": "boylam",
    "Tarih": "time",
    "Sicaklik_Ort_C": "temperature_2m_mean"
})

b["kaynak"] = "Open-Meteo guncel"

bugun = pd.Timestamp(date.today())
dun = bugun - pd.Timedelta(days=1)

for d in (a, b):
    d["time"] = pd.to_datetime(d["time"])
    d[["enlem", "boylam"]] = d[["enlem", "boylam"]].round(6)

b = b[(b.time > a.time.max()) & (b.time < bugun)]

d = pd.concat([a[sutunlar], b[sutunlar]], ignore_index=True)

if d.duplicated(anahtar).any():
    raise ValueError("Tekrarlanan kayit var.")

if d[sutunlar].isna().any().any():
    raise ValueError("Eksik veri var.")

beklenen = pd.date_range("2020-01-01", dun)

if set(d.time) != set(beklenen):
    raise ValueError("Arsivde eksik gun var.")

koordinatlar = set(map(tuple, a[["enlem", "boylam"]].values))

for tarih, grup in d.groupby("time"):
    if len(grup) != 50:
        raise ValueError("Eksik koordinat: " + str(tarih))
    if set(map(tuple, grup[["enlem", "boylam"]].values)) != koordinatlar:
        raise ValueError("Koordinat uyusmazligi.")

yil = dun.year
s = d[d.time.dt.year == yil].copy()
s["DD"] = (s.temperature_2m_mean - 13).clip(lower=0)

sonuc = s.groupby(["enlem", "boylam"], as_index=False).agg(
    Birikimli_DD=("DD", "sum"),
    Gun_Sayisi=("time", "nunique")
)

sonuc["Son_Tarih"] = dun.date()

def kaydet(veri, dosya):
    gecici = dosya.with_suffix(".tmp")
    veri.to_csv(gecici, index=False, encoding="utf-8-sig")
    gecici.replace(dosya)

kaydet(d, arsiv)
kaydet(sonuc, BASE / f"tekkekoy_birikimli_dd_{yil}.csv")

print("Birikimli derece-gun guncellendi.")
print("Koordinat:", len(sonuc))
print("Son tarih:", dun.date())
print("Ortalama DD:", round(sonuc.Birikimli_DD.mean(), 2))
# 2020-2026 birikimli derece-gun arsivi
gecmis = d.copy()
gecmis["Yil"] = gecmis.time.dt.year
gecmis["DD"] = (
    gecmis.temperature_2m_mean - 13
).clip(lower=0)

grup = ["enlem", "boylam", "Yil"]
gecmis = gecmis.sort_values(grup + ["time"])

gecmis["Birikimli_DD"] = (
    gecmis.groupby(grup)["DD"].cumsum().round(2)
)

kaydet(
    gecmis,
    BASE / "tekkekoy_derece_gun_2020_2026.csv"
)

print("2020-2026 derece-gun arsivi hazir.")
