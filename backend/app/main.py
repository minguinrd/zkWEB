import asyncio
import csv
import hmac
import io
import logging
import sqlite3
from collections.abc import Iterator
from contextlib import asynccontextmanager, closing, suppress
from datetime import date, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints
from starlette.middleware.sessions import SessionMiddleware

from app.backup import backup_loop, last_backup
from app.config import Settings, load_settings
from app.db import connect_db
from app.device import K20, DeviceBusy, DeviceError, InvalidUser, UserExists, UserNotFound, make_k20
from app.sync import clear_punches, sync, sync_loop

PAGE_SIZE = 50
STATUS_WAIT = 2  # seconds the dashboard waits for a busy K20

# Handlers are plain functions so blocking device and database calls run in the thread pool.


class LoginBody(BaseModel):
    password: str


Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, pattern=r"^[^\x00-\x1f]+$")
]


class UserEdit(BaseModel):
    name: Name
    card: int = Field(0, ge=0, le=4294967295)
    pin: str | None = Field(None, pattern=r"^[0-9]{0,8}$")
    is_admin: bool = False


class UserCreate(UserEdit):
    user_id: str = Field(pattern=r"^[1-9][0-9]{0,8}$")


class ClearBody(BaseModel):
    confirm: Literal["CLEAR"]


def require_login(request: Request) -> None:
    if not request.session.get("admin"):
        raise HTTPException(401, "Log in first.")


def get_k20(request: Request) -> K20:
    return request.app.state.k20


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
    with closing(connect_db(request.app.state.settings.db_path)) as db:
        yield db


Device = Annotated[K20, Depends(get_k20)]
Db = Annotated[sqlite3.Connection, Depends(get_db)]

public = APIRouter(prefix="/api")
private = APIRouter(prefix="/api", dependencies=[Depends(require_login)])


@public.get("/health")
def health() -> dict:
    return {"ok": True}


@public.post("/login", status_code=204)
def login(body: LoginBody, request: Request) -> None:
    expected = request.app.state.settings.admin_password
    if not hmac.compare_digest(body.password.encode(), expected.encode()):
        raise HTTPException(401, "Wrong password.")
    request.session["admin"] = True


@public.post("/logout", status_code=204)
def logout(request: Request) -> None:
    request.session.clear()


@private.get("/me", status_code=204)
def me() -> None:
    pass


@private.get("/status")
def status(request: Request, k20: Device, db: Db) -> dict:
    device, error, busy = None, None, False
    try:
        device = k20.info(wait=STATUS_WAIT)
    except DeviceBusy:
        busy = True
    except DeviceError as exc:
        error = str(exc)
    state = db.execute("SELECT last_success, last_error FROM sync_state").fetchone()
    backed_up = last_backup(request.app.state.settings)
    return {
        "online": device is not None,
        "device": device,
        "busy": busy,
        "error": error,
        "last_backup": backed_up,
        "backup_overdue": not backed_up or date.today() - backed_up > timedelta(days=1),
        "stored_punches": db.execute("SELECT count(*) FROM punches").fetchone()[0],
        **dict(state),
    }


@private.post("/sync")
def sync_now(k20: Device, db: Db) -> dict:
    return {"new": sync(k20, db)}


@private.get("/users")
def list_users(k20: Device) -> list[dict]:
    return k20.list_users()


@private.post("/users", status_code=201)
def create_user(body: UserCreate, k20: Device, db: Db) -> None:
    # History is stored by ID, so a new person on an old ID would inherit someone's punches.
    old = db.execute("SELECT name FROM people WHERE user_id = ?", (body.user_id,)).fetchone()
    if old and old["name"].casefold() != body.name.casefold():
        raise UserExists(
            f"ID {body.user_id} belongs to {old['name']} in the history. Use another ID, "
            f"or enter the name {old['name']} to add the same person again."
        )
    k20.create_user(body.user_id, body.name, body.card, body.pin or "", body.is_admin)


@private.put("/users/{user_id}", status_code=204)
def update_user(user_id: str, body: UserEdit, k20: Device) -> None:
    k20.update_user(user_id, body.name, body.card, body.pin, body.is_admin)


