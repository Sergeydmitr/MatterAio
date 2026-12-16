from __future__ import annotations

from collections.abc import Callable
from time import monotonic

import httpx
import pytest

from matteraio import (
    AuthError,
    MattermostClient,
    MattermostConfig,
    MattermostWebSocketClient,
    PostedEvent,
    TypedWebSocketEvent,
    WebSocketMessage,
)

pytestmark = pytest.mark.integration


async def receive_until(
    client: MattermostWebSocketClient,
    predicate: Callable[[TypedWebSocketEvent | WebSocketMessage], bool],
    *,
    timeout: float = 30.0,
) -> TypedWebSocketEvent | WebSocketMessage:
    deadline = monotonic() + timeout

    while True:
        remaining = deadline - monotonic()
        if remaining <= 0:
            pytest.fail("Timed out waiting for a matching Mattermost WebSocket message.")

        message = await client.receive_event(timeout=remaining)
        if predicate(message):
            return message


async def test_rest_resources_work_against_live_server(
    integration_workspace: dict[str, str],
) -> None:
    async with MattermostClient(base_url=integration_workspace["base_url"]) as login_client:
        login = await login_client.users.login(
            login_id=integration_workspace["email"],
            password=integration_workspace["password"],
        )
        assert login.user.username == integration_workspace["username"]

        logged_in_user = await login_client.users.me()
        assert logged_in_user.username == integration_workspace["username"]

    async with MattermostClient(
        base_url=integration_workspace["base_url"],
        token=integration_workspace["token"],
    ) as client:
        team = await client.teams.get(integration_workspace["team_id"])
        assert team.name == integration_workspace["team_name"]

        named_team = await client.teams.get_by_name(integration_workspace["team_name"])
        assert named_team.id == integration_workspace["team_id"]

        me = await client.users.me()
        assert me.username == integration_workspace["username"]

        user = await client.users.get(me.id)
        assert user.username == integration_workspace["username"]

        user_by_username = await client.users.get_by_username(integration_workspace["username"])
        assert user_by_username.id == me.id

        user_by_email = await client.users.get_by_email(integration_workspace["email"])
        assert user_by_email.id == me.id

        search_results = await client.users.search(
            integration_workspace["username"],
            team_id=integration_workspace["team_id"],
            limit=10,
        )
        assert any(item.id == me.id for item in search_results)

        channel = await client.channels.get(integration_workspace["channel_id"])
        assert channel.id == integration_workspace["channel_id"]

        named_channel = await client.channels.get_by_name(
            integration_workspace["team_id"],
            integration_workspace["channel_name"],
        )
        assert named_channel.id == integration_workspace["channel_id"]

        channels = await client.channels.list(integration_workspace["team_id"])
        assert any(item.id == integration_workspace["channel_id"] for item in channels)

        created_channel = await client.channels.create(
            team_id=integration_workspace["team_id"],
            name=f"{integration_workspace['channel_name']}-extra",
            display_name="MatterAio Extra",
        )
        assert created_channel.team_id == integration_workspace["team_id"]

        upload = await client.files.upload(
            channel_id=integration_workspace["channel_id"],
            filename="integration.txt",
            content=b"live integration payload",
            content_type="text/plain",
        )
        assert len(upload.file_infos) == 1

        file_info = upload.file_infos[0]
        assert file_info.name == "integration.txt"

        fetched_file_info = await client.files.info(file_info.id)
        assert fetched_file_info.name == "integration.txt"

        file_content = await client.files.download(file_info.id)
        assert file_content == b"live integration payload"

        post = await client.posts.create(
            channel_id=integration_workspace["channel_id"],
            message="MatterAio live integration post",
            file_ids=[file_info.id],
        )
        assert post.channel_id == integration_workspace["channel_id"]
        assert post.message == "MatterAio live integration post"
        assert post.file_ids == [file_info.id]

        fetched_post = await client.posts.get(post.id)
        assert fetched_post.id == post.id
        assert fetched_post.message == post.message


