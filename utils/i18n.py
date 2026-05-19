"""
Internationalization (i18n) system.
Supports RU and EN based on user's language_code.
"""

TRANSLATIONS = {
    "ru": {
        # Welcome
        "welcome_title": "DiceRoom — Кости на TON & Stars",
        "welcome_no_premium": "Никакого 5-го уровня. Никакого Telegram Premium.\nЗдесь играют <b>все</b> — без ограничений и условий.",
        "welcome_desc": "Бросай кубик, выигрывай крипту — честно,\nпрозрачно и моментально.",
        "welcome_multipliers": "Множители: от x0 до x2",
        "welcome_jackpot": "Джекпот: три 🎲6 подряд = x7!",
        "welcome_deposit": "Депозит: TON и Telegram Stars",
        "welcome_play": "Жми <b>Играть</b> и испытай удачу",
        # Buttons
        "btn_play": "Играть",
        "btn_cabinet": "Кабинет",
        "btn_top": "Топ игроков",
        "btn_rules": "Правила",
        "btn_menu": "Меню",
        "btn_back": "Назад",
        "btn_repeat": "Повторить",
        "btn_custom_bet": "Своя ставка",
        "btn_deposit": "Пополнить",
        "btn_withdraw": "Вывести",
        "btn_daily": "Ежедневный бонус",
        "btn_referral": "Пригласить друга",
        "btn_achievements": "Достижения",
        "btn_duel": "Дуэль",
        "btn_duel_create": "Создать дуэль",
        "btn_duel_list": "Открытые дуэли",
        "btn_balance": "Баланс",
        "btn_stats": "Статистика",
        "btn_history": "История ставок",
        "btn_transactions": "Транзакции",
        "btn_ton_wallet": "Кошелёк TON",
        # Game
        "choose_bet": "Выберите ставку",
        "send_bet_cmd": "Нажмите кнопку или отправьте:",
        "win": "Выигрыш",
        "loss": "Не повезло.",
        "profit": "Профит",
        "streak": "Серия",
        "jackpot": "ДЖЕКПОТ! Серия из {n} шестёрок!",
        "balance": "Баланс",
        "insufficient_funds": "Недостаточно средств",
        "bet_limits_ton": "Ставка TON: {min} – {max}",
        "bet_limits_stars": "Ставка Stars: {min} – {max}",
        "rate_limited": "Подождите {sec} сек. между ставками.",
        "banned": "Ваш аккаунт заблокирован.",
        # Daily
        "daily_title": "Ежедневный бонус",
        "daily_claimed": "Вы уже забрали бонус сегодня!\nСледующий через: <b>{hours}ч {mins}мин</b>",
        "daily_reward": "Получено: <b>{amount} {currency}</b>",
        "daily_streak_msg": "Серия дней: <b>{days}</b> 🔥",
        "daily_streak_bonus": "Бонус за серию: +{bonus}!",
        # Referral
        "ref_title": "Реферальная программа",
        "ref_link": "Ваша ссылка:",
        "ref_stats": "Приглашено: <b>{count}</b> чел.",
        "ref_earned": "Заработано с рефералов: <b>{amount} TON</b>",
        "ref_welcome_bonus": "Вас пригласил друг! Бонус: +{amount} {currency}",
        "ref_referrer_bonus": "Ваш реферал {name} зарегистрировался! +{amount} {currency}",
        # Achievements
        "ach_title": "Достижения",
        "ach_unlocked": "Новое достижение!",
        "ach_none": "У вас пока нет достижений. Играйте больше!",
        # Duels
        "duel_title": "Дуэли (PvP)",
        "duel_create_title": "Создание дуэли",
        "duel_waiting": "Ожидание соперника...",
        "duel_no_open": "Сейчас нет открытых дуэлей.",
        "duel_accepted": "Дуэль принята!",
        "duel_win": "Вы победили в дуэли! +{amount} {currency}",
        "duel_lose": "Вы проиграли дуэль. -{amount} {currency}",
        "duel_draw": "Ничья! Ставки возвращены.",
        "duel_cancelled": "Дуэль отменена. Ставка возвращена.",
        "duel_own": "Нельзя играть против себя!",
        # TON
        "ton_wallet_title": "Кошелёк TON",
        "ton_wallet_set": "Ваш кошелёк: <code>{addr}</code>",
        "ton_wallet_not_set": "Кошелёк не привязан.\nОтправьте адрес TON-кошелька:",
        "ton_wallet_saved": "Кошелёк сохранён!",
        "ton_wallet_invalid": "Неверный адрес. Попробуйте снова.",
        "ton_withdraw_title": "Вывод TON",
        "ton_withdraw_min": "Минимум для вывода: {min} TON",
        "ton_withdraw_sent": "Заявка на вывод {amount} TON создана.\nОбработка до 24ч.",
        # Leaderboard
        "top_title": "Топ-10 игроков",
        "top_empty": "Пока нет игроков.",
        # Rules
        "rules_title": "Правила игры",
        "rules_desc": "Сделайте ставку → бросьте кубик → получите выигрыш!",
        # Cabinet
        "cabinet_title": "Личный кабинет",
        # Stats
        "stats_title": "Ваша статистика",
        "stats_total_bets": "Всего ставок",
        "stats_won": "Выиграно",
        "stats_lost": "Проиграно",
        "stats_net": "Чистая прибыль",
        "stats_empty": "Вы ещё не сделали ни одной ставки.",
        # Errors
        "error_generic": "Произошла ошибка. Попробуйте позже.",
        "unknown_cmd": "Неизвестная команда.\nНажмите /help для списка команд.",
    },
    "en": {
        "welcome_title": "DiceRoom — Dice on TON & Stars",
        "welcome_no_premium": "No Level 5 required. No Telegram Premium.\n<b>Everyone</b> can play — no restrictions.",
        "welcome_desc": "Roll the dice, win crypto — fair,\ntransparent and instant.",
        "welcome_multipliers": "Multipliers: x0 to x2",
        "welcome_jackpot": "Jackpot: three 🎲6 in a row = x7!",
        "welcome_deposit": "Deposit: TON and Telegram Stars",
        "welcome_play": "Press <b>Play</b> and test your luck",
        "btn_play": "Play",
        "btn_cabinet": "Cabinet",
        "btn_top": "Leaderboard",
        "btn_rules": "Rules",
        "btn_menu": "Menu",
        "btn_back": "Back",
        "btn_repeat": "Repeat",
        "btn_custom_bet": "Custom bet",
        "btn_deposit": "Deposit",
        "btn_withdraw": "Withdraw",
        "btn_daily": "Daily Bonus",
        "btn_referral": "Invite Friend",
        "btn_achievements": "Achievements",
        "btn_duel": "Duel",
        "btn_duel_create": "Create Duel",
        "btn_duel_list": "Open Duels",
        "btn_balance": "Balance",
        "btn_stats": "Statistics",
        "btn_history": "Bet History",
        "btn_transactions": "Transactions",
        "btn_ton_wallet": "TON Wallet",
        "choose_bet": "Choose your bet",
        "send_bet_cmd": "Tap a button or send:",
        "win": "Win",
        "loss": "Bad luck.",
        "profit": "Profit",
        "streak": "Streak",
        "jackpot": "JACKPOT! {n} sixes in a row!",
        "balance": "Balance",
        "insufficient_funds": "Insufficient funds",
        "bet_limits_ton": "TON bet: {min} – {max}",
        "bet_limits_stars": "Stars bet: {min} – {max}",
        "rate_limited": "Wait {sec} sec between bets.",
        "banned": "Your account is blocked.",
        "daily_title": "Daily Bonus",
        "daily_claimed": "Already claimed today!\nNext in: <b>{hours}h {mins}m</b>",
        "daily_reward": "Received: <b>{amount} {currency}</b>",
        "daily_streak_msg": "Day streak: <b>{days}</b> 🔥",
        "daily_streak_bonus": "Streak bonus: +{bonus}!",
        "ref_title": "Referral Program",
        "ref_link": "Your link:",
        "ref_stats": "Invited: <b>{count}</b> people",
        "ref_earned": "Earned from referrals: <b>{amount} TON</b>",
        "ref_welcome_bonus": "Invited by a friend! Bonus: +{amount} {currency}",
        "ref_referrer_bonus": "Your referral {name} joined! +{amount} {currency}",
        "ach_title": "Achievements",
        "ach_unlocked": "Achievement unlocked!",
        "ach_none": "No achievements yet. Play more!",
        "duel_title": "Duels (PvP)",
        "duel_create_title": "Create Duel",
        "duel_waiting": "Waiting for opponent...",
        "duel_no_open": "No open duels right now.",
        "duel_accepted": "Duel accepted!",
        "duel_win": "You won the duel! +{amount} {currency}",
        "duel_lose": "You lost the duel. -{amount} {currency}",
        "duel_draw": "Draw! Bets returned.",
        "duel_cancelled": "Duel cancelled. Bet returned.",
        "duel_own": "Can't duel yourself!",
        "ton_wallet_title": "TON Wallet",
        "ton_wallet_set": "Your wallet: <code>{addr}</code>",
        "ton_wallet_not_set": "No wallet linked.\nSend your TON wallet address:",
        "ton_wallet_saved": "Wallet saved!",
        "ton_wallet_invalid": "Invalid address. Try again.",
        "ton_withdraw_title": "TON Withdrawal",
        "ton_withdraw_min": "Minimum withdrawal: {min} TON",
        "ton_withdraw_sent": "Withdrawal of {amount} TON submitted.\nProcessing up to 24h.",
        "top_title": "Top 10 Players",
        "top_empty": "No players yet.",
        "rules_title": "Game Rules",
        "rules_desc": "Place a bet → roll the dice → get your payout!",
        "cabinet_title": "Personal Cabinet",
        "stats_title": "Your Statistics",
        "stats_total_bets": "Total bets",
        "stats_won": "Won",
        "stats_lost": "Lost",
        "stats_net": "Net profit",
        "stats_empty": "No bets yet.",
        "error_generic": "An error occurred. Try again later.",
        "unknown_cmd": "Unknown command.\nPress /help for available commands.",
    },
}

DEFAULT_LANG = "ru"


def t(key: str, lang: str = None, **kwargs) -> str:
    """Get translation by key. Falls back to RU if key missing."""
    lang = lang or DEFAULT_LANG
    if lang not in TRANSLATIONS:
        lang = DEFAULT_LANG

    text = TRANSLATIONS[lang].get(key) or TRANSLATIONS[DEFAULT_LANG].get(key, key)
    if kwargs:
        try:
            text = text.format(**kwargs)
        except (KeyError, IndexError):
            pass
    return text


def get_user_lang(user_obj) -> str:
    """Determine user language from Telegram user object or stored preference."""
    if hasattr(user_obj, 'language') and user_obj.get('language'):
        return user_obj['language']
    if hasattr(user_obj, 'language_code'):
        code = user_obj.language_code or "ru"
        return "en" if code.startswith("en") else "ru"
    return DEFAULT_LANG
