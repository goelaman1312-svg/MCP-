import json
import os
import sqlite3
from contextlib import closing
from datetime import date as _date

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")
CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")

mcp = FastMCP("ExpenseTracker")


def connect() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def init_db():
    with closing(connect()) as c, c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS expenses(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
        """)


init_db()


def load_categories() -> dict[str, list[str]]:
    # Read fresh each time so the file can be edited without restarting
    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def check_date(value: str, field: str = "date") -> str:
    try:
        _date.fromisoformat(value)
    except ValueError:
        raise ToolError(f"{field} must be in YYYY-MM-DD format, got {value!r}.")
    return value


@mcp.tool()
def add_expense(
    date: str,
    amount: float,
    category: str,
    subcategory: str = "",
    note: str = "",
) -> dict:
    '''Add a new expense entry. date is YYYY-MM-DD. category and subcategory
    must come from get_categories (call it first if unsure).'''
    check_date(date)
    if amount <= 0:
        raise ToolError("amount must be greater than 0.")

    categories = load_categories()
    if category not in categories:
        raise ToolError(
            f"Unknown category {category!r}. Valid categories: {', '.join(categories)}."
        )
    if subcategory and subcategory not in categories[category]:
        raise ToolError(
            f"Unknown subcategory {subcategory!r} for {category!r}. "
            f"Valid subcategories: {', '.join(categories[category])}."
        )

    with closing(connect()) as c, c:
        cur = c.execute(
            "INSERT INTO expenses(date, amount, category, subcategory, note) VALUES (?,?,?,?,?)",
            (date, amount, category, subcategory, note),
        )
        return {"status": "ok", "id": cur.lastrowid}


@mcp.tool()
def list_expenses(start_date: str, end_date: str) -> list[dict]:
    '''List expense entries within an inclusive date range (dates are YYYY-MM-DD).'''
    check_date(start_date, "start_date")
    check_date(end_date, "end_date")
    with closing(connect()) as c:
        cur = c.execute(
            """
            SELECT id, date, amount, category, subcategory, note
            FROM expenses
            WHERE date BETWEEN ? AND ?
            ORDER BY id ASC
            """,
            (start_date, end_date),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]


@mcp.tool()
def summarize(
    start_date: str, end_date: str, category: str | None = None
) -> list[dict]:
    '''Summarize expenses by category within an inclusive date range (dates are
    YYYY-MM-DD). Optionally filter to a single category.'''
    check_date(start_date, "start_date")
    check_date(end_date, "end_date")
    query = """
        SELECT category, SUM(amount) AS total_amount
        FROM expenses
        WHERE date BETWEEN ? AND ?
    """
    params: list = [start_date, end_date]

    if category:
        query += " AND category = ?"
        params.append(category)

    query += " GROUP BY category ORDER BY category ASC"

    with closing(connect()) as c:
        cur = c.execute(query, params)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]


@mcp.tool()
def get_categories() -> dict[str, list[str]]:
    '''Return the allowed expense categories and their subcategories. Call this
    before add_expense to choose valid values.'''
    return load_categories()


@mcp.resource("expense://categories", mime_type="application/json")
def categories() -> str:
    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return f.read()


if __name__ == "__main__":
    mcp.run()
