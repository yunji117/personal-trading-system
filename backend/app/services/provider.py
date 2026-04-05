from functools import lru_cache

from ..clients.kis_account_client import KoreaInvestmentAccountApiClient
from ..clients.kis_auth_client import KoreaInvestmentAuthClient
from ..clients.kis_client import KoreaInvestmentApiClient
from ..clients.kis_order_client import KoreaInvestmentOrderApiClient
from ..clients.kis_stock_client import KoreaInvestmentStockApiClient
from ..config import settings
from .account.mock_service import MockAccountService
from .account.real_service import RealAccountService
from .auth.token_manager import KISTokenManager
from .interfaces import AccountService, OrderService, StockService
from .order.mock_service import MockOrderService
from .order.real_service import RealOrderService
from .stock.mock_service import MockStockService
from .stock.real_service import RealStockService


@lru_cache
def get_kis_auth_client() -> KoreaInvestmentAuthClient:
    return KoreaInvestmentAuthClient(
        api_base_url=settings.kis_api_base_url,
        app_key=settings.kis_app_key or "",
        app_secret=settings.kis_app_secret or "",
    )


@lru_cache
def get_kis_token_manager() -> KISTokenManager:
    return KISTokenManager(auth_client=get_kis_auth_client())


@lru_cache
def get_kis_client() -> KoreaInvestmentApiClient:
    return KoreaInvestmentApiClient(
        api_base_url=settings.kis_api_base_url,
        app_key=settings.kis_app_key or "",
        app_secret=settings.kis_app_secret or "",
        account_no=settings.kis_account_no or "",
        token_provider=get_kis_token_manager(),
    )


@lru_cache
def get_kis_stock_api_client() -> KoreaInvestmentStockApiClient:
    return KoreaInvestmentStockApiClient(kis_client=get_kis_client())


@lru_cache
def get_kis_account_api_client() -> KoreaInvestmentAccountApiClient:
    return KoreaInvestmentAccountApiClient(kis_client=get_kis_client())


@lru_cache
def get_kis_order_api_client() -> KoreaInvestmentOrderApiClient:
    return KoreaInvestmentOrderApiClient(kis_client=get_kis_client())


@lru_cache
def get_stock_service() -> StockService:
    if settings.use_mock:
        return MockStockService()

    return RealStockService(get_kis_stock_api_client())


@lru_cache
def get_account_service() -> AccountService:
    if settings.use_mock:
        return MockAccountService()

    return RealAccountService(get_kis_account_api_client())


@lru_cache
def get_order_service() -> OrderService:
    if settings.use_mock:
        return MockOrderService()

    return RealOrderService(get_kis_order_api_client())
