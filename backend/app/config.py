from functools import lru_cache
from typing import Optional

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Personal Trading API"
    app_env: str = "development"
    cors_origins: str = "http://localhost:3000"
    use_mock: bool = True
    risk_max_order_amount: float = Field(
        default=1_000_000,
        validation_alias=AliasChoices("RISK_MAX_ORDER_AMOUNT", "MAX_ORDER_AMOUNT"),
    )
    risk_daily_max_orders: int = Field(
        default=10,
        validation_alias=AliasChoices("RISK_DAILY_MAX_ORDERS", "MAX_DAILY_ORDERS"),
    )
    risk_duplicate_order_block_seconds: int = Field(
        default=30,
        validation_alias=AliasChoices("RISK_DUPLICATE_ORDER_BLOCK_SECONDS", "DUPLICATE_ORDER_BLOCK_SECONDS"),
    )
    risk_emergency_stop: bool = Field(
        default=False,
        validation_alias=AliasChoices("RISK_EMERGENCY_STOP", "ORDER_EMERGENCY_STOP"),
    )
    kis_api_base_url: str = Field(
        default="https://openapi.koreainvestment.com:9443",
        validation_alias=AliasChoices("KIS_API_BASE_URL", "API_BASE_URL"),
    )
    kis_app_key: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("KIS_APP_KEY", "APP_KEY"),
    )
    kis_app_secret: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("KIS_APP_SECRET", "APP_SECRET"),
    )
    kis_account_no: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("KIS_ACCOUNT_NO", "ACCOUNT_NO"),
    )
    database_url: str = "postgresql://postgres:postgres@localhost:5432/personal_trading"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @model_validator(mode="after")
    def validate_real_mode_required_fields(self) -> "Settings":
        if self.risk_max_order_amount <= 0:
            raise ValueError("RISK_MAX_ORDER_AMOUNT must be greater than 0.")
        if self.risk_daily_max_orders <= 0:
            raise ValueError("RISK_DAILY_MAX_ORDERS must be greater than 0.")
        if self.risk_duplicate_order_block_seconds < 0:
            raise ValueError("RISK_DUPLICATE_ORDER_BLOCK_SECONDS must be 0 or greater.")

        if self.use_mock:
            return self

        missing_fields: list[str] = []
        if not self.kis_app_key:
            missing_fields.append("KIS_APP_KEY")
        if not self.kis_app_secret:
            missing_fields.append("KIS_APP_SECRET")
        if not self.kis_account_no:
            missing_fields.append("KIS_ACCOUNT_NO")
        if not self.kis_api_base_url:
            missing_fields.append("KIS_API_BASE_URL")

        if missing_fields:
            missing = ", ".join(missing_fields)
            raise ValueError(f"USE_MOCK=false requires the following env values: {missing}")

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
