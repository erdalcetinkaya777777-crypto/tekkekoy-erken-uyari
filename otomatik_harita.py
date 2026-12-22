from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent

d = pd.read_csv(
    BASE / "tekkekoy_biyolojik_risk.csv"
)

puan = pd.to_numeric(
    d["Biyolojik_Puan"], errors="coerce"
)
puan = puan.where(puan.between(0, 100))

d["Sinif"] = pd.cut(
    puan,
    bins=[0, 20, 40, 60, 80, 101],
    labels=[
        "Cok dusuk",
        "Dusuk",
        "Orta",
        "Yuksek",
        "Cok yuksek"
    ],
    right=False
)

renkler = {
    "Cok dusuk": "#16803C",
    "Dusuk": "#8BC34A",
    "Orta": "#FDD835",
    "Yuksek": "#FB8C00",
    "Cok yuksek": "#D32F2F",
    "Degerlendirilmedi": "#9E9E9E"
}

d["Sinif"] = d["Sinif"].astype(
    object
).fillna("Degerlendirilmedi")

fig, ax = plt.subplots(figsize=(14, 12))

for sinif, renk in renkler.items():
    sec = d[d["Sinif"] == sinif]

    ax.scatter(
        sec["Boylam"],
        sec["Enlem"],
        c=renk,
        s=170,
        edgecolors="black",
        linewidths=0.5,
        label=f"{sinif} ({len(sec)})"
    )

for _, r in d.iterrows():
    ad = r.get("Yerlesim", "")
    if str(ad).strip().casefold().replace(" ", "") in ("yaylaköy", "yaylaköyü"):
        ad = ""
    if str(ad).strip().casefold() == "küllü":
        continue
    if pd.isna(ad):
        ad = ""

    p = pd.to_numeric(
        r["Biyolojik_Puan"],
        errors="coerce"
    )

    deger = (
        f"{p:.1f}/100"
        if pd.notna(p) and 0 <= p <= 100
        else "Veri yok"
    )

    ax.annotate(
        f"{ad}\n{deger}",
        (r["Boylam"], r["Enlem"]),
        xytext=(4, 5),
        textcoords="offset points",
        fontsize=11, fontweight="bold"
    )

import pandas as pd
aylar = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")
tarih = pd.Timestamp(d["Saat"].iloc[0])
if tarih.tzinfo is not None:
    tarih = tarih.tz_convert("Europe/Istanbul")
saat = f"{tarih.day} {aylar[tarih.month-1]} {tarih.year} - Saat {tarih:%H:%M}"

ax.set_title(
    "TEKKEKÖY KAHVERENGİ KOKARCA\n"
    f"Deneysel Biyolojik Risk - {saat}",
    fontsize=16
)

ax.set_xlabel("")
ax.set_ylabel("")
ax.legend(loc="best", fontsize=16, markerscale=1.4, framealpha=1.0)
ax.grid(False)
ax.set_aspect(1.33, adjustable="datalim", anchor="E"); ax.set_xticks([]); ax.set_yticks([])

import math
ax.annotate("K", xy=(0.95, 0.94), xytext=(0.95, 0.83), xycoords="axes fraction", ha="center", fontsize=16, fontweight="bold", arrowprops=dict(arrowstyle="->", lw=2))
xmin, xmax = ax.get_xlim()
ymin, ymax = ax.get_ylim()
km = 111.32 * math.cos(math.radians(d["Enlem"].mean()))
x = xmax - 0.08*(xmax-xmin) - 4/km
y = ymin + 0.06*(ymax-ymin)
ax.plot([x,x+4/km],[y,y],color="black",lw=3)
for k in (0,2,4):
    ax.plot(x+k/km,y,marker="|",color="black",markersize=12)
    ax.annotate(str(k)+(" km" if k==4 else ""), (x+k/km,y),xytext=(0,8),textcoords="offset points",ha="center",fontsize=10)
fig.subplots_adjust(left=0.015, right=0.998, bottom=0.02, top=0.93)

plt.setp(ax.spines.values(), color="#C62828", linewidth=3)
fig.canvas.draw()
import math
# Otomatik etiket yerlesimi
from matplotlib.transforms import Bbox
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
alan = ax.get_window_extent(renderer)
etiketler = [t for t in ax.texts if t.get_text().endswith("/100") or t.get_text().endswith("Veri yok")]
dolu = [t.get_window_extent(renderer).expanded(1.1, 1.2) for t in ax.texts if t not in etiketler]
if ax.get_legend() is not None:
    dolu.append(ax.get_legend().get_window_extent(renderer))
# Nokta koruma alani
for x, y in ax.transData.transform(d[["Boylam", "Enlem"]].to_numpy()):
    dolu.append(Bbox.from_extents(x-16, y-16, x+16, y+16))
