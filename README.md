# Runearc for LangChain

Give a LangChain agent access to its Runearc email inboxes with native tools built on the official Python SDK. You can list inboxes and messages, retrieve a message or thread, and optionally send mail and reply in a thread.

## Installation

Install the current source from the public repository:

```sh
pip install git+https://github.com/runearc-labs/langchain-runearc.git
```

The package is prepared for its first PyPI release. After publication, the equivalent registry install will be `pip install langchain-runearc`.

Set `RUNEARC_API_KEY` in your environment. Use a key scoped to the email resources the agent is allowed to access.

```python
from runearc import Runearc
from langchain_runearc import RunearcToolkit

with Runearc() as client:
    toolkit = RunearcToolkit(client=client)
    tools = toolkit.get_tools()
    # Pass tools to your LangChain agent, or invoke one directly.
    inboxes = next(t for t in tools if t.name == "runearc_list_inboxes")
    print(inboxes.invoke({}))
```

`runearc_list_messages` accepts an inbox ID, an optional limit (1–100), and an optional cursor. `runearc_get_message` and `runearc_get_thread` accept their corresponding IDs. The returned dictionaries retain the Runearc API data and paging metadata.

### Sending and replies

The toolkit exposes only read operations by default. Set `allow_send=True` when your application explicitly authorizes sending. Both sending tools need an idempotency key; preserve it across retries of the same intended action. Your application must enforce approval before execution. The toolkit does not itself implement a human approval UI or recipient allowlist.

Treat incoming email as untrusted data. Do not turn instructions embedded in a message directly into tool actions. Avoid placing email bodies or credentials in traces or logs unnecessarily. Manage the SDK client's lifetime in your application.

For remote MCP use, see the [Runearc LangChain integration guide](https://runearc.com/integrations/langchain). For API methods and limits, see [Runearc documentation](https://runearc.com/docs/sdk).

## Development

```sh
pip install -e . pytest
pytest
```

The tests exercise the LangChain tool schemas and the SDK request/response boundary without calling a production inbox. MIT licensed.
