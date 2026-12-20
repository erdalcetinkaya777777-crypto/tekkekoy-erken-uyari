import json
from pathlib import Path
import pandas as pd

base = Path(__file__).resolve().parent

df = pd.read_csv(
    base / "tekkekoy_ndvi_kalici.csv"
)

features = []

for row in df.to_dict("records"):
    props = {
        k: None if pd.isna(v) else v
        for k, v in row.items()
    }

    if not props["Yerlesim"]:
        props["Yerlesim"] = props["Nokta_ID"]

    features.append({
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [
                float(row["Boylam"]),
                float(row["Enlem"])
            ]
        },
        "properties": props
    })

geojson = {
    "type": "FeatureCollection",
    "features": features
}

output = base / "tekkekoy_ndvi_harita.geojson"

output.write_text(
    json.dumps(
        geojson,
        ensure_ascii=False,
        indent=2,
        allow_nan=False
    ),
    encoding="utf-8"
)

print("NDVI GeoJSON haritasi olusturuldu.")
print("Toplam nokta:", len(features))
print("Gecerli NDVI:", df.NDVI.notna().sum())
print("Eksik NDVI:", df.NDVI.isna().sum())
print(output)
