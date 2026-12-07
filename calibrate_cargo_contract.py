import cv2

from detect_activity import ROOT, read_image


def main():
    frame = read_image(ROOT / "captures/cargo_after_go.png")

    height, width = frame.shape[:2]
    if abs(width / height - 1.6) > 0.01:
        raise ValueError("Expected a 16:10 screenshot.")

    reference = cv2.resize(
        frame,
        (2048, 1280),
        interpolation=cv2.INTER_AREA,
    )

    # พิกัดอ้างอิงจากภาพบทสนทนาล่าสุดเท่านั้น
    regions = {
        "cargo_contract": (1525, 850, 1795, 895),
        "cargo_sunny": (975, 1048, 1075, 1088),
    }

    folder = ROOT / "assets/templates"
    folder.mkdir(parents=True, exist_ok=True)

    for name, (left, top, right, bottom) in regions.items():
        crop = reference[top:bottom, left:right]

        ok, encoded = cv2.imencode(".png", crop)
        if not ok:
            raise RuntimeError(f"Cannot encode {name}")

        path = folder / f"{name}.png"
        encoded.tofile(str(path))
        print(f"Saved: {path}")


if __name__ == "__main__":
    main()