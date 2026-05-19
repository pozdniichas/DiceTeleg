import sys
import signal
import time
from db.database import init_db
from utils.logger import get_logger

logger = get_logger(__name__)

# Import handlers and the bot instance
import bot  # noqa: E402 — registers all handlers
from bot.bot import bot as bot_instance, set_bot_commands


def graceful_shutdown(signum, frame):
    """Handle SIGINT/SIGTERM for clean shutdown."""
    logger.info("Shutdown signal received. Stopping bot...")
    bot_instance.stop_polling()
    sys.exit(0)


def main():
    signal.signal(signal.SIGINT, graceful_shutdown)
    signal.signal(signal.SIGTERM, graceful_shutdown)

    logger.info("Initializing database...")
    init_db()

    logger.info("Registering bot commands...")
    set_bot_commands()

    logger.info("Starting Emoji Stake bot in polling mode...")
    retry_delay = 5
    max_retry_delay = 60

    while True:
        try:
            bot_instance.polling(
                none_stop=True,
                timeout=60,
                long_polling_timeout=60,
                allowed_updates=["message", "callback_query", "pre_checkout_query"]
            )
        except KeyboardInterrupt:
            logger.info("Bot stopped by user.")
            break
        except Exception as e:
            logger.error(f"Bot polling error: {e}")
            time.sleep(retry_delay)
            retry_delay = min(retry_delay * 2, max_retry_delay)
        else:
            retry_delay = 5


if __name__ == "__main__":
    main()

