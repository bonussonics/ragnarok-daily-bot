import cv2

from detect_activity import ROOT, read_image


def main():
    frame = read_image(ROOT / "captures/cargo_capture.png")

    height, width = frame.shape[:2]
    if abs(width / height - 1.6) > 0.01:
        raise ValueError("Expected a 16:10 screenshot.")

    reference = cv2.resize(
        frame,
        (2048, 1280),
        interpolation=cv2.INTER_AREA,
    )

    # (left, top, right, bottom) ในภาพอ้างอิง 2048×1280
    regions = {
        "cargo_done_title": (770, 740, 930, 778),
        "cargo_done_one": (860, 848, 1005, 884),
        "cargo_done_check": (1135, 787, 1245, 890),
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