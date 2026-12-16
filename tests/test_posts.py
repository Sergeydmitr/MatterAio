from __future__ import annotations

import json
import unittest

import httpx

from matteraio import MattermostClient


def _post_payload(post_id: str = "post-1", message: str = "hello") -> dict[str, object]:
    return {
        "id": post_id,
        "channel_id": "channel-1",
        "message": message,
        "user_id": "user-1",
    }


def _post_list_payload(post_id: str = "post-1", message: str = "hello") -> dict[str, object]:
    return {
        "order": [post_id],
        "posts": {post_id: _post_payload(post_id, message)},
    }


def _file_info_payload(file_id: str = "file-1") -> dict[str, object]:
    return {
        "id": file_id,
        "user_id": "user-1",
        "channel_id": "channel-1",
        "post_id": "post-1",
        "name": "note.txt",
        "extension": "txt",
        "size": 12,
        "mime_type": "text/plain",
    }


class PostsResourceTests(unittest.IsolatedAsyncioTestCase):
    async def test_get_post_returns_typed_post(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.path, "/api/v4/posts/post-1")
            self.assertEqual(request.url.params["include_deleted"], "true")
            return httpx.Response(
                200,
                json={
                    "id": "post-1",
                    "channel_id": "channel-1",
                    "message": "hello",
                    "user_id": "user-1",
                },
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            post = await client.posts.get("post-1", include_deleted=True)

        self.assertEqual(post.id, "post-1")
        self.assertEqual(post.message, "hello")

    async def test_create_post_sends_expected_payload(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.url.path, "/api/v4/posts")
            self.assertEqual(
                json.loads(request.read()), {"channel_id": "channel-1", "message": "hello"}
            )
            return httpx.Response(
                201,
                json={
                    "id": "post-1",
                    "channel_id": "channel-1",
                    "message": "hello",
                    "user_id": "user-1",
                },
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            post = await client.posts.create(channel_id="channel-1", message="hello")

        self.assertEqual(post.id, "post-1")
        self.assertEqual(post.channel_id, "channel-1")
        self.assertEqual(post.message, "hello")

    async def test_create_post_accepts_file_ids(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.url.path, "/api/v4/posts")
            self.assertEqual(
                json.loads(request.read()),
                {
                    "channel_id": "channel-1",
                    "message": "with file",
                    "file_ids": ["file-1", "file-2"],
                },
            )
            return httpx.Response(
                201,
                json={
                    "id": "post-2",
                    "channel_id": "channel-1",
                    "message": "with file",
                    "user_id": "user-1",
                    "file_ids": ["file-1", "file-2"],
                },
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            post = await client.posts.create(
                channel_id="channel-1",
                message="with file",
                file_ids=["file-1", "file-2"],
            )

        self.assertEqual(post.id, "post-2")
        self.assertEqual(post.file_ids, ["file-1", "file-2"])

    async def test_update_patch_and_delete_post(self) -> None:
        calls: list[str] = []

        async def handler(request: httpx.Request) -> httpx.Response:
            calls.append(request.url.path)
            if len(calls) == 1:
                self.assertEqual(request.method, "PUT")
                self.assertEqual(request.url.path, "/api/v4/posts/post-1")
                self.assertEqual(
                    json.loads(request.read()),
                    {"id": "post-1", "message": "updated", "is_pinned": True},
                )
                return httpx.Response(
                    200, json=_post_payload(message="updated") | {"is_pinned": True}
                )

            if len(calls) == 2:
                self.assertEqual(request.method, "PUT")
                self.assertEqual(request.url.path, "/api/v4/posts/post-1/patch")
                self.assertEqual(
                    json.loads(request.read()), {"message": "patched", "file_ids": ["file-1"]}
                )
                return httpx.Response(200, json=_post_payload(message="patched"))

            self.assertEqual(request.method, "DELETE")
            self.assertEqual(request.url.path, "/api/v4/posts/post-1")
            return httpx.Response(200, json={"status": "OK"})

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            updated = await client.posts.update("post-1", message="updated", is_pinned=True)
            patched = await client.posts.patch("post-1", message="patched", file_ids=["file-1"])
            deleted = await client.posts.delete("post-1")

        self.assertTrue(updated.is_pinned)
        self.assertEqual(patched.message, "patched")
        self.assertEqual(deleted.status, "OK")
        self.assertEqual(
            calls, ["/api/v4/posts/post-1", "/api/v4/posts/post-1/patch", "/api/v4/posts/post-1"]
        )

    async def test_get_thread_and_channel_history(self) -> None:
        calls: list[str] = []

        async def handler(request: httpx.Request) -> httpx.Response:
            calls.append(request.url.path)
            if len(calls) == 1:
                self.assertEqual(request.method, "GET")
                self.assertEqual(request.url.path, "/api/v4/posts/post-1/thread")
                self.assertEqual(request.url.params["perPage"], "20")
                self.assertEqual(request.url.params["fromPost"], "post-0")
                self.assertEqual(request.url.params["fromCreateAt"], "1000")
                self.assertEqual(request.url.params["direction"], "up")
                self.assertEqual(request.url.params["collapsedThreads"], "true")
                return httpx.Response(200, json=_post_list_payload())

            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.path, "/api/v4/channels/channel-1/posts")
            self.assertEqual(request.url.params["page"], "2")
            self.assertEqual(request.url.params["per_page"], "10")
            self.assertEqual(request.url.params["before"], "post-3")
            self.assertEqual(request.url.params["include_deleted"], "true")
            self.assertEqual(request.url.params["type"], "files")
            return httpx.Response(200, json=_post_list_payload("post-2", "older"))

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            thread = await client.posts.thread(
                "post-1",
                per_page=20,
                from_post="post-0",
                from_create_at=1000,
                direction="up",
                collapsed_threads=True,
            )
            history = await client.posts.list(
                "channel-1",
                page=2,
                per_page=10,
                before="post-3",
                include_deleted=True,
                type="files",
            )

        self.assertEqual(thread.order, ["post-1"])
        self.assertEqual(history.order, ["post-2"])

    async def test_iter_channel_posts_fetches_until_empty_page(self) -> None:
        pages: list[int] = []

        async def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.path, "/api/v4/channels/channel-1/posts")
            self.assertEqual(request.url.params["per_page"], "1")
            page = int(request.url.params["page"])
            pages.append(page)

            if page == 0:
                return httpx.Response(200, json=_post_list_payload("post-1", "first"))
            if page == 1:
                return httpx.Response(200, json=_post_list_payload("post-2", "second"))
            return httpx.Response(200, json={"order": [], "posts": {}})

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            posts = [post async for post in client.posts.iter_channel("channel-1", per_page=1)]

        self.assertEqual([post.message for post in posts], ["first", "second"])
        self.assertEqual(pages, [0, 1, 2])

    async def test_post_paths_quote_segments(self) -> None:
        calls: list[bytes] = []

        async def handler(request: httpx.Request) -> httpx.Response:
            calls.append(request.url.raw_path)

            if len(calls) == 1:
                return httpx.Response(200, json=_post_payload("post/1"))

            return httpx.Response(200, json=_post_list_payload())

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            post = await client.posts.get("post/1")
            history = await client.posts.list("channel/1")

        self.assertEqual(post.id, "post/1")
        self.assertEqual(history.order, ["post-1"])
        self.assertEqual(calls[0], b"/api/v4/posts/post%2F1?include_deleted=false")
        self.assertTrue(calls[1].startswith(b"/api/v4/channels/channel%2F1/posts?"))

    async def test_search_posts_sends_expected_payload(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.url.path, "/api/v4/teams/team-1/posts/search")
            self.assertEqual(
                json.loads(request.read()),
                {
                    "terms": "deploy",
                    "is_or_search": True,
                    "time_zone_offset": 180,
                    "page": 1,
                    "per_page": 20,
                },
            )
            return httpx.Response(
                200,
                json=_post_list_payload(message="deploy finished")
                | {"matches": {"post-1": ["deploy"]}},
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            result = await client.posts.search(
                "team-1",
                "deploy",
                is_or_search=True,
                time_zone_offset=180,
                page=1,
                per_page=20,
            )

        self.assertEqual(result.order, ["post-1"])
        self.assertEqual(result.matches, {"post-1": ["deploy"]})

    async def test_pin_unpin_and_get_by_ids(self) -> None:
        calls: list[str] = []

        async def handler(request: httpx.Request) -> httpx.Response:
            calls.append(request.url.path)
            if len(calls) == 1:
                self.assertEqual(request.method, "POST")
                self.assertEqual(request.url.path, "/api/v4/posts/post-1/pin")
                return httpx.Response(200, json={"status": "OK"})

            if len(calls) == 2:
                self.assertEqual(request.method, "POST")
                self.assertEqual(request.url.path, "/api/v4/posts/post-1/unpin")
                return httpx.Response(200, json={"status": "OK"})

            self.assertEqual(request.method, "POST")
            self.assertEqual(request.url.path, "/api/v4/posts/ids")
            self.assertEqual(json.loads(request.read()), ["post-1", "post-2"])
            return httpx.Response(
                200,
                json=[_post_payload("post-1"), _post_payload("post-2", "second")],
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            pinned = await client.posts.pin("post-1")
            unpinned = await client.posts.unpin("post-1")
            posts = await client.posts.get_by_ids(["post-1", "post-2"])

        self.assertEqual(pinned.status, "OK")
        self.assertEqual(unpinned.status, "OK")
        self.assertEqual([post.id for post in posts], ["post-1", "post-2"])

    async def test_get_post_file_info(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.path, "/api/v4/posts/post-1/files/info")
            self.assertEqual(request.url.params["include_deleted"], "true")
            return httpx.Response(200, json=[_file_info_payload()])

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            files = await client.posts.files_info("post-1", include_deleted=True)

        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].id, "file-1")

    async def test_channel_history_rejects_since_with_pagination(self) -> None:
        transport = httpx.MockTransport(lambda request: httpx.Response(500))

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            with self.assertRaises(ValueError):
                await client.posts.list("channel-1", since=1, page=1)

    async def test_thread_rejects_incompatible_cursors_before_request(self) -> None:
        def unexpected(request: httpx.Request) -> httpx.Response:
            raise AssertionError("Invalid thread parameters reached HTTP transport")

        async with MattermostClient(
            "https://example.org", transport=httpx.MockTransport(unexpected)
        ) as client:
            with self.assertRaises(ValueError):
                await client.posts.thread("post", from_post="other")
            with self.assertRaises(ValueError):
                await client.posts.thread("post", from_create_at=1, from_update_at=2)
            with self.assertRaises(ValueError):
                await client.posts.thread("post", updates_only=True)
            with self.assertRaises(ValueError):
                await client.posts.thread(
                    "post", updates_only=True, from_update_at=1, direction="up"
                )
            with self.assertRaises(ValueError):
                await client.posts.thread("post", direction="sideways")

    async def test_thread_update_cursor_and_explicit_false_flags(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(
                dict(request.url.params),
                {
                    "fromUpdateAt": "1250",
                    "skipFetchThreads": "false",
                    "collapsedThreadsExtended": "true",
                    "updatesOnly": "true",
                },
            )
            return httpx.Response(200, json=_post_list_payload())

        async with MattermostClient(
            "https://example.org", transport=httpx.MockTransport(handler)
        ) as client:
            result = await client.posts.thread(
                "post-1",
                from_update_at=1250,
                skip_fetch_threads=False,
                collapsed_threads_extended=True,
                updates_only=True,
            )
        self.assertEqual(result.order, ["post-1"])

    async def test_history_since_omits_pagination_and_after_keeps_it(self) -> None:
        queries: list[dict[str, str]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            queries.append(dict(request.url.params))
            return httpx.Response(200, json=_post_list_payload())

        async with MattermostClient(
            "https://example.org", transport=httpx.MockTransport(handler)
        ) as client:
            await client.posts.list("channel", since=0)
            await client.posts.list("channel", after="post-1")
        self.assertEqual(
            queries,
            [
                {"since": "0", "include_deleted": "false"},
                {"after": "post-1", "page": "0", "per_page": "60", "include_deleted": "false"},
            ],
        )

    async def test_iterator_counts_missing_ids_in_page_size(self) -> None:
        pages: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            pages.append(request.url.params["page"])
            data = _post_list_payload("p2")
            if len(pages) == 1:
                data = _post_list_payload("p1")
                data["order"] = ["missing", "p1"]
            return httpx.Response(200, json=data)

        async with MattermostClient(
            "https://example.org", transport=httpx.MockTransport(handler)
        ) as client:
            ids = [p.id async for p in client.posts.iter_channel("channel", page=2, per_page=2)]
        self.assertEqual(ids, ["p1", "p2"])
        self.assertEqual(pages, ["2", "3"])

    async def test_search_accepts_null_highlights_without_losing_posts(self) -> None:
        payload = _post_list_payload()
        payload["matches"] = None
        transport = httpx.MockTransport(lambda request: httpx.Response(200, json=payload))
        async with MattermostClient("https://example.org", transport=transport) as client:
            result = await client.posts.search("team", "hello")
        self.assertEqual(result.matches, {})
        self.assertEqual(result.posts["post-1"].message, "hello")
