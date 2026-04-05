from functools import lru_cache

from ..clients.kis_client import KoreaInvestmentApiClient
from ..config import settings
from .account.mock_service import MockAccountService
from .account.real_service import RealAccountService
from .interfaces import AccountService, OrderService, StockService
from .order.mock_service import MockOrderService
from .order.real_service import RealOrderService
from .stock.mock_service import MockStockService
from .stock.real_service import RealStockService


@lru_cache
def get_kis_client() -> KoreaInvestmentApiClient:
    return KoreaInvestmentApiClient(
        api_base_url=settings.api_base_url,
        app_key=settings.app_key or "",
        app_secret=settings.app_secret or "",
        account_no=settings.account_no or "",
    )


@lru_cache
def get_stock_service() -> StockService:
    if settings.use_mock:
        return MockStockService()

    return RealStockService(get_kis_client())


@lru_cache
def get_account_service() -> AccountService:
    if settings.use_mock:
        return MockAccountService()

    return RealAccountService(get_kis_client())


@lru_cache
def get_order_service() -> OrderService:
    if settings.use_mock:
        return MockOrderService()

    return RealOrderService(get_kis_client())
