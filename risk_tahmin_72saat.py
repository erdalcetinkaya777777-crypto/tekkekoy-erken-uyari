import json
import time
import requests
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from biyolojik_model import biyolojik_model

BASE = Path(__file__).resolve().parent
TZ = ZoneInfo("Europe/Istanbul")

now = datetime.now(TZ)
bugun = now.date()
dun = bugun - timedelta(days=1)

baslangic = (
    now.replace(minute=0, second=0, microsecond=0)
    + timedelta(hours=1)
).replace(tzinfo=None)

saatler = pd.date_range(
    baslangic, periods=72, freq="h"
)

p = pd.read_csv(
    BASE / "tekkekoy_50_koordinat.csv",
    encoding="utf-8-sig"
)

if len(p) != 50 or p.Nokta_ID.nunique() != 50:
    raise ValueError("50 izleme noktasi gerekli.")

p[["Enlem", "Boylam"]] = (
    p[["Enlem", "Boylam"]].round(6)
)

p["Birikimli_DD"] = float("nan")

try:
    dd = pd.read_csv(
        BASE / f"tekkekoy_birikimli_dd_{dun.year}.csv"
    )

    if len(dd) == 50 and dd.Son_Tarih.eq(str(dun)).all():
        dd = dd.rename(columns={
            "enlem": "Enlem",
            "boylam": "Boylam"
        })

        dd[["Enlem", "Boylam"]] = (
            dd[["Enlem", "Boylam"]].round(6)
        )

        p = p.drop(columns="Birikimli_DD").merge(
            dd[["Enlem", "Boylam", "Birikimli_DD"]],
            on=["Enlem", "Boylam"],
            how="left",
            validate="one_to_one"
        )

except (OSError, ValueError, KeyError):
    print("Birikimli DD verisi eksik.")


def veri_al(grup):
    params = {
        "latitude": ",".join(grup.Enlem.astype(str)),
        "longitude": ",".join(grup.Boylam.astype(str)),
        "hourly": (
            "temperature_2m,relative_humidity_2m,"
            "precipitation,wind_speed_10m"
        ),
        "forecast_days": 4,
        "timezone": "Europe/Istanbul",
        "wind_speed_unit": "kmh"
    }

    for deneme in range(1, 4):
        try:
            print(f"Open-Meteo deneme: {deneme}/3")

            r = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params=params,
                timeout=(30, 60)
            )

            r.raise_for_status()
            data = r.json()

            if isinstance(data, dict):
                data = [data]

            if len(data) != len(grup):
                raise ValueError("Nokta sayisi uyusmuyor.")

            print("Meteorolojik veri basariyla alindi.")
            return data

        except (requests.RequestException, ValueError) as e:
            response = getattr(e, "response", None)
            bekleme = deneme * 10

            if response is not None:
                kod = response.status_code

                if 400 <= kod < 500 and kod != 429:
                    raise

                if kod == 429:
                    try:
                        bekleme = max(
                            bekleme,
                            int(response.headers.get(
                                "Retry-After", "30"
                            ))
                        )
                    except ValueError:
                        bekleme = 30

                    if bekleme > 60:
                        raise

            print(f"Baglanti denemesi {deneme}: {e}")

            if deneme == 3:
                print("Open-Meteo baglantisi basarisiz.")
                raise

            print(f"{bekleme} saniye sonra tekrar denenecek.")
            time.sleep(bekleme)


data = []

for i in range(0, len(p), 10):
    grup = p.iloc[i:i+10]

    print(f"Koordinatlar: {i+1}-{i+len(grup)}")

    data.extend(veri_al(grup))
    time.sleep(1)

if len(data) != 50:
    raise ValueError("50 nokta verisi alinamadi.")

satirlar = []

