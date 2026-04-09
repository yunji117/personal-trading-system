from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
import json
from threading import Lock
from urllib.error import URLError
from urllib.request import urlopen
from time import sleep
from typing import Any, Optional, cast
from zipfile import ZipFile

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
    StockUniverseItemResponse,
    StockUniverseSortOrder,
    StockUniverseResponse,
)


@dataclass(frozen=True)
class MarketSymbol:
    request_symbol: str
    display_symbol: str
    name: str


@dataclass(frozen=True)
class KRMasterSource:
    url: str
    trim_right: int
    price_slice: Optional[tuple[int, int]]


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
UNIVERSE_CACHE_TTL_SECONDS = 60 * 60 * 6
UNIVERSE_DISK_CACHE_TTL_SECONDS = 60 * 60 * 24
PRICE_CACHE_TTL_SECONDS = 8
UNIVERSE_LIVE_SORT_BATCH_SIZE = 40
UNIVERSE_LIVE_SORT_REFRESH_COOLDOWN_SECONDS = 1.0
UNIVERSE_LIVE_SORT_SKIP_REFRESH_SECONDS = 30
UNIVERSE_LIVE_SORT_PRICE_MAX_AGE_SECONDS = 60 * 15

KR_MASTER_SOURCES: list[KRMasterSource] = [
    KRMasterSource(
        url="https://new.real.download.dws.co.kr/common/master/kospi_code.mst.zip",
        trim_right=228,
        price_slice=(41, 50),
    ),
    KRMasterSource(
        url="https://new.real.download.dws.co.kr/common/master/kosdaq_code.mst.zip",
        trim_right=222,
        price_slice=(37, 46),
    ),
    KRMasterSource(
        url="https://new.real.download.dws.co.kr/common/master/konex_code.mst.zip",
        trim_right=184,
        price_slice=None,
    ),
]


