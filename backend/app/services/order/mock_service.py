from datetime import datetime, timezone

from ...schemas import (
    OrderCreateRequest,
    OrderCreateResponse,
    OrderHistoryItemResponse,
    OrderHistoryResponse,
)

_INITIAL_MOCK_ORDERS = [
    OrderHistoryItemResponse(
        order_id="mock-order-001",
        symbol="005930",
        order_type="BUY",
        quantity=3,
        price=72000,
        status="SUCCESS",
        message="Mock buy order completed successfully.",
        created_at=datetime.fromisoformat("2026-04-05T10:30:00"),
    ),
    OrderHistoryItemResponse(
        order_id="mock-order-002",
        symbol="TSLA",
        order_type="SELL",
        quantity=1,
        price=250,
        status="SUCCESS",
        message="Mock sell order completed successfully.",
        created_at=datetime.fromisoformat("2026-04-05T11:00:00"),
    ),
]


class MockOrderService:
    def __init__(self) -> None:
        self._orders: list[OrderHistoryItemResponse] = list(_INITIAL_MOCK_ORDERS)

    def place_order(self, payload: OrderCreateRequest) -> OrderCreateResponse:
        order_id = f"mock-order-{len(self._orders) + 1:03d}"
        message = f"Mock {payload.order_type.lower()} order completed successfully."
        created_at = datetime.now(tz=timezone.utc)

        order = OrderCreateResponse(
            order_id=order_id,
            symbol=payload.symbol.upper(),
            order_type=payload.order_type,
            quantity=payload.quantity,
            price=payload.price,
            status="SUCCESS",
            message=message,
            created_at=created_at,
        )

        self._orders.append(
            OrderHistoryItemResponse(
                order_id=order.order_id,
                symbol=order.symbol,
                order_type=order.order_type,
                quantity=order.quantity,
                price=order.price,
                status=order.status,
                message=order.message,
                created_at=order.created_at,
            )
        )

        return order

    def get_order_history(self) -> OrderHistoryResponse:
        return OrderHistoryResponse(orders=list(self._orders))
