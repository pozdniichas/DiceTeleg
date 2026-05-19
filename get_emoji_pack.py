"""
Utility script to fetch all custom_emoji_id values from a sticker/emoji pack.
Usage: python get_emoji_pack.py <pack_name>
Example: python get_emoji_pack.py tgmacicons
"""
import sys
import requests
from config import BOT_TOKEN

pack_name = sys.argv[1] if len(sys.argv) > 1 else "tgmacicons"

print(f"Fetching emoji pack: {pack_name}")
print("=" * 60)

url = f"https://api.telegram.org/bot{BOT_TOKEN}/getStickerSet"
resp = requests.get(url, params={"name": pack_name})
data = resp.json()

if not data.get("ok"):
    print(f"Error: {data.get('description', 'Unknown error')}")
    sys.exit(1)

result = data["result"]
print(f"Title: {result['title']}")
print(f"Type: {result.get('sticker_type', 'unknown')}")
stickers = result.get("stickers", [])
print(f"Count: {len(stickers)}")
print("=" * 60)
print()

for i, s in enumerate(stickers):
    emoji_char = s.get("emoji", "?")
    custom_emoji_id = s.get("custom_emoji_id", "N/A")
    print(f"  [{i+1:3d}] {emoji_char:4s}  ID: {custom_emoji_id}")

print()
print("=" * 60)
print("Done!")
