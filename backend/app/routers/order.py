from fastapi import APIRouter

from ..schemas import OrderHistoryResponse
from ..services.order_service import get_mock_order_history

router = APIRouter(prefix="/api/order", tags=["order"])


@router.get("/history", response_model=OrderHistoryResponse)
def get_order_history() -> OrderHistoryResponse:
    return get_mock_order_history()
