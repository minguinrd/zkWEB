# zkWEB: K20 device manager (design)

Status: approved 2026-12-23.

## Intent

A web app to manage one ZKTeco K20 fingerprint attendance terminal: its users,
its punches and the device itself. The user approved the device manager as the
first version; whether hours or payroll are wanted later is still unanswered.

## Goals

- **Login:** one admin account.
- **Dashboard:** online/offline, device info, user and punch counts, last sync,
  "Sync now".
- **Users:** list, add, edit, delete people on the device (name, ID, card, PIN,
  admin role); show which fingerprints are enrolled.
- **Attendance:** punches filtered by person and date; CSV export.
- **Device:** set the clock, restart, clear punches.

## Non-goals

Shifts, hours, lateness, payroll, punch corrections, multiple devices, live
punch feed, remote fingerprint enrollment, internet exposure.

## Rules

- Punches sync automatically every few minutes and never duplicate.
- SQLite keeps the punch history even if the device is wiped.
- Clearing punches requires a successful sync first, plus a typed confirmation.
  If the sync fails, nothing is cleared.
- With the K20 offline, history still works and device actions show a clear error.

## Constraints

- Stack chosen by the user: Python, FastAPI, pyzk, SQLite, React, Tailwind CSS,
  shadcn/ui, Docker, Docker Compose.
- pyzk can read all punches or wipe all of them; it cannot edit one.
- One device connection at a time, so the backend serializes device access.
- The device protocol is unencrypted: local network only.
- Firmware behavior is unverified until tested on the real K20.

## Approaches

1. **Device manager first (chosen):** smallest useful version; hours and payroll
   can be built later on the stored punches.
2. **Full attendance system now:** adds shifts, holidays and corrections, the
   largest part of the build, with those rules not yet known.

## How it is made

- Two containers: FastAPI, and nginx serving the React build and proxying the API.
- SQLite on a Docker volume.
- K20 IP, port and comm key in `.env`.
- A fake device allows development and tests without hardware.

Left to the builder: sync interval default, session mechanism, schema, page layout
details.