for (_, nokta), item in zip(p.iterrows(), data):

    h = pd.DataFrame(item["hourly"])
    h["time"] = pd.to_datetime(h["time"])
    h = h.set_index("time").sort_index()

    sicaklik = h["temperature_2m"].resample("D")

    gunluk_dd = (
        sicaklik.mean()-13
    ).clip(lower=0).where(sicaklik.count()==24)

    for saat in saatler:

        if saat not in h.index:
            raise ValueError("Saatlik tahmin eksik.")

        a = h.loc[saat]
        tarih = saat.date()

        onceki_gunler = gunluk_dd[
            (gunluk_dd.index.date >= bugun)
            & (gunluk_dd.index.date < tarih)
            & (gunluk_dd.index.year == tarih.year)
        ]

        if tarih.year == dun.year:
            dd_baslangic = nokta["Birikimli_DD"]
        else:
            dd_baslangic = 0.0

        dd_tahmin = (
            dd_baslangic +
            onceki_gunler.sum(skipna=False)
        )

        satirlar.append({
            "Nokta_ID": nokta["Nokta_ID"],
            "Yerlesim": nokta.get("Yerlesim", ""),
            "Enlem": nokta["Enlem"],
            "Boylam": nokta["Boylam"],
            "Saat": saat,
            "Sicaklik_C": a["temperature_2m"],
            "Nem": a["relative_humidity_2m"],
            "Yagis_mm": a["precipitation"],
            "Ruzgar_kmh": a["wind_speed_10m"],
            "Birikimli_DD": dd_tahmin
        })

d = pd.DataFrame(satirlar)


def aktivite(t):
    if pd.isna(t):
        return float("nan")

    if t < 10: return 0
    if t < 15: return 3
    if t < 20: return 61
    if t < 25: return 84
    if t < 30: return 87
    if t < 32: return 85
    if t < 35: return 70
    if t < 38: return 40
    if t <= 40: return 15

    return float("nan")


d["Aktivite_Puani"] = d.Sicaklik_C.apply(aktivite)

sonuclar = []

for saat, grup in d.groupby("Saat"):

    sonuc = biyolojik_model(
        grup.copy(),
        saat.to_pydatetime()
    )

    sonuclar.append(sonuc)

d = pd.concat(sonuclar, ignore_index=True)

d["Risk_Sinifi"] = pd.cut(
    d["Biyolojik_Puan"],
    bins=[0, 20, 40, 60, 80, 101],
    labels=[
        "Cok dusuk", "Dusuk",
        "Orta", "Yuksek", "Cok yuksek"
    ],
    right=False
).astype(object)

d["Risk_Sinifi"] = d.Risk_Sinifi.fillna(
    "Degerlendirilmedi"
)

if len(d) != 3600:
    raise ValueError("3600 tahmin kaydi gerekli.")

d["Saat"] = d.Saat.dt.strftime(
    "%Y-%m-%dT%H:%M:00+03:00"
)

d = d.round(2)

d.to_csv(
    BASE / "risk_tahmin_72saat.csv",
    index=False,
    encoding="utf-8-sig"
)

ozet = {
    "guncelleme_zamani": now.isoformat(),
    "kaynak": "Open-Meteo",
    "model": "Deneysel biyolojik risk tahmini",
    "tahmin_saati": 72,
    "nokta_sayisi": 50,
    "kayit_sayisi": len(d),
    "veriler": json.loads(
        d.to_json(orient="records", force_ascii=False)
    )
}

gecici = BASE / "risk_tahmin_72saat.tmp"

gecici.write_text(
    json.dumps(
        ozet,
        ensure_ascii=False,
        allow_nan=False
    ),
    encoding="utf-8"
)

gecici.replace(BASE / "risk_tahmin_72saat.json")

print("72 SAATLIK RISK TAHMINI TAMAMLANDI")
print("Izleme noktasi:", d.Nokta_ID.nunique())
print("Tahmin saati:", d.Saat.nunique())
print("Toplam kayit:", len(d))
print("Gecerli risk verisi:", d.Biyolojik_Puan.count())
print(d.Risk_Sinifi.value_counts())
