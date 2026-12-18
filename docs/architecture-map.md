---
status: current
mode: greenfield-bootstrap   # current (brownfield scan) | greenfield-bootstrap (target foundation)
updated_at: "2026-12-18"
reflects_commit: "f7365e2"
# machine-readable keys — greenfield: they encode the DECIDED toolchain; "" = not decided yet.
language: "python 3.14"
build_cmd: "uv sync"
test_cmd: "uv run pytest"
lint_cmd: "uv run ruff check ."
migration_tool: "alembic"
frontend: "pyside6 (qt quick / qml)"
---

# Architecture map — rasp-telemetria

> **Greenfield foundation.** No code exists yet. This map is the **target baseline** that
> `/sdd:scaffold` materializes and every feature builds into. Paths marked *(scaffold Sn)* are
> created by the scaffold task with that id (`docs/features/_scaffold/tasks.json`). Once the
> skeleton exists, re-run `survey` to turn this into a `mode: current` map with real anchors.
> The owner chose this foundation in guided-explained mode on 2026-12-18. The intent comes from
> `docs/idea-brief.md`: a Raspberry Pi 4 track-side timing unit for car runs with a touchscreen,
> a GPIO-driven start light, a GPIO finish beam, and a Telegram bot for sessions, pilots, results
> and penalties.

## Stack

- **Language / runtime:** Python 3.14, installed by **uv** into the project venv. The system
  Python is not used. Project and dependencies live in `pyproject.toml` *(scaffold S1)*.
  → [ADR-0001](adr/0001-use-python-uv-aiogram-long-polling.md)
- **Target device:** Raspberry Pi 4, **Raspberry Pi OS Trixie 64-bit** (Debian 13, glibc 2.41).
  This OS is required because PySide6 aarch64 wheels need glibc ≥ 2.39.
  → [ADR-0002](adr/0002-use-pyside6-qt-quick-touch-ui.md)
- **Frameworks:**
  - **PySide6 / Qt Quick (QML):** the full-screen touchscreen UI. → ADR-0002
  - **aiogram 3:** the Telegram bot, in long-polling mode. → ADR-0001
  - **libgpiod v2** Python bindings (`gpiod`): the 4 light outputs and the finish input, with
    kernel edge timestamps. Installed on Linux only.
    → [ADR-0004](adr/0004-use-libgpiod-behind-hardware-ports.md)
  - **SQLAlchemy 2** (async) over **aiosqlite**, with **Alembic** migrations.
    → [ADR-0005](adr/0005-use-sqlite-sqlalchemy-alembic.md)
  - **pydantic-settings** for configuration.
- **Build / test / lint:**
  - `uv sync` installs dependencies.
  - `uv run pytest` runs the tests (pytest + pytest-asyncio; Qt tests use
    `QT_QPA_PLATFORM=offscreen`).
  - `uv run ruff check .` lints and `uv run ruff format --check .` checks formatting.
  - `uv run mypy src` checks types in strict mode (the vet step).
- **Development machine:** Windows. There the app runs with **fake hardware**
  (`HARDWARE=fake`), and the finish is triggered from the UI or the keyboard.

## C4 — target baseline

```mermaid
C4Container
    title Target containers - rasp-telemetria v1
    Person(operator, "Track operator", "Picks the next pilot on the touchscreen")
    Person(organiser, "Organiser", "Runs sessions, pilots, penalties in Telegram")
    System_Ext(telegram, "Telegram Bot API", "Delivers bot messages and button callbacks")
    System_Ext(light, "Start light", "3 red LED sections + green, owner-built")
    System_Ext(beam, "Finish beam", "Laser or optical reflective sensor")
    Container(app, "rasp-telemetria process", "Python 3.14, PySide6, aiogram 3", "Qt UI thread + asyncio worker thread: use cases, bot, GPIO")
    ContainerDb(db, "telemetria.db", "SQLite via SQLAlchemy 2", "Sessions, pilots, queue, runs, penalties")
    Rel(operator, app, "Touches the screen")
    Rel(organiser, telegram, "Chats with the bot")
    Rel(app, telegram, "Long-polls updates, sends results", "HTTPS")
    Rel(app, light, "Drives 4 outputs", "GPIO via libgpiod")
    Rel(beam, app, "Edge on crossing", "GPIO via libgpiod")
    Rel(app, db, "Reads and writes", "SQLAlchemy async")
```

There is one process with two threads (→ [ADR-0003](adr/0003-use-single-process-layered-qt-asyncio-thread.md)):

- **Qt main thread:** the QML UI only.
- **asyncio worker thread:** use cases, the aiogram bot, DB access, the light sequence and the
  finish-edge reader. gpiod's file descriptor is read from the asyncio loop.

The two threads talk only through one bridge object in `ui/`. Commands from the UI go to the
loop with `asyncio.run_coroutine_threadsafe`. State changes come back to the UI as Qt signals
(queued connections).

## Module inventory

One package, `src/rasp_telemetria/`, split into layers. Dependencies point inward only:
`bot → app → domain`, `ui → app → domain`, `infra → app/domain`. `domain` imports nothing from
the other layers. → ADR-0003

