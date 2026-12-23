# K20 Device Manager Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A LAN web app to manage one ZKTeco K20: users, punches and the device itself.

**Architecture:** FastAPI wraps pyzk behind one `K20` class that serializes access and opens a connection per operation. A background task copies punches into SQLite, which serves all history. nginx serves the React build and proxies `/api`.

**Tech Stack:** Python 3.13, uv, FastAPI, pyzk 0.9, stdlib `sqlite3`, pytest; React, TypeScript, Vite, Tailwind CSS v4, shadcn/ui, React Router, TanStack Query, Vitest; Docker Compose.

**Spec:** `docs/superpowers/specs/2026-12-23-k20-device-manager-design.md`

## Global Constraints

- One K20, one admin login (password only). LAN use only.
- One device connection at a time: run exactly one uvicorn worker.
- Punches never duplicate; SQLite keeps them even if the device is wiped.
- Clearing requires a successful, complete sync first, plus typing `CLEAR`.
- With the K20 offline, history works and device actions return a clear error.
- Not in scope: shifts, payroll, corrections, multiple devices, live feed, remote enrollment.
- Timestamps are the device's local time, stored as naive ISO strings (`2026-12-23T08:01:00`). Never convert them to UTC.
- Never return a user's PIN from the API; return `has_pin`.

## pyzk 0.9 facts (read from its source)

- `ZK(ip, port, timeout, password, ommit_ping)`: `password` is the comm key. Use `ommit_ping=True`; slim images have no `ping`.
- `get_attendance()` can return `[]` or a short list without raising. `conn.records` holds the device's own count afterwards. Compare them.
- Call `get_users()` before `set_user()`: it sets `next_uid` and `user_packet_size`.
- `set_user()` silently truncates. Limits are name 24 bytes / PIN 8 when `user_packet_size` is 72, and name 8 bytes / PIN 5 when it is 28.
- `set_user()` turns any privilege other than 0 (user) or 14 (admin) into 0.
- `get_templates()` returns objects with `uid` and `fid` (finger 0-9).

## Review Focus

1. The device returns fewer punches than it reports: store what arrived, report an error, never clear. (Task 2)
2. Editing a user without typing a PIN: the existing PIN and group stay. (Task 3)
3. An accented name fits in characters but not in bytes: reject it, do not truncate. (Task 3)
4. A deleted person's old punches: still listed with their name. (Task 2)
5. A name starting with `=` in the CSV: spreadsheet must not run it as a formula. (Task 4)

## File Structure

```
backend/pyproject.toml, uv.lock, Dockerfile
backend/app/config.py     settings from environment
backend/app/db.py         schema and all SQL
backend/app/fake_zk.py    in-memory stand-in for a pyzk connection
backend/app/device.py     K20: locking, connection, users, info
backend/app/sync.py       sync, clear, background loop
backend/app/main.py       app factory, auth, routes
backend/tests/            conftest.py and one test file per module
frontend/src/lib/api.ts   fetch wrapper and API types
frontend/src/pages/       Login, Dashboard, Users, Attendance, Device
frontend/src/components/  Layout, ConfirmDialog, ui/ (shadcn)
frontend/Dockerfile, nginx.conf
compose.yaml, .env.example, .gitignore, README.md, CLAUDE.md
```

---

### Task 1: Backend base, database and device wrapper

**Files:** Create `.gitignore`, `backend/pyproject.toml`, `app/config.py`, `app/db.py`, `app/fake_zk.py`, `app/device.py`, `tests/conftest.py`, `tests/test_device.py`

**Interfaces, produces:**
- `Settings` (frozen dataclass) and `load_settings() -> Settings`: `device_ip`, `device_port=4370`, `device_comm_key=0`, `fake_device=False`, `admin_password`, `session_secret`, `db_path="/data/zkweb.db"`, `sync_minutes=5`. Environment names are the uppercase fields. Raise `ValueError` if the password is under 12 characters, the secret is under 32, or the IP is missing while not fake.
- `connect_db(path: str) -> sqlite3.Connection`: creates the schema, WAL mode, `Row` factory. One connection per request or sync.
- Tables: `punches(user_id TEXT, timestamp TEXT, status INT, punch INT, PRIMARY KEY(user_id, timestamp))`, `people(user_id TEXT PRIMARY KEY, name TEXT)`, `sync_state(id INT PRIMARY KEY CHECK(id=1), last_success TEXT, last_error TEXT)`.
- `FakeZK`: the pyzk methods used in this plan, same names and signatures, plus `users`, `records`, `user_packet_size=72`, and test switches `offline: bool` and `drop_records: int` (omits that many from `get_attendance()` while `records` stays full). Seed with 3 users and 20 punches. State survives reconnects.
- `DeviceError(Exception)`, `DeviceBusy(DeviceError)`
- `K20(factory: Callable[[], Any], lock_timeout: float = 30)` with `session() -> ContextManager[conn]` and `info() -> dict` (keys `name`, `serial`, `firmware`, `time`, `users`, `punches`, `fingers`).
- `make_k20(settings) -> K20`

