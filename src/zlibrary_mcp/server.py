import asyncio
import json
import os
from datetime import date
from typing import Any

from mcp.server.fastmcp import FastMCP

from zlibrary import AsyncZlib, Extension, Language, OrderOptions

mcp = FastMCP(
    "zlibrary",
    description="Search and browse Z-Library books, booklists, and download history",
)

# Global client state
_lib: AsyncZlib | None = None
_logged_in = False


async def _get_client() -> AsyncZlib:
    """Get or create an authenticated Z-Library client."""
    global _lib, _logged_in

    if _lib and _logged_in:
        return _lib

    email = os.environ.get("ZLIBRARY_EMAIL")
    password = os.environ.get("ZLIBRARY_PASSWORD")
    if not email or not password:
        raise ValueError(
            "ZLIBRARY_EMAIL and ZLIBRARY_PASSWORD environment variables must be set."
        )

    onion = os.environ.get("ZLIBRARY_ONION", "").lower() in ("1", "true", "yes")
    proxy_env = os.environ.get("ZLIBRARY_PROXY")
    proxy_list = [proxy_env] if proxy_env else None

    _lib = AsyncZlib(onion=onion, proxy_list=proxy_list)
    await _lib.login(email, password)
    _logged_in = True
    return _lib


def _serialize_book(book: dict) -> dict:
    """Serialize a book dict, filtering out None values."""
    return {k: v for k, v in book.items() if v is not None}


def _serialize_books(books: list) -> list[dict]:
    """Serialize a list of book items."""
    return [_serialize_book(b) for b in books]


def _serialize_booklist(bl: dict) -> dict:
    """Serialize a booklist item."""
    result = {}
    for k, v in bl.items():
        if k == "books_lazy":
            result["books_preview"] = _serialize_books(v)
        elif v is not None:
            result[k] = v
    return result


def _parse_extensions(extensions: list[str] | None) -> list[Extension | str]:
    if not extensions:
        return []
    result = []
    for ext in extensions:
        try:
            result.append(Extension[ext.upper()])
        except KeyError:
            result.append(ext)
    return result


def _parse_languages(languages: list[str] | None) -> list[Language | str]:
    if not languages:
        return []
    result = []
    for lang in languages:
        try:
            result.append(Language[lang.upper()])
        except KeyError:
            result.append(lang)
    return result


@mcp.tool()
async def search_books(
    query: str,
    exact: bool = False,
    from_year: int | None = None,
    to_year: int | None = None,
    languages: list[str] | None = None,
    extensions: list[str] | None = None,
    count: int = 10,
) -> str:
    """Search for books on Z-Library.

    Args:
        query: Search query string
        exact: Whether to match the exact phrase
        from_year: Filter results from this year
        to_year: Filter results up to this year
        languages: Filter by languages (e.g. ["english", "french"])
        extensions: Filter by file extensions (e.g. ["pdf", "epub"])
        count: Number of results per page (1-50, default 10)
    """
    lib = await _get_client()
    paginator = await lib.search(
        q=query,
        exact=exact,
        from_year=from_year,
        to_year=to_year,
        lang=_parse_languages(languages),
        extensions=_parse_extensions(extensions),
        count=count,
    )
    results = await paginator.next()
    return json.dumps(
        {
            "books": _serialize_books(results),
            "page": paginator.page,
            "total_pages": paginator.total,
        },
        indent=2,
    )


