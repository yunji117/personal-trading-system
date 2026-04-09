from datetime import datetime, timezone
from typing import Any, Optional, cast

from ...schemas import (
    StockMarketCode,
    StockPriceResponse,
    StockPriceSortOrder,
    StockPriceTopItemResponse,
    StockPriceTopResponse,
    StockRankingItemResponse,
    StockRankingResponse,
    StockUniverseItemResponse,
    StockUniverseResponse,
)

MOCK_STOCK_PRICES: dict[str, int] = {
    "005930": 72000,  # Samsung Electronics
    "AAPL": 180,      # Apple
    "TSLA": 250,      # Tesla
}

MOCK_MARKET_RANKINGS: dict[StockMarketCode, list[dict[str, Any]]] = {
    "KR": [
        {"symbol": "005930", "name": "삼성전자", "price": 72800, "change_rate": 1.42, "volume": 2_750_000, "turnover": 200_200_000_000, "currency": "KRW"},
        {"symbol": "000660", "name": "SK하이닉스", "price": 216500, "change_rate": 2.11, "volume": 1_640_000, "turnover": 355_060_000_000, "currency": "KRW"},
        {"symbol": "373220", "name": "LG에너지솔루션", "price": 384000, "change_rate": -0.84, "volume": 420_000, "turnover": 161_280_000_000, "currency": "KRW"},
        {"symbol": "005380", "name": "현대차", "price": 258000, "change_rate": 0.92, "volume": 630_000, "turnover": 162_540_000_000, "currency": "KRW"},
        {"symbol": "035420", "name": "NAVER", "price": 199000, "change_rate": -1.27, "volume": 710_000, "turnover": 141_290_000_000, "currency": "KRW"},
        {"symbol": "012450", "name": "한화에어로스페이스", "price": 241000, "change_rate": 3.25, "volume": 490_000, "turnover": 118_090_000_000, "currency": "KRW"},
        {"symbol": "034020", "name": "두산에너빌리티", "price": 21450, "change_rate": -2.06, "volume": 3_980_000, "turnover": 85_371_000_000, "currency": "KRW"},
        {"symbol": "068270", "name": "셀트리온", "price": 183200, "change_rate": -0.33, "volume": 390_000, "turnover": 71_448_000_000, "currency": "KRW"},
        {"symbol": "005490", "name": "POSCO홀딩스", "price": 342000, "change_rate": 0.44, "volume": 180_000, "turnover": 61_560_000_000, "currency": "KRW"},
        {"symbol": "035720", "name": "카카오", "price": 49200, "change_rate": -1.83, "volume": 1_220_000, "turnover": 60_024_000_000, "currency": "KRW"},
    ],
    "US": [
        {"symbol": "NVDA", "name": "NVIDIA", "price": 122.35, "change_rate": 2.74, "volume": 39_800_000, "turnover": 4_869_530_000, "currency": "USD"},
        {"symbol": "TSLA", "name": "Tesla", "price": 250.15, "change_rate": -1.36, "volume": 27_300_000, "turnover": 6_829_095_000, "currency": "USD"},
        {"symbol": "AAPL", "name": "Apple", "price": 189.82, "change_rate": 0.61, "volume": 20_400_000, "turnover": 3_872_328_000, "currency": "USD"},
        {"symbol": "MSFT", "name": "Microsoft", "price": 421.72, "change_rate": 0.83, "volume": 12_700_000, "turnover": 5_355_844_000, "currency": "USD"},
        {"symbol": "AMD", "name": "AMD", "price": 168.05, "change_rate": 3.12, "volume": 18_600_000, "turnover": 3_125_730_000, "currency": "USD"},
        {"symbol": "AMZN", "name": "Amazon", "price": 201.44, "change_rate": 0.24, "volume": 14_900_000, "turnover": 3_001_456_000, "currency": "USD"},
        {"symbol": "META", "name": "Meta", "price": 511.33, "change_rate": -0.48, "volume": 9_800_000, "turnover": 5_011_034_000, "currency": "USD"},
        {"symbol": "PLTR", "name": "Palantir", "price": 32.41, "change_rate": 4.08, "volume": 44_200_000, "turnover": 1_432_522_000, "currency": "USD"},
        {"symbol": "SOFI", "name": "SoFi", "price": 9.74, "change_rate": 1.85, "volume": 25_600_000, "turnover": 249_344_000, "currency": "USD"},
        {"symbol": "SMCI", "name": "Super Micro", "price": 904.26, "change_rate": -2.12, "volume": 3_100_000, "turnover": 2_803_206_000, "currency": "USD"},
    ],
    "HK": [
        {"symbol": "0700", "name": "텐센트", "price": 489.2, "change_rate": -1.49, "volume": 11_800_000, "turnover": 5_772_560_000, "currency": "HKD"},
        {"symbol": "9988", "name": "알리바바", "price": 118.5, "change_rate": -3.42, "volume": 23_500_000, "turnover": 2_784_750_000, "currency": "HKD"},
        {"symbol": "1211", "name": "비야디", "price": 238.2, "change_rate": -0.76, "volume": 9_600_000, "turnover": 2_286_720_000, "currency": "HKD"},
        {"symbol": "3690", "name": "메이투안", "price": 128.4, "change_rate": -2.31, "volume": 15_200_000, "turnover": 1_951_680_000, "currency": "HKD"},
        {"symbol": "1810", "name": "샤오미", "price": 23.82, "change_rate": 8.37, "volume": 78_900_000, "turnover": 1_879_398_000, "currency": "HKD"},
        {"symbol": "0388", "name": "홍콩거래소", "price": 310.0, "change_rate": 0.94, "volume": 4_100_000, "turnover": 1_271_000_000, "currency": "HKD"},
        {"symbol": "0939", "name": "건설은행", "price": 5.82, "change_rate": 0.69, "volume": 104_000_000, "turnover": 605_280_000, "currency": "HKD"},
        {"symbol": "1299", "name": "AIA", "price": 67.7, "change_rate": -0.52, "volume": 8_500_000, "turnover": 575_450_000, "currency": "HKD"},
        {"symbol": "2318", "name": "핑안보험", "price": 47.1, "change_rate": 1.21, "volume": 10_100_000, "turnover": 475_710_000, "currency": "HKD"},
        {"symbol": "9618", "name": "JD.com", "price": 111.8, "change_rate": -1.95, "volume": 4_200_000, "turnover": 469_560_000, "currency": "HKD"},
    ],
}


