from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    vapi_api_key: str = ""
    google_calendar_id: str = ""
    google_service_account_file: str = "credentials/service_account.json"
    server_url: str = "http://localhost:8000"

    model_config = {"env_file": ".env"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
