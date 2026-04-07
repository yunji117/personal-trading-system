from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from time import sleep
from typing import Any, cast

from ...clients.kis_stock_client import (
    KISCurrentPriceResult,
    KISStockApiError,
    KISStockApiInvalidSymbolError,
    KoreaInvestmentStockApiClient,
)
from ...schemas import (
    StockMarketCode,
    StockPriceResponse,
    StockPriceSortOrder,
    StockPriceTopItemResponse,
    StockPriceTopResponse,
    StockCurrencyCode,
    StockRankingItemResponse,
    StockRankingResponse,
)


@dataclass(frozen=True)
class MarketSymbol:
    request_symbol: str
    display_symbol: str
    name: str


REALTIME_MARKET_UNIVERSE: dict[StockMarketCode, list[MarketSymbol]] = {
    "KR": [
        MarketSymbol(request_symbol="005930", display_symbol="005930", name="삼성전자"),
        MarketSymbol(request_symbol="000660", display_symbol="000660", name="SK하이닉스"),
        MarketSymbol(request_symbol="373220", display_symbol="373220", name="LG에너지솔루션"),
        MarketSymbol(request_symbol="005380", display_symbol="005380", name="현대차"),
        MarketSymbol(request_symbol="035420", display_symbol="035420", name="NAVER"),
        MarketSymbol(request_symbol="035720", display_symbol="035720", name="카카오"),
        MarketSymbol(request_symbol="068270", display_symbol="068270", name="셀트리온"),
        MarketSymbol(request_symbol="012450", display_symbol="012450", name="한화에어로스페이스"),
        MarketSymbol(request_symbol="034020", display_symbol="034020", name="두산에너빌리티"),
        MarketSymbol(request_symbol="105560", display_symbol="105560", name="KB금융"),
    ],
    "US": [
        MarketSymbol(request_symbol="NAS:NVDA", display_symbol="NVDA", name="NVIDIA"),
        MarketSymbol(request_symbol="NAS:AAPL", display_symbol="AAPL", name="Apple"),
        MarketSymbol(request_symbol="NAS:TSLA", display_symbol="TSLA", name="Tesla"),
        MarketSymbol(request_symbol="NAS:MSFT", display_symbol="MSFT", name="Microsoft"),
        MarketSymbol(request_symbol="NAS:AMZN", display_symbol="AMZN", name="Amazon"),
        MarketSymbol(request_symbol="NAS:META", display_symbol="META", name="Meta"),
        MarketSymbol(request_symbol="NAS:AMD", display_symbol="AMD", name="AMD"),
        MarketSymbol(request_symbol="NAS:PLTR", display_symbol="PLTR", name="Palantir"),
        MarketSymbol(request_symbol="NYS:JPM", display_symbol="JPM", name="JPMorgan"),
        MarketSymbol(request_symbol="NYS:KO", display_symbol="KO", name="Coca-Cola"),
    ],
    "HK": [
        MarketSymbol(request_symbol="HKS:0700", display_symbol="0700", name="텐센트"),
        MarketSymbol(request_symbol="HKS:9988", display_symbol="9988", name="알리바바"),
        MarketSymbol(request_symbol="HKS:3690", display_symbol="3690", name="메이투안"),
        MarketSymbol(request_symbol="HKS:1810", display_symbol="1810", name="샤오미"),
        MarketSymbol(request_symbol="HKS:1211", display_symbol="1211", name="비야디"),
        MarketSymbol(request_symbol="HKS:0388", display_symbol="0388", name="홍콩거래소"),
        MarketSymbol(request_symbol="HKS:1299", display_symbol="1299", name="AIA"),
        MarketSymbol(request_symbol="HKS:0939", display_symbol="0939", name="건설은행"),
        MarketSymbol(request_symbol="HKS:2318", display_symbol="2318", name="핑안보험"),
        MarketSymbol(request_symbol="HKS:9618", display_symbol="9618", name="JD.com"),
    ],
}

MARKET_CURRENCY: dict[StockMarketCode, StockCurrencyCode] = {
    "KR": "KRW",
    "US": "USD",
    "HK": "HKD",
}

RANKING_CACHE_TTL_SECONDS = 12
QUOTE_REQUEST_INTERVAL_SECONDS = 0.12