async def test_websocket_receives_posted_event_from_live_server(
    integration_workspace: dict[str, str],
) -> None:
    async with MattermostClient(
        base_url=integration_workspace["base_url"],
        token=integration_workspace["token"],
    ) as rest_client:
        websocket = MattermostWebSocketClient(
            base_url=integration_workspace["base_url"],
            token=integration_workspace["token"],
        )
        await websocket.connect()

        try:
            seq = await websocket.authenticate()
            reply = await receive_until(
                websocket,
                lambda message: (
                    isinstance(message, WebSocketMessage)
                    and message.is_reply
                    and message.seq_reply == seq
                ),
            )
            assert isinstance(reply, WebSocketMessage)
            assert reply.status == "OK"

            post = await rest_client.posts.create(
                channel_id=integration_workspace["channel_id"],
                message="MatterAio websocket integration post",
            )

            posted = await receive_until(
                websocket,
                lambda message: (
                    isinstance(message, PostedEvent) and message.data.post.id == post.id
                ),
            )
            assert isinstance(posted, PostedEvent)
            assert posted.data.post.message == post.message
            assert posted.broadcast is not None
            assert posted.broadcast.channel_id == integration_workspace["channel_id"]
        finally:
            await websocket.aclose()


async def test_anonymous_access_is_denied(integration_workspace: dict[str, str]) -> None:
    async with MattermostClient(integration_workspace["base_url"]) as client:
        with pytest.raises(AuthError) as caught:
            await client.users.me()
        assert caught.value.status_code in {401, 403}


async def test_members_and_channel_patch(integration_workspace: dict[str, str]) -> None:
    workspace = integration_workspace
    async with MattermostClient(workspace["base_url"], workspace["token"]) as client:
        user = await client.users.me()
        team_members = [
            m.user_id async for m in client.teams.iter_members(workspace["team_id"], per_page=1)
        ]
        channel_members = [
            m.user_id
            async for m in client.channels.iter_members(workspace["channel_id"], per_page=1)
        ]
        assert team_members == channel_members == [user.id]
        await client.channels.patch(workspace["channel_id"], header="Updated header")
        updated = await client.channels.get(workspace["channel_id"])
        assert updated.header == "Updated header"


async def test_threads_reactions_and_search(integration_workspace: dict[str, str]) -> None:
    workspace = integration_workspace
    async with MattermostClient(workspace["base_url"], workspace["token"]) as client:
        me = await client.users.me()
        post = await client.posts.create(
            channel_id=workspace["channel_id"], message="matteraiotestmessage"
        )
        reply = await client.posts.create(
            channel_id=workspace["channel_id"], message="reply", root_id=post.id
        )
        thread = await client.posts.thread(post.id)
        assert thread.posts[reply.id].root_id == post.id
        reaction = await client.reactions.add(user_id=me.id, post_id=post.id, emoji_name="heart")
        assert reaction.emoji_name == "heart"
        assert any(r.user_id == me.id for r in await client.reactions.list(post.id))
        await client.reactions.remove(me.id, post.id, "heart")
        assert await client.reactions.list(post.id) == []
        results = await client.posts.search(workspace["team_id"], "matteraiotestmessage")
        assert post.id in results.posts


async def test_post_type_filter_on_mixed_history(integration_workspace: dict[str, str]) -> None:
    workspace = integration_workspace
    config = MattermostConfig(workspace["base_url"], workspace["token"])
    # The SDK intentionally exposes no custom post type on create.
    async with (
        MattermostClient(config.base_url, config.token) as client,
        httpx.AsyncClient(
            base_url=config.api_base_url, headers={"Authorization": f"Bearer {config.token}"}
        ) as api,
    ):
        response = await api.post(
            "/posts",
            json={
                "channel_id": workspace["channel_id"],
                "message": "typed",
                "type": "custom_matteraio",
            },
        )
        response.raise_for_status()
        assert response.json()["type"] == "custom_matteraio"
        typed_id = response.json()["id"]
        plain = await client.posts.create(channel_id=workspace["channel_id"], message="ordinary")
        history = await client.posts.list(workspace["channel_id"])
        assert {typed_id, plain.id} <= set(history.order)
        filtered = await client.posts.list(workspace["channel_id"], type="custom_matteraio")
        assert typed_id in filtered.order
        # Compare with the server directly. Some releases ignore the type parameter.
        raw = await api.get(
            f"/channels/{workspace['channel_id']}/posts",
            params={
                "page": 0,
                "per_page": 60,
                "include_deleted": False,
                "type": "custom_matteraio",
            },
        )
        raw.raise_for_status()
        assert filtered.order == raw.json()["order"]
        after = await client.posts.list(workspace["channel_id"], after=typed_id)
        both = await client.posts.list(workspace["channel_id"], after=typed_id, before=plain.id)
        assert plain.id in after.order
        assert both.order == after.order