@private.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: str, k20: Device, db: Db) -> None:
    name = k20.delete_user(user_id)
    # They may never have been synced, and their punches still need a name.
    db.execute("INSERT OR IGNORE INTO people VALUES (?, ?)", (user_id, name))
    db.commit()


@private.get("/people")
def people(db: Db) -> list[dict]:
    return [dict(r) for r in db.execute("SELECT user_id, name FROM people ORDER BY name")]


def punch_filter(
    user_id: str | None = None,
    from_: Annotated[date | None, Query(alias="from")] = None,
    to: date | None = None,
) -> tuple[str, list[str]]:
    where, params = ["1"], []
    if user_id:
        where.append("p.user_id = ?")
        params.append(user_id)
    if from_:
        where.append("p.timestamp >= ?")
        params.append(from_.isoformat())
    if to:
        where.append("p.timestamp < ?")
        params.append(f"{to.isoformat()}T24")  # sorts after every time on that day
    return " AND ".join(where), params


PunchFilter = Annotated[tuple[str, list[str]], Depends(punch_filter)]

# Only fixed SQL fragments are formatted in; every value is a bound parameter.
PUNCHES = """
SELECT p.user_id, coalesce(n.name, '') AS name, p.timestamp, p.status, p.punch
FROM punches p LEFT JOIN people n USING (user_id)
WHERE {} ORDER BY p.timestamp DESC, p.user_id
"""


@private.get("/punches")
def punches(db: Db, filters: PunchFilter, page: Annotated[int, Query(ge=1, le=10**9)] = 1) -> dict:
    where, params = filters
    rows = db.execute(
        PUNCHES.format(where) + "LIMIT ? OFFSET ?", [*params, PAGE_SIZE, (page - 1) * PAGE_SIZE]
    )
    items = [dict(r) for r in rows]
    total = db.execute(f"SELECT count(*) FROM punches p WHERE {where}", params).fetchone()[0]
    return {"items": items, "total": total}


def csv_safe(text: str) -> str:
    """Stop spreadsheets from running a name as a formula."""
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


@private.get("/punches.csv")
def punches_csv(db: Db, filters: PunchFilter) -> Response:
    where, params = filters
    out = io.StringIO()
    out.write("\ufeff")  # without it Excel garbles accented names
    writer = csv.writer(out)
    writer.writerow(["user_id", "name", "timestamp", "status", "punch"])
    for r in db.execute(PUNCHES.format(where), params):
        writer.writerow(
            [csv_safe(r["user_id"]), csv_safe(r["name"]), r["timestamp"], r["status"], r["punch"]]
        )
    return Response(
        out.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="punches.csv"'},
    )


@private.post("/device/time", status_code=204)
def set_time(k20: Device) -> None:
    with k20.session() as conn:
        conn.set_time(datetime.now())


@private.post("/device/restart", status_code=204)
def restart(k20: Device) -> None:
    with k20.session() as conn:
        conn.restart()


@private.post("/device/clear-punches")
def clear(body: ClearBody, k20: Device, db: Db) -> dict:
    return {"cleared": clear_punches(k20, db)}


ERROR_STATUS = {DeviceError: 503, UserExists: 409, UserNotFound: 404, InvalidUser: 422}


def create_app(settings: Settings, k20: K20 | None = None) -> FastAPI:
    device = k20 or make_k20(settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        tasks = [
            asyncio.create_task(sync_loop(device, settings)),
            asyncio.create_task(backup_loop(settings)),
        ]
        yield
        for task in tasks:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    app = FastAPI(title="zkWEB", lifespan=lifespan)
    app.state.settings = settings
    app.state.k20 = device
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret,
        same_site="strict",
        max_age=12 * 60 * 60,
    )
    for error, code in ERROR_STATUS.items():
        app.add_exception_handler(
            error, lambda _, exc, code=code: JSONResponse({"detail": str(exc)}, code)
        )
    app.include_router(public)
    app.include_router(private)
    return app


def serve() -> FastAPI:
    """Entry point: uvicorn app.main:serve --factory"""
    logging.basicConfig(level=logging.INFO)
    return create_app(load_settings())
