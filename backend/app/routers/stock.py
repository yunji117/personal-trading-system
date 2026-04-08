from fastapi import APIRouter, HTTPException, Query

from ..schemas import (
    StockPriceResponse,
    StockPriceTopResponse,
    StockRankingResponse,
    StockUniverseResponse,
)
from ..services.provider import get_stock_service

router = APIRouter(prefix="/api/stock", tags=["stock"])


@router.get("/price", response_model=StockPriceResponse)
def get_stock_price(symbol: str = Query(..., min_length=1, description="Stock symbol")) -> StockPriceResponse:
    normalized_symbol = symbol.strip().upper()

    try:
        return get_stock_service().get_price(normalized_symbol)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from None
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from None


@router.get("/ranking", response_model=StockRankingResponse)
def get_stock_realtime_ranking(
    market: str = Query("KR", min_length=2, max_length=2, description="Market code (KR, US, HK)"),
) -> StockRankingResponse:
    normalized_market = market.strip().upper()

    try:
        return get_stock_service().get_realtime_ranking(normalized_market)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from None


@router.get("/price-top", response_model=StockPriceTopResponse)
def get_stock_price_top(
    market: str = Query("KR", min_length=2, max_length=2, description="Market code (KR, US, HK)"),
    sort: str = Query("LOW", min_length=3, max_length=4, description="Sort order (LOW, HIGH)"),
    limit: int = Query(10, ge=1, le=50, description="Maximum item count"),
) -> StockPriceTopResponse:
    normalized_market = market.strip().upper()
    normalized_sort = sort.strip().upper()

    try:
        return get_stock_service().get_price_top(
            market=normalized_market,
            sort=normalized_sort,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from None


@router.get("/universe", response_model=StockUniverseResponse)
def get_stock_universe(
    market: str = Query("KR", min_length=2, max_length=2, description="Market code (KR, US, HK)"),
    sort: str = Query("NONE", min_length=3, max_length=4, description="Sort order (NONE, LOW, HIGH)"),
    query: str = Query("", min_length=0, max_length=60, description="Search text for symbol or name"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(30, ge=1, le=100, description="Page size"),
    live_price: bool = Query(False, description="When true, enrich page items with live quote prices."),
) -> StockUniverseResponse:
    normalized_market = market.strip().upper()
    normalized_sort = sort.strip().upper()

    try:
        return get_stock_service().get_universe(
            market=normalized_market,
            sort=normalized_sort,
            query=query,
            page=page,
            page_size=page_size,
            include_live_prices=live_price,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from None
