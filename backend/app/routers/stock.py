from fastapi import APIRouter, HTTPException, Query

from ..schemas import StockPriceResponse, StockPriceTopResponse, StockRankingResponse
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