- [ ] **Step 1:** Create the project with `uv`: runtime `fastapi`, `uvicorn`, `pyzk==0.9`, `itsdangerous`; dev `pytest`, `httpx`, `ruff`. Ignore `.env`, `.remember/`, `*.db`, `node_modules/`, `dist/`, `.venv/`.
- [ ] **Step 2: Write failing tests**

```python
def test_offline_becomes_device_error(k20, fake):
    fake.offline = True
    with pytest.raises(DeviceError):
        k20.info()

def test_second_session_is_busy(fake):
    k20 = K20(lambda: fake, lock_timeout=0.05)
    with k20.session(), ThreadPoolExecutor() as pool:
        with pytest.raises(DeviceBusy):
            pool.submit(k20.info).result()

def test_lock_released_after_error(k20, fake):
    fake.offline = True
    with pytest.raises(DeviceError):
        k20.info()
    fake.offline = False
    assert k20.info()["users"] == 3

def test_short_admin_password_rejected(monkeypatch):
    monkeypatch.setenv("FAKE_DEVICE", "1")
    monkeypatch.setenv("SESSION_SECRET", "x" * 32)
    monkeypatch.setenv("ADMIN_PASSWORD", "short")
    with pytest.raises(ValueError):
        load_settings()
```

- [ ] **Step 3:** Run `cd backend && uv run pytest`. Expected: FAIL on imports.
- [ ] **Step 4:** Implement the modules. `session()` converts `ZKError`, `OSError`, `struct.error` and `ValueError` raised by pyzk calls into `DeviceError`, always disconnects, and ignores errors from the disconnect itself. An existing `DeviceError` passes through unchanged.
- [ ] **Step 5:** Run `uv run pytest && uv run ruff check`. Expected: PASS.
- [ ] **Step 6:** Commit `feat: add device wrapper and database`.

### Task 2: Sync and safe clear

**Files:** Create `backend/app/sync.py`, `tests/test_sync.py`

**Interfaces**
- Consumes: `K20.session()`, `DeviceError`, `connect_db`.
- Produces: `sync(k20, db) -> int` (new punches), `clear_punches(k20, db) -> int` (punches cleared), `sync_loop(k20, settings) -> None` (async).

- [ ] **Step 1: Write failing tests**

```python
def count(db):
    return db.execute("SELECT count(*) FROM punches").fetchone()[0]

def test_sync_twice_never_duplicates(k20, db):
    assert sync(k20, db) == 20
    assert sync(k20, db) == 0
    assert count(db) == 20

def test_history_survives_device_wipe(k20, fake, db):
    sync(k20, db)
    fake.clear_attendance()
    assert sync(k20, db) == 0
    assert count(db) == 20

def test_incomplete_read_is_kept_but_never_cleared(k20, fake, db):
    fake.drop_records = 5
    with pytest.raises(DeviceError, match="15 of 20"):
        clear_punches(k20, db)
    assert count(db) == 15
    assert fake.records == 20

def test_clear_saves_first(k20, fake, db):
    assert clear_punches(k20, db) == 20
    assert count(db) == 20
    assert fake.records == 0

def test_deleted_person_keeps_name(k20, fake, db):
    sync(k20, db)
    user = fake.get_users()[0]
    fake.delete_user(uid=user.uid)
    sync(k20, db)
    row = db.execute("SELECT name FROM people WHERE user_id=?", (user.user_id,)).fetchone()
    assert row["name"] == user.name

def test_failed_sync_keeps_last_success(k20, fake, db):
    sync(k20, db)
    fake.offline = True
    with pytest.raises(DeviceError):
        sync(k20, db)
    state = db.execute("SELECT * FROM sync_state").fetchone()
    assert state["last_success"] and state["last_error"]
```

