import os
import csv
import json
import math
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path

BASE = Path(__file__).resolve().parent

sheet_id = os.environ.get("SAHA_SHEET_ID")
token = os.environ.get("GOOGLE_ACCESS_TOKEN")

if not sheet_id:
    raise SystemExit("SAHA_SHEET_ID eksik.")

if not token:
    raise SystemExit("Google erisim belirteci eksik.")

alan = urllib.parse.quote(
    "'Form Yanıtları 1'!A:U",
    safe=""
)

url = (
    "https://sheets.googleapis.com/v4/spreadsheets/"
    + sheet_id + "/values/" + alan
)

def veri_al(bicim):
    request = urllib.request.Request(
        url + "?valueRenderOption=" + bicim,
        headers={"Authorization": "Bearer " + token}
    )

    try:
        with urllib.request.urlopen(
            request, timeout=60
        ) as response:
            return json.load(response).get("values", [])

    except urllib.error.HTTPError as error:
        raise SystemExit(
            "Google Sheets HTTP hata: " + str(error.code)
        )

rows = veri_al("FORMATTED_VALUE")
raw_rows = veri_al("UNFORMATTED_VALUE")

if not rows:
    raise SystemExit("Google Sheets tablosu bos.")

headers = rows[0]

if "Gözlem Türü" not in headers:
    raise SystemExit("Beklenen saha tablosu bulunamadi.")

if len(rows) != len(raw_rows) or headers != raw_rows[0]:
    raise SystemExit("Ham ve bicimli tablo uyumsuz.")

enlem_idx = headers.index("Enlem (Latitude)")
boylam_idx = headers.index("Boylam (Longitude)")

records = []
gecersiz_koordinat = 0

for i, row in enumerate(rows[1:], start=1):

    if not any(str(value).strip() for value in row):
        continue

    row = row[:len(headers)]
    row += [""] * (len(headers) - len(row))

    raw = raw_rows[i]

    for idx, alt, ust in [
        (enlem_idx, -90, 90),
        (boylam_idx, -180, 180)
    ]:
        try:
            value = float(
                str(raw[idx]).strip().replace(",", ".")
            )

            if not math.isfinite(value) or not alt <= value <= ust:
                raise ValueError("Gecersiz koordinat")

            row[idx] = str(value)

        except (ValueError, IndexError, TypeError):
            row[idx] = ""
            gecersiz_koordinat += 1

    records.append(row)

output = BASE / "tekkekoy_saha_verileri.csv"

with output.open(
    "w", encoding="utf-8-sig", newline=""
) as file:

    writer = csv.writer(file)
    writer.writerow(headers)
    writer.writerows(records)

print("SAHA VERILERI BASARIYLA AKTARILDI")
print("Sutun sayisi:", len(headers))
print("Gozlem sayisi:", len(records))
print("Gecersiz koordinat hucresi:", gecersiz_koordinat)
print("Olusturulan dosya:", output.name)
print("KOORDINAT HASSASIYETI KORUNDU")