cakisan = 0
for t in etiketler:
    bulundu = False
    for mesafe in range(6, 181, 6):
        for aci in range(0, 360, 30):
            a = math.radians(aci)
            t.set_position((mesafe*math.cos(a), mesafe*math.sin(a)))
            kutu = t.get_window_extent(renderer).expanded(1.08, 1.15)
            if alan.contains(kutu.x0, kutu.y0) and alan.contains(kutu.x1, kutu.y1) and not any(kutu.overlaps(b) for b in dolu):
                bulundu = True
                break
        if bulundu:
            break
    if not bulundu:
        t.set_position((4, 5))
        cakisan += 1
    dolu.append(t.get_window_extent(renderer).expanded(1.08, 1.15))
print("Yerlesim kontrolu - Bos konum bulunamayan etiket:", cakisan)
plt.savefig(
    BASE / "tekkekoy_risk_haritasi.png",
    dpi=180,
    bbox_inches="tight", pad_inches=0.005
)

plt.close(fig)

print("Renkli risk haritasi olusturuldu.")




















# Saatlik web haritasi
import json

features = []
for r in json.loads(d.to_json(orient='records')):
    lon = r.pop('Boylam')
    lat = r.pop('Enlem')
    if lon is None or lat is None:
        continue
    features.append({
        'type': 'Feature',
        'geometry': {
            'type': 'Point',
            'coordinates': [lon, lat]
        },
        'properties': r
    })

(BASE / 'tekkekoy_saatlik_harita.geojson').write_text(
    json.dumps({'type': 'FeatureCollection', 'features': features}, ensure_ascii=False, allow_nan=False),
    encoding='utf-8'
)
print('Saatlik web haritasi olusturuldu.')

# Saatlik web haritasi
import json
features = []
for r in json.loads(d.to_json(orient='records', force_ascii=False)):
    t = pd.Timestamp(r['Saat'])
    if t.tzinfo is not None:
        t = t.tz_convert('Europe/Istanbul')
    r['Tarih'] = t.strftime('%Y-%m-%d %H:%M')
    r['Kritik_Uyari'] = r['Sinif']
    r['Renk'] = renkler[r['Sinif']]
    r['Sicaklik_Ort_C'] = r.get('Sicaklik_C', r.get('Sicaklik'))
    r['Nem_Ort_yuzde'] = r.get('Nem', r.get('Nem_yuzde'))
    r['Yagis_Toplam_mm'] = r.get('Yagis_mm')
    r['Ruzgar_Ort_kmh'] = r.get('Ruzgar_kmh')
    features.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [r['Boylam'], r['Enlem']]}, 'properties': r})
(BASE / 'tekkekoy_gunluk_harita.geojson').write_text(json.dumps({'type': 'FeatureCollection', 'features': features}, ensure_ascii=False, allow_nan=False), encoding='utf-8')
print('Saatlik web haritasi olusturuldu.')



# Saatlik web haritasi
import json

web_veri = pd.read_csv(BASE / 'tekkekoy_biyolojik_risk.csv')
features = []
for r in json.loads(web_veri.to_json(orient='records', force_ascii=False)):
    t = pd.Timestamp(r['Saat'])
    if t.tzinfo is not None:
        t = t.tz_convert('Europe/Istanbul')
    p = r.get('Biyolojik_Puan')
    sinif = 'Degerlendirilmedi'
    if p is not None and 0 <= p <= 100:
        sinif = ['Cok dusuk', 'Dusuk', 'Orta', 'Yuksek', 'Cok yuksek'][min(int(p // 20), 4)]
    features.append({
        'type': 'Feature',
        'geometry': {'type': 'Point', 'coordinates': [r['Boylam'], r['Enlem']]},
        'properties': {
            'Nokta_ID': r.get('Nokta_ID'),
            'Yerlesim': r.get('Yerlesim'),
            'Tarih': t.strftime('%Y-%m-%d %H:%M'),
            'Sicaklik_Ort_C': r.get('Sicaklik_C', r.get('Sicaklik')),
            'Nem_Ort_yuzde': r.get('Nem'),
            'Yagis_Toplam_mm': r.get('Yagis_mm'),
            'Ruzgar_Ort_kmh': r.get('Ruzgar_kmh'),
            'Derece_Gun': r.get('Derece_Gun'),
            'Biyolojik_Puan': p,
            'Kritik_Uyari': sinif,
            'Renk': renkler[sinif]
        }
    })
(BASE / 'tekkekoy_gunluk_harita.geojson').write_text(json.dumps({'type': 'FeatureCollection', 'features': features}, ensure_ascii=False, allow_nan=False), encoding='utf-8')
print('Saatlik web haritasi guncellendi.')
