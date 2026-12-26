
import csv
import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

BASE = Path(__file__).resolve().parent

def oku(dosya):
    with (BASE / dosya).open(
        encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))

def toplam(satirlar, sutun):
    return sum(int(float(r[sutun])) for r in satirlar)

def oran(a, b):
    return round(a / b, 2) if b > 0 else None

f = oku("tekkekoy_tuzak_ozeti.csv")
p = oku("tekkekoy_parazitlenme_analiz.csv")

gozlem = toplam(f, "Gozlem Sayisi")
ergin = toplam(f, "Toplam Ergin")
nimf = toplam(f, "Toplam Nimf")
gun = toplam(f, "Toplam Tuzak Gunu")

yumurta = toplam(p, "Toplam Yumurta")
parazit = toplam(p, "Parazitlenmis")
parazit_yok = toplam(p, "Parazitlenmemis")
belirsiz = toplam(p, "Belirsiz")

ozet = {
    "ilce": "Tekkekoy",
    "guncelleme_zamani": datetime.now(
        ZoneInfo("Europe/Istanbul")
    ).isoformat(timespec="seconds"),
    "kapsam": "Tum gecerli saha gozlemleri",
    "feromon": {
        "gozlem_sayisi": gozlem,
        "toplam_tuzak": 3,
        "verili_tuzak": sum(
            int(float(r["Gozlem Sayisi"])) > 0
            for r in f
        ),
        "toplam_ergin": ergin if gozlem else None,
        "toplam_nimf": nimf if gozlem else None,
        "tuzak_gunu": gun,
        "gunluk_ortalama": oran(ergin + nimf, gun)
    },
    "parazitlenme": {
        "gozlem_sayisi": len(p),
        "toplam_yumurta": yumurta if p else None,
        "parazitlenmis": parazit if p else None,
        "parazitlenmemis": parazit_yok if p else None,
        "belirsiz": belirsiz if p else None,
        "dogrulanmis_yuzde": oran(
            parazit * 100, yumurta
        ),
        "belirlenenlerde_yuzde": oran(
            parazit * 100, parazit + parazit_yok
        )
    }
}

(BASE / "saha_ozet.json").write_text(
    json.dumps(
        ozet, ensure_ascii=False, indent=2,
        allow_nan=False
    ),
    encoding="utf-8"
)

print("SAHA OZETI BASARIYLA OLUSTURULDU")
print("Feromon gozlemi:", gozlem)
print("Parazitlenme gozlemi:", len(p))
