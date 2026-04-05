from datetime import datetime

from ..schemas import OrderHistoryItemResponse, OrderHistoryResponse

# NOTE:
# This mock store is intentionally isolated in the service layer so that
# it can be replaced with a DB repository or brokerage API client later.
MOCK_ORDER_HISTORY: list[dict[str, object]] = [
    {
        "order_id": "mock-order-001",
        "symbol": "005930",
        "order_type": "BUY",
        "quantity": 3,
        "price": 72000,
        "status": "SUCCESS",
        "message": "Mock buy order completed successfully.",
        "created_at": "2026-04-05T10:30:00",
    },
    {
        "order_id": "mock-order-002",
        "symbol": "TSLA",
        "order_type": "SELL",
        "quantity": 1,
        "price": 250,
        "status": "SUCCESS",
        "message": "Mock sell order completed successfully.",
        "created_at": "2026-04-05T11:00:00",
    },
]


def get_mock_order_history() -> OrderHistoryResponse:
    orders: list[OrderHistoryItemResponse] = []
    for raw in MOCK_ORDER_HISTORY:
        orders.append(
            OrderHistoryItemResponse(
                order_id=str(raw["order_id"]),
                symbol=str(raw["symbol"]),
                order_type=str(raw["order_type"]),
                quantity=int(raw["quantity"]),
                price=float(raw["price"]),
                status=str(raw["status"]),
                message=str(raw["message"]),
                created_at=datetime.fromisoformat(str(raw["created_at"])),
            )
        )

    return OrderHistoryResponse(orders=orders)
