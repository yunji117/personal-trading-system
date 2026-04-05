from ...clients.kis_client import KoreaInvestmentApiClient
from ...schemas import AccountBalanceResponse, AccountHoldingResponse


class RealAccountService:
    def __init__(self, client: KoreaInvestmentApiClient):
        self._client = client

    def get_balance(self) -> AccountBalanceResponse:
        raw = self._client.get_account_balance()

        holdings: list[AccountHoldingResponse] = []
        for item in raw.get("holdings", []):
            holdings.append(
                AccountHoldingResponse(
                    symbol=str(item.get("symbol", "")),
                    name=str(item.get("name", "")),
                    quantity=int(item.get("quantity", 0)),
                    avg_price=float(item.get("avg_price", 0)),
                    current_price=float(item.get("current_price", 0)),
                    profit_loss=float(item.get("profit_loss", 0)),
                )
            )

        return AccountBalanceResponse(
            total_asset=float(raw.get("total_asset", 0)),
            cash=float(raw.get("cash", 0)),
            profit_loss=float(raw.get("profit_loss", 0)),
            holdings=holdings,
        )
