import pandas as pd
from pathlib import Path

p = Path("tekkekoy_ndvi_kalici.csv")
d = pd.read_csv("tekkekoy_ndvi_guncel.csv")
assert len(d)==50 and d.Nokta_ID.is_unique

v = d[d.NDVI.notna() & d.Tarih.notna() & d.Kalite.eq("Gecerli")].copy()

if p.exists():
    e = pd.read_csv(p)
    e = e[e.NDVI.notna() & e.Tarih.notna()]
    v = pd.concat([e,v],ignore_index=True)

v = v.sort_values("Tarih",kind="stable").drop_duplicates("Nokta_ID",keep="last")
eksik = d[~d.Nokta_ID.isin(v.Nokta_ID)]
v = pd.concat([v,eksik],ignore_index=True)
v["Veri_Yasi_Gun"] = (pd.Timestamp.today().normalize()-pd.to_datetime(v.Tarih)).dt.days.astype("Int64")
v = v.sort_values("Nokta_ID")

assert len(v)==50 and v.Nokta_ID.is_unique
tmp = p.with_suffix(".tmp")
v.to_csv(tmp,index=False,encoding="utf-8-sig")
tmp.replace(p)

print("Toplam nokta:",len(v))
print("Gecerli NDVI:",v.NDVI.notna().sum())
print("Eksik NDVI:",v.NDVI.isna().sum())
print("Kalici NDVI dosyasi hazir.")