- [ ] **Step 2:** Run `uv run pytest tests/test_sync.py`. Expected: FAIL on import.
- [ ] **Step 3:** Implement. `sync` and `clear_punches` share a helper that works on an open connection: `disable_device()`, read users and punches, `INSERT OR IGNORE` punches, upsert `people` (never delete), commit, then raise if `len(punches) != conn.records`. `clear_punches` calls `clear_attendance()` in that same session, only after the commit, so no punch can land in between. `enable_device()` runs in `finally`. A successful sync clears `last_error`.
- [ ] **Step 4:** Implement `sync_loop`: sync at startup, then every `sync_minutes`, using `asyncio.to_thread`. Log any exception and carry on; the loop must never die.
- [ ] **Step 5:** Run `uv run pytest`. Expected: PASS. Commit `feat: sync punches and clear safely`.

### Task 3: Device users

**Files:** Modify `backend/app/device.py`; create `tests/test_users.py`

**Interfaces, produces (methods on `K20`):**
- `list_users() -> list[dict]`: `user_id`, `name`, `card`, `is_admin`, `has_pin`, `fingers: list[int]`
- `create_user(user_id: str, name: str, card: int, pin: str, is_admin: bool) -> None`
- `update_user(user_id: str, name: str, card: int, pin: str | None, is_admin: bool) -> None`: `None` keeps the PIN, `""` removes it. `user_id` cannot change, because history is keyed on it.
- `delete_user(user_id: str) -> None`
- `UserExists`, `UserNotFound`, `InvalidUser`, all subclasses of `Exception`, not of `DeviceError`

- [ ] **Step 1: Write failing tests**

```python
def test_update_without_pin_keeps_pin_and_group(k20, fake):
    fake.set_user(uid=1, name="Ana", password="1234", group_id="2", user_id="1")
    k20.update_user("1", name="Ana B", card=0, pin=None, is_admin=False)
    user = next(u for u in fake.get_users() if u.user_id == "1")
    assert (user.name, user.password, user.group_id) == ("Ana B", "1234", "2")

def test_name_limit_is_bytes(k20):
    with pytest.raises(InvalidUser):
        k20.create_user("50", name="ñ" * 13, card=0, pin="", is_admin=False)

def test_small_format_limits(k20, fake):
    fake.user_packet_size = 28
    with pytest.raises(InvalidUser):
        k20.create_user("50", name="Ana", card=0, pin="123456", is_admin=False)

def test_duplicate_id_rejected(k20):
    with pytest.raises(UserExists):
        k20.create_user("1", name="Copy", card=0, pin="", is_admin=False)

def test_pin_never_listed(k20):
    assert all("password" not in u and "pin" not in u for u in k20.list_users())

def test_delete_missing_user(k20):
    with pytest.raises(UserNotFound):
        k20.delete_user("999")
```

- [ ] **Step 2:** Run `uv run pytest tests/test_users.py`. Expected: FAIL.
- [ ] **Step 3:** Implement. Each method calls `get_users()` inside its session and finds the person by `user_id`, never by a `uid` the browser sent. If `is_admin` matches the person's current state, pass their privilege through; otherwise use 14 or 0.
- [ ] **Step 4:** Run `uv run pytest`. Expected: PASS. Commit `feat: manage device users`.

### Task 4: HTTP API

**Files:** Create `backend/app/main.py`, `tests/test_api.py`

**Interfaces, produces:** `create_app(settings: Settings, k20: K20 | None = None) -> FastAPI`, which starts `sync_loop` in its lifespan, and these routes:

| Route | Result |
|---|---|
| `POST /api/login` `{password}` | 204 and session cookie, or 401 |
| `POST /api/logout`, `GET /api/me` | 204 |
| `GET /api/health` | 200, no login needed |
| `GET /api/status` | `{online, device: info or null, error, stored_punches, last_success, last_error}`; 200 even when offline |
| `POST /api/sync` | `{new}` |
| `GET, POST /api/users`; `PUT, DELETE /api/users/{user_id}` | list, 201, 204, 204 |
| `GET /api/people` | `[{user_id, name}]` from SQLite |
| `GET /api/punches?user_id&from&to&page` | `{items: [{user_id, name, timestamp, status, punch}], total}`, newest first, 50 per page |
| `GET /api/punches.csv?user_id&from&to` | columns `user_id,name,timestamp,status,punch` |
| `POST /api/device/time`, `POST /api/device/restart` | 204 |
| `POST /api/device/clear-punches` `{confirm}` | `{cleared}`; 422 unless `confirm == "CLEAR"` |

