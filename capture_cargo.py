import ctypes
import time
from pathlib import Path

import cv2
import mss
import numpy as np


ROOT = Path(__file__).resolve().parent


def main():
    # ให้ Windows ใช้พิกัดพิกเซลจริง แทนพิกัดที่ผ่าน Display Scaling
    ctypes.windll.user32.SetProcessDPIAware()

    print("Switch to game within 5 seconds. No clicks.")
    time.sleep(5)

    capture_class = getattr(mss, "MSS", None) or mss.mss

    with capture_class() as capture:
        monitor = capture.monitors[1]
        frame = np.asarray(capture.grab(monitor))[:, :, :3].copy()

    height, width = frame.shape[:2]
    print(f"Capture size: {width}x{height}")
    print(f"Aspect ratio: {width / height:.4f}")
    print(f"Monitor origin: ({monitor['left']}, {monitor['top']})")

    output = ROOT / "captures"
    output.mkdir(exist_ok=True)

    path = output / "cargo_capture.png"
    ok, encoded = cv2.imencode(".png", frame)
    if not ok:
        raise RuntimeError("Cannot encode captured image.")

    encoded.tofile(str(path))
    print(f"Saved: {path}")


if __name__ == "__main__":
    main()