from __future__ import annotations

from datetime import UTC
from email.utils import parsedate_to_datetime
from math import isfinite
from time import time
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from .exceptions import ApiError, AuthError, RateLimitError, ResponseValidationError
from .models import ErrorResponse

ModelT = TypeVar("ModelT", bound=BaseModel)


def _json(response: httpx.Response) -> object:
    try:
        return response.json()
    except ValueError as exc:
        raise _validation_error(response, "Mattermost returned invalid JSON.") from exc


def _validate(response: httpx.Response, model_type: type[ModelT], data: object) -> ModelT:
    try:
        return model_type.model_validate(data)
    except ValidationError as exc:
        raise _validation_error(response) from exc


def parse_model(response: httpx.Response, model_type: type[ModelT]) -> ModelT:
    return _validate(response, model_type, _json(response))


def parse_list(
    response: httpx.Response,
    model_type: type[ModelT],
    *,
    envelope: str | None = None,
    null_as_empty: bool = False,
) -> list[ModelT]:
    data = _json(response)
    if null_as_empty and data is None:
        return []
    # Search endpoints can return a bare array or a paginated object.
    if envelope is not None and isinstance(data, dict):
        data = data.get(envelope)
    if not isinstance(data, list):
        raise _validation_error(response)
    return [_validate(response, model_type, item) for item in data]


def api_error(response: httpx.Response) -> ApiError:
    try:
        payload = ErrorResponse.model_validate(response.json())
    except (ValidationError, ValueError, TypeError):
        payload = ErrorResponse(
            id="unknown_error",
            message=f"Mattermost returned HTTP {response.status_code}.",
            detailed_error=None,
            request_id=None,
            status_code=response.status_code,
        )

    error_type: type[ApiError]
    if response.status_code in {401, 403}:
        error_type = AuthError
    elif response.status_code == 429:
        error_type = RateLimitError
    else:
        error_type = ApiError

    retry_after = _parse_retry_after(response.headers.get("Retry-After"))
    request_id = payload.request_id or response.headers.get("X-Request-Id")
    return error_type(
        message=payload.message,
        status_code=response.status_code,
        error_id=payload.id,
        request_id=request_id,
        detailed_error=payload.detailed_error,
        retry_after=retry_after,
    )


def _validation_error(
    response: httpx.Response,
    reason: str = "Mattermost returned an unexpected response body.",
) -> ResponseValidationError:
    method = ""
    path = ""
    try:
        request = response.request
    except RuntimeError:
        request = None

    if request is not None:
        method = request.method
        path = request.url.raw_path.decode("ascii", errors="replace")

    request_id = response.headers.get("X-Request-Id")
    return ResponseValidationError(
        reason,
        method=method,
        path=path,
        status_code=response.status_code,
        request_id=request_id,
        raw_body=response.text,
        reason=reason,
    )


def _parse_retry_after(value: str | None) -> float | None:
    if value is None:
        return None

    try:
        seconds = float(value)
    except ValueError:
        try:
            retry_at = parsedate_to_datetime(value)
            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=UTC)
            return max(0.0, retry_at.timestamp() - time())
        except (TypeError, ValueError, OverflowError, OSError):
            return None
    return seconds if isfinite(seconds) and seconds >= 0 else None
