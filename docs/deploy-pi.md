# Deploying rasp-telemetria on the Raspberry Pi

Target: Raspberry Pi 4, **Raspberry Pi OS Trixie (64-bit) with desktop**. Bookworm does not
work: PySide6 aarch64 wheels need glibc 2.39 or newer, and Bookworm has 2.36 (ADR-0002).

## One-time setup

1. Flash Raspberry Pi OS Trixie 64-bit (with desktop) and boot the Pi.
2. Enable desktop autologin: `sudo raspi-config` → System Options → Boot / Auto Login →
   Desktop Autologin.
3. Give your user GPIO access (usually already true for the default user):
   `sudo usermod -aG gpio "$USER"`, then log out and in again.
4. Install uv: `curl -LsSf https://astral.sh/uv/install.sh | sh`. It lands in `~/.local/bin`.
5. Clone and install:
   ```
   git clone <repo-url> ~/rasp-telemetria
   cd ~/rasp-telemetria
   uv sync
   ```
   uv downloads Python 3.14 itself. `gpiod` installs from a prebuilt wheel: version 2.6.0 ships
   `cp314` `manylinux_2_28_aarch64` wheels (PyPI, checked 2026-12-18), so no build tools are
   needed.
6. Configure: `cp .env.example .env`, then set `BOT_TOKEN`, `HARDWARE=gpiod`,
   `UI_FULLSCREEN=true`, and the `GPIO_*` line numbers to match your wiring.
7. Create the database: `uv run alembic upgrade head`.
8. Install and enable the service:
   ```
   mkdir -p ~/.config/systemd/user
   cp deploy/rasp-telemetria.service ~/.config/systemd/user/
   systemctl --user daemon-reload
   systemctl --user enable --now rasp-telemetria.service
   ```
   Logs: `journalctl --user -u rasp-telemetria -f`.

**To verify on the device:** whether the Trixie desktop session (labwc) activates
`graphical-session.target` for user services. If the app does not start after login, start it
from `~/.config/labwc/autostart` instead:
`systemctl --user start rasp-telemetria.service`.

## Updating

```
cd ~/rasp-telemetria
git pull && uv sync && uv run alembic upgrade head
systemctl --user restart rasp-telemetria.service
```

## GPIO timing bench check

`scripts/gpio_bench.py` measures the software side of the timing error (open decision D2 in
`docs/roadmap.md`). Wire one free output line to the finish input line with a jumper (loopback),
stop the service, and run:

```
uv run python scripts/gpio_bench.py --out 23 --in 24 --runs 200
```

It prints the delay between setting the output (`time.monotonic_ns()`) and the kernel edge
timestamp of the input. It does not include the start light's switching delay or the beam
sensor's response time; those need a measurement with the real light and sensor.

## Electrical reminder

GPIO is 3.3 V and a few mA per pin. Drive the LED sections through transistors, MOSFETs or
relays, and level-shift or isolate the finish sensor output to 3.3 V.
