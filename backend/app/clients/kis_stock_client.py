from dataclasses import dataclass
from time import sleep
from typing import Any, Optional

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
    retry_attempts: int = 2
    retry_backoff_seconds: float = 0.25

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

        if self._is_domestic_symbol(normalized_symbol):
            return self._get_domestic_current_price(httpx=httpx, symbol=normalized_symbol)

        return self._get_overseas_current_price(httpx=httpx, symbol=normalized_symbol)

    def _get_domestic_current_price(self, *, httpx: Any, symbol: str) -> KISCurrentPriceResult:
        try:
            headers = self.kis_client.build_auth_headers(tr_id="FHKST01010100")
        except KISAuthError as exc:
            raise KISStockApiError(f"Failed to issue KIS access token: {exc}") from exc

        url = f"{self.kis_client.api_base_url.rstrip('/')}/uapi/domestic-stock/v1/quotations/inquire-price"
        params = {
            "fid_cond_mrkt_div_code": "J",
            "fid_input_iscd": symbol,
        }

        data = self._request_json(httpx=httpx, url=url, headers=headers, params=params)
        self._validate_rt_cd(data=data, symbol=symbol, market="domestic")

        output = data.get("output") or data.get("output1")
        if not isinstance(output, dict):
            raise KISStockApiError("KIS domestic stock API response missing 'output' object.")

        raw_price = (
            output.get("stck_prpr")
            or output.get("stck_clpr")
            or output.get("prpr")
            or output.get("last")
        )
        if raw_price is None:
            raise KISStockApiError("Current price is missing in KIS domestic stock API response.")

        return KISCurrentPriceResult(symbol=symbol, price=self._parse_price(raw_price), raw_response=data)

    def _get_overseas_current_price(self, *, httpx: Any, symbol: str) -> KISCurrentPriceResult:
        exchange, parsed_symbol = self._parse_symbol_and_exchange(symbol)
        exchanges = [exchange] if exchange else self._resolve_overseas_exchange_candidates(parsed_symbol)

        try:
            headers = self.kis_client.build_auth_headers(tr_id="HHDFS00000300")
        except KISAuthError as exc:
            raise KISStockApiError(f"Failed to issue KIS access token: {exc}") from exc

        url = f"{self.kis_client.api_base_url.rstrip('/')}/uapi/overseas-price/v1/quotations/price"
        last_message = "Unknown KIS API error."

        for excd in exchanges:
            params = {
                "AUTH": "",
                "EXCD": excd,
                "SYMB": parsed_symbol,
            }

            try:
                data = self._request_json(httpx=httpx, url=url, headers=headers, params=params)
            except KISStockApiInvalidSymbolError as exc:
                last_message = str(exc)
                continue

            rt_cd = str(data.get("rt_cd", "")).strip()
            if rt_cd and rt_cd != "0":
                message = self._extract_kis_message(data)
                last_message = message
                if self._looks_like_symbol_error(message):
                    continue
                raise KISStockApiError(f"KIS overseas stock API error: {message}")

            output = data.get("output") or data.get("output1")
            if not isinstance(output, dict):
                raise KISStockApiError("KIS overseas stock API response missing 'output' object.")

            raw_price = (
                output.get("last")
                or output.get("ovrs_nmix_prpr")
                or output.get("stck_prpr")
                or output.get("prpr")
            )
            if raw_price is None:
                raise KISStockApiError("Current price is missing in KIS overseas stock API response.")

            return KISCurrentPriceResult(
                symbol=parsed_symbol,
                price=self._parse_price(raw_price),
                raw_response=data,
            )

        raise KISStockApiInvalidSymbolError(
            f"Invalid overseas symbol '{parsed_symbol}': {last_message} "
            f"(tried exchanges: {', '.join(exchanges)})"
        )

    def _request_json(
        self,
        *,
        httpx: Any,
        url: str,
        headers: dict[str, str],
        params: dict[str, str],
    ) -> dict[str, Any]:
        attempts = max(0, self.retry_attempts) + 1

        for attempt_index in range(attempts):
            try:
                response = httpx.get(url, headers=headers, params=params, timeout=self.timeout_seconds)
            except httpx.RequestError as exc:
                if attempt_index < attempts - 1:
                    sleep(self.retry_backoff_seconds * (attempt_index + 1))
                    continue
                raise KISStockApiError(f"KIS stock API request failed: {exc}") from exc

            if response.status_code >= 400:
                message = self._extract_error_message(response)
                if self._looks_like_symbol_error(message):
                    raise KISStockApiInvalidSymbolError(message)
                if self._looks_like_rate_limit_error(message) and attempt_index < attempts - 1:
                    sleep(self.retry_backoff_seconds * (attempt_index + 1))
                    continue
                raise KISStockApiError(f"KIS stock API request failed ({response.status_code}): {message}")

            try:
                data = response.json()
            except ValueError as exc:
                raise KISStockApiError("KIS stock API response is not valid JSON.") from exc

            if not isinstance(data, dict):
                raise KISStockApiError("KIS stock API response JSON is not an object.")

            rt_cd = str(data.get("rt_cd", "")).strip()
            if rt_cd and rt_cd != "0":
                message = self._extract_kis_message(data)
                if self._looks_like_rate_limit_error(message) and attempt_index < attempts - 1:
                    sleep(self.retry_backoff_seconds * (attempt_index + 1))
                    continue

            return data

        raise KISStockApiError("KIS stock API retry attempts exceeded.")

    def _validate_rt_cd(self, *, data: dict[str, Any], symbol: str, market: str) -> None:
        rt_cd = str(data.get("rt_cd", "")).strip()
        if rt_cd and rt_cd != "0":
            message = self._extract_kis_message(data)
            if self._looks_like_symbol_error(message):
                raise KISStockApiInvalidSymbolError(f"Invalid symbol '{symbol}': {message}")
            raise KISStockApiError(f"KIS {market} stock API error: {message}")

    @staticmethod
    def _parse_symbol_and_exchange(symbol: str) -> tuple[Optional[str], str]:
        if ":" not in symbol:
            return None, symbol

        exchange, raw_symbol = symbol.split(":", 1)
        normalized_exchange = exchange.strip().upper()
        normalized_symbol = raw_symbol.strip().upper()
        if not normalized_exchange or not normalized_symbol:
            raise KISStockApiInvalidSymbolError(
                f"Invalid symbol format '{symbol}'. Use format like 'NAS:AAPL'."
            )

        return normalized_exchange, normalized_symbol

    @staticmethod
    def _resolve_overseas_exchange_candidates(symbol: str) -> list[str]:
        # KIS overseas quote EXCD codes (examples_user/overseas_stock):
        # NAS/NYS/AMS/HKS/SHS/SZS/TSE/HSX/HNX
        if symbol.isalpha():
            return ["NAS", "NYS", "AMS"]
        if symbol.isdigit():
            return ["HKS", "SHS", "SZS"]
        return ["NAS", "NYS", "AMS", "HKS", "SHS", "SZS", "TSE", "HSX", "HNX"]

    @staticmethod
    def _is_domestic_symbol(symbol: str) -> bool:
        return symbol.isdigit() and len(symbol) == 6

    @staticmethod
    def _parse_price(value: Any) -> int:
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(round(value))

        text = str(value).strip().replace(",", "")
        if not text:
            raise KISStockApiError("Current price is empty in KIS stock API response.")

        try:
            return int(text)
        except ValueError:
            try:
                return int(round(float(text)))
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
            "symb",
            "ticker",
        ]
        return any(keyword in lowered for keyword in keywords)

    @staticmethod
    def _looks_like_rate_limit_error(message: str) -> bool:
        lowered = message.lower()
        keywords = [
            "초당 거래건수",
            "too many requests",
            "rate limit",
            "호출량",
            "request limit",
        ]
        return any(keyword in lowered for keyword in keywords)
