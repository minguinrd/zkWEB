"""The punch list and the daily report: their queries, rows and export formats."""

import csv
import io
import sqlite3
from collections.abc import Iterable
from datetime import date, datetime, time, timedelta
from html import escape
from typing import Any

import xlsxwriter

# Only fixed SQL fragments are formatted into these; every value is a bound parameter.
PUNCHES = """
SELECT p.user_id, coalesce(n.name, '') AS name, p.timestamp, p.status, p.punch
FROM punches p LEFT JOIN people n USING (user_id)
WHERE {} ORDER BY p.timestamp DESC, p.user_id
"""
DAILY = """
SELECT p.user_id, coalesce(nullif(n.name, ''), 'ID ' || p.user_id) AS name,
    substr(p.timestamp, 1, 10) AS day,
    min(p.timestamp) AS first, max(p.timestamp) AS last,
    group_concat(substr(p.timestamp, 12, 5), ', ' ORDER BY p.timestamp) AS times
FROM punches p LEFT JOIN people n USING (user_id)
WHERE {} GROUP BY p.user_id, day ORDER BY day DESC, name, p.user_id
"""

ACTIVITY = "SELECT at, username, action, detail FROM activity WHERE {} ORDER BY id DESC"

# The state key pressed on the K20; it records 255 when nobody presses one.
STATES = ["Check-in", "Check-out", "Break out", "Break in", "Overtime in", "Overtime out"]
NO_STATE = 255

# People often scan twice on arrival. Punches this close together are not a departure.
SAME_ARRIVAL = timedelta(minutes=5)

PRINT_LIMIT = 10_000

PUNCH_COLUMNS = ["ID", "Name", "Date", "Time", "State", "Verify code"]
DAILY_COLUMNS = ["Name", "Date", "First", "Last", "Hours", "All punches"]


def state(code: int) -> str | None:
    if code == NO_STATE:
        return None
    return STATES[code] if 0 <= code < len(STATES) else f"Code {code}"


def punch_row(r: sqlite3.Row) -> list[Any]:
    when = datetime.fromisoformat(r["timestamp"])
    return [r["user_id"], r["name"], when.date(), when.time(), state(r["punch"]), r["status"]]


def daily_row(r: sqlite3.Row) -> list[Any]:
    # Whole minutes, so that the hours match the times shown.
    first, last = (datetime.fromisoformat(r[k]).replace(second=0) for k in ("first", "last"))
    left = last - first >= SAME_ARRIVAL
    return [
        r["name"],
        first.date(),
        first.time(),
        last.time() if left else None,
        last - first if left else None,
        ", ".join(text(time.fromisoformat(t)) for t in r["times"].split(", ")),
    ]


def text(value: Any, clock: str = "%I:%M %p") -> str:
    """A cell as shown on paper and in CSV."""
    if value is None:
        return ""
    if isinstance(value, timedelta):
        minutes = int(value.total_seconds()) // 60
        return f"{minutes // 60}:{minutes % 60:02}"
    if isinstance(value, time):
        return value.strftime(clock).lstrip("0")
    return str(value)


def csv_safe(value: str) -> str:
    """Stop spreadsheets from running a name as a formula."""
    return "'" + value if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


def to_csv(columns: list[str], rows: Iterable[list[Any]], clock: str) -> str:
    out = io.StringIO()
    out.write("\ufeff")  # without it Excel garbles accented names
    writer = csv.writer(out)
    writer.writerow(columns)
    writer.writerows([csv_safe(text(v, clock)) for v in row] for row in rows)
    return out.getvalue()


def to_xlsx(columns: list[str], rows: Iterable[list[Any]]) -> bytes:
    out = io.BytesIO()
    book = xlsxwriter.Workbook(out, {"in_memory": True})
    sheet = book.add_worksheet()
    has_id = columns[0] == "ID"  # the same word in Spanish
    formats = {
        date: book.add_format({"num_format": "yyyy-mm-dd"}),
        time: book.add_format({"num_format": "h:mm:ss AM/PM"}),
        timedelta: book.add_format({"num_format": "[h]:mm"}),
    }
    sheet.write_row(0, 0, columns, book.add_format({"bold": True}))
    last = 0
    for last, row in enumerate(rows, start=1):  # noqa: B007
        for column, value in enumerate(row):
            if type(value) in formats:
                sheet.write_datetime(last, column, value, formats[type(value)])
            elif has_id and column == 0 and value.isdecimal() and str(int(value)) == value:
                sheet.write_number(last, column, int(value))  # so that IDs sort as numbers
            elif isinstance(value, str):
                sheet.write_string(last, column, value)  # never as a formula
            else:
                sheet.write(last, column, value)
    sheet.freeze_panes(1, 0)
    sheet.autofilter(0, 0, last, len(columns) - 1)
    sheet.set_column(0, len(columns) - 1, 12)
    sheet.set_column(int(has_id), int(has_id), 28)  # the name
    book.close()
    return out.getvalue()


PAGE = """<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><title>{title}</title><style>
body {{ font: 10pt system-ui, sans-serif; margin: 1.5rem }}
h1 {{ font-size: 14pt; margin: 0 }}
table {{ border-collapse: collapse; width: 100%; margin-top: 1rem }}
th, td {{ border-bottom: 1px solid #ccc; padding: 3px 6px; text-align: left }}
tr {{ break-inside: avoid }}
@media print {{ body {{ margin: 0 }} }}
</style></head><body><h1>{title}</h1><p>{subtitle}</p>{body}</body></html>"""


def to_html(
    lang: str, title: str, subtitle: str, columns: list[str], rows: list[list[Any]], clock: str
) -> str:
    """A page that opens the browser's print dialog, which can also save it as PDF."""
    head = "".join(f"<th>{escape(c)}</th>" for c in columns)
    body = "".join(
        "<tr>" + "".join(f"<td>{escape(text(v, clock))}</td>" for v in row) + "</tr>"
        for row in rows
    )
    table = f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"
    script = "<script>window.onload = () => window.print()</script>"
    return PAGE.format(
        lang=lang, title=escape(title), subtitle=escape(subtitle), body=table + script
    )


def too_long_html(lang: str, title: str, message: str) -> str:
    return PAGE.format(lang=lang, title=escape(title), subtitle=escape(message), body="")
