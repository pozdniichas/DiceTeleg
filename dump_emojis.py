import requests
from config import BOT_TOKEN

r = requests.get(
    f"https://api.telegram.org/bot{BOT_TOKEN}/getStickerSet",
    params={"name": "tgmacicons"}
).json()

stickers = r["result"]["stickers"]
for i, s in enumerate(stickers):
    eid = s["custom_emoji_id"]
    em = s["emoji"]
    print(f"{i+1:03d}|{em}|{eid}")
