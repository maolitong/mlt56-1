from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    APP_NAME: str = "城市环卫清运调度与称重计费系统"
    API_V1_PREFIX: str = "/api/v1"
    DATABASE_URL: str = "sqlite:///./sanitation.db"
    DEBUG: bool = True

    WEIGHING_IDEMPOTENCY_TTL_HOURS: int = 24
    VEHICLE_LOAD_WARNING_RATIO: float = 0.9
    MAX_DRIVER_DAILY_HOURS: float = 10.0

    CARBON_EMISSION_FACTOR: float = 0.85

    class Config:
        env_file = ".env"


settings = Settings()
