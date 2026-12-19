import json

import httpx
import pytest
from pydantic import ValidationError
from runearc import Runearc

from langchain_runearc import RunearcToolkit


@pytest.fixture
def sdk():
    requests = []

    def handler(request):
        requests.append(request)
        path = request.url.path
        if path == "/v1/inboxes":
            return httpx.Response(200, json={"data": [{"id": "ibx_example"}]})
        if request.method == "GET" and path.endswith("/messages"):
            return httpx.Response(200, json={"data": [], "next_cursor": "next"})
        if request.method == "GET":
            return httpx.Response(
                200, json={"id": path.split("/")[-1], "text": "hello"}
            )
        return httpx.Response(200, json={"id": "msg_created", "direction": "outbound"})

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as http,
        Runearc(
            "local-fixture-key", base_url="http://localhost", http_client=http
        ) as client,
    ):
        yield client, requests


def test_read_only_default_and_read_tools(sdk):
    client, requests = sdk
    tools = {t.name: t for t in RunearcToolkit(client=client).get_tools()}
    assert set(tools) == {
        "runearc_list_inboxes",
        "runearc_list_messages",
        "runearc_get_message",
        "runearc_get_thread",
    }
    assert tools["runearc_list_inboxes"].invoke({})["data"][0]["id"] == "ibx_example"
    page = tools["runearc_list_messages"].invoke(
        {"inbox_id": "ibx_example", "limit": 10, "cursor": "cursor"}
    )
    assert page["next_cursor"] == "next"
    assert requests[-1].url.params["limit"] == "10"
    assert requests[-1].url.params["cursor"] == "cursor"
    assert (
        tools["runearc_get_message"].invoke({"message_id": "msg_example"})["id"]
        == "msg_example"
    )
    assert requests[-1].url.path == "/v1/messages/msg_example"
    assert (
        tools["runearc_get_thread"].invoke({"thread_id": "thr_example"})["id"]
        == "thr_example"
    )
    assert requests[-1].url.path == "/v1/threads/thr_example"
    assert all(r.method == "GET" for r in requests)
    assert "local-fixture-key" not in repr(RunearcToolkit(client=client))


def test_send_and_reply_opt_in_with_idempotency(sdk):
    client, requests = sdk
    tools = {
        t.name: t for t in RunearcToolkit(client=client, allow_send=True).get_tools()
    }
    sent = tools["runearc_send_message"].invoke(
        {
            "inbox_id": "ibx_example",
            "to": "fixture@invalid.local",
            "subject": "hello",
            "text": "body",
            "idempotency_key": "send-once",
        }
    )
    assert sent["id"] == "msg_created"
    assert requests[-1].method == "POST"
    assert requests[-1].url.path == "/v1/inboxes/ibx_example/messages"
    assert requests[-1].headers["Idempotency-Key"] == "send-once"
    assert json.loads(requests[-1].content)["text"] == "body"
    tools["runearc_reply_message"].invoke(
        {"message_id": "msg_example", "text": "reply", "idempotency_key": "reply-once"}
    )
    assert requests[-1].url.path == "/v1/messages/msg_example/reply"
    assert requests[-1].headers["Idempotency-Key"] == "reply-once"
    assert json.loads(requests[-1].content) == {"text": "reply"}


def test_validation_rejects_invalid_limit_before_request(sdk):
    client, requests = sdk
    tool = next(
        t
        for t in RunearcToolkit(client=client).get_tools()
        if t.name == "runearc_list_messages"
    )
    with pytest.raises(ValidationError):
        tool.invoke({"inbox_id": "ibx_example", "limit": 101})
    assert requests == []
