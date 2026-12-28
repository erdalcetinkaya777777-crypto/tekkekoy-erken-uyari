import pandas as pd
import requests
from pathlib import Path
from datetime import datetime, timedelta

BASE = Path(__file__).resolve().parent

def main():
    p = pd.read_csv(
        BASE / "tekkekoy_50_koordinat.csv",
        encoding="utf-8-sig"
    )

    if len(p) != 50 or p["Nokta_ID"].nunique() != 50:
        raise ValueError("50 nokta gerekli.")

    now = datetime.now()
    hour = now.strftime("%Y-%m-%dT%H:00")

    params = {
        "latitude": ",".join(p.Enlem.astype(str)),
        "longitude": ",".join(p.Boylam.astype(str)),
        "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
        "past_days": 7,
        "forecast_days": 1,
        "timezone": "Europe/Istanbul"
    }

    r = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params=params,
        timeout=90
    )
    r.raise_for_status()
    data = r.json()

    if not isinstance(data, list) or len(data) != 50:
        raise ValueError("50 noktanin verisi alinamadi.")

    rows = []

    for (_, point), item in zip(p.iterrows(), data):
        h = pd.DataFrame(item["hourly"])
        h["time"] = pd.to_datetime(h["time"])
        h["date"] = h["time"].dt.date

        past = h[
            (h["date"] >= now.date() - timedelta(days=7))
            & (h["date"] < now.date())
        ]

        daily = past.groupby("date")["temperature_2m"]

        if len(daily) != 7 or not daily.count().eq(24).all():
            raise ValueError("Gecmis sicaklik verisi eksik.")

        dd = (daily.mean() - 13).clip(lower=0).sum()
        a = h.loc[h["time"] == pd.Timestamp(hour)].iloc[0]

        rows.append({
            "Nokta_ID": point["Nokta_ID"],
            "Yerlesim": point.get("Yerlesim", ""),
            "Enlem": point["Enlem"],
            "Boylam": point["Boylam"],
            "Saat": hour,
            "Sicaklik_C": a["temperature_2m"],
            "Nem": a["relative_humidity_2m"],
            "Yagis_mm": a["precipitation"],
            "Ruzgar_kmh": a["wind_speed_10m"],
            "DD_7_Gun": dd
        })

    d = pd.DataFrame(rows)

    if d[[
        "Sicaklik_C", "Nem", "Yagis_mm",
        "Ruzgar_kmh", "DD_7_Gun"
    ]].isna().any().any():
        raise ValueError("Meteorolojik veri eksik.")

    d["Aktivite_Puani"] = d["Sicaklik_C"].apply(
        lambda t:
        0 if t < 10 else
        3 if t < 15 else
        61 if t < 20 else
        84 if t < 25 else
        87 if t < 30 else
        85 if t < 32 else
        70 if t < 35 else
        40 if t < 38 else
        15 if t <= 40 else
        float("nan")
    )

    d["Risk_Sinifi"] = d["Aktivite_Puani"].apply(
        lambda x:
        "Degerlendirilmedi" if pd.isna(x) else
        "Dusuk" if x < 30 else
        "Orta" if x < 70 else
        "Yuksek" if x < 85 else
        "Cok yuksek"
    )

    d["Birikimli_DD"] = float("nan")
    dun = now.date() - timedelta(days=1)

    try:
        dd = pd.read_csv(
            BASE / f"tekkekoy_birikimli_dd_{dun.year}.csv"
        )

        if len(dd) == 50 and dd.Son_Tarih.eq(str(dun)).all():
            dd = dd.rename(columns={
                "enlem": "Enlem",
                "boylam": "Boylam"
            })

            d[["Enlem", "Boylam"]] = d[
                ["Enlem", "Boylam"]
            ].round(6)

            dd[["Enlem", "Boylam"]] = dd[
                ["Enlem", "Boylam"]
            ].round(6)

            d = d.drop(columns="Birikimli_DD").merge(
                dd[["Enlem", "Boylam", "Birikimli_DD"]],
                on=["Enlem", "Boylam"],
                how="left",
                validate="one_to_one"
            )

    except (OSError, ValueError, KeyError) as e:
        print("Birikimli DD uyarisi:", e)

    print(
        "Birikimli DD eslesen nokta:",
        d.Birikimli_DD.count()
    )

    # Koordinat hassasiyetini koru
    d.to_csv(
        BASE / "tekkekoy_saatlik.csv",
        index=False,
        encoding="utf-8-sig"
    )

    dd_rapor = "Birikimli DD: Guncel veri yok"

    if d.Birikimli_DD.notna().all():
        dd_rapor = (
            f"{dun.year} birikimli DD ({dun}): "
            f"{d.Birikimli_DD.mean():.2f}"
        )

    fenoloji = (
        "Tahmini meyve donemi"
        if 5 <= now.month <= 9
        else "Tahmini meyve donemi disi"
    )

    aday = int(
        d.Risk_Sinifi.isin(
            ["Yuksek", "Cok yuksek"]
        ).sum()
    )

    uyari = (
        f"Saha kontrolu onerilen nokta: {aday}"
        if 5 <= now.month <= 9
        else "Meyve donemi disi - zarar esigi degerlendirilmedi"
    )

    from biyolojik_model import (
        biyolojik_model,
        gecmis_dd_karsilastirma
    )

    bio = biyolojik_model(d.copy(), now)

    # 2020-2025 gecmis yillar karsilastirmasi
    bio = gecmis_dd_karsilastirma(bio, now)

    gecerli = (
        bio.Birikimli_DD.notna()
        & bio.Gecmis_DD_Ort.notna()
        & bio.Referans_Yil_Sayisi.eq(6)
    )

    eslesen = int(gecerli.sum())

    gecmis_rapor = (
        f"Gecmis DD karsilastirmasi: {eslesen}/50 nokta"
    )

    if eslesen == 50:
        guncel = bio.Birikimli_DD.mean()
        referans = bio.Gecmis_DD_Ort.mean()
        sapma = guncel - referans

        yuzde = (
            f"%{100 * sapma / referans:+.2f}"
            if referans > 0
            else "Hesaplanamadi"
        )

        gecmis_rapor = "\n".join([
            "2020-2025 tarihsel DD referansi",
            f"Eslesen nokta: {eslesen}/50",
            f"Gecmis ortalama DD: {referans:.2f}",
            f"Guncel DD: {guncel:.2f}",
            f"DD sapmasi: {sapma:+.2f}",
            f"Yuzdesel sapma: {yuzde}"
        ])

    else:
        gecmis_rapor += "\nEksik veri: kesin karsilastirma yok."

    bio.to_csv(
        BASE / "tekkekoy_biyolojik_risk.csv",
        index=False,
        encoding="utf-8-sig"
    )

    bio_rapor = (
        "Biyolojik saha kontrolu (deneysel): "
        + ", ".join(
            f"{x}: {n}"
            for x, n in
            bio.Saha_Kontrol_Onceligi.value_counts().items()
        )
    )

    puan = pd.to_numeric(
        bio["Biyolojik_Puan"],
        errors="coerce"
    )

    puan = puan.where(puan.between(0, 100))

    sinif = pd.cut(
        puan,
        [0, 20, 40, 60, 80, 101],
        labels=[
            "Cok dusuk",
            "Dusuk",
            "Orta",
            "Yuksek",
            "Cok yuksek"
        ],
        right=False
    )

    satirlar = ["Biyolojik risk (deneysel):"]

    satirlar += [
        f"{k}: {(sinif == k).sum()}"
        for k in sinif.cat.categories
    ]

    satirlar += [
        f"Degerlendirilmedi: {puan.isna().sum()}"
    ]

    for i in puan[puan >= 60].sort_values(
        ascending=False
    ).index:
        satirlar.append(
            f'{bio.loc[i, "Yerlesim"]}: '
            f'%{puan.loc[i]:.1f} - {sinif.loc[i]}'
        )

    if not (puan >= 60).any():
        satirlar.append(
            "Yuksek risk bulunmuyor."
            if len(bio) == 50 and puan.notna().all()
            else "Eksik veri: kesin sonuc yok."
        )

    biyolojik_ozet = "\n".join(satirlar)

    mesaj = "\n".join([
        "TEKKEKÖY ERKEN UYARI SİSTEMİ",
        f"Saat: {hour}",
        "Kaynak: Open-Meteo model verisi",
        f"Koordinat: {len(d)}/50",
        f"Ortalama sıcaklık: {d.Sicaklik_C.mean():.1f} °C",
        f"Ortalama nem: %{d.Nem.mean():.1f}",
        f"Ortalama yağış: {d.Yagis_mm.mean():.2f} mm",
        f"Ortalama rüzgâr: {d.Ruzgar_kmh.mean():.1f} km/h",
        f"7 günlük derece-gün: {d.DD_7_Gun.mean():.2f}",
        "Dusuk: " + str((d.Risk_Sinifi == "Dusuk").sum()),
        "Orta: " + str((d.Risk_Sinifi == "Orta").sum()),
        "Yuksek: " + str((d.Risk_Sinifi == "Yuksek").sum()),
        "Cok yuksek: " + str((d.Risk_Sinifi == "Cok yuksek").sum()),
        "Degerlendirilmedi: " + str(d.Aktivite_Puani.isna().sum()),
        dd_rapor,
        gecmis_rapor,
        bio_rapor,
        biyolojik_ozet,
        "Risk modeli: Deneysel",
        "Fenoloji: " + fenoloji,
        "Deneysel uyari: " + uyari
    ])

    (BASE / "saatlik_rapor.txt").write_text(
        mesaj,
        encoding="utf-8"
    )

    print(mesaj)


if __name__ == "__main__":
    main()
