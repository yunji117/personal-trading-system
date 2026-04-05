from ...schemas import StockPriceResponse

MOCK_STOCK_PRICES: dict[str, int] = {
    "005930": 72000,  # Samsung Electronics
    "AAPL": 180,      # Apple
    "TSLA": 250,      # Tesla
}


class MockStockService:
    def get_price(self, symbol: str) -> StockPriceResponse:
        normalized_symbol = symbol.strip().upper()
        price = MOCK_STOCK_PRICES.get(normalized_symbol)
        if price is None:
            raise ValueError(f"Symbol '{symbol}' not found in mock data.")

        return StockPriceResponse(symbol=normalized_symbol, price=price)