| Module | Path | Layer | Wired at | Responsibility |
|---|---|---|---|---|
| domain | `src/rasp_telemetria/domain/` *(S1)* | domain | — (pure) | Session, pilot, queue, run, penalty. Run time = finish − green. Finish lockout (minimum run time, repeat triggers ignored). Total = run time + penalties. Ranking by best total. Domain exceptions. No I/O. |
| app | `src/rasp_telemetria/app/` *(S1)* | application | `__main__.py` *(S1)* | Use cases (start run, record finish, add penalty, close session…). Ports (protocols): `StartLight`, `FinishSensor`, `MonotonicClock`, `Clock`, repositories, `ResultNotifier`. |
| infra | `src/rasp_telemetria/infra/` *(S1, S3)* | infrastructure | `__main__.py` *(S1)* | Settings. `infra/gpio/` holds the gpiod adapters and the fake adapters. `infra/db/` holds the SQLAlchemy models and repositories. |
| bot | `src/rasp_telemetria/bot/` *(S1)* | ports (inbound/outbound) | `__main__.py` *(S1)* | aiogram routers and keyboards, the error middleware, and the Telegram `ResultNotifier`. |
| ui | `src/rasp_telemetria/ui/` *(S4)* | ports (inbound) | `__main__.py` *(S1)* | QML files, Python view-models exposed to QML, and the **thread bridge** (`ui/bridge.py`). It is the only code that touches both Qt and asyncio. |
| entry point | `src/rasp_telemetria/__main__.py` *(S1)* | composition root | `uv run python -m rasp_telemetria` | Loads settings, picks real or fake hardware, builds DB, use cases, bot and UI, starts the asyncio thread, then runs the Qt app. `--check` wires everything and exits without a window or Telegram. |

## Conventions (the rules a new feature must match)

- **Module wiring / registration:** manual dependency injection in the composition root
  `src/rasp_telemetria/__main__.py` *(S1)*. A feature adds an aiogram `Router` in `bot/` and/or
  a view-model and QML in `ui/`, and is wired there. No DI framework.
- **Threading rule:** Qt objects are touched only on the Qt main thread. Use cases, DB, bot and
  GPIO run only on the asyncio thread. They cross threads only through `ui/bridge.py` *(S4)*.
  Never block the asyncio loop: there are no sync DB or GPIO calls on it.
- **Timing:** run time is measured only on **CLOCK_MONOTONIC**, in integer nanoseconds. The
  green moment is `time.monotonic_ns()` taken right after the green line is set. The finish
  moment is the gpiod edge event `timestamp_ns`, which uses the kernel monotonic clock by
  default. Wall-clock time (`Clock`, UTC) is used only for record timestamps, never for
  durations. Display format is `mm:ss.mmm`. Penalties are stored separately from run time;
  the total is derived.
- **Hardware access:** only through the `StartLight` / `FinishSensor` ports. `HARDWARE=gpiod`
  on the Pi and `HARDWARE=fake` on Windows and in tests. Pin numbers come from settings, never
  hard-coded. → ADR-0004
- **Error handling:** user-explainable failures subclass `TelemetriaError`
  (`domain/errors.py` *(S1)*). The bot's error middleware (`bot/middleware.py` *(S1)*) and the
  UI bridge show their message. Everything else is logged with a traceback and answered
  generically.
- **IDs:** UUIDv7 from `uuid.uuid7()`, stored as TEXT. The Telegram user id and the pilot's race
  number are separate columns, never the PK.
- **Time:** timestamps are stored as UTC. Display uses the IANA timezone from settings
  (`zoneinfo`). Do not call `datetime.now()` / `time.*()` in domain or app code: inject `Clock`
  and `MonotonicClock` (`app/clock.py` *(S1)*).
- **Persistence / DB access:** repository protocols live in `app/` and SQLAlchemy
  implementations in `infra/db/` *(S3)*. The DB is plain storage: business rules stay in
  `domain`. SQLite runs in WAL mode so a power loss does not corrupt the file.
- **Migrations:** Alembic, `migrations/versions/NNNN_snake_case_name.py` *(S3)*. Each has
  `upgrade()` and `downgrade()`. Batch mode is on for SQLite. → ADR-0005
- **Configuration:** a `pydantic-settings` class in `infra/settings.py` *(S1)*, read from env
  and `.env`:
  - `BOT_TOKEN`, `DATABASE_URL` (default `sqlite+aiosqlite:///./data/telemetria.db`),
    `LOG_LEVEL`, `TIMEZONE`;
  - `HARDWARE` (`gpiod` | `fake`), `GPIO_CHIP`, and the pins `GPIO_RED1`, `GPIO_RED2`,
    `GPIO_RED3`, `GPIO_GREEN`, `GPIO_FINISH`.

  `.env` and `data/` are gitignored. `.env.example` is committed. Tokens and message contents
  are never logged.
