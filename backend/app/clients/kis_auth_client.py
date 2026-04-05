from dataclasses import dataclass
from typing import Any, Optional


class KISAuthError(RuntimeError):
    """Raised when KIS authentication request fails."""


@dataclass
class KISAccessTokenResult:
    access_token: str
    token_type: str
    expires_in: int
    access_token_expired_at: Optional[str]
    raw_response: dict[str, Any]


@dataclass
class KoreaInvestmentAuthClient:
    api_base_url: str
    app_key: str
    app_secret: str
    timeout_seconds: float = 10.0

    def issue_access_token(self) -> KISAccessTokenResult:
        try:
            import httpx
        except ImportError as exc:
            raise KISAuthError(
                "httpx is required for KIS auth requests. "
                "Install backend dependencies again (pip install -r requirements.txt)."
            ) from exc

        url = f"{self.api_base_url.rstrip('/')}/oauth2/tokenP"
        payload = {
            "grant_type": "client_credentials",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
        }
        headers = {
            "content-type": "application/json; charset=utf-8",
        }

        try:
            response = httpx.post(url, json=payload, headers=headers, timeout=self.timeout_seconds)
        except httpx.RequestError as exc:
            raise KISAuthError(f"KIS token request failed: {exc}") from exc

        if response.status_code >= 400:
            raise KISAuthError(
                f"KIS token request failed ({response.status_code}): {self._extract_error_message(response)}"
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise KISAuthError("KIS token response is not valid JSON.") from exc

        access_token = str(data.get("access_token", "")).strip()
        if not access_token:
            raise KISAuthError("KIS token response does not include 'access_token'.")

        token_type = str(data.get("token_type", "Bearer")).strip() or "Bearer"
        expires_in = self._parse_int(data.get("expires_in"), default=0)
        access_token_expired_at = data.get("access_token_token_expired") or data.get("access_token_expired")

        return KISAccessTokenResult(
            access_token=access_token,
            token_type=token_type,
            expires_in=expires_in,
            access_token_expired_at=str(access_token_expired_at) if access_token_expired_at else None,
            raw_response=data,
        )

    @staticmethod
    def _parse_int(value: Any, default: int) -> int:
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _extract_error_message(response: Any) -> str:
        try:
            data = response.json()
        except ValueError:
            return response.text.strip() or "Unknown error"

        for key in ("msg1", "message", "error_description", "error"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value

        return str(data)