- [ ] **Step 1: Write failing tests** (`client` is logged in; `anon` is not)

```python
PROTECTED = [("GET", "/api/status"), ("POST", "/api/sync"), ("GET", "/api/users"),
             ("GET", "/api/people"), ("GET", "/api/punches"), ("GET", "/api/punches.csv"),
             ("POST", "/api/device/time"), ("POST", "/api/device/restart"),
             ("POST", "/api/device/clear-punches")]

@pytest.mark.parametrize("method,path", PROTECTED)
def test_login_required(anon, method, path):
    assert anon.request(method, path).status_code == 401

def test_offline_history_works_and_device_actions_explain(client, fake):
    client.post("/api/sync")
    fake.offline = True
    assert client.get("/api/punches").json()["total"] == 20
    assert client.get("/api/status").json()["online"] is False
    response = client.get("/api/users")
    assert response.status_code == 503
    assert response.json()["detail"]

def test_clear_needs_exact_word(client, fake):
    assert client.post("/api/device/clear-punches", json={"confirm": "clear"}).status_code == 422
    assert fake.records == 20

def test_to_date_is_inclusive(client, db):
    db.execute("INSERT INTO punches VALUES ('77', '2026-01-05T23:59:00', 1, 0)")
    db.commit()
    params = {"user_id": "77", "from": "2026-01-05", "to": "2026-01-05"}
    assert client.get("/api/punches", params=params).json()["total"] == 1

def test_csv_neutralizes_formulas(client, db):
    db.execute("INSERT INTO people VALUES ('77', '=1+1')")
    db.execute("INSERT INTO punches VALUES ('77', '2026-01-05T08:00:00', 1, 0)")
    db.commit()
    assert ",'=1+1," in client.get("/api/punches.csv", params={"user_id": "77"}).text
```

- [ ] **Step 2:** Run `uv run pytest tests/test_api.py`. Expected: FAIL on import.
- [ ] **Step 3:** Implement with plain `def` routes, so blocking device calls run in the thread pool. Put every route except login and health behind one router-level login dependency. Use Starlette `SessionMiddleware` (`same_site="strict"`, 12-hour `max_age`) and `hmac.compare_digest`. Map `DeviceError` to 503, `UserExists` to 409, `UserNotFound` to 404, `InvalidUser` to 422, each with a readable `detail`.
- [ ] **Step 4:** Validate bodies with Pydantic: `user_id` `^[1-9]\d{0,8}$`, `card` 0 to 4294967295, `pin` `^\d{0,8}$`, `name` not blank. In the CSV, prefix `'` to names starting with `=`, `+`, `-`, `@`, tab or carriage return. The clock is set from the server's `datetime.now()`.
- [ ] **Step 5:** Run `uv run pytest && uv run ruff check`. Expected: PASS. Commit `feat: add HTTP API`.

### Task 5: Frontend shell, login and dashboard

**Files:** Create the `frontend/` Vite React TypeScript app, `src/lib/api.ts`, `src/components/Layout.tsx`, `src/pages/Login.tsx`, `src/pages/Dashboard.tsx`, `src/pages/Dashboard.test.tsx`

**Interfaces, produces:** `api<T>(path: string, init?: RequestInit): Promise<T>`, which throws `ApiError {status, message}` using the server's `detail` and sends the user to `/login` on 401; types `Status`, `DeviceUser`, `Person`, `Punch`; `<Layout>` with links Dashboard, Users, Attendance, Device, and Log out.

**UI rules for Tasks 5 and 6:** the repo has no earlier pages, so these set the pattern. Use shadcn components and theme tokens only, no raw colors. Every page has one `h1`, with its main action on the right. Loading uses `Skeleton`; load errors use `Alert` with a Retry button; action results use `sonner` toasts; forms open in `Dialog` with labelled fields and inline errors. Buttons are disabled while their request runs.

