"""The fake hardware adapters behave like the ports promise."""

from rasp_telemetria.app.hardware import Lamp
from rasp_telemetria.infra.gpio.fake import FakeFinishSensor, FakeStartLight


def test_fake_light_shows_exactly_the_given_lamps() -> None:
    light = FakeStartLight()

    light.show(frozenset({Lamp.RED1, Lamp.RED2}))
    light.show(frozenset({Lamp.GREEN}))

    assert light.lamps == frozenset({Lamp.GREEN})


def test_fake_light_close_switches_everything_off() -> None:
    light = FakeStartLight()
    light.show(frozenset(Lamp))

    light.close()

    assert light.lamps == frozenset()
    assert light.closed


async def test_fake_finish_returns_triggered_timestamps_in_order() -> None:
    sensor = FakeFinishSensor()

    sensor.trigger(100)
    sensor.trigger(250)

    assert await sensor.next_edge() == 100
    assert await sensor.next_edge() == 250
