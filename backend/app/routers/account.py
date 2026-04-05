from fastapi import APIRouter

from ..schemas import AccountBalanceResponse
from ..services.account_service import get_mock_account_balance

router = APIRouter(prefix="/api/account", tags=["account"])


@router.get("/balance", response_model=AccountBalanceResponse)
def get_account_balance() -> AccountBalanceResponse:
    return get_mock_account_balance()
