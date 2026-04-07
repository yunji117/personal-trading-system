from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import Callable, Optional

from ...schemas import OrderCreateRequest, OrderCreateResponse, OrderHistoryResponse
from ..interfaces import OrderService

logger = logging.getLogger(__name__)


class OrderRiskCheckError(ValueError):
    """Raised when order request is blocked by risk policy."""


@dataclass
class _OrderEvent:
    symbol: str
    created_at: datetime


class OrderRiskService:
    def __init__(
        self,
        *,
        max_order_amount: float,
        daily_max_orders: int,
        duplicate_order_block_seconds: int,
        emergency_stop: bool,
        now_provider: Optional[Callable[[], datetime]] = None,
    ) -> None:
        self._max_order_amount = max_order_amount
        self._daily_max_orders = daily_max_orders
        self._duplicate_order_block_seconds = duplicate_order_block_seconds
        self._emergency_stop = emergency_stop
        self._now_provider = now_provider or (lambda: datetime.now(tz=timezone.utc))

        self._events: list[_OrderEvent] = []
        self._last_order_by_symbol: dict[str, datetime] = {}
        self._lock = Lock()

    def validate_order(self, payload: OrderCreateRequest) -> None:
        symbol = payload.symbol.strip().upper()
        order_type = payload.order_type.strip().upper()
        quantity = payload.quantity
        price = payload.price

        self._validate_input(symbol=symbol, order_type=order_type, quantity=quantity, price=price)
        self._check_emergency_stop(symbol=symbol, order_type=order_type)
        self._check_max_order_amount(symbol=symbol, quantity=quantity, price=price)

        now = self._now_provider()
        with self._lock:
            self._prune_old_events(now)
            self._check_daily_limit(symbol=symbol, now=now)
            self._check_duplicate_cooldown(symbol=symbol, now=now)

    def record_successful_order(self, payload: OrderCreateRequest) -> None:
        symbol = payload.symbol.strip().upper()
        now = self._now_provider()

        with self._lock:
            self._prune_old_events(now)
            self._events.append(_OrderEvent(symbol=symbol, created_at=now))
            self._last_order_by_symbol[symbol] = now
            logger.info("Risk event recorded: symbol=%s daily_count=%s", symbol, self._count_todays_orders(now))

    def _count_todays_orders(self, now: datetime) -> int:
        today = now.date()
        return sum(1 for event in self._events if event.created_at.date() == today)

    def _check_emergency_stop(self, *, symbol: str, order_type: str) -> None:
        if not self._emergency_stop:
            return

        logger.warning("Order blocked by emergency stop: symbol=%s order_type=%s", symbol, order_type)
        raise OrderRiskCheckError("Order blocked: emergency stop is enabled.")

    def _check_max_order_amount(self, *, symbol: str, quantity: int, price: float) -> None:
        order_amount = price * quantity
        if order_amount <= self._max_order_amount:
            return

        logger.warning(
            "Order blocked by max amount: symbol=%s amount=%.0f limit=%.0f",
            symbol,
            order_amount,
            self._max_order_amount,
        )
        raise OrderRiskCheckError(
            "Order blocked: maximum order amount exceeded. "
            f"limit={self._max_order_amount:.0f}, requested={order_amount:.0f}"
        )

    def _check_daily_limit(self, *, symbol: str, now: datetime) -> None:
        todays_order_count = self._count_todays_orders(now)
        if todays_order_count < self._daily_max_orders:
            return

        logger.warning(
            "Order blocked by daily limit: symbol=%s current=%s limit=%s",
            symbol,
            todays_order_count,
            self._daily_max_orders,
        )
        raise OrderRiskCheckError(
            "Order blocked: daily order limit reached. "
            f"limit={self._daily_max_orders}, current={todays_order_count}"
        )

    def _check_duplicate_cooldown(self, *, symbol: str, now: datetime) -> None:
        if self._duplicate_order_block_seconds <= 0:
            return

        last_order_at = self._last_order_by_symbol.get(symbol)
        if last_order_at is None:
            return

        elapsed_seconds = (now - last_order_at).total_seconds()
        if elapsed_seconds >= self._duplicate_order_block_seconds:
            return

        remaining_seconds = self._duplicate_order_block_seconds - int(elapsed_seconds)
        logger.warning(
            "Order blocked by duplicate cooldown: symbol=%s cooldown_seconds=%s",
            symbol,
            self._duplicate_order_block_seconds,
        )
        raise OrderRiskCheckError(
            "Order blocked: duplicate order detected for symbol "
            f"'{symbol}'. Retry after {max(1, remaining_seconds)} seconds."
        )

    def _prune_old_events(self, now: datetime) -> None:
        # Keep only recent events (last 2 days) to bound memory.
        min_timestamp = now - timedelta(days=2)
        self._events = [event for event in self._events if event.created_at >= min_timestamp]

        symbol_expiry = now - timedelta(seconds=max(self._duplicate_order_block_seconds, 1))
        self._last_order_by_symbol = {
            symbol: ts for symbol, ts in self._last_order_by_symbol.items() if ts >= symbol_expiry
        }

    @staticmethod
    def _validate_input(symbol: str, order_type: str, quantity: int, price: float) -> None:
        if order_type not in {"BUY", "SELL"}:
            raise OrderRiskCheckError("Order blocked: order_type must be BUY or SELL.")
        if quantity <= 0:
            raise OrderRiskCheckError("Order blocked: quantity must be greater than 0.")
        if price <= 0:
            raise OrderRiskCheckError("Order blocked: price must be greater than 0.")
        if not symbol:
            raise OrderRiskCheckError("Order blocked: symbol is required.")


class RiskCheckedOrderService:
    """
    Decorator service:
    - Run risk checks before order execution.
    - Record successful orders for risk counters/cooldown checks.
    """

    def __init__(self, *, order_service: OrderService, risk_service: OrderRiskService) -> None:
        self._order_service = order_service
        self._risk_service = risk_service

    def place_order(self, payload: OrderCreateRequest) -> OrderCreateResponse:
        self._risk_service.validate_order(payload)
        response = self._order_service.place_order(payload)
        self._risk_service.record_successful_order(payload)
        return response

    def get_order_history(self) -> OrderHistoryResponse:
        return self._order_service.get_order_history()
