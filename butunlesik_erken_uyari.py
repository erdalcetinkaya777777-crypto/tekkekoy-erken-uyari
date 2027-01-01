import json
import math
import unicodedata
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfoimport json
import math
import unicodedata
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

BASE = Path(__file__).resolve().parent
NOW = datetime.now(ZoneInfo("Europe/Istanbul"))

def oku(ad):
    return json.loads((BASE / ad).read_text(encoding="utf-8-sig"))

def sayi(v):
    try:
        n = float(str(v).replace(",", "."))
        return n if math.isfinite(n) else None
    except (ValueError, TypeError):
        return None

def norm(v):
    s = str(v or "").strip().lower().replace("ı", "i")
    return "".join(c for c in unicodedata.normalize("NFKD", s)
                   if not unicodedata.combining(c))

def tarih(v):
    for b in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(str(v)[:10], b).date()
        except ValueError:
            pass
    return None

def guncel(v, gun):
    t = tarih(v)
    return t is not None and 0 <= (NOW.date() - t).days <= gun

def sinif(p):
    if p is None:
        return "Degerlendirilmedi", "#9E9E9E"
    if p < 10:
        return "Cok dusuk", "#16803C"
    if p < 30:
        return "Dusuk", "#8BC34A"


BASE = Path(__file__).resolve().parent
NOW = datetime.now(ZoneInfo("Europe/Istanbul"))

def oku(ad):
    return json.loads((BASE / ad).read_text(encoding="utf-8-sig"))

def sayi(v):
    try:
        n = float(str(v).replace(",", "."))
        return n if math.isfinite(n) else None
    except (ValueError, TypeError):
        return None

def norm(v):
    s = str(v or "").strip().lower().replace("ı", "i")
    return "".join(c for c in unicodedata.normalize("NFKD", s)
                   if not unicodedata.combining(c))

def tarih(v):
    for b in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(str(v)[:10], b).date()
        except ValueError:
            pass
    return None

def guncel(v, gun):
    t = tarih(v)
    return t is not None and 0 <= (NOW.date() - t).days <= gun

def sinif(p):
    if p is None:
        return "Degerlendirilmedi", "#9E9E9E"
    if p < 10:
        return "Cok dusuk", "#16803C"
    if p < 30:
        return "Dusuk", "#8BC34A"
