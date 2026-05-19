# Import handlers to register them with the bot instance
# Order matters: specific handlers first, fallback last
from . import commands
from . import cabinet
from . import payments
from . import admin
from . import daily
from . import referral
from . import achievements
from . import duels
from . import ton_connect
from . import fallback
