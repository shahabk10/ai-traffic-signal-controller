"""
Real camera detector (optional) — OpenCV + YOLOv8 via ultralytics.

Not needed for the demo: traffic_ai.py uses SimulatedDetector.
On a real intersection camera this class replaces the simulation:

    pip install ultralytics opencv-python
    detector = YoloDetector("yolov8n.pt")
    counts = detector.count_frame(frame, lane_zones)

YOLO classes used: 2=car, 3=motorcycle, 5=bus, 7=truck.
Each lane is a polygon zone drawn on the camera view; a vehicle counts
toward the lane whose zone contains the centre of its bounding box.
"""
try:
    import cv2  # noqa: F401
    from ultralytics import YOLO
    HAS_YOLO = True
except ImportError:
    HAS_YOLO = False

VEHICLE_CLASSES = {2, 3, 5, 7}  # car, motorcycle, bus, truck


class YoloDetector:
    def __init__(self, weights: str = "yolov8n.pt"):
        if not HAS_YOLO:
            raise RuntimeError(
                "Install real-detection deps first: "
                "pip install ultralytics opencv-python")
        self.model = YOLO(weights)

    def count_frame(self, frame, lane_zones: dict) -> dict:
        """frame: OpenCV BGR image. lane_zones: {lane: [(x,y),...] polygon}"""
        import cv2
        import numpy as np

        counts = {lane: 0 for lane in lane_zones}
        results = self.model(frame, verbose=False)[0]
        for box in results.boxes:
            if int(box.cls) not in VEHICLE_CLASSES:
                continue
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            centre = ((x1 + x2) / 2, (y1 + y2) / 2)
            for lane, polygon in lane_zones.items():
                zone = np.array(polygon, dtype=np.int32)
                if cv2.pointPolygonTest(zone, centre, False) >= 0:
                    counts[lane] += 1
                    break
        return counts
