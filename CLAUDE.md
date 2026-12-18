# rasp-telemetria

Track-side timing unit for timed car runs. Raspberry Pi 4 + touchscreen, Python 3.14, PySide6 /
Qt Quick UI, aiogram 3 bot (long polling), libgpiod v2 (start light + finish beam), SQLite via
async SQLAlchemy 2, Alembic. Architecture: [docs/architecture-map.md](docs/architecture-map.md);
decisions: [docs/adr/](docs/adr/); plan: [docs/roadmap.md](docs/roadmap.md); Pi setup:
[docs/deploy-pi.md](docs/deploy-pi.md).

## Commands

| What | Command |
|---|---|
| Install / sync deps | `uv sync` |
| Run (dev, fake hardware, no bot) | `uv run python -m rasp_telemetria --no-bot` |
| Run with the bot | `uv run python -m rasp_telemetria` (needs `.env`, copy from `.env.example`) |
| Wiring check (no window, no Telegram) | `uv run python -m rasp_telemetria --check` |
| Tests | `uv run pytest` (Qt runs offscreen, set by `tests/conftest.py`) |
| Lint | `uv run ruff check .` |
| Format | `uv run ruff format .` (CI runs `--check`) |
| Types | `uv run mypy src` (strict) |
| Migrate | `uv run alembic upgrade head` / `uv run alembic downgrade -1` |
| New migration | `uv run alembic revision -m "<snake_case_name>" --rev-id NNNN` |
| GPIO bench (on the Pi) | `uv run python scripts/gpio_bench.py --out N --in M` |

## Layers (src/rasp_telemetria/)

Dependencies point inward only: `bot -> app -> domain`, `ui -> app -> domain`,
`infra -> app/domain`.

- `domain/`: pure rules (sessions, pilots, runs, penalties, finish lockout, ranking). No I/O, no
  imports from other layers.
- `app/`: use cases, plus the ports they need: repositories, `Clock`, `MonotonicClock`,
  `StartLight`, `FinishSensor`.
- `infra/`: settings, `infra/db/` (SQLAlchemy models + repositories), `infra/gpio/` (gpiod and
  fake adapters).
- `bot/`: aiogram routers, keyboards, `ErrorMiddleware`.
- `ui/`: QML (`ui/qml/`, `Theme.qml` tokens, shared `components/`), view-models
  (`ui/viewmodels/`), and `ui/bridge.py`.
- `__main__.py`: the composition root. Manual DI; new routers and view-models are wired here.

## Threading rule (ADR-0003)

- Qt objects live and are touched only on the **Qt main thread**.
- Use cases, the bot, the DB and GPIO run only on the **asyncio thread** (`AsyncioThread`).
- They meet only in `ui/bridge.py`: `Bridge.submit(coro, on_done)` runs on the loop and calls
  `on_done(result, error)` back on the Qt thread. Never block the asyncio loop (no sync DB/GPIO).
- QtAsyncio is not used: it has no network I/O, which aiogram needs.

## Conventions

- **Timing:** durations only on CLOCK_MONOTONIC, integer nanoseconds. Green moment =
  `MonotonicClock.now_ns()` right after the green line is set; finish = gpiod edge
  `timestamp_ns`. Display `mm:ss.mmm`. Penalties stored separately; the total is derived.
- **Hardware:** only through `StartLight` / `FinishSensor`. `HARDWARE=fake` on Windows and in
  tests, `gpiod` on the Pi. Pin numbers come from settings, never hard-coded. Real GPIO is never
  touched in tests or CI.
- **IDs:** UUIDv7 from `uuid.uuid7()`, stored as TEXT. Telegram user id and race number are
  separate columns, never the PK.
- **Time:** store UTC only; display through `TIMEZONE` (`zoneinfo`). Never call
  `datetime.now()` / `time.*()` in domain/app code; inject `Clock` / `MonotonicClock`.
- **Errors:** raise `TelemetriaError` subclasses for user-explainable failures. Their message is
  shown by `bot/middleware.py` (and by the UI through the bridge). Everything else is logged and
  answered generically.
- **Config:** `infra/settings.py` (pydantic-settings) from env / `.env`. Never commit `.env`;
  never log tokens or message contents.
- **DB:** business rules live in `domain`, not in the DB. Repository protocols in `app/`,
  implementations in `infra/db/`. SQLite runs in WAL mode.
- **Migrations:** `migrations/versions/NNNN_snake_case_name.py`. Each has `upgrade()` and
  `downgrade()`. Batch mode is on for SQLite.
- **UI:** QML only (no QtWidgets, no web views). Colors/sizes from `Theme.qml`; reuse
  `ui/qml/components/`. No business logic in QML; view-models get state via the bridge.
- **Tests:** `tests/unit/` (domain + app with fakes and fixed clocks), `tests/integration/`
  (real temp SQLite), `tests/ui/` (offscreen Qt: view-models, bridge, QML loading).
  `tests/test_smoke.py` is the skeleton smoke test and must stay green.
- **Single instance:** long polling + SQLite + GPIO line ownership means only one process may
  run at a time.
