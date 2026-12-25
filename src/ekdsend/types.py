"""
Response types for the EKDSend SDK
"""

from datetime import datetime
from typing import Generic, List, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Email(BaseModel):
    """An email"""

    id: str
    status: str
    from_email: Optional[str] = None
    to: List[str] = []
    subject: Optional[str] = None
    html: Optional[str] = None
    text: Optional[str] = None
    error: Optional[str] = None
    created_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    bounced_at: Optional[datetime] = None


class SMS(BaseModel):
    """A text message"""

    id: str
    status: str
    to: str = ""
    from_number: Optional[str] = None
    message: Optional[str] = None
    segments: int = 1
    error: Optional[str] = None
    created_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None


class VoiceCall(BaseModel):
    """A voice call"""

    id: str
    status: str
    to: str = ""
    from_number: Optional[str] = None
    direction: Optional[str] = None
    duration: Optional[float] = None
    created_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None


class PaginatedResponse(BaseModel, Generic[T]):
    """One page of results"""

    data: List[T]
    total: int
    limit: int
    has_more: bool
    page: Optional[int] = None
    offset: Optional[int] = None
