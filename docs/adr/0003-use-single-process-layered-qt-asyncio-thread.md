---
status: Accepted
owner: "stadnyk"
reviewers: []
updated_at: "2026-12-18"
feature_size: "n/a (foundation)"
ticket: ""
---

# 0003 — Run one process with layered modules: Qt on the main thread, asyncio on a worker thread

- **Status:** Accepted
- **Date:** 2026-12-18
- **Deciders:** stadnyk (owner), with Claude during the `survey` foundation session

## Context

One program handles three event sources: touches on the screen, Telegram updates and GPIO
edges. Every future feature is built into this structure. Qt has its own event loop; aiogram,
aiohttp and async SQLAlchemy need a full asyncio loop with network I/O.

## Decision drivers

- One device and one owner: avoid multi-process protocols.
- Business rules testable without hardware, Qt or Telegram.
- QtAsyncio does not implement network I/O (`create_connection`, `getaddrinfo`), so the bot cannot run on it (Qt for Python QtAsyncio docs; Qt forum topic 161741; checked 2026-12-18).

## Considered options

Process structure:
1. **One process, layered** — `domain ← app ← infra / bot / ui`, as in habit-tracker.
2. **Two processes** — timer+screen and bot, sharing SQLite or a local socket.

Loop integration (within option 1):
1. **asyncio on a worker thread** — Qt main thread for UI; a bridge object crosses threads.
2. **qasync** — a third-party Qt-based asyncio loop, single thread.
3. **QtAsyncio** — rejected: no network I/O.

## Decision outcome

**Chosen:** one process, layered modules, with asyncio on a worker thread. Only the stdlib and Qt
are involved, and a slow bot handler cannot freeze the UI thread.

## Consequences

**Positive**
- Domain and use cases are pure and tested with fakes.
- The UI stays responsive regardless of network or DB latency.

**Negative**
- Threading discipline: Qt objects only on the main thread; use cases, DB, bot and GPIO only on the asyncio thread; all crossings through `ui/bridge.py`.
- A crash in either thread takes down the whole process (systemd restarts it).

**Neutral**
- Timing accuracy does not depend on either loop: edge timestamps come from the kernel (ADR-0004).

## Links

- Architecture map: [[../architecture-map.md]] §C4, §Module inventory, §Conventions (threading rule)
- Related: [[0002-use-pyside6-qt-quick-touch-ui]], [[0004-use-libgpiod-behind-hardware-ports]]
