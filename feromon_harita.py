import csv
import json
import re
import math
from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
KAYNAK = BASE / 'tekkekoy_saha_verileri.csv'
CIKTI = BASE / 'feromon.geojson'
TUZAKLAR = {'Tuzak 01', 'Tuzak 02', 'Tuzak 03'}
TEST_GOSTER = False

def tam_sayi(v):
    v = str(v or '').strip()
    if re.fullmatch(r'[0-9]{1,3}(\.[0-9]{3})+', v):
        v = v.replace('.', '')
    return int(v) if re.fullmatch(r'[0-9]+', v) else None

def koordinat(v):
    try:
        n = float(str(v).strip().replace(',', '.'))
        return n if math.isfinite(n) else None
    except (ValueError, TypeError):
        return None

def tarih_oku(v):
    for fmt in ('%d.%m.%Y', '%d/%m/%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(v.strip(), fmt)
        except ValueError:
            continue
    return None

son_kayitlar = {}
test_kayitlar = {}
with KAYNAK.open(encoding='utf-8-sig', newline='') as f:
    okuyucu = csv.DictReader(f)
    gerekli = {'Gözlem Türü', 'Gözlem Tarihi', 'Gözlem Saati', 'Tuzak Numarası', 'Mahalle Adı', 'Enlem (Latitude)', 'Boylam (Longitude)', 'Ergin Kokarca Sayısı', 'Nimf Kokarca Sayısı', 'Tuzak Kontrol Aralığı (Gün)', 'Gözlem Notları'}
    eksik = gerekli - set(okuyucu.fieldnames or [])
    if eksik:
        raise ValueError(f'Eksik sütunlar: {eksik}')
    for satir, s in enumerate(okuyucu, start=2):
        s = {k: (v or '').strip() for k, v in s.items() if k is not None}
        if s['Gözlem Türü'] != 'Feromon Tuzağı Sayımı':
            print(f'Satır {satir}: feromon gözlemi değil')
            continue
        test = s['Gözlem Notları'].upper().startswith('TEST')
        if test and not TEST_GOSTER:
            print(f'Satır {satir}: test gösterimi kapalı')
            continue
        tuzak = s['Tuzak Numarası']
        if tuzak not in TUZAKLAR:
            print(f'Satır {satir}: geçersiz tuzak numarası')
            continue
        enlem = koordinat(s['Enlem (Latitude)'])
        boylam = koordinat(s['Boylam (Longitude)'])
        ergin = tam_sayi(s['Ergin Kokarca Sayısı'])
        nimf = tam_sayi(s['Nimf Kokarca Sayısı'])
        gun = tam_sayi(s['Tuzak Kontrol Aralığı (Gün)'])
        tarih = tarih_oku(s['Gözlem Tarihi'])
        alanlar = {'Enlem': enlem, 'Boylam': boylam, 'Ergin': ergin, 'Nimf': nimf, 'Kontrol aralığı': gun, 'Tarih': tarih}
        hatalar = [k for k, v in alanlar.items() if v is None]
        if hatalar:
            print(f'Satır {satir}: geçersiz alanlar: {", ".join(hatalar)}')
            if tarih is None:
                print('Tarih biçimi:', repr(s['Gözlem Tarihi']))
            continue
        if not (-90 <= enlem <= 90 and -180 <= boylam <= 180) or gun < 1:
            print(f'Satır {satir}: koordinat veya kontrol aralığı sınır dışında')
            continue
        zaman = None
        for fmt in ('%H:%M:%S', '%H:%M', '%I:%M:%S %p', '%I:%M %p'):
            try:
                zaman = datetime.strptime(s['Gözlem Saati'], fmt).time()
                break
            except ValueError:
                continue
        if zaman is None:
            print(f'Satır {satir}: geçersiz saat biçimi:', repr(s['Gözlem Saati']))
            continue
        print(f'Satır {satir}: doğrulama başarılı, TEST={test}')
        kontrol = datetime.combine(tarih.date(), zaman)
        feature = {'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [boylam, enlem]}, 'properties': {
            'Tuzak_ID': tuzak + ' - TEST' if test else tuzak,
            'Yerlesim': s['Mahalle Adı'] + ' - TEST / Deneme Verisi (yaklaşık konum)' if test else s['Mahalle Adı'],
            'Tarih': kontrol.strftime('%d.%m.%Y %H:%M'),
            'Ergin': ergin, 'Nimf': nimf, 'Toplam': ergin + nimf,
            'Kontrol_Gunu': gun, 'Gunluk_Ortalama': round((ergin + nimf) / gun, 3),
            'Risk_Puani': None, 'Test_Kaydi': test,
            'Veri_Durumu': 'Deneme Verisi' if test else 'Gerçek Gözlem'}}
        hedef = test_kayitlar if test else son_kayitlar
        if tuzak not in hedef or kontrol >= hedef[tuzak][0]:
            hedef[tuzak] = (kontrol, feature)
features = [son_kayitlar[t][1] for t in sorted(son_kayitlar)]
features += [test_kayitlar[t][1] for t in sorted(test_kayitlar) if t not in son_kayitlar]
eski = json.loads(CIKTI.read_text(encoding='utf-8')) if CIKTI.exists() else {}
if eski.get('features') != features:
    veri = {'type': 'FeatureCollection', 'Guncelleme_Zamani': datetime.now(timezone.utc).isoformat(), 'features': features}
    CIKTI.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'Gerçek tuzak kaydı: {len(son_kayitlar)}')
print('Haritada gösterilen test kaydı:', sum(f['properties']['Test_Kaydi'] for f in features))
print('Feromon GeoJSON işlemi tamamlandı.')
