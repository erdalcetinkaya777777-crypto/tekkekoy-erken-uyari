import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent

def biyolojik_model(d, now):
    d = d.copy()

    # Deneysel model katsayilari
    sicaklik = d.Aktivite_Puani / 100
    gelisim = (d.Birikimli_DD / 600).clip(0, 1)
    nem = (1 - (d.Nem - 70).abs() / 70).clip(0, 1)
    yagis = (1 - d.Yagis_mm / 5).clip(0, 1)
    ruzgar = (1 - d.Ruzgar_kmh / 30).clip(0, 1)

    fenoloji = {
        4: 0.4,
        5: 0.8,
        6: 1.0,
        7: 1.0,
        8: 0.8,
        9: 0.4
    }.get(now.month, 0)

    d["Biyolojik_Puan"] = (
        100 * fenoloji * sicaklik * (
            0.50 * gelisim +
            0.20 * nem +
            0.15 * yagis +
            0.15 * ruzgar
        )
    ).round(2)

    def sinif(p):
        if pd.isna(p):
            return "Degerlendirilmedi"
        if fenoloji == 0:
            return "Meyve donemi disi"
        if p < 25:
            return "Dusuk"
        if p < 50:
            return "Orta"
        if p < 75:
            return "Yuksek"
        return "Cok yuksek"

    d["Saha_Kontrol_Onceligi"] = (
        d.Biyolojik_Puan.apply(sinif)
    )

    return d

if __name__ == "__main__":
    from datetime import datetime

    d = pd.read_csv(BASE / "tekkekoy_saatlik.csv")
    now = datetime.now()

    if not pd.to_datetime(d.Saat).dt.date.eq(now.date()).all():
        raise ValueError("Saatlik veri guncel degil.")

    d = biyolojik_model(d, now)

    d.to_csv(
        BASE / "tekkekoy_biyolojik_risk.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("Biyolojik model tamamlandi.")
    print("Koordinat:", len(d))
    print(d.Saha_Kontrol_Onceligi.value_counts())