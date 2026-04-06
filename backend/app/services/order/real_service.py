from ...clients.kis_order_client import (
    KISOrderApiConfigError,
    KISOrderApiError,
    KISOrderApiValidationError,
    KoreaInvestmentOrderApiClient,
)
from ...schemas import (
    OrderCreateRequest,
    OrderCreateResponse,
    OrderHistoryResponse,
)


class RealOrderService:
    def __init__(self, order_client: KoreaInvestmentOrderApiClient):
        self._order_client = order_client

    def place_order(self, payload: OrderCreateRequest) -> OrderCreateResponse:
        normalized_symbol = payload.symbol.strip().upper()
        normalized_order_type = payload.order_type.strip().upper()

        try:
            result = self._order_client.submit_limit_order(
                symbol=normalized_symbol,
                order_type=normalized_order_type,
                quantity=payload.quantity,
                price=payload.price,
            )
        except (KISOrderApiConfigError, KISOrderApiValidationError) as exc:
            raise ValueError(str(exc)) from exc
        except KISOrderApiError as exc:
            raise RuntimeError(str(exc)) from exc

        return OrderCreateResponse(
            order_id=result.order_id,
            symbol=result.symbol,
            order_type=result.order_type,
            quantity=result.quantity,
            price=result.price,
            status=result.status,
            message=result.message,
            created_at=result.created_at,
        )

    def get_order_history(self) -> OrderHistoryResponse:
        # TODO:
        # Wire this to DB or broker history API once implemented.
        # For now, do not fail dashboard rendering in real mode.
        return OrderHistoryResponse(orders=[])
