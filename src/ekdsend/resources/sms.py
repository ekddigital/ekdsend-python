"""
EKDSend SMS API Resource
"""

from __future__ import annotations

from typing import Any, Dict, Optional, TYPE_CHECKING

from ekdsend.types import SMS, PaginatedResponse


if TYPE_CHECKING:
    from ekdsend.client import EKDSend, AsyncEKDSend


def _send_payload(
    *,
    to: str,
    message: str,
    from_number: Optional[str] = None,
    kind: Optional[str] = None,
    idempotency_key: Optional[str] = None,
) -> Dict[str, Any]:
    payload = {
        "to": to,
        "message": message,
        "from": from_number,
        "kind": kind,
        "idempotencyKey": idempotency_key,
    }
    return {k: v for k, v in payload.items() if v is not None}


def _sent(payload: Dict[str, Any], response: Dict[str, Any]) -> SMS:
    data = response["data"]
    return SMS(
        id=data["messageId"],
        status=data["status"].lower(),
        segments=data.get("segments", 1),
        to=payload["to"],
        message=payload["message"],
        from_number=payload.get("from"),
    )


def _sms(data: Dict[str, Any]) -> SMS:
    times = data.get("timestamps") or data
    to = data.get("to") or ""
    return SMS(
        id=data["id"],
        status=data["status"].lower(),
        to=to[0] if isinstance(to, list) else to,
        from_number=data.get("from"),
        message=data.get("message"),
        segments=data.get("segments", 1),
        error=data.get("error"),
        created_at=times.get("created") or times.get("createdAt"),
        sent_at=times.get("sent") or times.get("sentAt"),
        delivered_at=times.get("delivered") or times.get("deliveredAt"),
    )


def _list_params(
    *,
    limit: int = 50,
    offset: int = 0,
    status: Optional[str] = None,
    direction: Optional[str] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    params = {
        "limit": limit,
        "offset": offset,
        "status": status,
        "direction": direction,
        "search": search,
    }
    return {k: v for k, v in params.items() if v is not None}


def _page(response: Dict[str, Any]) -> PaginatedResponse[SMS]:
    data = response["data"]
    paging = data["pagination"]
    return PaginatedResponse[SMS](
        data=[_sms(item) for item in data["messages"]],
        total=paging["total"],
        limit=paging["limit"],
        offset=paging["offset"],
        has_more=paging["hasMore"],
    )


class SMSAPI:
    """Synchronous SMS API"""

    def __init__(self, client: "EKDSend"):
        self._client = client

    def send(self, **params: Any) -> SMS:
        """
        Send a text message.

        Args:
            to: Recipient number (E.164)
            message: Message text
            from_number: Sender ID or number you own (optional)
            kind: "transactional" or "marketing" (optional)
            idempotency_key: Stops a repeat of the same send (optional)
        """
        payload = _send_payload(**params)
        return _sent(payload, self._client.request("POST", "/sms", json=payload))

    def get(self, sms_id: str) -> SMS:
        """Get a text message by ID."""
        return _sms(self._client.request("GET", f"/sms/{sms_id}")["data"])

    def list(self, **filters: Any) -> PaginatedResponse[SMS]:
        """List texts. Filters: limit, offset, status, direction, search."""
        params = _list_params(**filters)
        return _page(self._client.request("GET", "/sms", params=params))


class AsyncSMSAPI:
    """Asynchronous SMS API"""

    def __init__(self, client: "AsyncEKDSend"):
        self._client = client

    async def send(self, **params: Any) -> SMS:
        """Send a text message. Same arguments as SMSAPI.send."""
        payload = _send_payload(**params)
        response = await self._client.request("POST", "/sms", json=payload)
        return _sent(payload, response)

    async def get(self, sms_id: str) -> SMS:
        """Get a text message by ID."""
        return _sms((await self._client.request("GET", f"/sms/{sms_id}"))["data"])

    async def list(self, **filters: Any) -> PaginatedResponse[SMS]:
        """List texts. Same filters as SMSAPI.list."""
        params = _list_params(**filters)
        return _page(await self._client.request("GET", "/sms", params=params))
