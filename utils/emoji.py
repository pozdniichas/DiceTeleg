"""
Premium Telegram Custom Emoji support.
Patches InlineKeyboardButton to support icon_custom_emoji_id.
"""
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup


# ─── Monkey-patch InlineKeyboardButton to support icon_custom_emoji_id ────────

_original_init = InlineKeyboardButton.__init__
_original_to_dict = InlineKeyboardButton.to_dict


def _patched_init(self, *args, **kwargs):
    icon_id = kwargs.pop("icon_custom_emoji_id", None)
    _original_init(self, *args, **kwargs)
    self.icon_custom_emoji_id = icon_id


def _patched_to_dict(self):
    result = _original_to_dict(self)
    if getattr(self, "icon_custom_emoji_id", None):
        result["icon_custom_emoji_id"] = self.icon_custom_emoji_id
    return result


InlineKeyboardButton.__init__ = _patched_init
InlineKeyboardButton.to_dict = _patched_to_dict


# ─── Premium Emoji ID Constants ──────────────────────────────────────────────

class Emoji:
    """Custom emoji IDs from tgmacicons pack (t.me/addemoji/tgmacicons)."""
    # Navigation & UI
    HOME = "5257963315258204021"       # 🏘
    BACK = "5258236805890710909"       # ⬅️
    SETTINGS = "5258096772776991776"   # ⚙
    INFO = "5258503720928288433"       # ℹ️

    # Game
    DICE = "5258508428212445001"       # 🎮
    FIRE = "5258152182150077732"       # ⚡️
    TROPHY = "5260412365739925015"     # ⭐️

    # Finance
    WALLET = "5258204546391351475"     # 💰
    MONEY = "5258368777350816286"      # 🪙
    DEPOSIT = "5260450573768990626"    # ➡️ (arrow in)
    SEND_MONEY = "5257991477358763590" # ↗️ (send)

    # Status
    CHECK = "5260726538302660868"      # ✅
    CROSS = "5260342697075416641"      # ❌
    LOCK = "5258476306152038031"       # 🔒
    UNLOCK = "5258084656674250503"     # 🚪

    # Objects
    FOLDER = "5257965810634202885"     # 📁
    GIFT = "5258185631355378853"       # ⭐️ (star/gift)
    CLOCK = "5258258882022612173"      # ⏲
    CALENDAR = "5258105663359294787"   # 🗓
    CHART = "5258391025281408576"      # 📈
    BELL = "5260268501515377807"       # 📣
    TAG = "5296348778012361146"        # 🏷

    # People
    PROFILE = "5258011929993026890"    # 👤
    PEOPLE = "5258486128742244085"     # 👥
    BOT = "5258093637450866522"        # 🤖

    # Extra (from tgmacicons)
    DIAMOND = "5359719332542718652"    # 💎
    REFRESH = "5258420634785947640"    # 🔄
    STAR = "5258165702707125574"       # ⭐️
    CAMERA = "5258205968025525531"     # 📸
    PIN = "5258461531464539536"        # 📌
    PLUS = "5258108352008823107"       # ➕
    VIDEO = "5258077307985207053"      # 📹
    PHONE = "5258020476977946656"      # 📞
    LINK = "5260730055880876557"       # ⛓
    GUN = "5260221883940347555"        # 🔫 (duel)
    SEARCH = "5429571366384842791"     # 🔎
    HEART = "5258179403652801593"      # ❤️
    BULB = "5258216851472654189"       # 💡
    MUSIC = "5258289810082111221"      # 🎵
    PC = "5258423306255604960"         # 💻


# ─── Helper: wrap text with premium emoji for messages ────────────────────────

def e(emoji_id: str, fallback: str = "") -> str:
    """Create a tg-emoji HTML tag for use in messages."""
    return f'<tg-emoji emoji-id="{emoji_id}">{fallback}</tg-emoji>'


# ─── Shortcut functions ──────────────────────────────────────────────────────

def btn(text: str, callback_data: str = None, url: str = None,
        icon: str = None) -> InlineKeyboardButton:
    """Create an InlineKeyboardButton with optional premium emoji icon."""
    kwargs = {"text": text}
    if callback_data:
        kwargs["callback_data"] = callback_data
    if url:
        kwargs["url"] = url
    if icon:
        kwargs["icon_custom_emoji_id"] = icon
    return InlineKeyboardButton(**kwargs)
