from dataclasses import dataclass
from typing import Any

from .kis_auth_client import KISAuthError
from .kis_client import KoreaInvestmentApiClient


class KISStockApiError(RuntimeError):
    """Raised when KIS stock current-price API call fails."""


class KISStockApiInvalidSymbolError(ValueError):
    """Raised when symbol is invalid for KIS current-price API."""


@dataclass
class KISCurrentPriceResult:
    symbol: str
    price: int
    raw_response: dict[str, Any]


@dataclass
class KoreaInvestmentStockApiClient:
    kis_client: KoreaInvestmentApiClient
    timeout_seconds: float = 10.0

    def get_current_price(self, symbol: str) -> KISCurrentPriceResult:
        normalized_symbol = symbol.strip().upper()
        if not normalized_symbol:
            raise KISStockApiInvalidSymbolError("Symbol is required.")

        try:
            import httpx
        except ImportError as exc:
            raise KISStockApiError(
                "httpx is required for KIS stock API calls. "
                "Install backend dependencies again (pip install -r requirements.txt)."
            ) from exc

        try:
            headers = self.kis_client.build_auth_headers(tr_id="FHKST01010100")
        except KISAuthError as exc:
            raise KISStockApiError(f"Failed to issue KIS access token: {exc}") from exc

        url = f"{self.kis_client.api_base_url.rstrip('/')}/uapi/domestic-stock/v1/quotations/inquire-price"
        params = {
            "fid_cond_mrkt_div_code": "J",
            "fid_input_iscd": normalized_symbol,
        }

        try:
            response = httpx.get(url, headers=headers, params=params, timeout=self.timeout_seconds)
        except httpx.RequestError as exc:
            raise KISStockApiError(f"KIS stock API request failed: {exc}") from exc

        if response.status_code >= 400:
            raise KISStockApiError(
                f"KIS stock API request failed ({response.status_code}): {self._extract_error_message(response)}"
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise KISStockApiError("KIS stock API response is not valid JSON.") from exc

        rt_cd = str(data.get("rt_cd", "")).strip()
        if rt_cd and rt_cd != "0":
            message = self._extract_kis_message(data)
            if self._looks_like_symbol_error(message):
                raise KISStockApiInvalidSymbolError(
                    f"Invalid symbol '{normalized_symbol}': {message}"
                )

            raise KISStockApiError(f"KIS stock API error: {message}")

        output = data.get("output") or data.get("output1")
        if not isinstance(output, dict):
            raise KISStockApiError("KIS stock API response missing 'output' object.")

        raw_price = (
            output.get("stck_prpr")
            or output.get("stck_clpr")
            or output.get("prpr")
            or output.get("last")
        )
        if raw_price is None:
            raise KISStockApiError("Current price is missing in KIS stock API response.")

        price = self._parse_price(raw_price)
        return KISCurrentPriceResult(symbol=normalized_symbol, price=price, raw_response=data)

    @staticmethod
    def _parse_price(value: Any) -> int:
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value)

        text = str(value).strip().replace(",", "")
        if not text:
            raise KISStockApiError("Current price is empty in KIS stock API response.")

        try:
            return int(text)
        except ValueError:
            try:
                return int(float(text))
            except ValueError as exc:
                raise KISStockApiError(
                    f"Could not parse current price from KIS response value: {value}"
                ) from exc

    @staticmethod
    def _extract_kis_message(data: dict[str, Any]) -> str:
        for key in ("msg1", "message", "error_description", "error"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value

        return "Unknown KIS API error."

    @staticmethod
    def _extract_error_message(response: Any) -> str:
        try:
            data = response.json()
        except ValueError:
            return response.text.strip() or "Unknown error"

        if isinstance(data, dict):
            return KoreaInvestmentStockApiClient._extract_kis_message(data)

        return str(data)

    @staticmethod
    def _looks_like_symbol_error(message: str) -> bool:
        lowered = message.lower()
        keywords = [
            "종목코드",
            "종목 코드",
            "유효하지",
            "없는",
            "invalid symbol",
            "invalid code",
            "not found",
        ]
        return any(keyword in lowered for keyword in keywords)
