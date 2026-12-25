"""Every test answers requests from a mock transport: nothing leaves the machine."""

import asyncio
import json

import httpx
import pytest

from ekdsend import AsyncEKDSend, EKDSend, EKDSendError, ValidationError

SENT = {"success": True, "messageId": "msg_1", "type": "email",
        "queuedAt": "2026-12-25T10:00:00.000Z"}


def make_client(status=200, body=None, seen=None, cls=EKDSend, http=httpx.Client):
    def handler(request):
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, json=body or {})

    client = cls("ek_test_abc")
    client._client = http(
        base_url=client._base_url,
        headers=client._client.headers,
        transport=httpx.MockTransport(handler),
    )
    return client


def test_send_email_uses_send_route():
    seen = []
    client = make_client(202, SENT, seen)
    email = client.emails.send(
        from_email="a@example.com", to="b@example.com", subject="Hi",
        html="<p>x</p>", reply_to="c@example.com",
    )
    request = seen[0]
    assert request.method == "POST"
    assert str(request.url) == "https://es.ekddigital.com/api/v1/send"
    assert request.headers["authorization"] == "Bearer ek_test_abc"
    assert json.loads(request.content) == {
        "type": "email", "from": "a@example.com", "to": ["b@example.com"],
        "subject": "Hi", "html": "<p>x</p>", "replyTo": "c@example.com",
    }
    assert (email.id, email.status) == ("msg_1", "queued")


def test_text_only_email_is_sent_as_body():
    seen = []
    make_client(202, SENT, seen).emails.send(to="b@example.com", subject="Hi", text="x")
    assert json.loads(seen[0].content)["body"] == "x"


def test_async_send():
    seen = []

    async def run():
        client = make_client(202, SENT, seen, AsyncEKDSend, httpx.AsyncClient)
        return await client.emails.send(to="b@example.com", subject="Hi", text="x")

    assert asyncio.run(run()).id == "msg_1"
    assert seen[0].url.path == "/api/v1/send"


def test_get_email():
    body = {"success": True, "data": {
        "id": "msg_1", "status": "SENT", "from": "a@example.com",
        "to": ["b@example.com"], "subject": "Hi",
        "timestamps": {"created": "2026-12-25T10:00:00.000Z"}}}
    seen = []
    email = make_client(200, body, seen).emails.get("msg_1")
    assert seen[0].url.path == "/api/v1/messages/msg_1"
    assert email.status == "sent"


def test_send_sms_and_call_routes():
    seen = []
    body = {"success": True, "data": {"messageId": "s1", "status": "QUEUED", "segments": 1}}
    assert make_client(200, body, seen).sms.send(to="+231770000000", message="hi").id == "s1"
    call = {"id": "c1", "status": "queued", "to": "+231770000000"}
    assert make_client(201, call, seen).calls.create(to="+231770000000", message="hi").id == "c1"
    assert [r.url.path for r in seen] == ["/api/v1/sms", "/api/v1/calls"]


@pytest.mark.parametrize("body", [
    {"error": {"message": "Bad sender", "code": "VALIDATION_ERROR"}},
    {"success": False, "error": "Bad sender"},
])
def test_both_error_shapes(body):
    with pytest.raises(ValidationError) as caught:
        make_client(400, body).sms.send(to="+231770000000", message="hi")
    assert caught.value.message == "Bad sender"


def test_failed_send_is_not_repeated():
    seen = []
    with pytest.raises(EKDSendError):
        make_client(503, {}, seen).emails.send(to="b@example.com", subject="Hi", text="x")
    assert len(seen) == 1


def test_unsupported_option_is_refused():
    with pytest.raises(TypeError):
        make_client().emails.send(to="b@example.com", subject="Hi", scheduled_at="2030-01-01")
