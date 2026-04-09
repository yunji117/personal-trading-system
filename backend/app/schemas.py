from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

class StockPriceResponse(BaseModel):
    symbol: str
    price: int
    previous_close: Optional[float] = None
    change: Optional[float] = None
    change_rate: Optional[float] = None
    currency: Optional[StockCurrencyCode] = None


StockMarketCode = Literal["KR", "US", "HK"]
StockCurrencyCode = Literal["KRW", "USD", "HKD"]


class StockRankingItemResponse(BaseModel):
    rank: int = Field(ge=1)
    symbol: str
    name: str
    price: float = Field(gt=0)
    change_rate: float
    volume: int = Field(ge=0)
    turnover: float = Field(ge=0)
    currency: StockCurrencyCode


class StockRankingResponse(BaseModel):
    market: StockMarketCode
    updated_at: datetime
    items: list[StockRankingItemResponse]


StockPriceSortOrder = Literal["LOW", "HIGH"]
StockUniverseSortOrder = Literal["NONE", "LOW", "HIGH"]


class StockPriceTopItemResponse(BaseModel):
    rank: int = Field(ge=1)
    symbol: str
    name: str
    price: float = Field(gt=0)
    currency: StockCurrencyCode


class StockPriceTopResponse(BaseModel):
    market: StockMarketCode
    sort: StockPriceSortOrder
    updated_at: datetime
    items: list[StockPriceTopItemResponse]


class StockUniverseItemResponse(BaseModel):
    symbol: str
    name: str
    price: Optional[float] = None
    currency: Optional[StockCurrencyCode] = None


class StockUniverseResponse(BaseModel):
    market: StockMarketCode
    sort: StockUniverseSortOrder
    query: str
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total: int = Field(ge=0)
    items: list[StockUniverseItemResponse]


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

class OrderCreateRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=10)
    order_type: Literal["BUY", "SELL"]
    quantity: int = Field(gt=0)
    price: float = Field(gt=0)


class OrderCreateResponse(BaseModel):
    order_id: str
    symbol: str
    order_type: Literal["BUY", "SELL"]
    quantity: int
    price: float
    status: Literal["SUCCESS", "FAILED"]
    message: str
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
