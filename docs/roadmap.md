---
status: living
updated_at: "2026-12-18"
---

# Roadmap — rasp-telemetria

> **A decomposition, not a promise.** The overall idea broken into incremental steps: what each
> step is, where it comes from, how big it is — or that nobody has looked at it yet — and in which
> order, and parallel lanes, we walk them. **No dates** (except shipped history), **no scores** —
> order is the prioritization. The *solution* for any step lives in its `docs/features/<slug>/`
> spec, not here.

## Destination

An organiser of timed car runs starts every run from the Raspberry Pi touchscreen with the start light, and each pilot's run time, penalties and the session's final ranking reach Telegram automatically.

## Steps

| # | Step | Source | Size | Status |
|---|---|---|:---:|---|
| 1 | Project skeleton: the app builds, opens an empty Qt window with fake hardware, and the test suite and migrations run (`/sdd:scaffold`) | architecture-map.md §Stack | S | idea |
| 2 | Timed run on the bench: red 1-2-3 then green on the light, a `mm:ss.mmm` stopwatch on screen, the finish beam stops it after the minimum run time, and GPIO timing accuracy is measured on the Pi | idea-brief.md §7. Recommendation | M | idea |
| 3 | Session and pilots in the bot: create a run session and register pilots with their race numbers in Telegram; only allowed users can do it | idea-brief.md §1. Raw idea | M | idea |
| 4 | Pilot queue on the touchscreen: scroll the session's queue, tap who runs next, and the run time is stored for that pilot; runs do not start without internet | idea-brief.md §1. Raw idea | M | idea |
| 5 | Result and penalties in Telegram: each result arrives at once, the bot asks for penalties, and shows run time, penalties and total separately | idea-brief.md §1. Raw idea | S | idea |
| 6 | Close the session and rank: a bot button ends the session and ranks pilots by their best total (run time + penalties) | idea-brief.md §7. Recommendation | S | idea |
| 7 | Dashboard and statistics → see [Not yet specified](#not-yet-specified) | idea-brief.md §1. Raw idea | fog | idea |

## Not yet specified

| Area | What we'd have to learn | Blocks | How it gets sharpened |
|---|---|:---:|---|
| Dashboard and statistics | What the organiser wants to see beyond the ranking (per-pilot history, run spread, penalty counts?), in which form (Telegram message, image, file, web page) and for whom (organiser only or pilots too) | 7 | After a few real sessions with step 6, a short conversation with the owner, then `/sdd:specify` |

## Out of scope

- Offline operation and resending results later: the owner chose mandatory internet for simplicity (idea-brief.md §5).
- A start-line sensor, reaction-time and false-start detection: time runs from green (idea-brief.md §5).
- Official-grade ±0.001 s timing and a dedicated hardware timer: ±0.01 s is the target (idea-brief.md §5).
- Building the light and sensor electronics: the owner's hardware work, outside the software (architecture-map.md §Constraints).

## Open decisions

| # | Question | Type | Owner | Blocks |
|---|---|:---:|:---:|:---:|
| D1 | Who may use the bot: one organiser, several judges, pilots read-only? How is access granted? | grilling | human | 3 |
| D2 | Does the Pi 4 with Python and gpiod meet ±0.01 s end-to-end (light switching + beam + edge timestamp)? | prototype | human | 2 |
| D3 | How does the operator void or redo a run after a false finish, and on which side (screen or bot)? | grilling | human | 4 |
| D4 | What happens to a run that finishes while the internet is down? | grilling | human | 4 |
| D5 | Penalty input format: seconds, a count of penalty units, DNF/DSQ statuses? | grilling | human | 5 |
| D6 | Does `gpiod` install as a wheel on aarch64 with Python 3.14, or does it need build tools on the Pi? | research | agent | 1 |
| D7 | How long does the battery-powered unit run on one charge? | prototype | human | — |

## Decisions so far

- Run time starts at green; no start sensor → [`docs/idea-brief.md` §5](idea-brief.md)
- Internet is mandatory; no offline mode → [`docs/idea-brief.md` §5](idea-brief.md)
- Finish lockout by a per-session minimum run time; repeat triggers ignored → [`docs/idea-brief.md` §7](idea-brief.md)
- Ranking by best run (run time + penalties) → [`docs/idea-brief.md` §7](idea-brief.md)
- Python 3.14 via uv, aiogram 3 with long polling → [`docs/adr/0001-use-python-uv-aiogram-long-polling.md`](adr/0001-use-python-uv-aiogram-long-polling.md)
- PySide6 / Qt Quick UI on Raspberry Pi OS Trixie → [`docs/adr/0002-use-pyside6-qt-quick-touch-ui.md`](adr/0002-use-pyside6-qt-quick-touch-ui.md)
- One process: Qt main thread + asyncio worker thread behind one bridge → [`docs/adr/0003-use-single-process-layered-qt-asyncio-thread.md`](adr/0003-use-single-process-layered-qt-asyncio-thread.md)
- libgpiod v2 behind hardware ports, CLOCK_MONOTONIC timing → [`docs/adr/0004-use-libgpiod-behind-hardware-ports.md`](adr/0004-use-libgpiod-behind-hardware-ports.md)
- SQLite (WAL) + SQLAlchemy 2 + Alembic → [`docs/adr/0005-use-sqlite-sqlalchemy-alembic.md`](adr/0005-use-sqlite-sqlalchemy-alembic.md)
- Waves run strictly one step at a time; no parallel lanes → owner choice in the roadmap session

## Dependency graph

```mermaid
flowchart LR
  s1["1 · Skeleton"] -->|needs package layout, Qt shell, DB and test harness| s2["2 · Timed run on the bench"]
  s1 -->|needs bot wiring, DB and migrations| s3["3 · Session and pilots in the bot"]
  s2 -->|tapping a pilot starts the timed run| s4["4 · Pilot queue on screen"]
  s3 -->|the queue lists the session's registered pilots| s4
  s4 -->|a result exists only once a run is stored for a pilot| s5["5 · Result and penalties in Telegram"]
  s5 -->|ranking uses totals that include penalties| s6["6 · Close session and rank"]
  s6 -->|statistics extend the session results| s7["7 · Dashboard and statistics (fog)"]
```

## Execution path

| Wave | Steps | Zone per step (why parallel-safe) | Unlocks |
|:---:|---|---|---|
| 1 | 1 | whole repo skeleton (new) | 2, 3 |
| 2 | 2 | `src/rasp_telemetria/{domain,app}/` timing + `infra/gpio/` + `ui/qml/` (new) | 4 (with 3) |
| 3 | 3 | `src/rasp_telemetria/bot/` + `infra/db/` + `migrations/` (new) | 4 |
| 4 | 4 | `src/rasp_telemetria/{domain,app,infra/db,ui}/` + `migrations/` (new) | 5 |
| 5 | 5 | `src/rasp_telemetria/{domain,app,bot}/` (new) | 6 |
| 6 | 6 | `src/rasp_telemetria/{domain,app,bot}/` (new) | 7 (after recon) |

Steps 2 and 3 have no edge between them and could run in parallel, but the owner chose one step at a time.

## Shipped

| Step | Shipped | Link |
|---|---|---|
