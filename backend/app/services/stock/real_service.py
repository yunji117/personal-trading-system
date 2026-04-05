from ...clients.kis_client import KoreaInvestmentApiClient
from ...schemas import StockPriceResponse


class RealStockService:
    def __init__(self, client: KoreaInvestmentApiClient):
        self._client = client

    def get_price(self, symbol: str) -> StockPriceResponse:
        normalized_symbol = symbol.strip().upper()
        raw = self._client.get_stock_price(normalized_symbol)

        return StockPriceResponse(
            symbol=str(raw.get("symbol", normalized_symbol)),
            price=int(raw.get("price", 0)),
        )
