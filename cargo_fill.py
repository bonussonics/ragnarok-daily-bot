import time

from cargo_status import cargo_state
from open_activity import stable_target, save_image


LOADING_STATES = {
    "cargo_loading",
    "reload_available",
    "buy_available",
    "cargo_ready",
}


def packed_slots(state):
    """คืนหมายเลขช่องที่ยืนยันว่าบรรจุแล้ว หรือ None หากไม่ใช่หน้าขนส่ง"""
    if state["state"] not in LOADING_STATES:
        return None

    slots = state.get("slots", [])

    if (
        len(slots) != 8
        or {slot["slot"] for slot in slots} != set(range(1, 9))
    ):
        return None

    return {
        slot["slot"]
        for slot in slots
        if slot["state"] == "packed"
    }


def action_target(state):
    """แปลงผลตรวจเป็นรูปแบบที่ stable_target() ใช้"""
    if state["state"] == "reload_available":
        return (
            min(state["heading_score"], state["reload_score"]),
            tuple(state["reload_box"]),
        )

    if state["state"] == "buy_available":
        return (
            min(state["heading_score"], state["buy_score"]),
            tuple(state["buy_box"]),
        )

    raise RuntimeError("No verified cargo action.")


def fill_cargo(grab, wait, click, enabled=False):
    # expected เก็บช่องที่เราเคยยืนยันแล้ว
    expected = None
    actions_sent = 0

    while True:
        deadline = time.monotonic() + 30

        # รอภาพสองภาพที่สถานะและช่องที่บรรจุแล้วตรงกัน
        while time.monotonic() < deadline:
            first = cargo_state(grab())
            wait(0.3)
            frame = grab()
            second = cargo_state(frame)

            before = packed_slots(second)

            if before is None or packed_slots(first) != before:
                wait(0.3)
                continue

            # หลังทำรายการ ห้ามเริ่มรอบใหม่จากผลตรวจที่ถอยหลัง
            if expected is not None and before != expected:
                wait(0.3)
                continue

            if len(before) == 8:
                save_image("cargo_ready.png", frame)
                print("cargo_ready: 8/8 verified. Final submit not clicked.")
                return "cargo_ready"

            if first["state"] != second["state"]:
                wait(0.3)
                continue

            if second["state"] not in (
                "reload_available",
                "buy_available",
            ):
                wait(0.3)
                continue

            target = stable_target(
                action_target(first),
                action_target(second),
            )
            break
        else:
            save_image("cargo_fill_unverified.png", grab())
            raise RuntimeError(
                "No stable cargo action within 30 seconds. No click."
            )

        action = second["state"]
        print(
            f"Packed: {len(before)}/8; "
            f"action: {action}; target: {target}"
        )

        if not enabled:
            save_image("cargo_fill_preview.png", frame)
            print("READ ONLY. No click.")
            return "preview"

        if actions_sent >= 8:
            raise RuntimeError("Action limit reached. Stopped.")

        step = actions_sent + 1
        save_image(f"cargo_fill_{step:02d}_before.png", frame)

        # ส่งคลิกครั้งเดียว แล้วเข้าสู่ช่วงรอตรวจผล
        click(target)
        actions_sent += 1
        print(f"Action {actions_sent} sent once: {action}")

        deadline = time.monotonic() + 15
        previous = None

        while time.monotonic() < deadline:
            wait(0.5)
            after_frame = grab()
            after = cargo_state(after_frame)
            current = packed_slots(after)

            if current is None:
                previous = None
                continue

            added = current - before
            progressed = before.issubset(current) and len(added) == 1

            if progressed and current == previous:
                expected = current

                save_image(
                    f"cargo_fill_{step:02d}_after.png",
                    after_frame,
                )

                print(
                    f"Newly packed: {sorted(added)}; "
                    f"verified count: {len(current)}/8"
                )
                break

            previous = current
        else:
            save_image("cargo_fill_unverified.png", grab())
            raise RuntimeError(
                "Action sent, but packing progress was not verified. "
                "Stopped without retrying the purchase or reload."
            )