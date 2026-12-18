"""GPIO adapters for the hardware ports, selected by ``Settings.hardware``."""

from rasp_telemetria.app.hardware import FinishSensor, Lamp, StartLight
from rasp_telemetria.infra.gpio.fake import FakeFinishSensor, FakeStartLight
from rasp_telemetria.infra.settings import Settings


def build_hardware(settings: Settings) -> tuple[StartLight, FinishSensor]:
    """Return the start light and finish sensor for the configured hardware."""
    if settings.hardware == "fake":
        return FakeStartLight(), FakeFinishSensor()

    # Imported here so Windows and CI never load libgpiod.
    from rasp_telemetria.infra.gpio.gpiod_adapter import GpiodFinishSensor, GpiodStartLight

    pins = {
        Lamp.RED1: settings.gpio_red1,
        Lamp.RED2: settings.gpio_red2,
        Lamp.RED3: settings.gpio_red3,
        Lamp.GREEN: settings.gpio_green,
    }
    light = GpiodStartLight(settings.gpio_chip, pins)
    finish = GpiodFinishSensor(
        settings.gpio_chip,
        settings.gpio_finish,
        edge=settings.gpio_finish_edge,
        bias=settings.gpio_finish_bias,
    )
    return light, finish