- **Tests:**
  - `tests/unit/`: domain and app, with fake ports and fixed clocks.
  - `tests/integration/`: repositories and migrations against a temp SQLite file.
  - `tests/ui/`: view-models and the bridge, with `QT_QPA_PLATFORM=offscreen`.
  - `tests/test_smoke.py` *(S2)*: the skeleton smoke test, which must stay green.
  - Real GPIO is never touched in CI. The gpiod adapter is checked on the Pi with a manual bench
    script (`scripts/`).
- **Lint / types:** ruff (lint + format, config in `pyproject.toml`) and mypy strict on `src/`.
- **Inter-module communication:** direct in-process calls through the layers. The only async
  hand-off is the Qt ↔ asyncio bridge. No brokers.
- **Logging:** stdlib `logging`, configured once in the entry point. Logs go to stderr and are
  captured by journald on the Pi.
- **CI:** GitHub Actions `.github/workflows/ci.yml` *(S5)* on Ubuntu runs `uv sync`, ruff check
  and format check, mypy, then pytest (offscreen Qt, fake hardware).
- **Deployment:** the Pi holds a git clone. To update: `git pull && uv sync && uv run alembic
  upgrade head`. A **systemd user service** (`deploy/rasp-telemetria.service` *(S6)*) starts the
  app full-screen after desktop autologin and restarts it on crash. One-time Pi setup (OS,
  autologin, `gpio` group, uv) is in `docs/deploy-pi.md` *(S6)*.
- **UI / styling:** Qt Quick Controls 2 with one QML theme file. See §Frontend / UI foundation.

## Datastores

| Store | Engine | Accessed via | Notes |
|---|---|---|---|
| `telemetria.db` | SQLite (file, `data/`), WAL mode | SQLAlchemy 2 async + aiosqlite, repositories in `infra/db/` | Single writer: one process, asyncio thread only. Survives restarts and power loss, so an open session resumes after reboot. |

## Frontend / UI foundation

No UI code exists yet. These are the rules the first UI feature establishes:

- **Component library / design system:** Qt Quick Controls 2. Shared QML components go in
  `src/rasp_telemetria/ui/qml/components/` *(S4)*. Reuse them; do not restyle per screen.
- **Design tokens:** one `Theme.qml` singleton *(S4)* with colors, font sizes and touch-target
  sizes. Targets are large: gloved fingers, daylight, a 7" class screen.
- **Styling approach:** QML only. No widgets (`QtWidgets`) and no web views.
- **Shared primitives:** none yet. The first feature (stopwatch, pilot queue list) creates them.
- **State / data-fetching:** Python view-models (`QObject` with `Property` and `Signal`) in
  `ui/viewmodels/`. They receive state from the asyncio side only through the bridge. QML has no
  business logic.
- **Closest UI precedent:** none yet. The empty main window from *(S4)* is the starting point.

## Where things live / closest precedents

- **A new bot command or dialog step:** a router in `bot/`, a use case in `app/`, and pure rules
  in `domain/`. No precedent yet; the first feature becomes it.
- **A new screen or panel:** QML in `ui/qml/`, a view-model in `ui/viewmodels/`, and a bridge
  method if it triggers a use case.
- **New hardware I/O:** a port in `app/`, plus a gpiod adapter and a fake adapter in
  `infra/gpio/`.
- **A new table or column:** an Alembic migration in `migrations/versions/` and a model in
  `infra/db/models.py`.

## Constraints & known tech-debt

- **Internet is mandatory** (owner decision, idea brief §5). No offline queue. Without a
  connection the system refuses to start runs.
- **Timing accuracy target is about ±0.01 s.** It is assumed, not measured (idea brief §6). A
  bench test belongs in the first timing feature. If it fails, timing moves to a
  microcontroller behind the same `FinishSensor` / `StartLight` ports.
- **Light sequence:** red 1, then +1 s red 2, then +1 s red 3, then +1 s all green. The run
  timer starts at green. There is no start sensor and no false-start detection.
- **GPIO electrical limits:** 3.3 V logic and a few mA per pin. LEDs need driver stages, and the
  sensor output must be level-shifted. This is the owner's hardware work, outside the software.
- **Single instance only:** long polling, SQLite and the GPIO line ownership mean exactly one
  process may run.
- **Raspberry Pi OS Trixie is required.** PySide6 wheels do not install on Bookworm (glibc 2.36).
- **QtAsyncio is not used.** As of the PySide6 docs and the 2024–2025 bug reports, it does not
  implement network I/O (`create_connection`, `getaddrinfo`), which aiogram/aiohttp need. Hence
  the separate asyncio thread (ADR-0003).
- **`gpiod` installs from a prebuilt wheel.** Version 2.6.0 ships `cp314`
  `manylinux_2_28_aarch64` wheels (PyPI, checked during scaffold), so no build tools are needed on
  the Pi. It also ships `py.typed`, so mypy checks the adapter against real types on Linux.
- **Bot access control is undecided** (idea brief §8). To be settled in `specify`.

## Reconciliation with the authored architecture doc

No authored architecture doc exists. This map is the current reference.
