# Expense Tracker MCP Server

A local [MCP](https://modelcontextprotocol.io) server built with [FastMCP](https://gofastmcp.com) that lets Claude record and summarize your expenses. Data is stored in a local SQLite database.

## Tools

| Tool | Description |
|------|-------------|
| `add_expense(date, amount, category, subcategory="", note="")` | Add an expense. `date` is `YYYY-MM-DD`. Category and subcategory are validated against `categories.json`. |
| `list_expenses(start_date, end_date)` | List expenses in an inclusive date range. |
| `summarize(start_date, end_date, category=None)` | Total spend per category in a date range, optionally for one category. |
| `get_categories()` | Return the allowed categories and subcategories. |

It also exposes the same category list as a resource: `expense://categories`.

## Project structure

```
main.py           # the MCP server (tools + resource)
categories.json   # allowed categories and subcategories (edit freely, no restart needed)
expenses.db       # SQLite database, created on first run (git-ignored)
pyproject.toml    # dependencies (fastmcp)
```

## Setup

Requires Python 3.14+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/goelaman1312-svg/MCP-.git
cd MCP-
uv sync
```

## Run and test

Open the MCP Inspector to try the tools in your browser (needs Node.js):

```bash
uv run fastmcp dev inspector main.py
```

Running `uv run python main.py` directly will appear to hang. That is normal: the server is waiting for an MCP client on stdio.

## Connect to Claude Desktop

Open **Settings → Developer → Edit Config** and add this under `mcpServers`, adjusting the paths for your machine:

```json
"expense-tracker": {
  "command": "C:/path/to/uv.exe",
  "args": [
    "run",
    "--directory",
    "C:/path/to/MCP-",
    "python",
    "main.py"
  ]
}
```

Find your `uv` path with `where uv` (Windows) or `which uv` (macOS/Linux). Then fully quit and reopen Claude Desktop and start a **new chat**.

### Windows Store (MSIX) installs

Use **Edit Config** rather than hunting for the file. Some versions read `%LOCALAPPDATA%\Claude-Data\<package>\claude_desktop_config.json`, not the `%APPDATA%\Claude` location, so editing the wrong copy has no effect.

## Connect to Claude Code

```bash
claude mcp add expense-tracker -- uv run --directory /path/to/MCP- python main.py
```

## Example prompts

- "Add an expense of 1000 rupees for groceries yesterday."
- "Summarize my expenses for December 2026."
- "How much did I spend on food this month?"

Claude calls `get_categories` first so it picks a valid category and subcategory.

## Customizing categories

Edit `categories.json`. The format is `{"category": ["subcategory", ...]}`. Changes apply immediately, because the file is read on every call.
