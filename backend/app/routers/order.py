from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from ..schemas import OrderCreateRequest, OrderCreateResponse, OrderHistoryResponse
from ..services.provider import get_order_service

router = APIRouter(prefix="/api/order", tags=["order"])


@router.post("", response_model=OrderCreateResponse)
def place_order(payload: OrderCreateRequest) -> OrderCreateResponse:
    try:
        return get_order_service().place_order(payload)
    except ValueError as exc:
        message = str(exc)
        return JSONResponse(
            status_code=400,
            content={
                "status": "FAIL",
                "message": message,
                "detail": message,
            },
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from None


@router.get("/history", response_model=OrderHistoryResponse)
def get_order_history() -> OrderHistoryResponse:
    try:
        return get_order_service().get_order_history()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from None
