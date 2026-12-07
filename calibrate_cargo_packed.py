import cv2

from detect_activity import ROOT, read_image


def main():
    frame = read_image(ROOT / "captures/cargo_after_reload.png")

    height, width = frame.shape[:2]
    if abs(width / height - 1.6) > 0.01:
        raise ValueError("Expected a 16:10 screenshot.")

    reference = cv2.resize(
        frame,
        (2048, 1280),
        interpolation=cv2.INTER_AREA,
    )

    regions = {
        "cargo_slot_check": (522, 590, 585, 656),
        "cargo_slot_packed": (421, 773, 541, 811),
        "cargo_buy": (1490, 745, 1685, 795),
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