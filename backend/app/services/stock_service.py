MOCK_STOCK_PRICES: dict[str, int] = {
    "005930": 72000,  # Samsung Electronics
    "AAPL": 180,      # Apple
    "TSLA": 250,      # Tesla
}


def get_mock_stock_price(symbol: str) -> int:
    normalized_symbol = symbol.strip().upper()
    price = MOCK_STOCK_PRICES.get(normalized_symbol)
    if price is None:
        raise ValueError(f"Symbol '{symbol}' is not supported.")

    return price