@mcp.tool()
async def full_text_search(
    query: str,
    phrase: bool = False,
    words: bool = False,
    exact: bool = False,
    from_year: int | None = None,
    to_year: int | None = None,
    languages: list[str] | None = None,
    extensions: list[str] | None = None,
    count: int = 10,
) -> str:
    """Search within the full text content of books on Z-Library.

    Args:
        query: Search query string
        phrase: Match as an exact phrase (requires at least 2 words)
        words: Match individual words
        exact: Whether to match exact terms in metadata
        from_year: Filter results from this year
        to_year: Filter results up to this year
        languages: Filter by languages (e.g. ["english", "french"])
        extensions: Filter by file extensions (e.g. ["pdf", "epub"])
        count: Number of results per page (1-50, default 10)
    """
    lib = await _get_client()
    paginator = await lib.full_text_search(
        q=query,
        phrase=phrase,
        words=words,
        exact=exact,
        from_year=from_year,
        to_year=to_year,
        lang=_parse_languages(languages),
        extensions=_parse_extensions(extensions),
        count=count,
    )
    results = await paginator.next()
    return json.dumps(
        {
            "books": _serialize_books(results),
            "page": paginator.page,
            "total_pages": paginator.total,
        },
        indent=2,
    )


@mcp.tool()
async def get_book(book_id: str) -> str:
    """Get detailed information about a specific book by its ID.

    Args:
        book_id: The Z-Library book ID
    """
    lib = await _get_client()
    book = await lib.get_by_id(book_id)
    return json.dumps(_serialize_book(book), indent=2)


@mcp.tool()
async def get_download_limits() -> str:
    """Get the current user's daily download limits and remaining quota."""
    lib = await _get_client()
    limits = await lib.profile.get_limits()
    return json.dumps(limits, indent=2)


@mcp.tool()
async def get_download_history(
    page: int = 1,
    date_from: str | None = None,
    date_to: str | None = None,
) -> str:
    """Get the user's book download history.

    Args:
        page: Page number (default 1)
        date_from: Start date filter in YYYY-MM-DD format
        date_to: End date filter in YYYY-MM-DD format
    """
    lib = await _get_client()

    df = date.fromisoformat(date_from) if date_from else None
    dt = date.fromisoformat(date_to) if date_to else None

    paginator = await lib.profile.download_history(page=page, date_from=df, date_to=dt)
    return json.dumps(
        {
            "downloads": _serialize_books(paginator.result),
            "page": paginator.page,
        },
        indent=2,
    )


@mcp.tool()
async def search_public_booklists(
    query: str,
    count: int = 10,
    order: str | None = None,
) -> str:
    """Search public booklists on Z-Library.

    Args:
        query: Search query for booklists
        count: Number of results per page (default 10)
        order: Sort order - "popular", "newest", or "recent"
    """
    lib = await _get_client()

    order_opt: OrderOptions | str = ""
    if order:
        order_map = {
            "popular": OrderOptions.POPULAR,
            "newest": OrderOptions.NEWEST,
            "recent": OrderOptions.RECENT,
        }
        order_opt = order_map.get(order.lower(), "")

    paginator = await lib.profile.search_public_booklists(
        q=query, count=count, order=order_opt
    )
    results = await paginator.next()
    return json.dumps(
        {
            "booklists": [_serialize_booklist(bl) for bl in results],
            "page": paginator.page,
            "total_pages": paginator.total,
        },
        indent=2,
    )


@mcp.tool()
async def search_private_booklists(
    query: str,
    count: int = 10,
    order: str | None = None,
) -> str:
    """Search your private booklists on Z-Library.

    Args:
        query: Search query for booklists
        count: Number of results per page (default 10)
        order: Sort order - "popular", "newest", or "recent"
    """
    lib = await _get_client()

    order_opt: OrderOptions | str = ""
    if order:
        order_map = {
            "popular": OrderOptions.POPULAR,
            "newest": OrderOptions.NEWEST,
            "recent": OrderOptions.RECENT,
        }
        order_opt = order_map.get(order.lower(), "")

    paginator = await lib.profile.search_private_booklists(
        q=query, count=count, order=order_opt
    )
    results = await paginator.next()
    return json.dumps(
        {
            "booklists": [_serialize_booklist(bl) for bl in results],
            "page": paginator.page,
            "total_pages": paginator.total,
        },
        indent=2,
    )


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
