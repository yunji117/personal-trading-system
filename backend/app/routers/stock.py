from fastapi import APIRouter, HTTPException, Query

from ..schemas import StockPriceResponse
from ..services.stock_service import get_mock_stock_price

router = APIRouter(prefix="/api/stock", tags=["stock"])


@router.get("/price", response_model=StockPriceResponse)
def get_stock_price(symbol: str = Query(..., min_length=1, description="Stock symbol")) -> StockPriceResponse:
    normalized_symbol = symbol.strip().upper()

    try:
        price = get_mock_stock_price(normalized_symbol)
    except ValueError:
        raise HTTPException(
            status_code=404,
            detail=f"Symbol '{symbol}' not found in mock data.",
        ) from None

    return StockPriceResponse(symbol=normalized_symbol, price=price)
