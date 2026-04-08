from __future__ import annotations

from typing import Protocol

from ..schemas import (
    AccountBalanceResponse,
    OrderCreateRequest,
    OrderCreateResponse,
    OrderHistoryResponse,
    StockPriceResponse,
    StockPriceTopResponse,
    StockRankingResponse,
    StockUniverseResponse,
)


class StockService(Protocol):
    def get_price(self, symbol: str) -> StockPriceResponse:
        ...

    def get_realtime_ranking(self, market: str) -> StockRankingResponse:
        ...

    def get_price_top(self, market: str, sort: str, limit: int) -> StockPriceTopResponse:
        ...

    def get_universe(
        self,
        market: str,
        sort: str,
        query: str,
        page: int,
        page_size: int,
        include_live_prices: bool = False,
    ) -> StockUniverseResponse:
        ...


class AccountService(Protocol):
    def get_balance(self) -> AccountBalanceResponse:
        ...


class OrderService(Protocol):
    def place_order(self, payload: OrderCreateRequest) -> OrderCreateResponse:
        ...

    def get_order_history(self) -> OrderHistoryResponse:
        ...
