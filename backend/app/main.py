from __future__ import annotations

from datetime import UTC, datetime
from typing import Optional
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routers.account import router as account_router
from .routers.order import router as order_router
from .routers.stock import router as stock_router
from .schemas import BalanceResponse, OrderRequest, OrderResponse, PriceResponse

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(account_router)
app.include_router(order_router)
app.include_router(stock_router)

MOCK_PRICES: dict[str, float] = {
    "AAPL": 172.35,
    "MSFT": 414.2,
    "TSLA": 179.8,
    "NVDA": 903.5,
}

account_state: dict[str, object] = {
    "cash": 100000.0,
    "holdings": {
        "AAPL": 10,
        "TSLA": 3,
    },
}

orders: dict[str, OrderResponse] = {}


def now_utc() -> datetime:
    return datetime.now(tz=UTC)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "environment": settings.app_env}


@app.get(f"{settings.api_v1_prefix}/price/{{symbol}}", response_model=PriceResponse)
def get_current_price(symbol: str) -> PriceResponse:
    normalized_symbol = symbol.upper()
    price = MOCK_PRICES.get(normalized_symbol, 100.0)

    return PriceResponse(
        symbol=normalized_symbol,
        price=price,
        as_of=now_utc(),
    )


@app.get(f"{settings.api_v1_prefix}/account/balance", response_model=BalanceResponse)
def get_account_balance() -> BalanceResponse:
    holdings = account_state["holdings"]
    cash = float(account_state["cash"])

    holdings_value = 0.0
    for symbol, quantity in holdings.items():
        holdings_value += quantity * MOCK_PRICES.get(symbol, 100.0)

    return BalanceResponse(
        cash=round(cash, 2),
        holdings=holdings,
        total_asset_value=round(cash + holdings_value, 2),
    )


def create_order(side: str, payload: OrderRequest) -> OrderResponse:
    normalized_symbol = payload.symbol.upper()
    market_price = MOCK_PRICES.get(normalized_symbol, 100.0)
    order_price = payload.price if payload.price is not None else market_price

    holdings = account_state["holdings"]
    cash = float(account_state["cash"])

    status = "filled"
    reason: Optional[str] = None

    if side == "buy":
        total_cost = payload.quantity * order_price
        if cash >= total_cost:
            account_state["cash"] = round(cash - total_cost, 2)
            holdings[normalized_symbol] = holdings.get(normalized_symbol, 0) + payload.quantity
        else:
            status = "rejected"
            reason = "Insufficient cash balance."

    elif side == "sell":
        current_quantity = holdings.get(normalized_symbol, 0)
        if current_quantity >= payload.quantity:
            new_quantity = current_quantity - payload.quantity
            if new_quantity == 0:
                holdings.pop(normalized_symbol)
            else:
                holdings[normalized_symbol] = new_quantity

            account_state["cash"] = round(cash + payload.quantity * order_price, 2)
        else:
            status = "rejected"
            reason = "Insufficient holdings."
    else:
        raise HTTPException(status_code=400, detail="Invalid side")

    order = OrderResponse(
        order_id=str(uuid4()),
        side=side,
        symbol=normalized_symbol,
        quantity=payload.quantity,
        price=order_price,
        status=status,
        reason=reason,
        created_at=now_utc(),
    )

    orders[order.order_id] = order
    return order


@app.post(f"{settings.api_v1_prefix}/orders/buy", response_model=OrderResponse)
def place_buy_order(payload: OrderRequest) -> OrderResponse:
    return create_order("buy", payload)


@app.post(f"{settings.api_v1_prefix}/orders/sell", response_model=OrderResponse)
def place_sell_order(payload: OrderRequest) -> OrderResponse:
    return create_order("sell", payload)


@app.get(f"{settings.api_v1_prefix}/orders/{{order_id}}", response_model=OrderResponse)
def get_order_result(order_id: str) -> OrderResponse:
    order = orders.get(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return order