- [ ] **Step 1:** Scaffold Vite, Tailwind v4 and shadcn/ui. Proxy `/api` to `localhost:8000` in the Vite dev server. Add Vitest and Testing Library.
- [ ] **Step 2:** Write failing tests with a mocked `fetch`: offline status shows `Offline`, the error text, the stored punch count and the last sync; "Sync now" posts to `/api/sync` and shows `3 new punches` for `{new: 3}`.
- [ ] **Step 3:** Run `npx vitest run`. Expected: FAIL.
- [ ] **Step 4:** Implement the shell, login and dashboard. Dashboard shows status, device name, serial, firmware, clock, user and punch counts, last sync and last error. Refetch every 30 seconds.
- [ ] **Step 5:** Run `npx vitest run && npm run build`. Expected: PASS. Commit `feat: add web shell and dashboard`.

### Task 6: Users, Attendance and Device pages

**Files:** Create `src/pages/Users.tsx`, `Attendance.tsx`, `Device.tsx`, `src/components/ConfirmDialog.tsx`, `src/pages/Users.test.tsx`, `src/pages/Device.test.tsx`

**Interfaces**
- Consumes: `api`, the types and the UI rules from Task 5.
- Produces: `<ConfirmDialog title description confirmLabel onConfirm requireText?: string>`; the confirm button stays disabled until the typed text equals `requireText`.

- [ ] **Step 1:** Write failing tests: saving an edit with the PIN field untouched sends `pin: null`; the clear button is disabled for `clear` and enabled for `CLEAR`.
- [ ] **Step 2:** Run `npx vitest run`. Expected: FAIL.
- [ ] **Step 3:** Users: table with name, ID, card, role, PIN set or not, and enrolled finger count; add and edit dialogs. ID is read-only when editing. The PIN field says "Leave blank to keep the current PIN" and has a "Remove PIN" checkbox, which sends `""`. The delete dialog says fingerprints are deleted from the device and punch history is kept.
- [ ] **Step 4:** Attendance: person and date filters held in the URL, 50 per page, and an "Export CSV" link carrying the same filters. Show timestamps exactly as stored, without `new Date()` conversion.
- [ ] **Step 5:** Device: "Set clock to server time", "Restart" with a confirmation, and "Clear punches" with `requireText="CLEAR"`.
- [ ] **Step 6:** Run `npx vitest run && npm run build`. Expected: PASS. Commit `feat: add users, attendance and device pages`.

### Task 7: Docker, docs and real-device check

**Files:** Create `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`, `compose.yaml`, `.env.example`, `README.md`, `CLAUDE.md`

- [ ] **Step 1:** Backend image: `python:3.13-slim`, `uv sync --frozen --no-dev`, non-root user that owns `/data`, one uvicorn worker. Frontend image: Node build stage, then nginx with SPA fallback and an `/api` proxy with a 120-second read timeout.
- [ ] **Step 2:** `compose.yaml`: services `api` (not published to the host) and `web` (`${WEB_PORT:-8080}:80`), volume `zkweb-data:/data`, `restart: unless-stopped`, health check on `/api/health`. Pass `TZ` to `api` and install `tzdata`; the device clock is set from it. `.env.example` lists every setting, with `FAKE_DEVICE=1` and blank secrets.
- [ ] **Step 3:** With a filled `.env`, run `docker compose up --build -d`. In a browser on port 8080: log in, sync, add, edit and delete a user, filter, export, and clear. Then run `docker compose down && docker compose up -d` and confirm the 20 punches are still listed.
- [ ] **Step 4:** Write `README.md` (setup, settings, LAN-only warning, backing up the volume) and `CLAUDE.md` (commands that were actually run, including a single test, and the pyzk facts above).
- [ ] **Step 5:** Commit `feat: add Docker deployment and docs`.
- [ ] **Step 6: With the user, on the real K20.** Set `FAKE_DEVICE=0` with its IP. Run only reads first: status, users, and a sync whose total matches the device's own count. Then add, edit and delete one test user. Record `user_packet_size` and the attendance record size in `CLAUDE.md`. If records are 8 bytes, pyzk derives the person's ID from the current user list, so deleting someone whose ID differs from their `uid` could re-import their punches under another ID; fix that before anyone uses delete. Do not clear or restart the real device without the user's explicit go-ahead.
