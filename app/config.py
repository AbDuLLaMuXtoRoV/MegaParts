from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://megaparts:megaparts@localhost:5432/megaparts"
    api_prefix: str = "/api/v1"
    pilot_mode: bool = False
    search_debug: bool = False
    offer_fresh_hours: float = 2
    offer_recent_hours: float = 24
    # Price lists go grey ("may be outdated") after a week and disappear after two.
    offer_outdated_days: float = 7
    offer_hidden_days: float = 14
    preferred_supplier_ids: str = ""
    # Admin pages and /api/admin stay locked until ADMIN_PASSWORD is set.
    admin_username: str = "irizon"
    admin_password: str = ""
    session_secret: str = ""
    admin_session_hours: float = 12
    # Set true when served over HTTPS so the session cookie is never sent in clear text.
    secure_cookies: bool = False
    # VIN layer 3, the paid provider (17vin.com). Off until the user and password are set.
    vin17_user: str = ""
    vin17_password: str = ""
    vin17_url: str = "https://api.17vin.com:8443"
    # US dollars per new VIN under the contract; only for the cost shown to staff.
    vin17_price: float = 0.18
    # Paid lookups allowed per day: for the whole site, and per visitor.
    vin17_daily_limit: int = 100
    vin17_visitor_daily_limit: int = 3
    # Delivery (app/delivery_providers.py): "mock" until Noor's API documentation and keys
    # arrive, then "noor". The keys stay on the server; the site never sends them to browsers.
    delivery_provider: str = "mock"
    noor_api_base_url: str = ""
    noor_api_key: str = ""
    noor_api_secret: str = ""
    noor_webhook_secret: str = ""
    # The mock provider's webhook secret, for testing the webhook path end to end.
    mock_webhook_secret: str = "mock-webhook-secret"
    # Log in with Telegram (app/telegram_login.py): the bot made in @BotFather. Without the
    # token the Telegram button is hidden. The token stays on the server.
    telegram_bot_token: str = ""
    telegram_bot_username: str = ""  # without the @
    # The server listens to the bot itself (long polling); off in tests.
    telegram_polling: bool = True
    # The site's https address, for the bot's buttons that open the Telegram app (/tg).
    # Empty on Render, which gives its own; start-demo.ps1 sets the tunnel's link.
    public_url: str = ""
    # Sign in with an SMS code (app/sms.py, app/sms_login.py): "" off, "log" test mode
    # (codes shown to staff, nothing sent), "eskiz" real SMS. With real SMS, passwords are off.
    sms_provider: str = ""
    eskiz_email: str = ""
    eskiz_password: str = ""
    eskiz_from: str = "4546"
    eskiz_url: str = "https://notify.eskiz.uz"
    # Exactly the template text Eskiz approved; {code} is the six digits.
    sms_code_text: str = "MegaParts: kirish kodi {code}. Kodni hech kimga bermang."
    # Every SMS costs money: at most this many codes a day for the whole site.
    sms_daily_limit: int = 300

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("database_url")
    @classmethod
    def name_the_driver(cls, value: str) -> str:
        """Hosts such as Neon hand out postgresql:// URLs; SQLAlchemy needs psycopg named."""
        for scheme in ("postgres://", "postgresql://"):
            if value.startswith(scheme):
                return "postgresql+psycopg://" + value.removeprefix(scheme)
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
