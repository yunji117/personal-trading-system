from dataclasses import dataclass
from time import sleep
from typing import Any, Optional

from .kis_auth_client import KISAuthError
from .kis_client import KoreaInvestmentApiClient


class KISAccountApiError(RuntimeError):
    """Raised when KIS account-balance API call fails."""


class KISAccountApiConfigError(ValueError):
    """Raised when account-related configuration is invalid."""


@dataclass
class KISAccountHoldingItem:
    symbol: str
    name: str
    quantity: int
    avg_price: float
    current_price: float
    profit_loss: float


@dataclass
class KISAccountBalanceResult:
    total_asset: float
    cash: float
    profit_loss: float
    holdings: list[KISAccountHoldingItem]
    raw_response: dict[str, Any]


@dataclass
class KoreaInvestmentAccountApiClient:
    kis_client: KoreaInvestmentApiClient
    timeout_seconds: float = 10.0
    retry_attempts: int = 2
    retry_backoff_seconds: float = 0.35

    def get_account_balance(self) -> KISAccountBalanceResult:
        cano, acnt_prdt_cd = self._parse_account_number(self.kis_client.account_no)

        try:
            import httpx
        except ImportError as exc:
            raise KISAccountApiError(
                "httpx is required for KIS account API calls. "
                "Install backend dependencies again (pip install -r requirements.txt)."
            ) from exc

        try:
            headers = self.kis_client.build_auth_headers(tr_id=self._resolve_tr_id())
        except KISAuthError as exc:
            raise KISAccountApiError(f"Failed to issue KIS access token: {exc}") from exc

        url = f"{self.kis_client.api_base_url.rstrip('/')}/uapi/domestic-stock/v1/trading/inquire-balance"
        params = {
            "CANO": cano,
            "ACNT_PRDT_CD": acnt_prdt_cd,
            "AFHR_FLPR_YN": "N",
            "OFL_YN": "",
            "INQR_DVSN": "02",
            "UNPR_DVSN": "01",
            "FUND_STTL_ICLD_YN": "N",
            "FNCG_AMT_AUTO_RDPT_YN": "N",
            "PRCS_DVSN": "01",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": "",
        }

        data = self._request_account_balance_json(
            httpx=httpx,
            url=url,
            headers=headers,
            params=params,
        )

        holdings = self._parse_holdings(data.get("output1"))
        summary = self._extract_summary(data.get("output2"))

        cash = self._pick_float(summary, ["dnca_tot_amt", "dnca_tot", "cash"], default=0.0)
        profit_loss = self._pick_float(
            summary,
            ["evlu_pfls_smtl_amt", "tot_evlu_pfls_amt", "evlu_pfls_amt", "profit_loss"],
            default=sum(item.profit_loss for item in holdings),
        )
        total_asset = self._pick_float(
            summary,
            ["tot_evlu_amt", "tot_asst_amt", "total_asset"],
            default=cash + sum(item.current_price * item.quantity for item in holdings),
        )

        return KISAccountBalanceResult(
            total_asset=total_asset,
            cash=cash,
            profit_loss=profit_loss,
            holdings=holdings,
            raw_response=data,
        )

    def _request_account_balance_json(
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
                raise KISAccountApiError(f"KIS account API request failed: {exc}") from exc

            if response.status_code >= 400:
                message = self._extract_error_message(response)
                if self._looks_like_rate_limit_error(message) and attempt_index < attempts - 1:
                    sleep(self.retry_backoff_seconds * (attempt_index + 1))
                    continue

                raise KISAccountApiError(
                    f"KIS account API request failed ({response.status_code}): {message}"
                )

            try:
                data = response.json()
            except ValueError as exc:
                raise KISAccountApiError("KIS account API response is not valid JSON.") from exc

            rt_cd = str(data.get("rt_cd", "")).strip()
            if rt_cd and rt_cd != "0":
                message = self._extract_kis_message(data)
                if self._looks_like_rate_limit_error(message) and attempt_index < attempts - 1:
                    sleep(self.retry_backoff_seconds * (attempt_index + 1))
                    continue

                if self._looks_like_account_error(message):
                    raise KISAccountApiConfigError(message)

                raise KISAccountApiError(f"KIS account API error: {message}")

            if not isinstance(data, dict):
                raise KISAccountApiError("KIS account API response JSON is not an object.")

            return data

        raise KISAccountApiError("KIS account API retry attempts exceeded.")

    def _parse_holdings(self, raw_output1: Any) -> list[KISAccountHoldingItem]:
        if not isinstance(raw_output1, list):
            return []

        items: list[KISAccountHoldingItem] = []
        for raw in raw_output1:
            if not isinstance(raw, dict):
                continue

            quantity = self._to_int(raw.get("hldg_qty") or raw.get("hold_qty") or raw.get("quantity"), default=0)
            if quantity <= 0:
                continue

            symbol = str(raw.get("pdno") or raw.get("mksc_shrn_iscd") or raw.get("symbol") or "").strip()
            name = str(raw.get("prdt_name") or raw.get("hts_kor_isnm") or raw.get("name") or "").strip()
            avg_price = self._to_float(raw.get("pchs_avg_pric") or raw.get("avg_price"), default=0.0)
            current_price = self._to_float(raw.get("prpr") or raw.get("stck_prpr") or raw.get("current_price"), default=0.0)
            profit_loss = self._to_float(raw.get("evlu_pfls_amt") or raw.get("profit_loss"), default=0.0)

            if profit_loss == 0.0 and quantity > 0:
                profit_loss = (current_price - avg_price) * quantity

            items.append(
                KISAccountHoldingItem(
                    symbol=symbol,
                    name=name,
                    quantity=quantity,
                    avg_price=avg_price,
                    current_price=current_price,
                    profit_loss=profit_loss,
                )
            )

        return items

    @staticmethod
    def _extract_summary(raw_output2: Any) -> dict[str, Any]:
        if isinstance(raw_output2, dict):
            return raw_output2
        if isinstance(raw_output2, list) and raw_output2 and isinstance(raw_output2[0], dict):
            return raw_output2[0]
        return {}

    @staticmethod
    def _pick_float(source: dict[str, Any], keys: list[str], default: float) -> float:
        for key in keys:
            if key in source:
                return KoreaInvestmentAccountApiClient._to_float(source.get(key), default=default)
        return default

    @staticmethod
    def _to_float(value: Any, default: float) -> float:
        if isinstance(value, (int, float)):
            return float(value)

        text = str(value).strip().replace(",", "")
        if not text:
            return default
        try:
            return float(text)
        except ValueError:
            return default

    @staticmethod
    def _to_int(value: Any, default: int) -> int:
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value)

        text = str(value).strip().replace(",", "")
        if not text:
            return default
        try:
            return int(text)
        except ValueError:
            try:
                return int(float(text))
            except ValueError:
                return default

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
            return KoreaInvestmentAccountApiClient._extract_kis_message(data)
        return str(data)

    @staticmethod
    def _looks_like_account_error(message: str) -> bool:
        lowered = message.lower()
        keywords = [
            "계좌",
            "account",
            "cano",
            "acnt",
            "acnt_prdt_cd",
            "계좌번호",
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

    @staticmethod
    def _parse_account_number(account_no: str) -> tuple[str, str]:
        normalized = account_no.strip()
        if not normalized:
            raise KISAccountApiConfigError("KIS_ACCOUNT_NO is empty.")

        if "-" in normalized:
            parts = normalized.split("-")
            if len(parts) != 2:
                raise KISAccountApiConfigError(
                    f"Invalid KIS_ACCOUNT_NO format: '{account_no}'. Expected '12345678-01'."
                )
            cano = parts[0].strip()
            acnt_prdt_cd = parts[1].strip()
        else:
            digits_only = "".join(ch for ch in normalized if ch.isdigit())
            if len(digits_only) < 10:
                raise KISAccountApiConfigError(
                    f"Invalid KIS_ACCOUNT_NO format: '{account_no}'. Expected at least 10 digits."
                )
            cano = digits_only[:8]
            acnt_prdt_cd = digits_only[8:10]

        if not (cano.isdigit() and len(cano) == 8 and acnt_prdt_cd.isdigit() and len(acnt_prdt_cd) == 2):
            raise KISAccountApiConfigError(
                f"Invalid KIS_ACCOUNT_NO format: '{account_no}'. Expected '12345678-01'."
            )

        return cano, acnt_prdt_cd

    def _resolve_tr_id(self) -> str:
        base_url = self.kis_client.api_base_url.lower()
        if "openapivts" in base_url:
            return "VTTC8434R"
        return "TTTC8434R"
