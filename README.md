# AI Traffic Signal Controller 🚦

An AI system that watches traffic with cameras and gives **more green time to the
busier road** — instead of old fixed timers that keep empty roads green while
busy roads wait. Built as a government / smart-city use case (e.g. Islamabad
traffic police, CDA smart signals).

## Result (30-minute simulated rush, same traffic for both)

| Controller | Vehicles served | Avg wait / vehicle |
|---|---|---|
| Fixed timer (30s each side) | 340 | 12.7 s |
| **AI adaptive** | 332 | **6.6 s (−48%)** |

## How it works

```
Camera on each road
      │  video frames
      ▼
YOLO vehicle detection  ── counts cars/buses/trucks/motorcycles per lane
      │  per-lane counts
      ▼
Adaptive controller     ── green time ∝ queue length (min 10s, max 60s)
      │                     + ambulance/emergency pre-emption
      ▼
Traffic signal          ── North+South green ⇄ East+West green, 3s yellow
      │
      ▼
Metrics dashboard data  ── wait time, throughput, queue length (report.json)
```

1. **Detection:** In a real deployment each lane is a polygon zone on the camera
   view; YOLO detects vehicles and each vehicle is counted into the lane whose
   zone contains it (`detector.py` — real OpenCV + YOLOv8 code).
2. **Decision:** The controller sets green time from the detected queue:
   `green = clamp(queue / discharge_rate, 10s, 60s)`. Busy East road gets a
   long green; empty West road gets the minimum.
3. **Emergency priority:** An ambulance on a lane forces that phase green
   immediately and holds it until it clears.
4. **Measurement:** Every phase logs queues/green time to `report.json`, and the
   demo benchmarks AI vs fixed timer on identical traffic.

**Demo honesty note:** this repo runs with a *simulated* detector (synthetic
vehicle arrivals + 5% detection-miss noise, like real YOLO) so it works on any
laptop with no downloads. The controller, phases, emergency logic and metrics
are the real system; only the camera input is simulated. Swap
`SimulatedDetector` for `YoloDetector` in `detector.py` for a live camera.

## Languages & libraries

| Part | Technology |
|---|---|
| Language | **Python 3.12** |
| Demo core | Python standard library only (`random`, `json`, `dataclasses`) — zero installs |
| Real detection (optional) | **OpenCV** (`opencv-python`) for camera frames, **YOLOv8** via **Ultralytics** for vehicle detection, **NumPy** for zone geometry |
| Tests | Plain Python asserts (pytest-compatible) |

## Run it

```bash
cd ai-traffic
python3 traffic_ai.py        # AI vs fixed-timer benchmark -> report.json
python3 test_traffic_ai.py   # 3 tests
# optional, only for a real camera:
pip install -r requirements.txt
```

## Files

- `traffic_ai.py` — simulation, adaptive + fixed controllers, emergency logic, benchmark
- `detector.py` — real OpenCV + YOLOv8 lane-counting detector (optional)
- `test_traffic_ai.py` — tests (green bounds, busy-lane priority, AI beats fixed)
- `report.json` — generated run log (queues, green times, wait metrics)
- `requirements.txt` — optional real-camera dependencies

## Government / real-world path

Pilot on one busy intersection with existing CCTV → measure wait-time and fuel
savings → expand corridor by corridor. Same system extends to: red-light /
overspeed challan detection, stolen-vehicle (ANPR) alerts, flood/accident
detection, and a city traffic dashboard for authorities.

*© Shahab Ullah Khattak — Nexora AI. All rights reserved.*
