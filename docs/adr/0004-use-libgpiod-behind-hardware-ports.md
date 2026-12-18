---
status: Accepted
owner: "stadnyk"
reviewers: []
updated_at: "2026-12-18"
feature_size: "n/a (foundation)"
ticket: ""
---

# 0004 — Use libgpiod v2 behind StartLight/FinishSensor ports, timing on CLOCK_MONOTONIC

- **Status:** Accepted
- **Date:** 2026-12-18
- **Deciders:** stadnyk (owner), with Claude during the `survey` foundation session

## Context

The unit drives 4 outputs (three red sections and green) and reads one finish-beam input (idea
brief §5). The accuracy target is about ±0.01 s (idea brief §5), and it is not yet measured
(idea brief §6). Development and CI run without hardware.

## Decision drivers

- The finish timestamp must not depend on Python scheduling or CPU load from the UI and bot.
- The code must run on Windows and in CI with simulated hardware.
- Work on current Raspberry Pi kernels (Pi 4, and Pi 5 if the hardware changes).

## Considered options

1. **libgpiod v2 (`gpiod`)** — the Linux GPIO character-device API; edge events carry the kernel `timestamp_ns`.
2. **gpiozero** — a simple high-level API; edges are timestamped in a Python callback thread.

## Decision outcome

**Chosen:** libgpiod v2, hidden behind the `StartLight` and `FinishSensor` ports in `app/`.
A gpiod adapter and a fake adapter live in `infra/gpio/`, selected by `HARDWARE`. Run time =
finish edge `timestamp_ns` − `time.monotonic_ns()` taken right after the green line is set,
both on CLOCK_MONOTONIC.

## Consequences

**Positive**
- The finish time is stamped by the kernel when the edge happens, not when Python gets to it.
- Fakes make domain, use cases and UI testable on Windows and in CI.
- If ±0.01 s is missed, a microcontroller can replace the adapter without changing callers.

**Negative**
- A lower-level API than gpiozero: more adapter code.
- The green timestamp is taken in user space after the line write; its jitter adds to the error budget and must be part of the bench test.
- `gpiod` aarch64 / Python 3.14 wheels are not yet verified; installation may need build tools.

## Links

- Idea brief: [[../idea-brief.md]] §5, §6, §8 (timing accuracy open question)
- Source: https://libgpiod.readthedocs.io/en/v2.3/python_edge_event.html (EdgeEvent.timestamp_ns, checked 2026-12-18)
- Related: [[0003-use-single-process-layered-qt-asyncio-thread]]
