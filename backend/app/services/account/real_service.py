from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from ...clients.kis_account_client import (
    KISAccountApiConfigError,
    KISAccountApiError,
    KoreaInvestmentAccountApiClient,
)
from ...schemas import AccountBalanceResponse, AccountHoldingResponse

BALANCE_CACHE_TTL_SECONDS = 20


class RealAccountService:
    def __init__(self, account_client: KoreaInvestmentAccountApiClient):
        self._account_client = account_client
        self._last_balance: Optional[AccountBalanceResponse] = None
        self._last_balance_at: Optional[datetime] = None

    def get_balance(self) -> AccountBalanceResponse:
        try:
            result = self._account_client.get_account_balance()
        except KISAccountApiConfigError as exc:
            raise ValueError(str(exc)) from exc
        except KISAccountApiError as exc:
            if self._is_rate_limit_error(str(exc)) and self._has_fresh_cached_balance():
                cached_balance = self._last_balance
                if cached_balance is not None:
                    return cached_balance
            raise RuntimeError(str(exc)) from exc

        holdings: list[AccountHoldingResponse] = []
        for item in result.holdings:
            holdings.append(
                AccountHoldingResponse(
                    symbol=item.symbol,
                    name=item.name,
                    quantity=item.quantity,
                    avg_price=item.avg_price,
                    current_price=item.current_price,
                    profit_loss=item.profit_loss,
                )
            )

        response = AccountBalanceResponse(
            total_asset=result.total_asset,
            cash=result.cash,
            profit_loss=result.profit_loss,
            holdings=holdings,
        )
        self._last_balance = response
        self._last_balance_at = datetime.now(tz=timezone.utc)
        return response

    def _has_fresh_cached_balance(self) -> bool:
        if self._last_balance is None or self._last_balance_at is None:
            return False

        now = datetime.now(tz=timezone.utc)
        return (now - self._last_balance_at) <= timedelta(seconds=BALANCE_CACHE_TTL_SECONDS)

    @staticmethod
    def _is_rate_limit_error(message: str) -> bool:
        lowered = message.lower()
        keywords = [
            "초당 거래건수",
            "rate limit",
            "too many requests",
            "호출량",
            "request limit",
        ]
        return any(keyword in lowered for keyword in keywords)
