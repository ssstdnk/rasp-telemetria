---
status: Accepted
owner: "stadnyk"
reviewers: []
updated_at: "2026-12-18"
feature_size: "n/a (foundation)"
ticket: ""
---

# 0001 — Use Python 3.14 managed by uv, with aiogram 3 in long-polling mode

- **Status:** Accepted
- **Date:** 2026-12-18
- **Deciders:** stadnyk (owner), with Claude during the `survey` foundation session

## Context

rasp-telemetria is a greenfield track-side timing unit on a Raspberry Pi 4 with a Telegram bot
(`docs/idea-brief.md` §1, §5). The language, its version management and the bot framework are the
least reversible choices: changing them is a rewrite. Development happens on Windows; the target
is Raspberry Pi OS Trixie, whose system Python is 3.13.

## Decision drivers

- Owner-required constraint: a Python application with a Telegram bot (idea brief §5).
- The unit sits at a track with outbound internet only; no public URL or TLS endpoint exists.
- The same environment on the Windows dev machine and on the Pi.
- Consistency with the owner's other project (habit-tracker: Python 3.14, uv, aiogram 3).

## Considered options

1. **Python 3.14 via uv** — uv installs 3.14 into the project venv on both machines; all packages from PyPI.
2. **System Python 3.13 + apt packages** — python3-pyside6 / python3-libgpiod from Debian; no matching packages on Windows.

Bot delivery: **long polling** (the bot pulls updates) vs **webhook** (needs a public HTTPS URL).

## Decision outcome

**Chosen:** Python 3.14 via uv, aiogram 3, long polling. One reproducible environment everywhere,
`uuid.uuid7()` in the stdlib, and no inbound network requirement at the track.

## Consequences

**Positive**
- Identical toolchain on Windows and the Pi; `uv sync` reproduces it from the lock file.
- No public endpoint, TLS or port forwarding at the track.

**Negative**
- Every dependency must have an aarch64 wheel for 3.14 or build from source on the Pi
  (verified for PySide6; `gpiod` to be verified in scaffold).
- Long polling allows exactly one running instance per bot token.

**Neutral**
- Switching to a webhook later is a configuration change plus hosting work, not a rewrite.

## Links

- Idea brief: [[../idea-brief.md]] §1, §5
- Architecture map: [[../architecture-map.md]] §Stack
- Related: [[0002-use-pyside6-qt-quick-touch-ui]], [[0003-use-single-process-layered-qt-asyncio-thread]]
