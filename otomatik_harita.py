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
        s=110,
        edgecolors="black",
        linewidths=0.5,
        label=f"{sinif} ({len(sec)})"
    )

for _, r in d.iterrows():
    ad = r.get("Yerlesim", "")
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
        fontsize=6
    )

saat = str(d["Saat"].iloc[0])

ax.set_title(
    "TEKKEKÖY KAHVERENGİ KOKARCA\n"
    f"Deneysel Biyolojik Risk - {saat}",
    fontsize=16
)

ax.set_xlabel("Boylam")
ax.set_ylabel("Enlem")
ax.legend(loc="best")
ax.grid(alpha=0.2)
ax.set_aspect(1.33)

plt.tight_layout()

plt.savefig(
    BASE / "tekkekoy_risk_haritasi.png",
    dpi=180,
    bbox_inches="tight"
)

plt.close(fig)

print("Renkli risk haritasi olusturuldu.")
