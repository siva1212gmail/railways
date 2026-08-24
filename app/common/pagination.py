"""Shared pagination primitives for list endpoints across all modules."""

import math
from dataclasses import dataclass
from typing import Any

from fastapi import Query

from app.common.constants import FETCHED_MESSAGE, SUCCESS_CODE
from app.common.response_helper import build_response


@dataclass(frozen=True)
class PaginationParams:
    """Drop-in dependency for list endpoints: params: PaginationParams = Depends()"""

    page: int = Query(default=1, ge=1, description="Page number (1-based)")
    page_size: int = Query(default=10, ge=1, le=100, description="Items per page (max 100)")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


def build_paginated_response(items: list[Any], total: int, params: PaginationParams) -> dict:
    """Wrap one page of results in the standard envelope with pagination metadata."""
    total_pages = math.ceil(total / params.limit) if total else 0
    return build_response(
        SUCCESS_CODE,
        FETCHED_MESSAGE,
        {
            "items": items,
            "pagination": {
                "page": params.page,
                "page_size": params.limit,
                "total_items": total,
                "total_pages": total_pages,
            },
        },
    )
