from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import Optional

from ...clients.kis_auth_client import KISAccessTokenResult, KISAuthError, KoreaInvestmentAuthClient


@dataclass
class KISTokenSnapshot:
    access_token: Optional[str]
    token_type: Optional[str]
    expires_at: Optional[datetime]
    is_expired: bool


class KISTokenManager:
    """
    In-memory token manager for KIS Open API.
    - Issues token on demand.
    - Reuses token while valid.
    - Refreshes token when expired (or close to expiration).
    """

    def __init__(
        self,
        auth_client: KoreaInvestmentAuthClient,
        refresh_margin_seconds: int = 60,
        default_ttl_seconds: int = 3600,
    ) -> None:
        self._auth_client = auth_client
        self._refresh_margin_seconds = refresh_margin_seconds
        self._default_ttl_seconds = default_ttl_seconds

        self._lock = Lock()
        self._access_token: Optional[str] = None
        self._token_type: Optional[str] = None
        self._expires_at: Optional[datetime] = None

    def get_access_token(self, force_refresh: bool = False) -> str:
        if force_refresh or self._is_refresh_required():
            with self._lock:
                if force_refresh or self._is_refresh_required():
                    self._refresh_token()

        if not self._access_token:
            raise KISAuthError("KIS access token is unavailable after refresh.")

        return self._access_token

    def get_authorization_header(self, force_refresh: bool = False) -> str:
        token = self.get_access_token(force_refresh=force_refresh)
        token_type = self._token_type or "Bearer"
        return f"{token_type} {token}"

    def get_cached_token(self) -> Optional[str]:
        return self._access_token

    def get_token_snapshot(self) -> KISTokenSnapshot:
        return KISTokenSnapshot(
            access_token=self._access_token,
            token_type=self._token_type,
            expires_at=self._expires_at,
            is_expired=self._is_expired(),
        )

    def _refresh_token(self) -> None:
        token_result = self._auth_client.issue_access_token()
        expires_at = self._resolve_expires_at(token_result)

        self._access_token = token_result.access_token
        self._token_type = token_result.token_type
        self._expires_at = expires_at

    def _resolve_expires_at(self, token_result: KISAccessTokenResult) -> datetime:
        parsed_expired_at = self._parse_expired_at(token_result.access_token_expired_at)
        if parsed_expired_at is not None:
            return parsed_expired_at

        if token_result.expires_in > 0:
            return datetime.now(tz=timezone.utc) + timedelta(seconds=token_result.expires_in)

        return datetime.now(tz=timezone.utc) + timedelta(seconds=self._default_ttl_seconds)

    @staticmethod
    def _parse_expired_at(raw_value: Optional[str]) -> Optional[datetime]:
        if not raw_value:
            return None

        value = raw_value.strip()
        if not value:
            return None

        normalized = value.replace("Z", "+00:00")

        try:
            parsed = datetime.fromisoformat(normalized)
        except ValueError:
            parsed = None

        if parsed is None:
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y%m%d%H%M%S"):
                try:
                    parsed = datetime.strptime(value, fmt)
                    break
                except ValueError:
                    continue

        if parsed is None:
            return None

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed.astimezone(timezone.utc)

    def _is_expired(self) -> bool:
        if self._expires_at is None:
            return True

        return datetime.now(tz=timezone.utc) >= self._expires_at

    def _is_refresh_required(self) -> bool:
        if not self._access_token or self._expires_at is None:
            return True

        refresh_at = self._expires_at - timedelta(seconds=self._refresh_margin_seconds)
        return datetime.now(tz=timezone.utc) >= refresh_at
