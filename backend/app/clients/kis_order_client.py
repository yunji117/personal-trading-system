from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Literal

from .kis_auth_client import KISAuthError
from .kis_client import KoreaInvestmentApiClient

logger = logging.getLogger(__name__)


class KISOrderApiError(RuntimeError):
    """Raised when KIS order API call fails."""


class KISOrderApiConfigError(ValueError):
    """Raised when order-related configuration is invalid."""


class KISOrderApiValidationError(ValueError):
    """Raised when order input is invalid."""


@dataclass
class KISOrderResult:
    order_id: str
    symbol: str
    order_type: Literal["BUY", "SELL"]
    quantity: int
    price: float
    status: Literal["SUCCESS", "FAILED"]
    message: str
    created_at: datetime
    raw_response: dict[str, Any]


@dataclass
class KoreaInvestmentOrderApiClient:
    kis_client: KoreaInvestmentApiClient
    timeout_seconds: float = 10.0

    def submit_limit_order(self, *, symbol: str, order_type: str, quantity: int, price: float) -> KISOrderResult:
        normalized_symbol = symbol.strip().upper()
        normalized_order_type = order_type.strip().upper()

        self._validate_order_input(
            symbol=normalized_symbol,
            order_type=normalized_order_type,
            quantity=quantity,
            price=price,
        )

        cano, acnt_prdt_cd = self._parse_account_number(self.kis_client.account_no)

        try:
            import httpx
        except ImportError as exc:
            raise KISOrderApiError(
                "httpx is required for KIS order API calls. "
                "Install backend dependencies again (pip install -r requirements.txt)."
            ) from exc

        tr_id = self._resolve_tr_id(normalized_order_type)

        try:
            headers = self.kis_client.build_auth_headers(tr_id=tr_id)
        except KISAuthError as exc:
            raise KISOrderApiError(f"Failed to issue KIS access token: {exc}") from exc

        url = f"{self.kis_client.api_base_url.rstrip('/')}/uapi/domestic-stock/v1/trading/order-cash"
        payload = {
            "CANO": cano,
            "ACNT_PRDT_CD": acnt_prdt_cd,
            "PDNO": normalized_symbol,
            "ORD_DVSN": "00",  # limit order only
            "ORD_QTY": str(quantity),
            "ORD_UNPR": str(int(price)),
        }

        logger.info(
            "Submitting KIS %s limit order: symbol=%s quantity=%s price=%s",
            normalized_order_type,
            normalized_symbol,
            quantity,
            int(price),
        )

        try:
            response = httpx.post(url, headers=headers, json=payload, timeout=self.timeout_seconds)
        except httpx.RequestError as exc:
            raise KISOrderApiError(f"KIS order API request failed: {exc}") from exc

        if response.status_code >= 400:
            message = self._extract_error_message(response)
            if self._looks_like_validation_error(message):
                raise KISOrderApiValidationError(message)
            if self._looks_like_account_error(message):
                raise KISOrderApiConfigError(message)
            raise KISOrderApiError(f"KIS order API request failed ({response.status_code}): {message}")

        try:
            data = response.json()
        except ValueError as exc:
            raise KISOrderApiError("KIS order API response is not valid JSON.") from exc

        rt_cd = str(data.get("rt_cd", "")).strip()
        if rt_cd and rt_cd != "0":
            message = self._extract_kis_message(data)
            if self._looks_like_validation_error(message):
                raise KISOrderApiValidationError(message)
            if self._looks_like_account_error(message):
                raise KISOrderApiConfigError(message)
            raise KISOrderApiError(f"KIS order API error: {message}")

        output = data.get("output")
        if not isinstance(output, dict):
            output = data.get("output1") if isinstance(data.get("output1"), dict) else {}

        order_id = str(output.get("ODNO") or output.get("odno") or output.get("order_id") or "").strip()
        if not order_id:
            timestamp = datetime.now(tz=timezone.utc).strftime("%Y%m%d%H%M%S")
            order_id = f"kis-order-{timestamp}"

        return KISOrderResult(
            order_id=order_id,
            symbol=normalized_symbol,
            order_type=normalized_order_type,
            quantity=quantity,
            price=float(int(price)),
            status="SUCCESS",
            message=self._extract_kis_message(data) or "Order request submitted successfully.",
            created_at=datetime.now(tz=timezone.utc),
            raw_response=data,
        )

    @staticmethod
    def _validate_order_input(symbol: str, order_type: str, quantity: int, price: float) -> None:
        if order_type not in {"BUY", "SELL"}:
            raise KISOrderApiValidationError("order_type must be either BUY or SELL.")
        if not symbol:
            raise KISOrderApiValidationError("symbol is required.")
        if not (symbol.isdigit() and len(symbol) == 6):
            raise KISOrderApiValidationError(
                f"Invalid symbol '{symbol}'. KIS domestic order expects a 6-digit stock code."
            )
        if quantity <= 0:
            raise KISOrderApiValidationError("quantity must be greater than 0.")
        if price <= 0:
            raise KISOrderApiValidationError("price must be greater than 0.")
        if int(price) != price:
            raise KISOrderApiValidationError("price must be an integer KRW value for limit order.")

    @staticmethod
    def _parse_account_number(account_no: str) -> tuple[str, str]:
        normalized = account_no.strip()
        if not normalized:
            raise KISOrderApiConfigError("KIS_ACCOUNT_NO is empty.")

        if "-" in normalized:
            parts = normalized.split("-")
            if len(parts) != 2:
                raise KISOrderApiConfigError(
                    f"Invalid KIS_ACCOUNT_NO format: '{account_no}'. Expected '12345678-01'."
                )
            cano = parts[0].strip()
            acnt_prdt_cd = parts[1].strip()
        else:
            digits_only = "".join(ch for ch in normalized if ch.isdigit())
            if len(digits_only) < 10:
                raise KISOrderApiConfigError(
                    f"Invalid KIS_ACCOUNT_NO format: '{account_no}'. Expected at least 10 digits."
                )
            cano = digits_only[:8]
            acnt_prdt_cd = digits_only[8:10]

        if not (cano.isdigit() and len(cano) == 8 and acnt_prdt_cd.isdigit() and len(acnt_prdt_cd) == 2):
            raise KISOrderApiConfigError(
                f"Invalid KIS_ACCOUNT_NO format: '{account_no}'. Expected '12345678-01'."
            )

        return cano, acnt_prdt_cd

    def _resolve_tr_id(self, order_type: str) -> str:
        base_url = self.kis_client.api_base_url.lower()
        is_virtual = "openapivts" in base_url

        if order_type == "BUY":
            return "VTTC0802U" if is_virtual else "TTTC0802U"
        return "VTTC0801U" if is_virtual else "TTTC0801U"

    @staticmethod
    def _extract_kis_message(data: dict[str, Any]) -> str:
        for key in ("msg1", "message", "error_description", "error"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value
        return "Order request submitted successfully."

    @staticmethod
    def _extract_error_message(response: Any) -> str:
        try:
            data = response.json()
        except ValueError:
            return response.text.strip() or "Unknown error"

        if isinstance(data, dict):
            return KoreaInvestmentOrderApiClient._extract_kis_message(data)

        return str(data)

    @staticmethod
    def _looks_like_validation_error(message: str) -> bool:
        lowered = message.lower()
        keywords = [
            "종목",
            "symbol",
            "pdno",
            "수량",
            "quantity",
            "ord_qty",
            "가격",
            "price",
            "ord_unpr",
            "주문가능",
            "주문 가능",
            "invalid",
        ]
        return any(keyword in lowered for keyword in keywords)

    @staticmethod
    def _looks_like_account_error(message: str) -> bool:
        lowered = message.lower()
        keywords = [
            "계좌",
            "계좌번호",
            "account",
            "cano",
            "acnt",
            "acnt_prdt_cd",
        ]
        return any(keyword in lowered for keyword in keywords)