class RealStockService:
    def __init__(self, stock_client: KoreaInvestmentStockApiClient):
        self._stock_client = stock_client
        self._ranking_cache: dict[StockMarketCode, tuple[datetime, StockRankingResponse]] = {}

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

    def get_realtime_ranking(self, market: str) -> StockRankingResponse:
        normalized_market = self._normalize_market(market)
        cached = self._get_cached_ranking(normalized_market)
        if cached is not None:
            return cached

        target_symbols = REALTIME_MARKET_UNIVERSE[normalized_market]
        items: list[StockRankingItemResponse] = []
        errors: list[str] = []
        updated_at = datetime.now(tz=timezone.utc)

        for index, symbol_meta in enumerate(target_symbols):
            try:
                price_result = self._stock_client.get_current_price(symbol_meta.request_symbol)
            except KISStockApiInvalidSymbolError as exc:
                errors.append(f"{symbol_meta.request_symbol}: {exc}")
                continue
            except KISStockApiError as exc:
                errors.append(f"{symbol_meta.request_symbol}: {exc}")
                continue
            finally:
                if index < len(target_symbols) - 1:
                    sleep(QUOTE_REQUEST_INTERVAL_SECONDS)

            item = self._build_ranking_item(
                market=normalized_market,
                symbol_meta=symbol_meta,
                price_result=price_result,
            )
            if item is not None:
                items.append(item)

        if not items:
            cached_anyway = self._ranking_cache.get(normalized_market)
            if cached_anyway is not None:
                return cached_anyway[1]

            reason = errors[0] if errors else "no quote data was returned"
            raise RuntimeError(f"KIS ranking quote fetch failed for market '{normalized_market}': {reason}")

        ranked_items = sorted(
            items,
            key=lambda item: (item.turnover, item.volume, item.price),
            reverse=True,
        )

        response = StockRankingResponse(
            market=normalized_market,
            updated_at=updated_at,
            items=[
                item.model_copy(update={"rank": index + 1})
                for index, item in enumerate(ranked_items)
            ],
        )
        self._ranking_cache[normalized_market] = (updated_at, response)
        return response

    def get_price_top(self, market: str, sort: str, limit: int) -> StockPriceTopResponse:
        normalized_market = self._normalize_market(market)
        normalized_sort = sort.strip().upper()
        if normalized_sort not in {"LOW", "HIGH"}:
            raise ValueError("sort must be one of LOW, HIGH.")

        ranking = self.get_realtime_ranking(normalized_market)
        reverse = normalized_sort == "HIGH"
        sorted_items = sorted(ranking.items, key=lambda item: item.price, reverse=reverse)
        limited_items = sorted_items[: max(1, limit)]

        return StockPriceTopResponse(
            market=normalized_market,
            sort=cast(StockPriceSortOrder, normalized_sort),
            updated_at=ranking.updated_at,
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

    def _get_cached_ranking(self, market: StockMarketCode) -> StockRankingResponse | None:
        cache_entry = self._ranking_cache.get(market)
        if cache_entry is None:
            return None

        cached_at, cached_response = cache_entry
        age_seconds = (datetime.now(tz=timezone.utc) - cached_at).total_seconds()
        if age_seconds <= RANKING_CACHE_TTL_SECONDS:
            return cached_response
        return None

    @staticmethod
    def _normalize_market(market: str) -> StockMarketCode:
        normalized = market.strip().upper()
        if normalized not in REALTIME_MARKET_UNIVERSE:
            raise ValueError("market must be one of KR, US, HK.")
        return cast(StockMarketCode, normalized)

    def _build_ranking_item(
        self,
        *,
        market: StockMarketCode,
        symbol_meta: MarketSymbol,
        price_result: KISCurrentPriceResult,
    ) -> StockRankingItemResponse | None:
        output = self._extract_output(price_result.raw_response)
        if output is None:
            return None

        price = self._pick_first_number(
            output,
            keys=["stck_prpr", "last", "ovrs_nmix_prpr", "prpr", "stck_clpr"],
            default=float(price_result.price),
        )
        if price <= 0:
            return None

        change_rate = self._pick_first_number(
            output,
            keys=["prdy_ctrt", "rate", "fltt_rt", "chg_rt"],
            default=0.0,
        )
        volume = int(
            max(
                0.0,
                self._pick_first_number(
                    output,
                    keys=["acml_vol", "tvol", "vol", "acml_vol_trm"],
                    default=0.0,
                ),
            )
        )
        turnover = self._pick_first_number(
            output,
            keys=["acml_tr_pbmn", "tamt", "amt", "tr_pbmn"],
            default=price * volume,
        )
        turnover = max(0.0, turnover)

        return StockRankingItemResponse(
            rank=1,
            symbol=symbol_meta.display_symbol,
            name=symbol_meta.name,
            price=round(price, 2),
            change_rate=round(change_rate, 2),
            volume=volume,
            turnover=round(turnover, 2),
            currency=MARKET_CURRENCY[market],
        )

    @staticmethod
    def _extract_output(raw_response: dict[str, Any]) -> dict[str, Any] | None:
        output = raw_response.get("output") or raw_response.get("output1")
        if isinstance(output, dict):
            return output
        return None

    @staticmethod
    def _pick_first_number(
        data: dict[str, Any],
        *,
        keys: list[str],
        default: float,
    ) -> float:
        for key in keys:
            value = data.get(key)
            parsed = RealStockService._to_float(value)
            if parsed is not None:
                return parsed
        return default

    @staticmethod
    def _to_float(value: Any) -> float | None:
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)

        text = str(value).strip().replace(",", "")
        if text in {"", "-", "--"}:
            return None
        try:
            return float(text)
        except ValueError:
            return None
