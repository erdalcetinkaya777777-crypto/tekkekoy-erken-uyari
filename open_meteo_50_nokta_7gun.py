
# -*- coding: utf-8 -*-
"""
Tekkekoy 50 nokta - son 7 gunluk meteoroloji verisi
Girdi : tekkekoy_50_koordinat.csv
Cikti : open_meteo_50_nokta_7gunluk.csv
"""
import time
import requests
import pandas as pd

INPUT_FILE = "tekkekoy_50_koordinat.csv"
OUTPUT_FILE = "open_meteo_50_nokta_7gunluk.csv"
URL = "https://api.open-meteo.com/v1/forecast"

def main():
    points = pd.read_csv(INPUT_FILE, encoding="utf-8-sig")
    required = {"Nokta_ID", "Enlem", "Boylam"}
    missing = required - set(points.columns)
    if missing:
        raise ValueError("CSV sutunlari eksik: " + ", ".join(sorted(missing)))

    points["Enlem"] = pd.to_numeric(points["Enlem"], errors="coerce")
    points["Boylam"] = pd.to_numeric(points["Boylam"], errors="coerce")
    points = points.dropna(subset=["Enlem", "Boylam"]).copy()

    session = requests.Session()
    rows = []

    for _, point in points.iterrows():
        point_id = str(point["Nokta_ID"])
        place = str(point.get("Yerlesim", ""))
        params = {
            "latitude": float(point["Enlem"]),
            "longitude": float(point["Boylam"]),
            "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
            "past_days": 7,
            "forecast_days": 1,
            "timezone": "Europe/Istanbul",
        }
        try:
            r = session.get(URL, params=params, timeout=40)
            r.raise_for_status()
            data = r.json()
            hourly = data.get("hourly", {})
            if not hourly or "time" not in hourly:
                raise ValueError("Saatlik veri donmedi")

            day = pd.DataFrame({
                "Saat": hourly.get("time", []),
                "Sicaklik_C": hourly.get("temperature_2m", []),
                "Bagil_Nem_yuzde": hourly.get("relative_humidity_2m", []),
                "Yagis_mm": hourly.get("precipitation", []),
                "Ruzgar_kmh": hourly.get("wind_speed_10m", []),
            })
            day["Tarih"] = pd.to_datetime(day["Saat"]).dt.date
            daily = day.groupby("Tarih", as_index=False).agg(
                Sicaklik_Ort_C=("Sicaklik_C", "mean"),
                Sicaklik_Min_C=("Sicaklik_C", "min"),
                Sicaklik_Maks_C=("Sicaklik_C", "max"),
                Nem_Ort_yuzde=("Bagil_Nem_yuzde", "mean"),
                Yagis_Toplam_mm=("Yagis_mm", "sum"),
                Ruzgar_Ort_kmh=("Ruzgar_kmh", "mean"),
                Ruzgar_Maks_kmh=("Ruzgar_kmh", "max"),
            )
            for _, d in daily.iterrows():
                rows.append({
                    "Nokta_ID": point_id,
                    "Yerlesim": place,
                    "Enlem": float(point["Enlem"]),
                    "Boylam": float(point["Boylam"]),
                    "Tarih": str(d["Tarih"]),
                    "Sicaklik_Ort_C": round(d["Sicaklik_Ort_C"], 2) if pd.notna(d["Sicaklik_Ort_C"]) else None,
                    "Sicaklik_Min_C": round(d["Sicaklik_Min_C"], 2) if pd.notna(d["Sicaklik_Min_C"]) else None,
                    "Sicaklik_Maks_C": round(d["Sicaklik_Maks_C"], 2) if pd.notna(d["Sicaklik_Maks_C"]) else None,
                    "Nem_Ort_yuzde": round(d["Nem_Ort_yuzde"], 2) if pd.notna(d["Nem_Ort_yuzde"]) else None,
                    "Yagis_Toplam_mm": round(d["Yagis_Toplam_mm"], 2) if pd.notna(d["Yagis_Toplam_mm"]) else None,
                    "Ruzgar_Ort_kmh": round(d["Ruzgar_Ort_kmh"], 2) if pd.notna(d["Ruzgar_Ort_kmh"]) else None,
                    "Ruzgar_Maks_kmh": round(d["Ruzgar_Maks_kmh"], 2) if pd.notna(d["Ruzgar_Maks_kmh"]) else None,
                    "Durum": "OK",
                })
            print(f"{point_id} - {place}: gunluk veriler alindi ({len(daily)} gun)")
        except Exception as exc:
            print(f"{point_id}: HATA - {exc}")
        time.sleep(0.2)

    result = pd.DataFrame(rows)
    result.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
    print("")
    print(f"Koordinat sayisi: {len(points)}")
    print(f"Gunluk kayit sayisi: {len(result)}")
    print(f"Basarili koordinat: {result['Nokta_ID'].nunique() if not result.empty else 0}")
    print(f"Dosya: {OUTPUT_FILE}")
    print("Islem tamamlandi.")

if __name__ == "__main__":
    main()