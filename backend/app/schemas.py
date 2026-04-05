from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class PriceResponse(BaseModel):
    symbol: str
    price: float
    currency: str = "USD"
    as_of: datetime


class StockPriceResponse(BaseModel):
    symbol: str
    price: int


class AccountHoldingResponse(BaseModel):
    symbol: str
    name: str
    quantity: int
    avg_price: float
    current_price: float
    profit_loss: float


class AccountBalanceResponse(BaseModel):
    total_asset: float
    cash: float
    profit_loss: float
    holdings: list[AccountHoldingResponse]


class BalanceResponse(BaseModel):
    cash: float
    holdings: dict[str, int]
    total_asset_value: float
    currency: str = "USD"


class OrderRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=10)
    quantity: int = Field(gt=0)
    price: Optional[float] = Field(default=None, gt=0)


class OrderResponse(BaseModel):
    order_id: str
    side: Literal["buy", "sell"]
    symbol: str
    quantity: int
    price: float
    status: Literal["filled", "rejected"]
    reason: Optional[str] = None
    created_at: datetime


class OrderHistoryItemResponse(BaseModel):
    order_id: str
    symbol: str
    order_type: Literal["BUY", "SELL"]
    quantity: int
    price: float
    status: Literal["SUCCESS", "FAILED"]
    message: str
    created_at: datetime


class OrderHistoryResponse(BaseModel):
    orders: list[OrderHistoryItemResponse]
