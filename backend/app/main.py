import asyncio
import logging
import sqlite3
from collections.abc import Iterator
from contextlib import asynccontextmanager, closing, suppress
from datetime import date, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel, Field, StringConstraints
from starlette.middleware.sessions import SessionMiddleware

from app import accounts, reports
from app.activity import recorded
from app.backup import backup_file, backup_loop, last_backup, list_backups
from app.config import Settings, load_settings
from app.db import connect_db, upgrade
from app.device import (
    K20,
    DeviceBusy,
    DeviceError,
    InvalidUser,
    ProtectedUser,
    UserExists,
    UserNotFound,
    make_k20,
)
from app.i18n import Translator, translate_entry, translator
from app.sync import clear_punches, sync, sync_loop

PAGE_SIZE = 50
STATUS_WAIT = 2  # seconds the dashboard waits for a busy K20

# Handlers are plain functions so blocking device and database calls run in the thread pool.


class LoginBody(BaseModel):
    username: str
    password: str


Role = Literal["admin", "operator", "viewer"]
Password = Annotated[str, Field(min_length=accounts.MIN_PASSWORD, max_length=200)]


class AccountCreate(BaseModel):
    username: str = Field(pattern=r"^[A-Za-z0-9._-]{1,32}$")
    password: Password
    role: Role


class AccountEdit(BaseModel):
    role: Role
    password: Password | None = None


class OwnPassword(BaseModel):
    current: str
    new: Password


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


def get_k20(request: Request) -> K20:
    return request.app.state.k20


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
    with closing(connect_db(request.app.state.settings.db_path)) as db:
        yield db


Device = Annotated[K20, Depends(get_k20)]
Db = Annotated[sqlite3.Connection, Depends(get_db)]
T = Annotated[Translator, Depends(translator)]


def require_login(request: Request, db: Db) -> sqlite3.Row:
    """The account behind the session, read each time so that changes apply at once."""
    session = request.session
    account = db.execute(
        "SELECT * FROM accounts WHERE id = ? AND version = ?",
        (session.get("account"), session.get("version")),
    ).fetchone()
    if not account:
        raise HTTPException(401, "Log in first.")
    return account


Account = Annotated[sqlite3.Row, Depends(require_login)]


def require_operator(account: Account) -> None:
    if account["role"] not in ("admin", "operator"):
        raise HTTPException(403, "Only an operator or an administrator can do this.")


def check_k20_role(account: sqlite3.Row, is_admin: bool) -> bool:
    """Whether the account is limited to ordinary K20 users.

    A K20 administrator can wipe the terminal from its keypad, so operators cannot create one.
    """
    limited = account["role"] != "admin"
    if limited and is_admin:
        raise HTTPException(403, "Only an administrator can make someone a K20 administrator.")
    return limited


def require_admin(account: Account) -> None:
    if account["role"] != "admin":
        raise HTTPException(403, "Only an administrator can do this.")


public = APIRouter(prefix="/api")
private = APIRouter(prefix="/api", dependencies=[Depends(require_login)])
operator = APIRouter(prefix="/api", dependencies=[Depends(require_operator)])
admin = APIRouter(prefix="/api", dependencies=[Depends(require_admin)])


Page = Annotated[int, Query(ge=1, le=10**9)]


def fetch_page(db: sqlite3.Connection, sql: str, filters: tuple, page: int) -> tuple[list, int]:
    where, params = filters
    query = sql.format(where)
    rows = db.execute(f"{query} LIMIT ? OFFSET ?", [*params, PAGE_SIZE, (page - 1) * PAGE_SIZE])
    total = db.execute(f"SELECT count(*) FROM ({query})", params).fetchone()[0]
    return rows.fetchall(), total


@public.get("/health")
def health() -> dict:
    return {"ok": True}


@public.post("/login", status_code=204)
def login(body: LoginBody, request: Request, db: Db) -> None:
    account = accounts.log_in(db, body.username, body.password)
    if not account:
        raise HTTPException(401, "Wrong username or password.")
    request.session.update(account=account["id"], version=account["version"])


@public.post("/logout", status_code=204)
def logout(request: Request) -> None:
    request.session.clear()


@private.get("/me")
def me(account: Account) -> dict:
    return {"username": account["username"], "role": account["role"]}


@private.put("/me/password", status_code=204)
def change_own_password(body: OwnPassword, request: Request, account: Account, db: Db) -> None:
    if not accounts.matches(body.current, account["password"]):
        raise HTTPException(422, "The current password is wrong.")
    with recorded(db, account, "Changed own password"):
        request.session["version"] = accounts.set_password(db, account["id"], body.new)


