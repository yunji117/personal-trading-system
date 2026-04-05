from dataclasses import dataclass
from typing import Any, Optional, Protocol


class AccessTokenProvider(Protocol):
    def get_authorization_header(self, force_refresh: bool = False) -> str:
        ...


@dataclass
class KoreaInvestmentApiClient:
    api_base_url: str
    app_key: str
    app_secret: str
    account_no: str
    token_provider: AccessTokenProvider

    def build_auth_headers(self, tr_id: Optional[str] = None, force_refresh: bool = False) -> dict[str, str]:
        headers = {
            "authorization": self.token_provider.get_authorization_header(force_refresh=force_refresh),
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "content-type": "application/json; charset=utf-8",
            "custtype": "P",
        }
        if tr_id:
            headers["tr_id"] = tr_id

        return headers

    def get_stock_price(self, symbol: str) -> dict[str, Any]:
        raise NotImplementedError(
            "KoreaInvestmentApiClient.get_stock_price is not implemented yet. "
            "Use build_auth_headers(...) and wire this method to the real Korea Investment API."
        )

    def get_account_balance(self) -> dict[str, Any]:
        raise NotImplementedError(
            "KoreaInvestmentApiClient.get_account_balance is not implemented yet. "
            "Use build_auth_headers(...) and wire this method to the real Korea Investment API."
        )

    def place_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError(
            "KoreaInvestmentApiClient.place_order is not implemented yet. "
            "Use build_auth_headers(...) and wire this method to the real Korea Investment API."
        )

    def get_order_history(self) -> list[dict[str, Any]]:
        raise NotImplementedError(
            "KoreaInvestmentApiClient.get_order_history is not implemented yet. "
            "Use build_auth_headers(...) and wire this method to the real Korea Investment API."
        )
