import telebot
from telebot.types import BotCommand
from config import BOT_TOKEN
from utils.logger import get_logger

logger = get_logger(__name__)

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is not set in .env file!")

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML", num_threads=4)


# Global exception handler for unhandled errors in handlers
class ExceptionHandler(telebot.ExceptionHandler):
    def handle(self, exception):
        logger.error(f"Unhandled exception: {exception}", exc_info=True)
        return True


bot.exception_handler = ExceptionHandler()


def safe_edit(call, text: str, markup=None):
    """Edit message text or handle photo messages gracefully.
    Photo messages can't be edited to text — delete and send new instead."""
    chat_id = call.message.chat.id
    msg_id = call.message.message_id
    try:
        if call.message.photo:
            try:
                bot.delete_message(chat_id, msg_id)
            except:
                pass
            bot.send_message(chat_id, text, reply_markup=markup)
        else:
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=markup)
    except Exception:
        try:
            bot.send_message(chat_id, text, reply_markup=markup)
        except:
            pass


def set_bot_commands():
    """Set bot menu commands visible in Telegram UI."""
    commands = [
        BotCommand("start", "Начать игру"),
        BotCommand("bet", "Сделать ставку"),
        BotCommand("cabinet", "Личный кабинет"),
        BotCommand("top", "Рейтинг игроков"),
        BotCommand("help", "Правила и помощь"),
    ]
    try:
        bot.set_my_commands(commands)
        logger.info("Bot commands registered.")
    except Exception as e:
        logger.warning(f"Failed to set bot commands: {e}")
