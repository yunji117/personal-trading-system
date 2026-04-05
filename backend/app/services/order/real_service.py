from datetime import datetime

from ...clients.kis_client import KoreaInvestmentApiClient
from ...schemas import (
    OrderCreateRequest,
    OrderCreateResponse,
    OrderHistoryItemResponse,
    OrderHistoryResponse,
)


class RealOrderService:
    def __init__(self, client: KoreaInvestmentApiClient):
        self._client = client

    @staticmethod
    def _normalize_order_type(value: object) -> str:
        normalized = str(value).upper()
        return normalized if normalized in {"BUY", "SELL"} else "BUY"

    @staticmethod
    def _normalize_status(value: object) -> str:
        normalized = str(value).upper()
        return normalized if normalized in {"SUCCESS", "FAILED"} else "FAILED"

    def place_order(self, payload: OrderCreateRequest) -> OrderCreateResponse:
        raw = self._client.place_order(payload.model_dump(mode="json"))

        return OrderCreateResponse(
            order_id=str(raw.get("order_id", "")),
            symbol=str(raw.get("symbol", payload.symbol.upper())),
            order_type=self._normalize_order_type(raw.get("order_type", payload.order_type)),
            quantity=int(raw.get("quantity", payload.quantity)),
            price=float(raw.get("price", payload.price)),
            status=self._normalize_status(raw.get("status", "FAILED")),
            message=str(raw.get("message", "")),
            created_at=datetime.fromisoformat(str(raw.get("created_at"))),
        )

    def get_order_history(self) -> OrderHistoryResponse:
        raw_items = self._client.get_order_history()
        orders: list[OrderHistoryItemResponse] = []

        for item in raw_items:
            orders.append(
                OrderHistoryItemResponse(
                    order_id=str(item.get("order_id", "")),
                    symbol=str(item.get("symbol", "")),
                    order_type=self._normalize_order_type(item.get("order_type", "BUY")),
                    quantity=int(item.get("quantity", 0)),
                    price=float(item.get("price", 0)),
                    status=self._normalize_status(item.get("status", "FAILED")),
                    message=str(item.get("message", "")),
                    created_at=datetime.fromisoformat(str(item.get("created_at"))),
                )
            )

        return OrderHistoryResponse(orders=orders)
