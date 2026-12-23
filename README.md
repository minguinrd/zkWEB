# zkWEB

Web app to manage one ZKTeco K20 attendance terminal: its users, its punches and the device itself.
Punches are copied into SQLite every few minutes, so the history survives even if the K20 is wiped.

**Keep it on your local network.** The K20's protocol is not encrypted, and the web app is served
over plain HTTP with a single password. Do not expose either to the internet.

## Run

```sh
cp .env.example .env    # then set ADMIN_PASSWORD and SESSION_SECRET
docker compose up --build -d
```

Open <http://localhost:8080>. `FAKE_DEVICE=1` uses a simulated K20. For the real one, set
`FAKE_DEVICE=0` and `DEVICE_IP`, plus `DEVICE_COMM_KEY` if the terminal has one. Set `TZ` to your
time zone (for example `America/New_York`): "Set clock" copies that local time to the K20.

Switching from the simulated K20 to the real one keeps the simulated punches in the history. Start
clean with `docker compose down -v`, which **deletes all stored history**.

## Good to know

- The terminal is locked for a moment during each sync, so that no punch is missed.
- A user's ID cannot be changed, because their history is stored under it.
- Deleting a user also deletes their fingerprints from the K20. Enroll fingerprints on the terminal.
- A deleted person's ID cannot be given to someone else here, because their old punches would change
  owner. The terminal's own keypad does not prevent this, so avoid reusing IDs there too.
- Editing a user saves them as a normal user or an administrator. The K20's other roles are lost.
- "State on device" is what the K20 recorded. If people never press the state keys, it may always
  say the same thing.

## Back up

```sh
docker compose exec api .venv/bin/python -c "import sqlite3; sqlite3.connect('/data/zkweb.db').execute(\"VACUUM INTO '/data/backup.db'\")"
docker compose cp api:/data/backup.db ./zkweb-backup.db
docker compose exec api rm /data/backup.db
```
