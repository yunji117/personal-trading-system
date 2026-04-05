from __future__ import annotations

from typing import Protocol

from ..schemas import (
    AccountBalanceResponse,
    OrderCreateRequest,
    OrderCreateResponse,
    OrderHistoryResponse,
    StockPriceResponse,
)


class StockService(Protocol):
    def get_price(self, symbol: str) -> StockPriceResponse:
        ...


class AccountService(Protocol):
    def get_balance(self) -> AccountBalanceResponse:
        ...


class OrderService(Protocol):
    def place_order(self, payload: OrderCreateRequest) -> OrderCreateResponse:
        ...

    def get_order_history(self) -> OrderHistoryResponse:
        ...
