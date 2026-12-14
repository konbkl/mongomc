from os import getenv
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


def get_env_int(name: str, default: Optional[int] = None) -> Optional[int]:
    value = getenv(name)
    if value is None:
        return default
    try:
        return int(value.strip())
    except (TypeError, ValueError):
        return default


def get_env_str(name: str, fallback_name: Optional[str] = None) -> Optional[str]:
    value = getenv(name)
    if (not value or not value.strip()) and fallback_name:
        value = getenv(fallback_name)
    return value.strip() if value and value.strip() else None


API_ID: Optional[int] = get_env_int("API_ID")
API_HASH: Optional[str] = get_env_str("API_HASH")
TOKEN: Optional[str] = get_env_str("TOKEN", "BOT_TOKEN")
OWNER_ID: int = get_env_int("OWNER_ID", 5938660179)


def validate_config() -> None:
    missing = []
    if not API_ID:
        missing.append("API_ID")
    if not API_HASH:
        missing.append("API_HASH")
    if not TOKEN:
        missing.append("TOKEN (or BOT_TOKEN)")
    if missing:
        raise RuntimeError(
            f"Missing required environment variable(s): {', '.join(missing)}. "
            "Set them in Railway Variables or in a .env file."
        )
