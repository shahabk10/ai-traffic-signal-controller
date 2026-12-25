"""Run: python3 -m pytest test_traffic_ai.py  (or plain python3 test_traffic_ai.py)"""
from traffic_ai import (AdaptiveController, FixedController, MAX_GREEN,
                        MIN_GREEN, simulate)


def test_green_time_within_bounds():
    c = AdaptiveController()
    assert c.green_time({"North": 0, "South": 0}, ["North", "South"]) == MIN_GREEN
    assert c.green_time({"North": 500, "South": 500},
                        ["North", "South"]) == MAX_GREEN


def test_busier_lane_gets_more_green():
    c = AdaptiveController()
    busy = c.green_time({"East": 40, "West": 5}, ["East", "West"])
    quiet = c.green_time({"North": 4, "South": 2}, ["North", "South"])
    assert busy > quiet


def test_ai_beats_fixed_timer():
    ai = simulate(AdaptiveController(), minutes=30, seed=42)
    fixed = simulate(FixedController(), minutes=30, seed=42)
    assert ai["vehicles_served"] > 0
    assert ai["avg_wait_sec_per_vehicle"] < fixed["avg_wait_sec_per_vehicle"]


if __name__ == "__main__":
    test_green_time_within_bounds()
    test_busier_lane_gets_more_green()
    test_ai_beats_fixed_timer()
    print("All 3 tests passed.")
