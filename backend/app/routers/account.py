from fastapi import APIRouter, HTTPException

from ..schemas import AccountBalanceResponse
from ..services.provider import get_account_service

router = APIRouter(prefix="/api/account", tags=["account"])


@router.get("/balance", response_model=AccountBalanceResponse)
def get_account_balance() -> AccountBalanceResponse:
    try:
        return get_account_service().get_balance()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from None
