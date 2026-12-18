"""Manual on-Pi bench: delay from setting an output line to the kernel timestamp of an input edge.

Wire OUT to IN with a jumper (loopback), stop the rasp-telemetria service, then:

    uv run python scripts/gpio_bench.py --out 23 --in 24 --runs 200

Linux only (needs gpiod). Measures the software part of the timing error budget (roadmap D2).
"""

import argparse
import statistics
import time
from datetime import timedelta

import gpiod
from gpiod.line import Clock, Direction, Edge, Value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chip", default="/dev/gpiochip0")
    parser.add_argument("--out", type=int, required=True, help="output line offset")
    parser.add_argument("--in", dest="inp", type=int, required=True, help="input line offset")
    parser.add_argument("--runs", type=int, default=100)
    args = parser.parse_args()

    out_settings = gpiod.LineSettings(direction=Direction.OUTPUT, output_value=Value.INACTIVE)
    in_settings = gpiod.LineSettings(
        direction=Direction.INPUT, edge_detection=Edge.RISING, event_clock=Clock.MONOTONIC
    )
    delays_us: list[float] = []
    with (
        gpiod.request_lines(args.chip, config={args.out: out_settings}, consumer="bench") as out,
        gpiod.request_lines(args.chip, config={args.inp: in_settings}, consumer="bench") as inp,
    ):
        for _ in range(args.runs):
            out.set_value(args.out, Value.INACTIVE)
            time.sleep(0.02)
            if inp.wait_edge_events(timedelta(0)):  # drop a stale edge from the reset
                inp.read_edge_events()
            out.set_value(args.out, Value.ACTIVE)
            set_ns = time.monotonic_ns()
            if not inp.wait_edge_events(timedelta(seconds=1)):
                print("no edge seen: check the jumper and the line numbers")
                return 1
            edge_ns = inp.read_edge_events()[0].timestamp_ns
            delays_us.append((edge_ns - set_ns) / 1000)
            time.sleep(0.02)

    delays_us.sort()
    print(f"runs: {len(delays_us)}")
    print(
        f"edge - set (us): min {delays_us[0]:.1f}  median {statistics.median(delays_us):.1f}  "
        f"p99 {delays_us[int(len(delays_us) * 0.99) - 1]:.1f}  max {delays_us[-1]:.1f}"
    )
    print("Negative values mean the edge was stamped before monotonic_ns() returned (expected).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
