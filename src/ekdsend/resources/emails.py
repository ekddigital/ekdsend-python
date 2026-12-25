"""
EKDSend Email API Resource

Sending goes to POST /send; reading goes to GET /messages.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, TYPE_CHECKING, Union

from ekdsend.types import Email, PaginatedResponse


if TYPE_CHECKING:
    from ekdsend.client import EKDSend, AsyncEKDSend


Recipients = Union[str, List[str]]


def _send_payload(
    *,
    to: Recipients,
    subject: str,
    from_email: Optional[str] = None,
    html: Optional[str] = None,
    text: Optional[str] = None,
    cc: Optional[Recipients] = None,
    bcc: Optional[Recipients] = None,
    reply_to: Optional[str] = None,
    attachments: Optional[List[Dict[str, str]]] = None,
    template: Optional[str] = None,
    template_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    def as_list(value: Optional[Recipients]) -> Optional[List[str]]:
        return [value] if isinstance(value, str) else value

    if attachments:
        attachments = [
            {
                "filename": a["filename"],
                "content": a["content"],
                "contentType": a.get("content_type")
                or a.get("contentType")
                or "application/octet-stream",
            }
            for a in attachments
        ]
    payload = {
        "type": "email",
        "from": from_email,
        "to": as_list(to),
        "subject": subject,
        "html": html,
        # The server requires html or body; text alone is sent as the body
        "body": text if not html and not template else None,
        "text": text,
        "cc": as_list(cc),
        "bcc": as_list(bcc),
        "replyTo": reply_to,
        "attachments": attachments,
        "template": template,
        "templateData": template_data,
    }
    return {k: v for k, v in payload.items() if v is not None}


def _sent(payload: Dict[str, Any], response: Dict[str, Any]) -> Email:
    return Email(
        id=response["messageId"],
        status="queued",
        from_email=payload.get("from"),
        to=payload["to"],
        subject=payload["subject"],
        created_at=response.get("queuedAt"),
    )


def _email(data: Dict[str, Any]) -> Email:
    times = data.get("timestamps") or data
    return Email(
        id=data["id"],
        status=data["status"].lower(),
        from_email=data.get("from"),
        to=data.get("to") or [],
        subject=data.get("subject"),
        html=data.get("htmlBody"),
        text=data.get("textBody"),
        error=data.get("error"),
        created_at=times.get("created") or times.get("createdAt"),
        sent_at=times.get("sent") or times.get("sentAt"),
        delivered_at=times.get("delivered") or times.get("deliveredAt"),
        bounced_at=times.get("bounced") or times.get("bouncedAt"),
    )


def _list_params(
    *,
    page: int = 1,
    limit: int = 50,
    status: Optional[str] = None,
    from_email: Optional[str] = None,
    to: Optional[str] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    params = {
        "channel": "email",
        "page": page,
        "limit": limit,
        "status": status,
        "from": from_email,
        "to": to,
        "search": search,
    }
    return {k: v for k, v in params.items() if v is not None}


def _page(response: Dict[str, Any]) -> PaginatedResponse[Email]:
    data = response["data"]
    paging = data["pagination"]
    return PaginatedResponse[Email](
        data=[_email(item) for item in data["messages"]],
        total=paging["total"],
        limit=paging["limit"],
        page=paging["page"],
        has_more=paging["hasMore"],
    )


class EmailsAPI:
    """Synchronous Email API"""

    def __init__(self, client: "EKDSend"):
        self._client = client

    def send(self, **params: Any) -> Email:
        """
        Send an email.

        Args:
            to: Recipient email(s), up to 50 counting cc and bcc
            subject: Subject line
            from_email: Sender, a plain address on a verified domain
            html: HTML content
            text: Plain text content
            cc: CC recipient(s)
            bcc: BCC recipient(s)
            reply_to: Reply-to address
            attachments: Dicts with 'filename', 'content' (base64) and
                optionally 'content_type'
            template: Name of a built-in template
            template_data: Values for the template
        """
        payload = _send_payload(**params)
        return _sent(payload, self._client.request("POST", "/send", json=payload))

    def get(self, email_id: str) -> Email:
        """Get an email by ID."""
        return _email(self._client.request("GET", f"/messages/{email_id}")["data"])

    def list(self, **filters: Any) -> PaginatedResponse[Email]:
        """List emails. Filters: page, limit, status, from_email, to, search."""
        params = _list_params(**filters)
        return _page(self._client.request("GET", "/messages", params=params))


class AsyncEmailsAPI:
    """Asynchronous Email API"""

    def __init__(self, client: "AsyncEKDSend"):
        self._client = client

    async def send(self, **params: Any) -> Email:
        """Send an email. Same arguments as EmailsAPI.send."""
        payload = _send_payload(**params)
        response = await self._client.request("POST", "/send", json=payload)
        return _sent(payload, response)

    async def get(self, email_id: str) -> Email:
        """Get an email by ID."""
        response = await self._client.request("GET", f"/messages/{email_id}")
        return _email(response["data"])

    async def list(self, **filters: Any) -> PaginatedResponse[Email]:
        """List emails. Same filters as EmailsAPI.list."""
        params = _list_params(**filters)
        return _page(await self._client.request("GET", "/messages", params=params))