def normalize_market_code(market: str) -> StockMarketCode:
    normalized_market = market.strip().upper()
    if normalized_market not in MOCK_MARKET_RANKINGS:
        raise ValueError("market must be one of KR, US, HK.")

    return cast(StockMarketCode, normalized_market)


def _build_ranking_item(raw_item: dict[str, Any], index: int, now: datetime) -> StockRankingItemResponse:
    pulse = ((now.minute + now.second + index * 3) % 13) - 6
    base_price = float(raw_item["price"])
    dynamic_price = base_price * (1 + pulse * 0.0012)
    currency = str(raw_item["currency"]).upper()

    if currency == "KRW":
        normalized_price = float(max(1, round(dynamic_price)))
    else:
        normalized_price = round(max(0.01, dynamic_price), 2)

    return StockRankingItemResponse(
        rank=1,
        symbol=str(raw_item["symbol"]).upper(),
        name=str(raw_item["name"]),
        price=normalized_price,
        change_rate=round(float(raw_item["change_rate"]) + pulse * 0.09, 2),
        volume=int(max(0, int(raw_item["volume"]) + pulse * 2200)),
        turnover=round(max(0, float(raw_item["turnover"]) * (1 + pulse * 0.018)), 2),
        currency=currency,
    )


class MockStockService:
    def get_price(self, symbol: str) -> StockPriceResponse:
        normalized_symbol = symbol.strip().upper()
        price = MOCK_STOCK_PRICES.get(normalized_symbol)
        if price is None:
            raise ValueError(f"Symbol '{symbol}' not found in mock data.")

        matched_item: Optional[dict[str, Any]] = None
        for market_items in MOCK_MARKET_RANKINGS.values():
            for item in market_items:
                if str(item["symbol"]).strip().upper() == normalized_symbol:
                    matched_item = item
                    break
            if matched_item is not None:
                break

        change_rate: Optional[float] = None
        previous_close: Optional[float] = None
        change: Optional[float] = None

        if matched_item is not None:
            change_rate = float(matched_item["change_rate"])
            if change_rate != -100:
                previous_close = float(price) / (1 + (change_rate / 100))
                change = float(price) - previous_close

        currency = self._infer_currency(normalized_symbol=normalized_symbol)

        return StockPriceResponse(
            symbol=normalized_symbol,
            price=price,
            previous_close=round(previous_close, 2) if previous_close is not None else None,
            change=round(change, 2) if change is not None else None,
            change_rate=round(change_rate, 2) if change_rate is not None else None,
            currency=currency,
        )

    @staticmethod
    def _infer_currency(*, normalized_symbol: str) -> str:
        if normalized_symbol.isdigit() and len(normalized_symbol) == 6:
            return "KRW"
        if normalized_symbol.isdigit():
            return "HKD"
        return "USD"

    def get_realtime_ranking(self, market: str) -> StockRankingResponse:
        normalized_market = normalize_market_code(market)
        now = datetime.now(tz=timezone.utc)
        base_items = MOCK_MARKET_RANKINGS[normalized_market]

        generated_items = [
            _build_ranking_item(raw_item=raw_item, index=index, now=now)
            for index, raw_item in enumerate(base_items)
        ]
        ranked_items = sorted(generated_items, key=lambda item: item.turnover, reverse=True)

        return StockRankingResponse(
            market=normalized_market,
            updated_at=now,
            items=[
                item.model_copy(update={"rank": index + 1})
                for index, item in enumerate(ranked_items)
            ],
        )

    def get_price_top(self, market: str, sort: str, limit: int) -> StockPriceTopResponse:
        normalized_market = normalize_market_code(market)
        normalized_sort = sort.strip().upper()
        if normalized_sort not in {"LOW", "HIGH"}:
            raise ValueError("sort must be one of LOW, HIGH.")

        now = datetime.now(tz=timezone.utc)
        generated_items = [
            _build_ranking_item(raw_item=raw_item, index=index, now=now)
            for index, raw_item in enumerate(MOCK_MARKET_RANKINGS[normalized_market])
        ]
        reverse = normalized_sort == "HIGH"
        sorted_items = sorted(generated_items, key=lambda item: item.price, reverse=reverse)

        limited_items = sorted_items[: max(1, limit)]
        return StockPriceTopResponse(
            market=normalized_market,
            sort=cast(StockPriceSortOrder, normalized_sort),
            updated_at=now,
            items=[
                StockPriceTopItemResponse(
                    rank=index + 1,
                    symbol=item.symbol,
                    name=item.name,
                    price=item.price,
                    currency=item.currency,
                )
                for index, item in enumerate(limited_items)
            ],
        )

    def get_universe(
        self,
        market: str,
        sort: str,
        query: str,
        page: int,
        page_size: int,
        include_live_prices: bool = False,
    ) -> StockUniverseResponse:
        normalized_market = normalize_market_code(market)
        normalized_sort = sort.strip().upper()
        if normalized_sort not in {"NONE", "LOW", "HIGH"}:
            raise ValueError("sort must be one of NONE, LOW, HIGH.")

        normalized_query = query.strip()
        lowered_query = normalized_query.lower()

        base_items = [
            StockUniverseItemResponse(
                symbol=str(raw_item["symbol"]).upper(),
                name=str(raw_item["name"]),
                price=float(raw_item["price"]),
                currency=str(raw_item["currency"]).upper(),
            )
            for raw_item in MOCK_MARKET_RANKINGS[normalized_market]
        ]

        if lowered_query:
            filtered_items = [
                item
                for item in base_items
                if lowered_query in item.symbol.lower() or lowered_query in item.name.lower()
            ]
        else:
            filtered_items = base_items

        if normalized_sort == "LOW":
            filtered_items = sorted(
                filtered_items,
                key=lambda item: (
                    item.price is None,
                    float(item.price) if item.price is not None else float("inf"),
                    item.symbol,
                ),
            )
        elif normalized_sort == "HIGH":
            filtered_items = sorted(
                filtered_items,
                key=lambda item: (
                    item.price is None,
                    -(float(item.price) if item.price is not None else 0.0),
                    item.symbol,
                ),
            )

        total = len(filtered_items)
        start_index = (page - 1) * page_size
        end_index = start_index + page_size

        return StockUniverseResponse(
            market=normalized_market,
            sort=cast(StockPriceSortOrder, normalized_sort),
            query=normalized_query,
            page=page,
            page_size=page_size,
            total=total,
            items=filtered_items[start_index:end_index],
        )
