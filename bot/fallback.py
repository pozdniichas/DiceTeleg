from bot.bot import bot


@bot.message_handler(func=lambda message: True, content_types=['text'])
def fallback_handler(message):
    """Handle any unrecognized text messages."""
    if message.text and message.text.startswith('/'):
        bot.reply_to(
            message,
            "❓ Неизвестная команда.\n"
            "Нажмите /help для списка доступных команд."
        )
    else:
        bot.reply_to(
            message,
            "🎲 Чтобы начать, нажмите /start\n"
            "Чтобы сделать ставку: /bet &lt;сумма&gt; [TON/STARS]"
        )
