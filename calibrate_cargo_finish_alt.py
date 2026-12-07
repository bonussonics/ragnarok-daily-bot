import cv2

from detect_activity import ROOT, read_image
from guild_status import reference


def main():
    frame = read_image(ROOT / "captures/cargo_finish_live.png")

    # ใช้วิธีย่อและแปลงสีเดียวกับตัวตรวจจริง
    gray = reference(frame)

    # ตำแหน่งชื่อ Sunny ในภาพอ้างอิง 2048×1280
    crop = gray[1048:1088, 975:1075]

    folder = ROOT / "assets/templates"
    folder.mkdir(parents=True, exist_ok=True)

    path = folder / "cargo_finish_sunny_alt.png"

    ok, encoded = cv2.imencode(".png", crop)
    if not ok:
        raise RuntimeError("Cannot encode Sunny template.")

    encoded.tofile(str(path))
    print(f"Saved: {path}")


if __name__ == "__main__":
    main()