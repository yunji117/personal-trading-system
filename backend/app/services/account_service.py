from ..schemas import AccountBalanceResponse, AccountHoldingResponse

# NOTE:
# Keep this service boundary stable and only replace the internals when
# connecting a real brokerage API in the future.

MOCK_ACCOUNT_SUMMARY = {
    "total_asset": 1_500_000,
    "cash": 500_000,
    "profit_loss": 45_000,
}

MOCK_HOLDINGS = [
    {
        "symbol": "005930",
        "name": "삼성전자",
        "quantity": 10,
        "avg_price": 70000,
        "current_price": 72000,
    },
    {
        "symbol": "TSLA",
        "name": "테슬라",
        "quantity": 2,
        "avg_price": 230,
        "current_price": 250,
    },
]


def get_mock_account_balance() -> AccountBalanceResponse:
    holdings: list[AccountHoldingResponse] = []
    for item in MOCK_HOLDINGS:
        profit_loss = (item["current_price"] - item["avg_price"]) * item["quantity"]
        holdings.append(
            AccountHoldingResponse(
                symbol=item["symbol"],
                name=item["name"],
                quantity=item["quantity"],
                avg_price=item["avg_price"],
                current_price=item["current_price"],
                profit_loss=profit_loss,
            )
        )

    return AccountBalanceResponse(
        total_asset=MOCK_ACCOUNT_SUMMARY["total_asset"],
        cash=MOCK_ACCOUNT_SUMMARY["cash"],
        profit_loss=MOCK_ACCOUNT_SUMMARY["profit_loss"],
        holdings=holdings,
    )
