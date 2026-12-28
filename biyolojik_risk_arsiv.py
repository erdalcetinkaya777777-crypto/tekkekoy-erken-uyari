
import os
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent

source = BASE / "tekkekoy_biyolojik_risk.csv"
archive = BASE / "risk_arsiv"
archive.mkdir(exist_ok=True)

columns = [
    "Nokta_ID",
    "Yerlesim",
    "Enlem",
    "Boylam",
    "Saat",
    "Sicaklik_C",
    "Nem",
    "Yagis_mm",
    "Ruzgar_kmh",
    "DD_7_Gun",
    "Birikimli_DD",
    "Aktivite_Puani",
    "Biyolojik_Puan",
    "Saha_Kontrol_Onceligi",
    "Gecmis_DD_Ort",
    "Gecmis_DD_Min",
    "Gecmis_DD_Max",
    "Referans_Yil_Sayisi",
    "DD_Sapma",
    "DD_Sapma_Yuzde"
]

d = pd.read_csv(
    source,
    encoding="utf-8-sig",
    dtype={"Nokta_ID": str}
)

eksik = set(columns) - set(d.columns)

if eksik:
    raise ValueError(f"Eksik sutunlar: {eksik}")

if len(d) != 50 or d["Nokta_ID"].nunique() != 50:
    raise ValueError("50 benzersiz izleme noktasi gerekli.")

d = d[columns].copy()

d["Saat"] = pd.to_datetime(
    d["Saat"], errors="raise"
)

if d["Saat"].nunique() != 1:
    raise ValueError("Tek bir saatlik veri gerekli.")

tarih = d["Saat"].iloc[0].strftime("%Y-%m-%d")

d["Saat"] = d["Saat"].dt.strftime(
    "%Y-%m-%dT%H:%M"
)

puan = pd.to_numeric(
    d["Biyolojik_Puan"], errors="coerce"
)

d["Biyolojik_Puan"] = puan.where(
    puan.between(0, 100)
)

d["Model_Surumu"] = os.environ.get(
    "GITHUB_SHA", "yerel"
)

d["Arsiv_Zamani_UTC"] = datetime.now(
    timezone.utc
).isoformat()

output = archive / f"{tarih}.csv"

eski_sayi = 0

if output.exists():
    old = pd.read_csv(
        output,
        encoding="utf-8-sig",
        dtype={"Nokta_ID": str}
    )

    eski_sayi = len(old)

    d = pd.concat([old, d], ignore_index=True)

d = d.drop_duplicates(
    subset=["Nokta_ID", "Saat"],
    keep="first"
)

d = d.sort_values(
    ["Saat", "Nokta_ID"]
)

temp = output.with_suffix(".tmp")

d.to_csv(
    temp,
    index=False,
    encoding="utf-8-sig"
)

temp.replace(output)

print("BIYOLOJIK RISK ARSIVI GUNCELLENDI")
print("Tarih:", tarih)
print("Yeni kayit:", len(d) - eski_sayi)
print("Toplam gunluk kayit:", len(d))
print("Arsiv dosyasi:", output.name)
