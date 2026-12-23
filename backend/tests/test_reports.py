import csv
import io
from datetime import date, datetime, time, timedelta

import pytest
from openpyxl import load_workbook

from app import reports

EXPORTS = ["/api/punches", "/api/daily"]


@pytest.fixture
def history(db):
    db.executemany(
        "INSERT INTO people VALUES (?, ?)", [("7", "Luis Peña"), ("8", "=1+1"), ("9", "<b>Eva</b>")]
    )
    rows = [
        ("7", "2026-01-05T07:58:10"),
        ("7", "2026-01-05T12:01:00"),
        ("7", "2026-01-05T16:03:40"),
        ("8", "2026-01-05T08:00:00"),
        ("8", "2026-01-05T08:04:59"),  # the same arrival, scanned twice
        ("9", "2026-01-06T08:10:00"),
    ]
    db.executemany("INSERT INTO punches VALUES (?, ?, 1, 255)", rows)
    db.commit()


def test_daily_rows(client, history):
    report = client.get("/api/daily").json()
    assert report["total"] == 3
    eva, twice, luis = report["items"]
    assert luis == {
        "user_id": "7",
        "name": "Luis Peña",
        "date": "2026-01-05",
        "first": "7:58 AM",
        "last": "4:03 PM",
        "hours": "8:05",
        "times": "7:58 AM, 12:01 PM, 4:03 PM",
    }
    assert (eva["first"], eva["last"], eva["hours"]) == ("8:10 AM", None, None)
    assert (twice["first"], twice["last"], twice["times"]) == ("8:00 AM", None, "8:00 AM, 8:04 AM")


def test_daily_filters_and_pages(client, db, history):
    params = {"user_id": "7", "from": "2026-01-05", "to": "2026-01-05"}
    assert client.get("/api/daily", params=params).json()["total"] == 1
    start = datetime(2025, 1, 1, 8)
    db.executemany(
        "INSERT INTO punches VALUES ('7', ?, 1, 255)",
        [((start + timedelta(days=i)).isoformat(),) for i in range(60)],
    )
    db.commit()
    first = client.get("/api/daily").json()
    second = client.get("/api/daily", params={"page": 2}).json()
    assert (first["total"], len(first["items"]), len(second["items"])) == (63, 50, 13)


def test_punch_state_is_readable(client, db, history):
    db.execute("INSERT INTO punches VALUES ('7', '2026-01-07T08:00:00', 1, 1)")
    db.execute("INSERT INTO punches VALUES ('7', '2026-01-08T08:00:00', 1, 99)")
    db.commit()
    states = [p["state"] for p in client.get("/api/punches").json()["items"]]
    assert states[:3] == ["Code 99", "Check-out", None]


def test_daily_excel_has_real_dates_times_and_durations(client, history):
    response = client.get("/api/daily.xlsx", params={"from": "2026-01-05", "to": "2026-01-05"})
    assert (
        'filename="daily_from-2026-01-05_to-2026-01-05.xlsx"'
        in (response.headers["content-disposition"])
    )
    rows = list(load_workbook(io.BytesIO(response.content)).active.iter_rows(values_only=True))
    assert rows[0] == ("Name", "Date", "First", "Last", "Hours", "All punches")
    assert rows[1][0] == "=1+1"  # text, not a formula
    luis = rows[2]
    assert luis[1].date() == date(2026, 1, 5)
    assert (luis[2], luis[3]) == (time(7, 58), time(16, 3))
    assert luis[4] in (time(8, 5), timedelta(hours=8, minutes=5))


def test_daily_csv(client, history):
    text = client.get("/api/daily.csv").content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text)))
    assert rows[2][0] == "'=1+1"
    assert rows[3] == [
        "Luis Peña", "2026-01-05", "7:58 AM", "4:03 PM", "8:05", "7:58 AM, 12:01 PM, 4:03 PM"
    ]  # fmt: skip


def test_punches_csv(client, history):
    text = client.get("/api/punches.csv", params={"user_id": "7"}).content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text)))
    assert rows[0] == ["ID", "Name", "Date", "Time", "State", "Verify code"]
    assert rows[1] == ["7", "Luis Peña", "2026-01-05", "4:03:40 PM", "", "1"]
    assert rows[2][3] == "12:01:00 PM"


@pytest.mark.parametrize("path", EXPORTS)
def test_print_page_escapes_names_and_shows_the_period(client, history, path):
    response = client.get(f"{path}.html", params={"from": "2026-01-06"})
    assert response.headers["content-type"].startswith("text/html")
    assert "&lt;b&gt;Eva" in response.text
    assert "<b>Eva" not in response.text
    assert "from 2026-01-06" in response.text


def test_print_page_refuses_a_huge_table(client, history, monkeypatch):
    monkeypatch.setattr("app.reports.PRINT_LIMIT", 2)
    response = client.get("/api/daily.html")
    assert response.status_code == 422
    assert "shorter period" in response.text
    assert "Luis" not in response.text


@pytest.mark.parametrize("path", EXPORTS)
def test_exports_need_login_and_a_known_format(anon, client, path):
    assert client.get(f"{path}.exe").status_code == 422
    client.post("/api/logout")
    for ext in ("csv", "xlsx", "html"):
        assert client.get(f"{path}.{ext}").status_code == 401


def test_midnight_and_noon():
    shown = [reports.text(time(h, 5)) for h in (0, 1, 11, 12, 13, 23)]
    assert shown == ["12:05 AM", "1:05 AM", "11:05 AM", "12:05 PM", "1:05 PM", "11:05 PM"]


def test_excel_shows_am_pm_but_keeps_real_times(client, history):
    book = load_workbook(io.BytesIO(client.get("/api/daily.xlsx").content))
    cell = next(r for r in book.active.iter_rows() if r[0].value == "Luis Peña")[2]
    assert cell.value == time(7, 58)
    assert cell.number_format == "h:mm:ss AM/PM"


def test_daily_report_shows_the_id_of_someone_without_a_name(client, db):
    db.execute("INSERT INTO people VALUES ('77', '')")
    for user_id in ("77", "78"):
        db.execute("INSERT INTO punches VALUES (?, '2026-01-05T08:00:00', 1, 255)", (user_id,))
    db.commit()
    names = [d["name"] for d in client.get("/api/daily").json()["items"]]
    assert names == ["ID 77", "ID 78"]


def test_punches_excel_keeps_ids_as_numbers(client, history):
    book = load_workbook(io.BytesIO(client.get("/api/punches.xlsx").content))
    assert book.active["A2"].value == 9
    assert book.active.column_dimensions["B"].width > 20