@admin.get("/accounts")
def list_accounts(db: Db) -> list[dict]:
    return accounts.list_accounts(db)


@admin.post("/accounts", status_code=201)
def create_account(body: AccountCreate, account: Account, db: Db) -> None:
    with recorded(db, account, "Added account", f"{body.username}, {body.role}"):
        accounts.create(db, body.username, body.password, body.role)


@admin.put("/accounts/{account_id}", status_code=204)
def edit_account(account_id: int, body: AccountEdit, account: Account, db: Db) -> None:
    old = accounts.get(db, account_id)
    changes = [f"role {old['role']} to {body.role}"] if body.role != old["role"] else []
    changes += ["password"] if body.password else []
    detail = f"{old['username']}: {', '.join(changes) or 'no changes'}"
    with recorded(db, account, "Edited account", detail):
        accounts.set_role(db, account_id, body.role)
        if body.password:
            accounts.set_password(db, account_id, body.password)


@admin.delete("/accounts/{account_id}", status_code=204)
def delete_account(account_id: int, account: Account, db: Db) -> None:
    with recorded(db, account, "Deleted account", accounts.get(db, account_id)["username"]):
        accounts.delete(db, account_id)


@admin.get("/activity")
def list_activity(db: Db, t: T, page: Page = 1) -> dict:
    rows, total = fetch_page(db, reports.ACTIVITY, ("1", []), page)
    return {"items": [translate_entry(dict(r), t) for r in rows], "total": total}


@private.get("/status")
def status(request: Request, k20: Device, db: Db, t: T) -> dict:
    device, error, busy = None, None, False
    try:
        device = k20.info(wait=STATUS_WAIT)
    except DeviceBusy:
        busy = True
    except DeviceError as exc:
        error = t(str(exc))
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
        "last_success": state["last_success"],
        "last_error": state["last_error"] and t(state["last_error"]),
    }


@operator.post("/sync")
def sync_now(k20: Device, db: Db) -> dict:
    return {"new": sync(k20, db)}


@operator.get("/users")
def list_users(k20: Device) -> list[dict]:
    return k20.list_users()


@operator.post("/users", status_code=201)
def create_user(body: UserCreate, account: Account, k20: Device, db: Db) -> None:
    check_k20_role(account, body.is_admin)
    # History is stored by ID, so a new person on an old ID would inherit someone's punches.
    old = db.execute("SELECT name FROM people WHERE user_id = ?", (body.user_id,)).fetchone()
    if old and old["name"].casefold() != body.name.casefold():
        raise UserExists(
            f"ID {body.user_id} belongs to {old['name']} in the history. Use another ID, "
            f"or enter the name {old['name']} to add the same person again."
        )
    with recorded(db, account, "Added K20 user", f"{body.name} ({body.user_id})"):
        k20.create_user(body.user_id, body.name, body.card, body.pin or "", body.is_admin)


@operator.put("/users/{user_id}", status_code=204)
def update_user(user_id: str, body: UserEdit, account: Account, k20: Device, db: Db) -> None:
    limited = check_k20_role(account, body.is_admin)
    who = f"{body.name} ({user_id})"
    with recorded(db, account, "Edited K20 user", who) as entry:
        changes = k20.update_user(user_id, body.name, body.card, body.pin, body.is_admin, limited)
        entry.detail = f"{who}: {', '.join(changes) or 'no changes'}"


@operator.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: str, account: Account, k20: Device, db: Db) -> None:
    with recorded(db, account, "Deleted K20 user", f"ID {user_id}") as entry:
        name = k20.delete_user(user_id, ordinary_only=account["role"] != "admin")
        entry.detail = f"{name} ({user_id})"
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


@private.get("/punches")
def punches(db: Db, t: T, filters: PunchFilter, page: Page = 1) -> dict:
    rows, total = fetch_page(db, reports.PUNCHES, filters, page)
    keys = ("user_id", "name", "timestamp")
    items = [
        {k: r[k] for k in keys} | {"state": (s := reports.state(r["punch"])) and t(s)} for r in rows
    ]
    return {"items": items, "total": total}


@private.get("/daily")
def daily(db: Db, filters: PunchFilter, page: Page = 1) -> dict:
    rows, total = fetch_page(db, reports.DAILY, filters, page)
    keys = ("name", "date", "first", "last", "hours", "times")
    items = [
        {"user_id": r["user_id"]}
        | {k: reports.text(v) or None for k, v in zip(keys, reports.daily_row(r), strict=True)}
        for r in rows
    ]
    return {"items": items, "total": total}


