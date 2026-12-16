# Endpoint Reference

MatterAio exposes one async resource object per Mattermost API area. Methods stay close to
Mattermost API v4 paths and return typed Pydantic models.

## Read a typed response

Inside an open [client session](quickstart.md#publish-a-greeting), look up a post
by ID and access its fields directly.

```python
from matteraio import Post

post: Post = await client.posts.get(post_id)
print(post.channel_id, post.message)
```

The client validates the response against the `Post` model and ignores unknown
fields. See [Posts](endpoints/posts.md) for thread, history and search methods.

## Client Lifecycle

| SDK method | Description |
| --- | --- |
| `async with MattermostClient(...) as client` | Open and close the shared HTTP client. |
| `await client.init_session()` | Fetch `/users/me` once and cache the authenticated bot session. |
| `client.require_session()` | Return the cached bot session or raise `MattermostError`. |
| `await client.aclose()` | Close the underlying HTTP client. |

`base_url` may be a server root such as `https://mm.example.com` or a full API base ending in
`/api/v4`. Authentication uses `Authorization: Bearer <token>` when a token is provided.
Pagination uses zero-based `page` values and accepts `per_page` values from 1 through the
Mattermost maximum of 200. Invalid values raise `ValueError` before a request is sent.

Empty path segments and the special segments `.` and `..` raise `ValueError` before
a request is sent. Configure the final server URL because REST redirects raise
`ApiError`, including during file downloads.

## REST Resources

| Area | Description |
| --- | --- |
| [Users and Auth](endpoints/users.md) | Login, current user, user lookup, and user search methods. |
| [Teams](endpoints/teams.md) | Team lookup, creation, updates, deletion, restore, and membership methods. |
| [Channels](endpoints/channels.md) | Channel lookup, creation, updates, archive/restore, membership, direct/group channels, search, stats, unread, and pinned posts. |
| [Posts](endpoints/posts.md) | Post lookup, creation, update, deletion, threads, channel history, search, pinning, batch lookup, and attached file metadata. |
| [Reactions](endpoints/reactions.md) | Add, remove, and list post reactions. |
| [Files](endpoints/files.md) | File metadata, download, and upload methods. |

## WebSocket

- [WebSocket client and event handlers](endpoints/websocket.md)

## Errors

REST methods raise `TransportError` for network failures and `ApiError` for non-2xx responses.
`AuthError` covers `401` and `403`. For `429`, inspect `RateLimitError.retry_after`.
The client converts a numeric delay or HTTP date to seconds. Past dates yield zero.
Missing or invalid values yield `None`. The client does not retry REST requests automatically.
`ResponseValidationError` is raised when a successful REST response cannot be decoded or does
not match the typed model expected by the SDK. It includes request method, path, status code,
request ID when present, and the raw response body. WebSocket methods raise `WebSocketError`
subclasses for connection, protocol, timeout, and closed-connection failures.

Avoid logging raw response bodies and serialized authentication payloads.
String representations hide password and token fields, but serialization retains
their values for use on the wire.
