from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    DATABASE_URL: str
    SERVICE_TOKEN: str = ""
    SEC_CONTACT: str = "github.com/brb2004/jobbot"


@lru_cache
def get_settings() -> Settings:
    return Settings()
