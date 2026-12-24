# zkWEB

Web app to manage one ZKTeco K20 attendance terminal: its users, its punches and the device itself.
Punches are copied into SQLite every few minutes, so the history survives even if the K20 is wiped.

**Keep it on your local network.** The K20's protocol is not encrypted, and the web app is served
over plain HTTP, so passwords are not encrypted on the way. Do not expose either to the internet.

## Run

```sh
cp .env.example .env    # then set ADMIN_PASSWORD and SESSION_SECRET
docker compose up --build -d
```

Open <http://localhost:8080> and log in as `admin` with `ADMIN_PASSWORD`. `FAKE_DEVICE=1` uses a simulated K20. For the real one, set
`FAKE_DEVICE=0` and `DEVICE_IP`, plus `DEVICE_COMM_KEY` if the terminal has one. Set `TZ` to your
time zone (for example `America/New_York`): "Set clock" copies that local time to the K20.

Switching from the simulated K20 to the real one keeps the simulated punches in the history. Start
clean with `docker compose down -v`, which **deletes all stored history**.

## Good to know

- When there are new punches, a sync locks the terminal while it reads all of them: about 14 seconds
  for 43,500 punches. Raise `SYNC_MINUTES`
  or set `QUIET_HOURS` if that gets in people's way; "Sync now" works at any time. Without new punches it does
  not lock.
- A user's ID cannot be changed, because their history is stored under it.
- Deleting a user also deletes their fingerprints from the K20. Enroll fingerprints on the terminal.
- A deleted person's ID cannot be given to someone else here, because their old punches would change
  owner. The terminal's own keypad does not prevent this, so avoid reusing IDs there too.
- Editing a user saves them as a normal user or an administrator. The K20's other roles are lost.
- The Dashboard warns when the K20's punch memory is 80% full.
- A punch whose date is impossible (such as February 30) is skipped and noted in
  `docker compose logs api`. Clearing the K20 removes it for good.
- "State on device" is the state key pressed on the K20, or "—" if none was.

## Accounts

Administrators add accounts on the **Accounts** page. There are three roles:

- **Administrator:** everything.
- **Operator:** what viewers can, plus "Sync now" and adding, editing and deleting K20 users. Not
  people with a special role on the K20: those can wipe the terminal from its keypad, so only
  administrators can create or change them.
- **Viewer:** the Dashboard, Attendance and Reports, with their exports. No changes, no card numbers
  and no backups.

People change their own password by clicking their name at the top. `ADMIN_PASSWORD` only sets the
password of the first account; changing it later does nothing. If nobody can log in as an
administrator, this sets a new password and makes the account an administrator:

```sh
docker compose exec api .venv/bin/python -m app.accounts admin
```

## Language

The app is in English and Spanish. It starts in the browser's language, and the button at the top
switches it for that browser. Exports, printed reports and error messages follow it too.

## Install it like an app

The app can be installed (PWA), with its own icon and window. In Chrome or Edge, use **Install app**
on the Dashboard. On an iPhone or iPad, use Share, then "Add to Home Screen".

Chrome and Edge only allow this on a secure address: `http://localhost:8080` on the server itself,
or HTTPS. This project does not set up HTTPS, so on other devices the button does not appear until
you put it behind an HTTPS proxy with a certificate those devices trust. The installed app still
needs the server; it does not work offline.

## Activity log

The **Activity** page (administrators only) shows who added, edited or deleted K20 users and
accounts, changed their password, set the clock, restarted the K20, cleared its punches or
downloaded a backup, and when. It never shows PINs, card numbers or passwords. "Not confirmed by the
K20" means the connection failed, so check whether the change was made. Changes made on the K20's
own keypad, logins and syncs are not recorded. Entries are never deleted.

## Reports and exports

**Reports** shows one row per person and day: first punch, last punch, the time between them (breaks
included) and every punch. If all of a day's punches fall within 5 minutes, they count as one arrival,
so the last punch and hours stay blank. A shift that crosses midnight appears as two days.

**Attendance** and **Reports** both export what the filters select to Excel, CSV, or a printable page
that your browser can save as PDF (up to 10,000 rows).

## Backups

The app writes one backup a day to `BACKUP_DIR` (default `./backups`) and keeps the last 5. The
Dashboard lists them for download and warns if they stop. They do not survive this server's disk
failing, so download one now and then and keep it elsewhere. They contain names, attendance and this
app's accounts (passwords only as salted hashes), but no PINs or fingerprints. Restoring one also
brings back that day's accounts and passwords. If the history ever shrinks, old backups are no longer deleted.

To restore one (this replaces the current history):

```sh
docker compose stop api
docker compose run --rm --no-deps -T --entrypoint sh api -c \
  'rm -f /data/zkweb.db-wal /data/zkweb.db-shm && cp /backups/zkweb-2026-01-31.db /data/zkweb.db'
docker compose up -d
```

`docker compose down -v` deletes the stored history. Backups are not touched.

## License

Copyright (C) 2026 Dom Hernandez

zkWEB is free software: you can redistribute it and/or modify it under the terms of the
[GNU General Public License](LICENSE), version 2 or (at your option) any later version. It comes
with no warranty. [pyzk](https://github.com/fananimi/pyzk), which it depends on, is also under the
GPL, version 2.
