import os
import csv
import json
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

request = urllib.request.Request(
    url,
    headers={"Authorization": "Bearer " + token}
)

try:
    with urllib.request.urlopen(
        request, timeout=60
    ) as response:
        data = json.load(response)

except urllib.error.HTTPError as error:
    raise SystemExit(
        "Google Sheets HTTP hata: " + str(error.code)
    )

rows = data.get("values", [])

if not rows:
    raise SystemExit("Google Sheets tablosu bos.")

headers = rows[0]

if "Gözlem Türü" not in headers:
    raise SystemExit("Beklenen saha tablosu bulunamadi.")

records = [
    row for row in rows[1:]
    if any(str(value).strip() for value in row)
]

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
print("Sutun sayisi:", len(headers))
print("Gozlem sayisi:", len(records))
print("Olusturulan dosya:", output.name)
