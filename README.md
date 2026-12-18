# rasp-telemetria

Track-side timing unit for timed car runs: a Raspberry Pi 4 with a touchscreen drives a start
light, reads a finish beam on GPIO, and reports results to a Telegram bot.

- Architecture: [docs/architecture-map.md](docs/architecture-map.md)
- Decisions: [docs/adr/](docs/adr/)
- Plan: [docs/roadmap.md](docs/roadmap.md)
- Raspberry Pi setup: [docs/deploy-pi.md](docs/deploy-pi.md)

Quick start (Windows or Linux, fake hardware):

```
uv sync
cp .env.example .env   # fill in BOT_TOKEN, or run with --no-bot
uv run alembic upgrade head
uv run python -m rasp_telemetria --no-bot
```
