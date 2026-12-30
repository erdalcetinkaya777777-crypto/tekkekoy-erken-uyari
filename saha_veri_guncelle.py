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
    raise SystemExit("GOOGLE_ACCESS_TOKEN eksik.")

alan = urllib.parse.quote(
    "'Form Yanıtları 1'!A:AB", safe=""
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

if not rows or not raw_rows:
    raise SystemExit("Google Sheets tablosu bos.")

headers = rows[0]

if len(rows) != len(raw_rows) or headers != raw_rows[0]:
    raise SystemExit("Ham ve bicimli tablo uyumsuz.")

zorunlu = [
    "Gözlem Türü",
    "Enlem (Latitude)",
    "Boylam (Longitude)",
    "Kayıt Niteliği",
    "Mahalle Adı"
]

for baslik in zorunlu:
    if headers.count(baslik) != 1:
        raise SystemExit(
            "Eksik veya tekrar eden sutun: " + baslik
        )

enlem_idx = headers.index("Enlem (Latitude)")
boylam_idx = headers.index("Boylam (Longitude)")
nitelik_idx = headers.index("Kayıt Niteliği")

def normalize(value):
    return " ".join(
        str(value).strip()
        .replace("İ", "i")
        .replace("I", "ı")
        .casefold().split()
    )

records = []
pilot_records = []

toplam = 0
test = 0
belirsiz = 0
gecersiz_koordinat = 0

for i, row in enumerate(rows[1:], start=1):

    if not any(str(value).strip() for value in row):
        continue

    toplam += 1

    row = row[:len(headers)]
    row += [""] * (len(headers) - len(row))

    nitelik = normalize(row[nitelik_idx])

    if nitelik == "sistem test kaydı":
        test += 1
        continue

    if nitelik not in [
        "gerçek saha gözlemi",
        "pilot gözlem"
    ]:
        belirsiz += 1
        continue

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

    if nitelik == "pilot gözlem":
        pilot_records.append(row)
    else:
        records.append(row)


def csv_yaz(dosya, veriler):

    output = BASE / dosya

    with output.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:

        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(veriler)

    print("Olusturulan dosya:", output.name)


csv_yaz("tekkekoy_saha_verileri.csv", records)
csv_yaz("tekkekoy_pilot_verileri.csv", pilot_records)


# BAGIMSIZ PILOT GOZLEM JSON DOSYASI

pilot_ozet = {}
pilot_eksik = 0

for row in pilot_records:

    kayit = dict(zip(headers, row))

    mahalle = str(
        kayit.get("Mahalle Adı", "")
    ).strip()

    if not mahalle:
        pilot_eksik += 1
        continue

    anahtar = normalize(mahalle)

    if anahtar not in pilot_ozet:

        pilot_ozet[anahtar] = {
            "mahalle": mahalle,
            "gozlem_sayisi": 0,
            "feromon_gozlem_sayisi": 0,
            "parazitlenme_gozlem_sayisi": 0,
            "diger_gozlem_sayisi": 0,
            "veri_turu": "PILOT",
            "risk_puani": None,
            "risk_sinifi": "Değerlendirilmedi",
            "renk": "#808080"
        }

    ozet = pilot_ozet[anahtar]

    ozet["gozlem_sayisi"] += 1

    gozlem_turu = normalize(
        kayit.get("Gözlem Türü", "")
    )

    if gozlem_turu == normalize("Feromon Tuzağı Sayımı"):

        ozet["feromon_gozlem_sayisi"] += 1

    elif gozlem_turu == normalize(
        "Yumurta Parazitlenme Gözlemi"
    ):

        ozet["parazitlenme_gozlem_sayisi"] += 1

    else:

        ozet["diger_gozlem_sayisi"] += 1


pilot_json = {
    "surum": "1.0",
    "veri_turu": "PILOT",
    "bilimsel_kalibrasyon": False,
    "gercek_riske_dahil": False,
    "uyari": (
        "Deneysel pilot gözlemler. "
        "Gerçek biyolojik risk değerlendirmesine dahil değildir."
    ),
    "toplam_pilot_gozlem": len(pilot_records),
    "eksik_mahalle_kaydi": pilot_eksik,
    "mahalle_sayisi": len(pilot_ozet),
    "mahalleler": list(pilot_ozet.values())
}

with (BASE / "pilot_gozlem.json").open(
    "w", encoding="utf-8"
) as file:

    json.dump(
        pilot_json,
        file,
        ensure_ascii=False,
        indent=2,
        allow_nan=False
    )


print("SAHA VERILERI BASARIYLA AKTARILDI")
print("Sutun sayisi:", len(headers))
print("Toplam gozlem:", toplam)
print("Gercek saha gozlemi:", len(records))
print("Pilot gozlem:", len(pilot_records))
print("Sistem test kaydi:", test)
print("Belirsiz kayit:", belirsiz)
print("Gecersiz koordinat hucresi:", gecersiz_koordinat)

print("KOORDINAT HASSASIYETI KORUNDU")
print("PILOT VERILER AYRI DOSYAYA AKTARILDI")
print("SISTEM TESTLERI ANALIZ DISI BIRAKILDI")

print("PILOT JSON DOSYASI OLUSTURULDU")
print("Pilot mahalle sayisi:", len(pilot_ozet))
print("Eksik pilot mahalle kaydi:", pilot_eksik)
print("PILOT VERILER GERCEK RISK HESABINA DAHIL EDILMEDI")
