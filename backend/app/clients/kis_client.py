from dataclasses import dataclass
from typing import Any


@dataclass
class KoreaInvestmentApiClient:
    api_base_url: str
    app_key: str
    app_secret: str
    account_no: str

    def get_stock_price(self, symbol: str) -> dict[str, Any]:
        raise NotImplementedError(
            "KoreaInvestmentApiClient.get_stock_price is not implemented yet. "
            "Wire this method to the real Korea Investment API."
        )

    def get_account_balance(self) -> dict[str, Any]:
        raise NotImplementedError(
            "KoreaInvestmentApiClient.get_account_balance is not implemented yet. "
            "Wire this method to the real Korea Investment API."
        )

    def place_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError(
            "KoreaInvestmentApiClient.place_order is not implemented yet. "
            "Wire this method to the real Korea Investment API."
        )

    def get_order_history(self) -> list[dict[str, Any]]:
        raise NotImplementedError(
            "KoreaInvestmentApiClient.get_order_history is not implemented yet. "
            "Wire this method to the real Korea Investment API."
        )
