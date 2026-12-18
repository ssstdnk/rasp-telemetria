---
status: Accepted
owner: "stadnyk"
reviewers: []
updated_at: "2026-12-18"
feature_size: "n/a (foundation)"
ticket: ""
---

# 0002 — Use PySide6 with Qt Quick (QML) for the touchscreen UI on Raspberry Pi OS Trixie

- **Status:** Accepted
- **Date:** 2026-12-18
- **Deciders:** stadnyk (owner), with Claude during the `survey` foundation session

## Context

The touchscreen shows a large mm:ss.mmm stopwatch and a scrollable pilot queue in which the
operator taps the next pilot (idea brief §1). The unit runs on batteries (idea brief §5).
Replacing the UI toolkit later means rewriting the whole UI.

## Decision drivers

- Smooth stopwatch and finger-friendly kinetic scrolling on a Pi 4 touchscreen.
- Battery power: prefer no browser runtime.
- Python only (owner constraint), living in the same process as the bot.

## Considered options

1. **PySide6 / Qt Quick** — native Qt with QML; kinetic scrolling built in; official aarch64 wheels.
2. **NiceGUI in a Chromium kiosk** — asyncio-native web UI; Chromium is heavy on a Pi and touch in Pi browsers is reported as poor.
3. **Kivy** — touch-oriented toolkit; smaller community; Python 3.14 wheels not verified.

## Decision outcome

**Chosen:** PySide6 / Qt Quick. It gives native, smooth touch UI without a browser and has
official aarch64 wheels.

## Consequences

**Positive**
- Native rendering and kinetic scrolling with no browser memory or power overhead.
- QML separates the view from Python view-models, which keeps logic testable.

**Negative**
- **Requires Raspberry Pi OS Trixie (64-bit):** PySide6 aarch64 wheels (6.8.1+) need glibc ≥ 2.39; Bookworm has 2.36 (PyPI wheel tags; Qt forum post/821804, checked 2026-12-18).
- Large dependency (~200+ MB). Qt UI tests need the offscreen platform.
- QtAsyncio cannot run aiohttp, so a thread bridge is needed (ADR-0003).

## Links

- Architecture map: [[../architecture-map.md]] §Frontend / UI foundation, §Constraints
- Sources: https://pypi.org/project/PySide6/ (aarch64 manylinux_2_39 wheels), https://forum.qt.io/post/821804
- Related: [[0003-use-single-process-layered-qt-asyncio-thread]]