REPORTS = {
    "punches": (
        "Punches",
        reports.PUNCHES,
        reports.PUNCH_COLUMNS,
        reports.punch_row,
        "%I:%M:%S %p",
    ),
    "daily": (
        "Daily attendance",
        reports.DAILY,
        reports.DAILY_COLUMNS,
        reports.daily_row,
        "%I:%M %p",
    ),
}
TOO_LONG = "{:,} rows are too many to print. Choose a shorter period or one person."
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@private.get("/{report}.{ext}")
def export(
    report: Literal["punches", "daily"],
    ext: Literal["csv", "xlsx", "html"],
    request: Request,
    db: Db,
    t: T,
    filters: PunchFilter,
    from_: Annotated[date | None, Query(alias="from")] = None,
    to: date | None = None,
) -> Response:
    title, sql, columns, to_row, clock = REPORTS[report]
    title, columns = t(title), [t(c) for c in columns]
    where, params = filters
    rows = [to_row(r) for r in db.execute(sql.format(where), params)]
    if report == "punches":
        for row in rows:
            row[4] = row[4] and t(row[4])  # the state
    period = [f"{t(word)} {day}" for word, day in (("from", from_), ("to", to)) if day]
    if ext == "html":
        lang = "es" if request.cookies.get("lang") == "es" else "en"
        if len(rows) > reports.PRINT_LIMIT:
            return HTMLResponse(
                reports.too_long_html(lang, title, t(TOO_LONG.format(len(rows)))), 422
            )
        subtitle = f"{' '.join(period) or t('All dates')} · {t(f'{len(rows):,} rows')}"
        return HTMLResponse(reports.to_html(lang, title, subtitle, columns, rows, clock))
    name = "_".join([t(report), *(p.replace(" ", "-") for p in period)])
    return Response(
        reports.to_csv(columns, rows, clock) if ext == "csv" else reports.to_xlsx(columns, rows),
        media_type="text/csv" if ext == "csv" else XLSX,
        headers={"Content-Disposition": f'attachment; filename="{name}.{ext}"'},
    )


@admin.get("/backups")
def backups(request: Request) -> list[dict]:
    return list_backups(request.app.state.settings)


@admin.get("/backups/{day}.db")
def download_backup(day: date, request: Request, account: Account, db: Db) -> FileResponse:
    file = backup_file(request.app.state.settings, day)
    if not file.is_file():
        raise HTTPException(404, f"There is no backup from {day}.")
    with recorded(db, account, "Downloaded backup", str(day)):
        return FileResponse(file, filename=file.name)


@admin.post("/device/time", status_code=204)
def set_time(account: Account, k20: Device, db: Db) -> None:
    with recorded(db, account, "Set K20 clock"), k20.session() as conn:
        conn.set_time(datetime.now())


@admin.post("/device/restart", status_code=204)
def restart(account: Account, k20: Device, db: Db) -> None:
    with recorded(db, account, "Restarted K20"), k20.session() as conn:
        conn.restart()


@admin.post("/device/clear-punches")
def clear(body: ClearBody, account: Account, k20: Device, db: Db) -> dict:
    with recorded(db, account, "Cleared punches from K20") as entry:
        cleared = clear_punches(k20, db)
        entry.detail = f"{cleared} punches"
    return {"cleared": cleared}


ERROR_STATUS = {
    DeviceError: 503,
    UserExists: 409,
    UserNotFound: 404,
    InvalidUser: 422,
    ProtectedUser: 403,
    accounts.AccountError: 409,
    accounts.AccountNotFound: 404,
}


def translated_http_error(request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        {"detail": translator(request)(exc.detail)}, exc.status_code, headers=exc.headers
    )


def translated_invalid_fields(request: Request, exc: RequestValidationError) -> JSONResponse:
    t = translator(request)
    errors = [error | {"msg": t(error["msg"])} for error in exc.errors()]
    return JSONResponse({"detail": jsonable_encoder(errors)}, 422)


def create_app(settings: Settings, k20: K20 | None = None) -> FastAPI:
    device = k20 or make_k20(settings)
    with closing(connect_db(settings.db_path)) as db:
        upgrade(db)
        accounts.ensure_admin(db, settings.admin_password)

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
            error,
            lambda request, exc, code=code: JSONResponse(
                {"detail": translator(request)(str(exc))}, code
            ),
        )
    app.add_exception_handler(HTTPException, translated_http_error)
    app.add_exception_handler(RequestValidationError, translated_invalid_fields)
    app.include_router(public)
    app.include_router(private)
    app.include_router(operator)
    app.include_router(admin)
    return app


def serve() -> FastAPI:
    """Entry point: uvicorn app.main:serve --factory"""
    logging.basicConfig(level=logging.INFO)
    return create_app(load_settings())
