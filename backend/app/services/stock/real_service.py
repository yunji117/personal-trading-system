from ...clients.kis_stock_client import (
    KISStockApiError,
    KISStockApiInvalidSymbolError,
    KoreaInvestmentStockApiClient,
)
from ...schemas import StockPriceResponse


class RealStockService:
    def __init__(self, stock_client: KoreaInvestmentStockApiClient):
        self._stock_client = stock_client

    def get_price(self, symbol: str) -> StockPriceResponse:
        normalized_symbol = symbol.strip().upper()
        try:
            result = self._stock_client.get_current_price(normalized_symbol)
        except KISStockApiInvalidSymbolError as exc:
            raise ValueError(str(exc)) from exc
        except KISStockApiError as exc:
            raise RuntimeError(str(exc)) from exc

        return StockPriceResponse(
            symbol=result.symbol,
            price=result.price,
        )
