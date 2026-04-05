from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class PriceResponse(BaseModel):
    symbol: str
    price: float
    currency: str = "USD"
    as_of: datetime


class StockPriceResponse(BaseModel):
    symbol: str
    price: int


class BalanceResponse(BaseModel):
    cash: float
    holdings: dict[str, int]
    total_asset_value: float
    currency: str = "USD"


class OrderRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=10)
    quantity: int = Field(gt=0)
    price: float | None = Field(default=None, gt=0)


class OrderResponse(BaseModel):
    order_id: str
    side: Literal["buy", "sell"]
    symbol: str
    quantity: int
    price: float
    status: Literal["filled", "rejected"]
    reason: str | None = None
    created_at: datetime
