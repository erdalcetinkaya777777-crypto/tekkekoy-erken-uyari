import os
import csv
import json
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent

sheet_id = os.environ.get("SAHA_SHEET_ID")
token = os.environ.get("GOOGLE_ACCESS_TOKEN")

if not sheet_id:
    raise SystemExit("SAHA_SHEET_ID eksik.")

if not token:
    raise SystemExit("Google erisim belirteci eksik.")

url = (
    f"https://sheets.googleapis.com/v4/"
    f"spreadsheets/{sheet_id}/values/A:U"
)

request = urllib.request.Request(
    url,
    headers={"Authorization": f"Bearer {token}"}
)

with urllib.request.urlopen(request, timeout=60) as response:
    data = json.load(response)

rows = data.get("values", [])

if not rows:
    raise SystemExit("Google Sheets tablosu bos.")

headers = rows[0]
records = rows[1:]

output = BASE / "tekkekoy_saha_verileri.csv"

with output.open(
    "w", encoding="utf-8-sig", newline=""
) as file:
    writer = csv.writer(file)
    writer.writerow(headers)

    for row in records:
        row = row[:len(headers)]
        row += [""] * (len(headers) - len(row))
        writer.writerow(row)

print("SAHA VERILERI BASARIYLA AKTARILDI")
print(f"Sutun sayisi: {len(headers)}")
print(f"Gozlem sayisi: {len(records)}")
print(f"Olusturulan dosya: {output.name}")
