from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from typing import TypeVar

MAX_PER_PAGE = 200
ItemT = TypeVar("ItemT")


def validate_page_args(page: int, per_page: int) -> None:
    if page < 0:
        raise ValueError("page must be greater than or equal to 0")
    if per_page <= 0:
        raise ValueError("per_page must be greater than 0")
    if per_page > MAX_PER_PAGE:
        raise ValueError(f"per_page must be less than or equal to {MAX_PER_PAGE}")


def validate_optional_page_args(page: int | None, per_page: int | None) -> None:
    validate_page_args(0 if page is None else page, MAX_PER_PAGE if per_page is None else per_page)


async def iter_items(
    fetch: Callable[[int, int], Awaitable[list[ItemT]]], *, page: int, per_page: int
) -> AsyncIterator[ItemT]:
    """Fetch one page at a time through the resource's validated list method."""
    while True:
        items = await fetch(page, per_page)
        for item in items:
            yield item
        if len(items) < per_page:
            return
        page += 1
