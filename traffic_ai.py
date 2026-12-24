#!/usr/bin/env python3
"""
AI Traffic Signal Controller — demo
====================================
Simulates a 4-way intersection (North/South/East/West).

Pipeline (same shape as a real deployment):
  camera frame -> YOLO vehicle detection -> per-lane counts
               -> adaptive signal controller -> green-time decision
               -> metrics (wait time, throughput, queue length)

In this demo the camera/YOLO step is SIMULATED (synthetic vehicle
arrivals + detection noise) so it runs anywhere with zero downloads.
`detector.py` shows the real OpenCV + YOLO (ultralytics) code path;
swap `SimulatedDetector` for `YoloDetector` when a camera is available.
"""
import json
import random
from dataclasses import dataclass, field

LANES = ["North", "South", "East", "West"]
# Average vehicles arriving per second per lane (rush-hour-ish, uneven)
ARRIVAL_RATE = {"North": 0.22, "South": 0.12, "East": 0.34, "West": 0.08}
DISCHARGE_RATE = 0.9          # vehicles/second leaving on green
MIN_GREEN, MAX_GREEN = 10, 60  # seconds
YELLOW = 3                     # seconds between phases


@dataclass
class Lane:
    name: str
    queue: float = 0.0
    total_wait: float = 0.0     # vehicle-seconds spent waiting
    served: float = 0.0
    emergency: bool = False


class SimulatedDetector:
    """Stands in for camera + YOLO: returns noisy per-lane vehicle counts."""

    def __init__(self, rng: random.Random, miss_rate: float = 0.05):
        self.rng = rng
        self.miss_rate = miss_rate  # YOLO occasionally misses a vehicle

    def count(self, lane: Lane) -> int:
        detected = lane.queue * (1 - self.miss_rate)
        detected += self.rng.uniform(-0.5, 0.5)  # detection jitter
        return max(0, round(detected))


class AdaptiveController:
    """AI controller: green time proportional to detected queue."""

    name = "AI adaptive"

    def green_time(self, detected_counts: dict, phase_lanes: list) -> int:
        demand = sum(detected_counts[l] for l in phase_lanes)
        return int(max(MIN_GREEN, min(MAX_GREEN, demand / DISCHARGE_RATE)))


class FixedController:
    """Baseline: old-style fixed timer, same green for every phase."""

    name = "Fixed timer"
    FIXED_GREEN = 30

    def green_time(self, detected_counts: dict, phase_lanes: list) -> int:
        return self.FIXED_GREEN


PHASES = [["North", "South"], ["East", "West"]]  # NS green, then EW green


def simulate(controller, minutes: int = 30, seed: int = 42,
             emergency_at_min: float = 10.0) -> dict:
    rng = random.Random(seed)
    detector = SimulatedDetector(rng)
    lanes = {n: Lane(n) for n in LANES}
    total_seconds = minutes * 60
    t = 0
    phase_idx = 0
    history = []
    emergency_done = False

    while t < total_seconds:
        phase = PHASES[phase_idx % 2]
        # Emergency vehicle (ambulance) arrives on East lane once.
        if t >= emergency_at_min * 60 and not emergency_done:
            lanes["East"].emergency = True
            emergency_done = True
        # Emergency pre-emption: jump straight to the ambulance's phase.
        if lanes["East"].emergency and "East" not in phase:
            phase = ["East", "West"]
            phase_idx = 1

        detected = {n: detector.count(lanes[n]) for n in LANES}
        green = controller.green_time(detected, phase)
        if lanes["East"].emergency and "East" in phase:
            green = MAX_GREEN  # hold green until ambulance clears

        for _ in range(green + YELLOW):
            if t >= total_seconds:
                break
            for n in LANES:
                lane = lanes[n]
                lane.queue += rng.expovariate(1.0) * ARRIVAL_RATE[n] \
                    if rng.random() < ARRIVAL_RATE[n] else 0
                lane.total_wait += lane.queue  # each queued vehicle waits 1s
            if _ < green:  # vehicles discharge only during green
                for n in phase:
                    lane = lanes[n]
                    leaving = min(lane.queue, DISCHARGE_RATE)
                    lane.queue -= leaving
                    lane.served += leaving
            t += 1

        if lanes["East"].emergency and "East" in phase:
            lanes["East"].emergency = False  # ambulance passed

        history.append({
            "t_sec": t, "phase": "+".join(phase), "green_sec": green,
            "queues": {n: round(lanes[n].queue, 1) for n in LANES},
        })
        phase_idx += 1

    served = sum(l.served for l in lanes.values())
    wait = sum(l.total_wait for l in lanes.values())
    return {
        "controller": controller.name,
        "simulated_minutes": minutes,
        "vehicles_served": round(served),
        "avg_wait_sec_per_vehicle": round(wait / max(served, 1), 1),
        "final_queues": {n: round(lanes[n].queue, 1) for n in LANES},
        "history": history,
    }


def main():
    ai = simulate(AdaptiveController())
    fixed = simulate(FixedController())
    for r in (fixed, ai):
        print(f"\n{r['controller']}: served={r['vehicles_served']} vehicles, "
              f"avg wait={r['avg_wait_sec_per_vehicle']}s/vehicle, "
              f"final queues={r['final_queues']}")
    if fixed["avg_wait_sec_per_vehicle"]:
        gain = 100 * (1 - ai["avg_wait_sec_per_vehicle"]
                      / fixed["avg_wait_sec_per_vehicle"])
        print(f"\nAI controller reduces average wait by {gain:.1f}% "
              f"vs fixed timer (same traffic, same seed).")
    with open("report.json", "w") as f:
        json.dump({"ai": ai, "fixed": fixed}, f, indent=2)
    print("Full log written to report.json")


if __name__ == "__main__":
    main()
