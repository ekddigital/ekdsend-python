"""
EKDSend Voice API Resource

Calls live at /calls; cancelling a queued call is DELETE /voice/{id}.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, TYPE_CHECKING

from ekdsend.types import VoiceCall, PaginatedResponse


if TYPE_CHECKING:
    from ekdsend.client import EKDSend, AsyncEKDSend


def _create_payload(
    *,
    to: str,
    message: Optional[str] = None,
    audio_url: Optional[str] = None,
    from_number: Optional[str] = None,
) -> Dict[str, Any]:
    if not message and not audio_url:
        raise ValueError("Either message or audio_url is required")
    payload = {
        "to": to,
        "message": message,
        "audioUrl": audio_url,
        "from": from_number,
    }
    return {k: v for k, v in payload.items() if v is not None}


def _call(data: Dict[str, Any]) -> VoiceCall:
    return VoiceCall(
        id=data["id"],
        status=data["status"],
        to=data.get("to") or "",
        from_number=data.get("from"),
        direction=data.get("direction"),
        duration=data.get("duration"),
        created_at=data.get("createdAt"),
        started_at=data.get("startedAt"),
        ended_at=data.get("endedAt"),
    )


def _list_params(
    *,
    page: int = 1,
    limit: int = 25,
    status: Optional[str] = None,
    direction: Optional[str] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
) -> Dict[str, Any]:
    params = {
        "page": page,
        "limit": limit,
        "status": status,
        "direction": direction,
        "start": start,
        "end": end,
    }
    return {k: v for k, v in params.items() if v is not None}


def _page(response: Dict[str, Any]) -> PaginatedResponse[VoiceCall]:
    paging = response["pagination"]
    return PaginatedResponse[VoiceCall](
        data=[_call(item) for item in response["data"]],
        total=paging["total"],
        limit=paging["limit"],
        page=paging["page"],
        has_more=paging["page"] < paging["pages"],
    )


class VoiceAPI:
    """Synchronous Voice API"""

    def __init__(self, client: "EKDSend"):
        self._client = client

    def create(self, **params: Any) -> VoiceCall:
        """
        Place a voice call.

        Args:
            to: Recipient number (E.164)
            message: Text read out to the person
            audio_url: Audio file to play instead of message
            from_number: Caller ID you own (optional)
        """
        payload = _create_payload(**params)
        return _call(self._client.request("POST", "/calls", json=payload))

    def get(self, call_id: str) -> VoiceCall:
        """Get a call by ID."""
        return _call(self._client.request("GET", f"/calls/{call_id}"))

    def list(self, **filters: Any) -> PaginatedResponse[VoiceCall]:
        """List calls. Filters: page, limit, status, direction, start, end."""
        params = _list_params(**filters)
        return _page(self._client.request("GET", "/calls", params=params))

    def cancel(self, call_id: str) -> None:
        """Cancel a call that has not been dialled yet."""
        self._client.request("DELETE", f"/voice/{call_id}")


class AsyncVoiceAPI:
    """Asynchronous Voice API"""

    def __init__(self, client: "AsyncEKDSend"):
        self._client = client

    async def create(self, **params: Any) -> VoiceCall:
        """Place a voice call. Same arguments as VoiceAPI.create."""
        payload = _create_payload(**params)
        return _call(await self._client.request("POST", "/calls", json=payload))

    async def get(self, call_id: str) -> VoiceCall:
        """Get a call by ID."""
        return _call(await self._client.request("GET", f"/calls/{call_id}"))

    async def list(self, **filters: Any) -> PaginatedResponse[VoiceCall]:
        """List calls. Same filters as VoiceAPI.list."""
        params = _list_params(**filters)
        return _page(await self._client.request("GET", "/calls", params=params))

    async def cancel(self, call_id: str) -> None:
        """Cancel a call that has not been dialled yet."""
        await self._client.request("DELETE", f"/voice/{call_id}")
