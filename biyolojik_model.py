import pandas as pd
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).resolve().parent


def gecmis_dd_karsilastirma(d, now):
    d = d.copy()

    arsiv = pd.read_csv(
        BASE / "tekkekoy_birlesik_sicaklik.csv",
        parse_dates=["time"]
    )

    dun = pd.Timestamp(now.date()) - pd.Timedelta(days=1)

    arsiv["Yil"] = arsiv.time.dt.year
    arsiv["AyGun"] = arsiv.time.dt.strftime("%m-%d")

    arsiv["DD"] = (
        arsiv.temperature_2m_mean - 13
    ).clip(lower=0)

    gecmis = arsiv[
        arsiv.Yil.between(2020, 2025) &
        (arsiv.AyGun <= dun.strftime("%m-%d"))
    ].copy()

    koordinat = ["enlem", "boylam"]

    gecmis[koordinat] = gecmis[koordinat].round(6)

    yillik = gecmis.groupby(
        koordinat + ["Yil"],
        as_index=False
    ).agg(
        Yillik_DD=("DD", "sum")
    )

    referans = yillik.groupby(
        koordinat,
        as_index=False
    ).agg(
        Gecmis_DD_Ort=("Yillik_DD", "mean"),
        Gecmis_DD_Min=("Yillik_DD", "min"),
        Gecmis_DD_Max=("Yillik_DD", "max"),
        Referans_Yil_Sayisi=("Yil", "nunique")
    )

    enlem = next(
        c for c in d.columns
        if c.lower() == "enlem"
    )

    boylam = next(
        c for c in d.columns
        if c.lower() == "boylam"
    )

    d["_lat"] = d[enlem].round(6)
    d["_lon"] = d[boylam].round(6)

    referans = referans.rename(columns={
        "enlem": "_lat",
        "boylam": "_lon"
    })

    d = d.merge(
        referans,
        on=["_lat", "_lon"],
        how="left",
        validate="many_to_one"
    )

    d = d.drop(columns=["_lat", "_lon"])

    d["DD_Sapma"] = (
        d.Birikimli_DD - d.Gecmis_DD_Ort
    ).round(2)

    d["DD_Sapma_Yuzde"] = (
        100 * d.DD_Sapma /
        d.Gecmis_DD_Ort.where(
            d.Gecmis_DD_Ort > 0
        )
    ).round(2)

    for c in [
        "Gecmis_DD_Ort",
        "Gecmis_DD_Min",
        "Gecmis_DD_Max"
    ]:
        d[c] = d[c].round(2)

    print(
        "Gecmis DD eslesen koordinat:",
        d.Gecmis_DD_Ort.notna().sum()
    )

    return d


def biyolojik_model(d, now):
    d = d.copy()

    sicaklik = d.Aktivite_Puani / 100
    gelisim = (d.Birikimli_DD / 600).clip(0, 1)
    nem = (1 - (d.Nem - 70).abs() / 70).clip(0, 1)
    yagis = (1 - d.Yagis_mm / 5).clip(0, 1)
    ruzgar = (1 - d.Ruzgar_kmh / 30).clip(0, 1)

    fenoloji = {
        4: 0.4,
        5: 0.8,
        6: 1.0,
        7: 1.0,
        8: 0.8,
        9: 0.4
    }.get(now.month, 0)

    d["Biyolojik_Puan"] = (
        100 * fenoloji * sicaklik * (
            0.50 * gelisim +
            0.20 * nem +
            0.15 * yagis +
            0.15 * ruzgar
        )
    ).round(2)

    def sinif(p):
        if pd.isna(p):
            return "Degerlendirilmedi"
        if fenoloji == 0:
            return "Meyve donemi disi"
        if p < 25:
            return "Dusuk"
        if p < 50:
            return "Orta"
        if p < 75:
            return "Yuksek"
        return "Cok yuksek"

    d["Saha_Kontrol_Onceligi"] = (
        d.Biyolojik_Puan.apply(sinif)
    )

    return d


if __name__ == "__main__":
    d = pd.read_csv(BASE / "tekkekoy_saatlik.csv")
    now = datetime.now()

    if not pd.to_datetime(d.Saat).dt.date.eq(now.date()).all():
        raise ValueError("Saatlik veri guncel degil.")

    d = biyolojik_model(d, now)
    d = gecmis_dd_karsilastirma(d, now)

    d.to_csv(
        BASE / "tekkekoy_biyolojik_risk.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("Biyolojik model tamamlandi.")
    print("2020-2025 DD karsilastirmasi tamamlandi.")
    print("Koordinat:", len(d))
    print(d.Saha_Kontrol_Onceligi.value_counts())
