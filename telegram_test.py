import os
import urllib.request
import urllib.parse
import json

url = os.environ["URL"]
data = urllib.parse.urlencode({
    "chat_id": os.environ["CHAT_ID"],
    "text": "Tekkeköy Erken Uyarı: GitHub bulut bağlantısı başarılı."
}).encode()

with urllib.request.urlopen(url, data=data, timeout=30) as response:
    result = json.load(response)
    if not result.get("ok"):
        raise RuntimeError("Telegram testi başarısız.")

print("Telegram testi başarılı.")
