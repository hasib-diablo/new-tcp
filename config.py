# DIABLO TCP configuration
# Bot account credentials are read from bot.txt (never commit that file).
import os
from pathlib import Path

def _read_bot_credentials():
    path = Path(os.environ.get("BOT_CREDENTIALS_FILE", "bot.txt"))
    values = {}
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip().lower()] = value.strip()
    return values.get("bot_uid", os.environ.get("BOT_UID", "")), values.get("bot_password", os.environ.get("BOT_PASSWORD", ""))

UID, PW = _read_bot_credentials()
REGION_PREF = os.environ.get("REGION_PREF", "BD")
ADMIN_UID = os.environ.get("ADMIN_UID", "YOUR_ADMIN_UID")