class RealStockService:
    def __init__(self, stock_client: KoreaInvestmentStockApiClient):
        self._stock_client = stock_client
        self._ranking_cache: dict[StockMarketCode, tuple[datetime, StockRankingResponse]] = {}
        self._universe_cache: dict[StockMarketCode, tuple[datetime, list[StockUniverseItemResponse]]] = {}
        self._price_cache: dict[str, tuple[datetime, StockPriceResponse]] = {}
        self._market_request_symbol_map: dict[StockMarketCode, dict[str, str]] = {
            market: {
                item.display_symbol.upper(): item.request_symbol
                for item in symbols
            }
            for market, symbols in REALTIME_MARKET_UNIVERSE.items()
        }
        self._universe_live_sort_cursor: dict[StockMarketCode, int] = {market: 0 for market in REALTIME_MARKET_UNIVERSE}
        self._universe_live_sort_refreshed_at: dict[StockMarketCode, datetime] = {}
        self._universe_live_sort_lock = Lock()

    def get_price(self, symbol: str) -> StockPriceResponse:
        normalized_symbol = symbol.strip().upper()
        cached_price = self._get_cached_price(normalized_symbol)
        if cached_price is not None:
            return cached_price

        try:
            result = self._stock_client.get_current_price(normalized_symbol)
        except KISStockApiInvalidSymbolError as exc:
            raise ValueError(str(exc)) from exc
        except KISStockApiError as exc:
            raise RuntimeError(str(exc)) from exc

        output = self._extract_output(result.raw_response)
        current_price = float(result.price)

        previous_close: Optional[float] = None
        change: Optional[float] = None
        change_rate: Optional[float] = None

        if output is not None:
            previous_close = self._pick_first_optional_number(
                output,
                keys=[
                    "stck_prdy_clpr",
                    "prdy_clpr",
                    "ovrs_nmix_prdy_clpr",
                    "base",
                    "base_price",
                    "prev_close",
                ],
            )
            change = self._pick_first_optional_number(
                output,
                keys=[
                    "prdy_vrss",
                    "ovrs_nmix_prdy_vrss",
                    "diff",
                    "tchg",
                    "change",
                    "chg",
                ],
            )
            change_rate = self._pick_first_optional_number(
                output,
                keys=["prdy_ctrt", "rate", "fltt_rt", "chg_rt"],
            )

        if previous_close is None and change is not None:
            previous_close = current_price - change

        if previous_close is None and change_rate is not None and change_rate != -100:
            previous_close = current_price / (1 + (change_rate / 100))

        if previous_close is not None and previous_close <= 0:
            previous_close = None

        if change is None and previous_close is not None:
            change = current_price - previous_close

        if change_rate is None and previous_close is not None and previous_close > 0:
            change_rate = ((current_price - previous_close) / previous_close) * 100

        response = StockPriceResponse(
            symbol=result.symbol,
            price=result.price,
            previous_close=round(previous_close, 2) if previous_close is not None else None,
            change=round(change, 2) if change is not None else None,
            change_rate=round(change_rate, 2) if change_rate is not None else None,
            currency=self._infer_price_currency(
                request_symbol=normalized_symbol,
                response_symbol=result.symbol,
            ),
        )
        self._price_cache[normalized_symbol] = (datetime.now(tz=timezone.utc), response)
        return response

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

    def get_universe(
        self,
        market: str,
        sort: str,
        query: str,
        page: int,
        page_size: int,
        include_live_prices: bool = False,
    ) -> StockUniverseResponse:
        normalized_market = self._normalize_market(market)
        normalized_sort = sort.strip().upper()
        if normalized_sort not in {"NONE", "LOW", "HIGH"}:
            raise ValueError("sort must be one of NONE, LOW, HIGH.")

        normalized_query = query.strip()
        lowered_query = normalized_query.lower()

        all_items = self._get_market_universe(normalized_market)
        if include_live_prices and normalized_sort != "NONE":
            self._refresh_universe_live_sort_batch(
                market=normalized_market,
                items=all_items,
            )
            all_items = self._merge_universe_items_with_cached_live_prices(
                market=normalized_market,
                items=all_items,
            )

        if lowered_query:
            filtered_items = [
                item
                for item in all_items
                if lowered_query in item.symbol.lower() or lowered_query in item.name.lower()
            ]
        else:
            filtered_items = all_items

        if normalized_sort != "NONE":
            filtered_items = self._sort_universe_items(
                items=filtered_items,
                sort=cast(StockPriceSortOrder, normalized_sort),
            )

        total = len(filtered_items)
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        page_items = filtered_items[start_index:end_index]

        if include_live_prices and normalized_sort == "NONE":
            page_items = self._enrich_universe_page_with_live_prices(
                market=normalized_market,
                items=page_items,
            )

        return StockUniverseResponse(
            market=normalized_market,
            sort=cast(StockUniverseSortOrder, normalized_sort),
            query=normalized_query,
            page=page,
            page_size=page_size,
            total=total,
            items=page_items,
        )

    def _get_market_universe(self, market: StockMarketCode) -> list[StockUniverseItemResponse]:
        cached = self._get_cached_universe(market)
        if cached is not None:
            return cached

        if market == "KR":
            disk_cached = self._load_universe_from_disk_cache(market)
            if disk_cached is not None:
                self._universe_cache[market] = (datetime.now(tz=timezone.utc), disk_cached)
                return disk_cached

            try:
                loaded_items = self._load_kr_universe_from_master()
                if loaded_items:
                    self._universe_cache[market] = (datetime.now(tz=timezone.utc), loaded_items)
                    self._save_universe_to_disk_cache(market, loaded_items)
                    return loaded_items
            except RuntimeError:
                pass

        ranking_price_map: dict[str, float] = {}
        try:
            ranking = self.get_realtime_ranking(market)
            ranking_price_map = {
                item.symbol: float(item.price)
                for item in ranking.items
            }
        except RuntimeError:
            ranking_price_map = {}

        fallback_items = [
            StockUniverseItemResponse(
                symbol=item.display_symbol,
                name=item.name,
                price=ranking_price_map.get(item.display_symbol),
                currency=MARKET_CURRENCY[market],
            )
            for item in REALTIME_MARKET_UNIVERSE[market]
        ]
        self._universe_cache[market] = (datetime.now(tz=timezone.utc), fallback_items)
        return fallback_items

    def _refresh_universe_live_sort_batch(
        self,
        *,
        market: StockMarketCode,
        items: list[StockUniverseItemResponse],
    ) -> None:
        if not items:
            return

        now = datetime.now(tz=timezone.utc)
        with self._universe_live_sort_lock:
            last_refreshed_at = self._universe_live_sort_refreshed_at.get(market)
            if last_refreshed_at is not None:
                elapsed = (now - last_refreshed_at).total_seconds()
                if elapsed < UNIVERSE_LIVE_SORT_REFRESH_COOLDOWN_SECONDS:
                    return

            total_count = len(items)
            batch_size = min(UNIVERSE_LIVE_SORT_BATCH_SIZE, total_count)
            start_index = self._universe_live_sort_cursor.get(market, 0) % total_count
            batch_indexes = [
                (start_index + offset) % total_count
                for offset in range(batch_size)
            ]
            self._universe_live_sort_cursor[market] = (start_index + batch_size) % total_count
            self._universe_live_sort_refreshed_at[market] = now

        for position, item_index in enumerate(batch_indexes):
            item = items[item_index]
            quote_symbol = self._resolve_universe_quote_symbol(
                market=market,
                display_symbol=item.symbol,
            )

            if self._has_recent_raw_cached_price(quote_symbol):
                continue

            try:
                self.get_price(quote_symbol)
            except (ValueError, RuntimeError):
                continue

            if position < len(batch_indexes) - 1:
                sleep(QUOTE_REQUEST_INTERVAL_SECONDS)

    def _merge_universe_items_with_cached_live_prices(
        self,
        *,
        market: StockMarketCode,
        items: list[StockUniverseItemResponse],
    ) -> list[StockUniverseItemResponse]:
        if not items:
            return items

        now = datetime.now(tz=timezone.utc)
        merged_items: list[StockUniverseItemResponse] = []
        for item in items:
            quote_symbol = self._resolve_universe_quote_symbol(
                market=market,
                display_symbol=item.symbol,
            )
            cache_entry = self._price_cache.get(quote_symbol) or self._price_cache.get(item.symbol.upper())

            live_price: Optional[float] = item.price
            if cache_entry is not None:
                cached_at, cached_response = cache_entry
                age_seconds = (now - cached_at).total_seconds()
                if age_seconds <= UNIVERSE_LIVE_SORT_PRICE_MAX_AGE_SECONDS:
                    live_price = float(cached_response.price)

            merged_items.append(
                item.model_copy(
                    update={
                        "price": live_price,
                        "currency": MARKET_CURRENCY[market],
                    }
                )
            )

        return merged_items

    def _enrich_universe_page_with_live_prices(
        self,
        *,
        market: StockMarketCode,
        items: list[StockUniverseItemResponse],
    ) -> list[StockUniverseItemResponse]:
        if not items:
            return items

        enriched_items: list[StockUniverseItemResponse] = []

        for index, item in enumerate(items):
            quote_symbol = self._resolve_universe_quote_symbol(
                market=market,
                display_symbol=item.symbol,
            )
            had_cached_price = self._get_cached_price(quote_symbol) is not None

            live_price: Optional[float] = item.price
            try:
                price_response = self.get_price(quote_symbol)
                live_price = float(price_response.price)
            except (ValueError, RuntimeError):
                live_price = item.price

            enriched_items.append(
                item.model_copy(
                    update={
                        "price": live_price,
                        "currency": MARKET_CURRENCY[market],
                    }
                )
            )

            if not had_cached_price and index < len(items) - 1:
                sleep(QUOTE_REQUEST_INTERVAL_SECONDS)

        return enriched_items

    def _resolve_universe_quote_symbol(
        self,
        *,
        market: StockMarketCode,
        display_symbol: str,
    ) -> str:
        normalized_symbol = display_symbol.strip().upper()
        mapped = self._market_request_symbol_map[market].get(normalized_symbol)
        if mapped is not None:
            return mapped

        if market == "HK" and normalized_symbol.isdigit():
            return f"HKS:{normalized_symbol}"
        return normalized_symbol

    def _has_recent_raw_cached_price(self, symbol: str) -> bool:
        cache_entry = self._price_cache.get(symbol)
        if cache_entry is None:
            return False

        cached_at, _ = cache_entry
        age_seconds = (datetime.now(tz=timezone.utc) - cached_at).total_seconds()
        return age_seconds <= UNIVERSE_LIVE_SORT_SKIP_REFRESH_SECONDS

    def _get_cached_universe(self, market: StockMarketCode) -> Optional[list[StockUniverseItemResponse]]:
        cache_entry = self._universe_cache.get(market)
        if cache_entry is None:
            return None

        cached_at, cached_items = cache_entry
        age_seconds = (datetime.now(tz=timezone.utc) - cached_at).total_seconds()
        if age_seconds <= UNIVERSE_CACHE_TTL_SECONDS:
            return cached_items
        return None

    @staticmethod
    def _get_universe_disk_cache_path(market: StockMarketCode) -> Path:
        project_root = Path(__file__).resolve().parents[4]
        cache_dir = project_root / ".cache"
        return cache_dir / f"universe_{market.lower()}.json"

    def _load_universe_from_disk_cache(self, market: StockMarketCode) -> Optional[list[StockUniverseItemResponse]]:
        cache_file = self._get_universe_disk_cache_path(market)
        if not cache_file.exists():
            return None

        try:
            payload = json.loads(cache_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

        if not isinstance(payload, dict):
            return None

        raw_cached_at = payload.get("cached_at")
        raw_items = payload.get("items")
        if not isinstance(raw_cached_at, str) or not isinstance(raw_items, list):
            return None

        try:
            cached_at = datetime.fromisoformat(raw_cached_at)
        except ValueError:
            return None

        if cached_at.tzinfo is None:
            cached_at = cached_at.replace(tzinfo=timezone.utc)
        if (datetime.now(tz=timezone.utc) - cached_at).total_seconds() > UNIVERSE_DISK_CACHE_TTL_SECONDS:
            return None

        parsed_items: list[StockUniverseItemResponse] = []
        for raw_item in raw_items:
            if not isinstance(raw_item, dict):
                continue
            symbol = raw_item.get("symbol")
            name = raw_item.get("name")
            if not isinstance(symbol, str) or not isinstance(name, str):
                continue
            price_raw = raw_item.get("price")
            price = float(price_raw) if isinstance(price_raw, (int, float)) else None
            currency_raw = raw_item.get("currency")
            currency = str(currency_raw).upper() if isinstance(currency_raw, str) else None
            if currency not in {"KRW", "USD", "HKD"}:
                currency = None
            parsed_items.append(
                StockUniverseItemResponse(
                    symbol=symbol,
                    name=name,
                    price=price,
                    currency=currency,
                )
            )

        return parsed_items if parsed_items else None

    def _save_universe_to_disk_cache(
        self,
        market: StockMarketCode,
        items: list[StockUniverseItemResponse],
    ) -> None:
        cache_file = self._get_universe_disk_cache_path(market)
        try:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "cached_at": datetime.now(tz=timezone.utc).isoformat(),
                "items": [
                    {
                        "symbol": item.symbol,
                        "name": item.name,
                        "price": item.price,
                        "currency": item.currency,
                    }
                    for item in items
                ],
            }
            cache_file.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        except OSError:
            # Ignore disk-cache write errors and continue with in-memory flow.
            return

    def _get_cached_price(self, symbol: str) -> Optional[StockPriceResponse]:
        cache_entry = self._price_cache.get(symbol)
        if cache_entry is None:
            return None

        cached_at, cached_price = cache_entry
        age_seconds = (datetime.now(tz=timezone.utc) - cached_at).total_seconds()
        if age_seconds <= PRICE_CACHE_TTL_SECONDS:
            return cached_price
        return None

    def _load_kr_universe_from_master(self) -> list[StockUniverseItemResponse]:
        merged: dict[str, tuple[str, Optional[float]]] = {}

        for source in KR_MASTER_SOURCES:
            for symbol, name, price in self._download_kr_master_items(source=source):
                if symbol in merged:
                    prev_name, prev_price = merged[symbol]
                    merged[symbol] = (prev_name, prev_price if prev_price is not None else price)
                    continue
                merged[symbol] = (name, price)

        if not merged:
            raise RuntimeError("KIS KR master universe is empty.")

        return [
            StockUniverseItemResponse(
                symbol=symbol,
                name=merged[symbol][0],
                price=merged[symbol][1],
                currency="KRW",
            )
            for symbol in sorted(merged.keys())
        ]

    @staticmethod
    def _download_kr_master_items(*, source: KRMasterSource) -> list[tuple[str, str, Optional[float]]]:
        try:
            with urlopen(source.url, timeout=15) as response:
                payload = response.read()
        except (TimeoutError, URLError) as exc:
            raise RuntimeError(f"KIS master download failed: {source.url}") from exc

        rows: list[str] = []
        with ZipFile(BytesIO(payload)) as zip_file:
            for info in zip_file.infolist():
                if info.is_dir():
                    continue
                with zip_file.open(info) as raw_file:
                    decoded = raw_file.read().decode("cp949", errors="ignore")
                rows.extend(decoded.splitlines())

        items: list[tuple[str, str, Optional[float]]] = []
        for row in rows:
            line = row.rstrip("\n").rstrip("\r")
            if not line or len(line) <= 21:
                continue

            raw_symbol = line[0:9].strip()
            symbol = RealStockService._extract_kr_symbol(raw_symbol)
            if symbol is None:
                continue

            end_index = len(line) - source.trim_right
            if end_index <= 21:
                continue

            name = line[21:end_index].strip()
            if not name:
                continue

            trailing = line[-source.trim_right:] if source.trim_right > 0 else ""
            price = RealStockService._extract_master_price(trailing=trailing, source=source)

            items.append((symbol, name, price))

        return items

    @staticmethod
    def _extract_master_price(*, trailing: str, source: KRMasterSource) -> Optional[float]:
        if source.price_slice is None or not trailing:
            return None

        start, end = source.price_slice
        if len(trailing) < end:
            # Some files include a 1-char left padding.
            start += 1
            end += 1
            if len(trailing) < end:
                return None

        raw_value = trailing[start:end].strip().replace(",", "")
        if not raw_value:
            return None

        try:
            value = float(raw_value)
        except ValueError:
            return None

        return value if value > 0 else None

    @staticmethod
    def _extract_kr_symbol(value: str) -> Optional[str]:
        digits_only = "".join(character for character in value if character.isdigit())
        if len(digits_only) < 6:
            return None
        return digits_only[:6]

    @staticmethod
    def _sort_universe_items(
        *,
        items: list[StockUniverseItemResponse],
        sort: StockPriceSortOrder,
    ) -> list[StockUniverseItemResponse]:
        if sort == "LOW":
            return sorted(
                items,
                key=lambda item: (
                    item.price is None,
                    float(item.price) if item.price is not None else float("inf"),
                    item.symbol,
                ),
            )

        return sorted(
            items,
            key=lambda item: (
                item.price is None,
                -(float(item.price) if item.price is not None else 0.0),
                item.symbol,
            ),
        )

    def _get_cached_ranking(self, market: StockMarketCode) -> Optional[StockRankingResponse]:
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

    @staticmethod
    def _infer_price_currency(*, request_symbol: str, response_symbol: str) -> StockCurrencyCode:
        normalized_request = request_symbol.strip().upper()
        normalized_response = response_symbol.strip().upper()

        if normalized_request.isdigit() and len(normalized_request) == 6:
            return "KRW"

        if normalized_request.startswith("HKS:"):
            return "HKD"

        if normalized_response.isdigit() and len(normalized_response) != 6:
            return "HKD"

        return "USD"

    def _build_ranking_item(
        self,
        *,
        market: StockMarketCode,
        symbol_meta: MarketSymbol,
        price_result: KISCurrentPriceResult,
    ) -> Optional[StockRankingItemResponse]:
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
    def _extract_output(raw_response: dict[str, Any]) -> Optional[dict[str, Any]]:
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
    def _pick_first_optional_number(
        data: dict[str, Any],
        *,
        keys: list[str],
    ) -> Optional[float]:
        for key in keys:
            value = data.get(key)
            parsed = RealStockService._to_float(value)
            if parsed is not None:
                return parsed
        return None

    @staticmethod
    def _to_float(value: Any) -> Optional[float]:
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
