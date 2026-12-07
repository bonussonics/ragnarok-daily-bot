import cv2

from detect_activity import ROOT, read_image


def main():
    frame = read_image(ROOT / "captures/cargo_ready.png")

    height, width = frame.shape[:2]
    if abs(width / height - 1.6) > 0.01:
        raise ValueError("Expected a 16:10 screenshot.")

    reference = cv2.resize(
        frame,
        (2048, 1280),
        interpolation=cv2.INTER_AREA,
    )

    # ปุ่มบรรจุเรียบร้อยจากภาพล่าสุด
    crop = reference[1040:1115, 885:1185]

    folder = ROOT / "assets/templates"
    folder.mkdir(parents=True, exist_ok=True)

    path = folder / "cargo_submit.png"
    ok, encoded = cv2.imencode(".png", crop)
    if not ok:
        raise RuntimeError("Cannot encode cargo_submit.")

    encoded.tofile(str(path))
    print(f"Saved: {path}")


if __name__ == "__main__":
    main()