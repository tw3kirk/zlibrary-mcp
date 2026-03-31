# zlibrary-mcp

A [Model Context Protocol (MCP)](https://modelcontextprotocol.io) server that wraps the unofficial Z-Library API, letting Claude search for books, browse booklists, check download limits, and more.

## Available Tools

| Tool | Description |
|------|-------------|
| `search_books` | Search for books by query with filters (year, language, extension, exact match) |
| `full_text_search` | Search within the full text content of books |
| `get_book` | Get detailed information about a specific book by its Z-Library ID |
| `get_download_limits` | Check your daily download quota and remaining downloads |
| `get_download_history` | Browse your download history with optional date filters |
| `search_public_booklists` | Search community-created public booklists |
| `search_private_booklists` | Search your own private booklists |

## Prerequisites

- Python 3.10+
- A Z-Library account (email and password)

## Installation

```bash
# Clone the repository
git clone https://github.com/tw3kirk/zlibrary-mcp.git
cd zlibrary-mcp

# Install with pip
pip install .
```

Or install in development mode:

```bash
pip install -e .
```

## Configuration

The server requires your Z-Library credentials as environment variables:

| Variable | Required | Description |
|----------|----------|-------------|
| `ZLIBRARY_EMAIL` | Yes | Your Z-Library account email |
| `ZLIBRARY_PASSWORD` | Yes | Your Z-Library account password |
| `ZLIBRARY_ONION` | No | Set to `true` to use Tor onion domains |
| `ZLIBRARY_PROXY` | No | Proxy URL (e.g. `socks5://127.0.0.1:9050` for Tor) |

## Using with Claude Desktop

Add this to your Claude Desktop configuration file:

- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "zlibrary": {
      "command": "zlibrary-mcp",
      "env": {
        "ZLIBRARY_EMAIL": "your-email@example.com",
        "ZLIBRARY_PASSWORD": "your-password"
      }
    }
  }
}
```

If you installed in a virtual environment or with `uv`, use the full path:

```json
{
  "mcpServers": {
    "zlibrary": {
      "command": "/path/to/your/venv/bin/zlibrary-mcp",
      "env": {
        "ZLIBRARY_EMAIL": "your-email@example.com",
        "ZLIBRARY_PASSWORD": "your-password"
      }
    }
  }
}
```

Or run it with `uvx` directly (no install needed):

```json
{
  "mcpServers": {
    "zlibrary": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/tw3kirk/zlibrary-mcp.git", "zlibrary-mcp"],
      "env": {
        "ZLIBRARY_EMAIL": "your-email@example.com",
        "ZLIBRARY_PASSWORD": "your-password"
      }
    }
  }
}
```

## Using with Claude Code

Add the MCP server to your Claude Code configuration:

```bash
claude mcp add zlibrary -- zlibrary-mcp \
  -e ZLIBRARY_EMAIL=your-email@example.com \
  -e ZLIBRARY_PASSWORD=your-password
```

## Using with Tor

If you want to route traffic through Tor for privacy:

1. Install and start the Tor service:
   ```bash
   sudo apt install tor
   sudo systemctl enable --now tor
   ```

2. Configure the MCP server with onion mode and proxy:
   ```json
   {
     "mcpServers": {
       "zlibrary": {
         "command": "zlibrary-mcp",
         "env": {
           "ZLIBRARY_EMAIL": "your-email@example.com",
           "ZLIBRARY_PASSWORD": "your-password",
           "ZLIBRARY_ONION": "true",
           "ZLIBRARY_PROXY": "socks5://127.0.0.1:9050"
         }
       }
     }
   }
   ```

## Tool Details

### search_books

Search for books with optional filters.

**Parameters:**
- `query` (string, required) - Search query
- `exact` (boolean) - Match exact phrase
- `from_year` (integer) - Filter from year
- `to_year` (integer) - Filter to year
- `languages` (string[]) - Language filters (e.g. `["english", "french"]`)
- `extensions` (string[]) - File type filters (e.g. `["pdf", "epub"]`)
- `count` (integer) - Results per page (1-50, default 10)

### full_text_search

Search within book content.

**Parameters:**
- `query` (string, required) - Search query
- `phrase` (boolean) - Match as exact phrase (needs 2+ words)
- `words` (boolean) - Match individual words
- `exact` (boolean) - Match exact terms in metadata
- `from_year`, `to_year`, `languages`, `extensions`, `count` - Same as `search_books`

### get_book

Fetch full details for a specific book.

**Parameters:**
- `book_id` (string, required) - The Z-Library book ID

### get_download_limits

Returns your daily download quota, usage, remaining downloads, and reset time. No parameters.

### get_download_history

Browse your download history.

**Parameters:**
- `page` (integer) - Page number (default 1)
- `date_from` (string) - Start date in `YYYY-MM-DD` format
- `date_to` (string) - End date in `YYYY-MM-DD` format

### search_public_booklists

Search community booklists.

**Parameters:**
- `query` (string, required) - Search query
- `count` (integer) - Results per page (default 10)
- `order` (string) - Sort: `"popular"`, `"newest"`, or `"recent"`

### search_private_booklists

Search your own booklists. Same parameters as `search_public_booklists`.

## Supported Languages

The server accepts language names as strings. Common values: `english`, `french`, `german`, `spanish`, `russian`, `chinese`, `japanese`, `korean`, `arabic`, `portuguese`, `italian`, `dutch`, `polish`, `turkish`, `hindi`, and [many more](src/zlibrary/const.py).

## Supported File Extensions

`txt`, `pdf`, `fb2`, `epub`, `lit`, `mobi`, `rtf`, `djv`, `djvu`, `azw`, `azw3`

## Python Library Usage

The underlying Z-Library client can also be used directly as a Python library:

```python
import zlibrary
import asyncio

async def main():
    lib = zlibrary.AsyncZlib()
    await lib.login(email, password)

    paginator = await lib.search(q="biology", count=10)
    results = await paginator.next()

    book = await results[0].fetch()
    print(book)

asyncio.run(main())
```

See the [zlibrary source](src/zlibrary/) for full API details.

## License

GPLv3
