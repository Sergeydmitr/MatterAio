from __future__ import annotations

from dataclasses import dataclass, replace
from types import TracebackType
from typing import TypedDict, TypeVar, Unpack

import httpx
from pydantic import BaseModel

from . import _responses
from .channels import ChannelsResource
from .config import MattermostConfig
from .exceptions import MattermostError, TransportError
from .files import FilesResource
from .models import User
from .posts import PostsResource
from .reactions import ReactionsResource
from .teams import TeamsResource
from .users import UsersResource

ModelT = TypeVar("ModelT", bound=BaseModel)


class _RequestOptions(TypedDict, total=False):
    params: dict[str, str | int | bool]
    json: BaseModel | list[str]
    data: dict[str, str]
    files: dict[str, tuple[str, bytes, str]]


@dataclass(frozen=True)
class BotSession:
    user: User

    @property
    def user_id(self) -> str:
        return self.user.id

    @property
    def username(self) -> str:
        return self.user.username

    @property
    def email(self) -> str | None:
        return self.user.email


class MattermostClient:
    def __init__(
        self,
        base_url: str,
        token: str = "",
        *,
        timeout: float = 10.0,
        connect_timeout: float = 5.0,
        max_connections: int = 20,
        max_keepalive_connections: int = 10,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = MattermostConfig(
            base_url=base_url,
            token=token,
            timeout=timeout,
            connect_timeout=connect_timeout,
            max_connections=max_connections,
            max_keepalive_connections=max_keepalive_connections,
        )

        timeout_config = httpx.Timeout(self.config.timeout, connect=self.config.connect_timeout)
        limits = httpx.Limits(
            max_connections=self.config.max_connections,
            max_keepalive_connections=self.config.max_keepalive_connections,
        )

        headers = {"Accept": "application/json"}
        if self.config.token:
            headers["Authorization"] = f"Bearer {self.config.token}"

        self._client = httpx.AsyncClient(
            base_url=self.config.api_base_url,
            headers=headers,
            timeout=timeout_config,
            limits=limits,
            transport=transport,
        )

        self.channels = ChannelsResource(self)
        self.files = FilesResource(self)
        self.users = UsersResource(self)
        self.posts = PostsResource(self)
        self.reactions = ReactionsResource(self)
        self.teams = TeamsResource(self)
        self._bot_session: BotSession | None = None

    async def __aenter__(self) -> MattermostClient:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        await self._client.aclose()

    @property
    def bot_session(self) -> BotSession | None:
        return self._bot_session

    async def init_session(self) -> BotSession:
        if self._bot_session is not None:
            return self._bot_session

        user = await self.users.me()
        return self._set_bot_session(user)

    def require_session(self) -> BotSession:
        if self._bot_session is None:
            raise MattermostError("Session is not initialized. Call await client.init_session().")
        return self._bot_session

    def _ensure_login_allowed(self) -> None:
        if self.config.token:
            raise MattermostError(
                "MattermostClient already has a token. Create a new client to log in again."
            )

    def _set_token(self, token: str) -> None:
        if self.config.token and self.config.token != token:
            raise MattermostError(
                "MattermostClient token is already set. Create a new client to use another token."
            )
        self.config = replace(self.config, token=token)
        self._client.headers["Authorization"] = f"Bearer {token}"

    def _set_bot_session(self, user: User) -> BotSession:
        if self._bot_session is not None:
            if self._bot_session.user_id != user.id:
                raise MattermostError(
                    "Session is already initialized for another user. "
                    "Create a new client to use another token."
                )
            return self._bot_session

        self._bot_session = BotSession(user=user)
        return self._bot_session

    async def _request(
        self, method: str, path: str, **options: Unpack[_RequestOptions]
    ) -> httpx.Response:
        payload = options.get("json")
        body = payload.model_dump(exclude_none=True) if isinstance(payload, BaseModel) else payload
        try:
            response = await self._client.request(
                method,
                path,
                params=options.get("params"),
                json=body,
                data=options.get("data"),
                files=options.get("files"),
            )
        except httpx.HTTPError as exc:
            raise TransportError("Request to Mattermost failed") from exc

        if not response.is_success:
            raise _responses.api_error(response)

        return response

    async def _request_model(
        self,
        method: str,
        path: str,
        model_type: type[ModelT],
        **options: Unpack[_RequestOptions],
    ) -> ModelT:
        response = await self._request(method, path, **options)
        return _responses.parse_model(response, model_type)

    async def _request_list(
        self,
        method: str,
        path: str,
        model_type: type[ModelT],
        *,
        envelope: str | None = None,
        null_as_empty: bool = False,
        **options: Unpack[_RequestOptions],
    ) -> list[ModelT]:
        response = await self._request(method, path, **options)
        return _responses.parse_list(
            response, model_type, envelope=envelope, null_as_empty=null_as_empty
        )
