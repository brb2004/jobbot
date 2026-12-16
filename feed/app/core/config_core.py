from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    DATABASE_URL: str
    SOURCE_DATABASE_URL: str
    CONTACTS_URL: str = ""
    CONTACTS_TOKEN: str = ""
    FRESH_DAYS: int = 180
    NEW_DAYS: int = 7
    BRAVE_API_KEY: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
