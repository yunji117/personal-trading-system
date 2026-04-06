from __future__ import annotations

from typing import Protocol

from ..schemas import (
    AccountBalanceResponse,
    OrderCreateRequest,
    OrderCreateResponse,
    OrderHistoryResponse,
    StockPriceResponse,
    StockRankingResponse,
)


class StockService(Protocol):
    def get_price(self, symbol: str) -> StockPriceResponse:
        ...

    def get_realtime_ranking(self, market: str) -> StockRankingResponse:
        ...


class AccountService(Protocol):
    def get_balance(self) -> AccountBalanceResponse:
        ...


class OrderService(Protocol):
    def place_order(self, payload: OrderCreateRequest) -> OrderCreateResponse:
        ...

    def get_order_history(self) -> OrderHistoryResponse:
        ...
