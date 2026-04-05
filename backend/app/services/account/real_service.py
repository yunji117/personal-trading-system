from ...clients.kis_account_client import (
    KISAccountApiConfigError,
    KISAccountApiError,
    KoreaInvestmentAccountApiClient,
)
from ...schemas import AccountBalanceResponse, AccountHoldingResponse


class RealAccountService:
    def __init__(self, account_client: KoreaInvestmentAccountApiClient):
        self._account_client = account_client

    def get_balance(self) -> AccountBalanceResponse:
        try:
            result = self._account_client.get_account_balance()
        except KISAccountApiConfigError as exc:
            raise ValueError(str(exc)) from exc
        except KISAccountApiError as exc:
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

        return AccountBalanceResponse(
            total_asset=result.total_asset,
            cash=result.cash,
            profit_loss=result.profit_loss,
            holdings=holdings,
        )
