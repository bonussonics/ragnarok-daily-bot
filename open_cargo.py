import argparse
import ctypes
from ctypes import wintypes
import time

import mss
import numpy as np

from cargo_status import cargo_state
from open_activity import stable_target, save_image
from cargo_fill import fill_cargo
from cargo_status import cargo_state, cargo_finish_state

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--click", action="store_true")
    parser.add_argument(
        "--contract",
        action="store_true",
        help="Detect and optionally click the cargo contract option.",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Detect and optionally click Reload once.",
    )
    parser.add_argument(
        "--buy",
        action="store_true",
        help="Buy and install the selected cargo item once.",
    )
    parser.add_argument(
        "--fill",
        action="store_true",
        help="Fill cargo slots until all eight are verified packed.",
    )
    parser.add_argument(
        "--submit",
        action="store_true",
        help="Submit fully packed cargo once.",
    )
    parser.add_argument(
        "--finish",
        action="store_true",
        help="Wait for the final Sunny dialog and optionally dismiss it once.",
    )
    
    args = parser.parse_args()

    if sum((
        args.contract,
        args.reload,
        args.buy,
        args.fill,
        args.submit,
        args.finish,
    )) > 1:
        parser.error("Choose only one cargo action mode.")

    user32 = ctypes.windll.user32
    user32.SetProcessDPIAware()
    user32.GetForegroundWindow.restype = wintypes.HWND
    
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int

    user32.GetWindowTextW.argtypes = [
        wintypes.HWND,
        wintypes.LPWSTR,
        ctypes.c_int,
    ]
    user32.GetWindowTextW.restype = ctypes.c_int

    user32.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND,
        ctypes.POINTER(wintypes.DWORD),
    ]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD

    def describe_window(hwnd):
        if not hwnd:
            return "HWND=0 (no foreground window)"

        length = user32.GetWindowTextLengthW(hwnd)
        title = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title, len(title))

        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

        return (
            f"HWND={hwnd}, PID={pid.value}, "
            f"title={title.value!r}"
        )

    # Import หลังตั้งค่า DPI เพื่อให้พิกัดตรงกับภาพจับหน้าจอ
    import pyautogui

    pyautogui.FAILSAFE = True

    if args.finish:
        print("Switch to game within 5 seconds. Waiting for final Sunny dialog.")
    elif args.submit:
        print("Open fully packed cargo, then switch to game within 5 seconds.")
    elif args.fill:
        print("Open cargo loading screen, then switch to game within 5 seconds.")
    elif args.buy:
        print("Open cargo with Buy visible, then switch to game within 5 seconds.")
    elif args.reload:
        print("Open cargo with Reload visible, then switch to game within 5 seconds.")
    elif args.contract:
        print("Open Sunny's contract dialog, then switch to game within 5 seconds.")
    else:
        print("Open daily activities, then switch to game within 5 seconds.")
        
    if not args.click:
        print("READ ONLY.")
    elif args.fill:
        print("FILL ENABLED. May reload or buy remaining cargo items.")
    else:
        print("ONE CLICK enabled.")

    
    print("Hold Esc or move mouse to a screen corner to stop.")

    time.sleep(5)

    game_window = user32.GetForegroundWindow()
    if not game_window:
        print(f"Captured starting window: {describe_window(game_window)}")
        raise RuntimeError("No foreground window.")
        

    def check():
        def check_cancel():
            pyautogui.failSafeCheck()

            if user32.GetAsyncKeyState(0x1B) & 0x8000:
                raise RuntimeError("Stopped by Esc.")

        check_cancel()

        current = user32.GetForegroundWindow()
        if current == game_window:
            return

        print(
            "Foreground changed:\n"
            f"  Expected: {describe_window(game_window)}\n"
            f"  Actual:   {describe_window(current)}\n"
            "Waiting up to 2 seconds."
        )

        deadline = time.monotonic() + 2.0

        while time.monotonic() < deadline:
            check_cancel()

            current = user32.GetForegroundWindow()
            if current == game_window:
                print("Original game window restored.")
                return

            time.sleep(0.05)

        raise RuntimeError(
            "Foreground did not return to the original window.\n"
            f"Expected: {describe_window(game_window)}\n"
            f"Actual:   {describe_window(current)}"
        )

    def wait(seconds):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            check()
            time.sleep(0.05)

    capture_class = getattr(mss, "MSS", None) or mss.mss

    with capture_class() as capture:
        monitor = capture.monitors[1]

        # รุ่นทดลองนี้รองรับจอหลักที่เริ่มพิกัด (0, 0)
        if (
            monitor["left"] != 0
            or monitor["top"] != 0
            or tuple(pyautogui.size())
            != (monitor["width"], monitor["height"])
        ):
            raise RuntimeError("Capture and mouse coordinate systems differ.")

        def grab():
            check()
            return np.asarray(capture.grab(monitor))[:, :, :3].copy()

        if args.fill:
            def guarded_click(target):
                check()
                pyautogui.click(*target)

            fill_cargo(
                grab=grab,
                wait=wait,
                click=guarded_click,
                enabled=args.click,
            )
            return

        def observe_target(frame):
            state = cargo_state(frame)
            print(state)
            
            if args.finish:
                if state["state"] != "finish_dialog":
                    raise RuntimeError(
                        "Final Sunny dialog not verified. No click."
                    )

                return (
                    min(
                        state["finish_sunny_score"],
                        state["finish_message_score"],
                    ),
                    tuple(state["finish_box"]),
                )
            
            if args.submit:
                if (
                    state["state"] != "cargo_ready"
                    or state.get("packed_count") != 8
                    or "submit_box" not in state
                ):
                    raise RuntimeError(
                        "Eight packed slots and Submit button not verified. "
                        "No click."
                    )

                score = min(
                    state["heading_score"],
                    state["submit_score"],
                    *(
                        min(slot["check_score"], slot["packed_score"])
                        for slot in state["slots"]
                    ),
                )

                return score, tuple(state["submit_box"])
            
            if args.buy:
                if state["state"] != "buy_available":
                    raise RuntimeError(
                        "Cargo Buy button not verified. No click."
                    )

                score = min(
                    state["heading_score"],
                    state["buy_score"],
                )
                return score, tuple(state["buy_box"])
            
            if args.reload:
                if state["state"] != "reload_available":
                    raise RuntimeError(
                        "Cargo Reload button not verified. No click."
                    )

                score = min(
                    state["heading_score"],
                    state["reload_score"],
                )
                return score, tuple(state["reload_box"])
            
            if args.contract:
                if state["state"] != "contract":
                    raise RuntimeError(
                        "Sunny's contract option not verified. No click."
                    )

                score = min(
                    state["contract_score"],
                    state["sunny_score"],
                )
                return score, tuple(state["contract_box"])

            if state["state"] != "pending":
                raise RuntimeError(
                    "Cat Cargo pending not verified. No click."
                )

            score = min(
                state["title_score"],
                state["zero_score"],
                state["go_score"],
            )
            return score, tuple(state["go_box"])

        if args.finish:
            deadline = time.monotonic() + 120
            consecutive = 0
            next_log = 0.0
            while time.monotonic() < deadline:
                frame = grab()
                state = cargo_finish_state(frame)
                now = time.monotonic()

                if now >= next_log:
                    print(f"Finish detection: {state}", flush=True)
                    save_image("cargo_finish_live.png", frame)
                    next_log = now + 5.0
                    
                if state["state"] == "finish_dialog":
                    consecutive += 1
                else:
                    consecutive = 0

                if consecutive >= 2:
                    print("Final Sunny dialog observed twice.")
                    break

                wait(0.5)
            else:
                save_image("cargo_finish_timeout.png", grab())
                raise RuntimeError(
                    "Final Sunny dialog not found within 120 seconds. No click."
                )

        frame = grab()
        first = observe_target(frame)
        wait(0.3)

        frame = grab()
        second = observe_target(frame)

        target = stable_target(first, second)
        
        if args.finish:
            action = "finish"
        elif args.submit:
            action = "submit"
        elif args.buy:
            action = "buy"
        elif args.reload:
            action = "reload"
        elif args.contract:
            action = "contract"
        else:
            action = "go"
            
        save_image(f"cargo_before_{action}.png", frame)
        print(f"Verified target: {target}")

        if not args.click:
            return

        before_packed = set()

        if args.buy:
            before = cargo_state(frame)

            if before["state"] != "buy_available":
                raise RuntimeError("Buy state not verified. No click.")

            before_packed = {
                slot["slot"]
                for slot in before["slots"]
                if slot["state"] == "packed"
            }

            if len(before_packed) == 8:
                raise RuntimeError("All slots already packed. No purchase.")

        check()
        pyautogui.click(*target)
        
        if args.finish:
            print("Final dialog click sent once.")
            wait(3)
            save_image("cargo_after_finish.png", grab())
            print("Dialog dismissal sent. Activity completion not yet verified.")

        elif args.submit:
            print("Submit click sent once. Waiting for NPC dialog.")
            wait(3)
            save_image("cargo_after_submit.png", grab())
            print("Screenshot saved. Daily completion is not yet verified.")

        elif args.buy:
            print("Buy click sent once. Waiting for a newly packed slot.")

            deadline = time.monotonic() + 15
            previous_packed = None
            verified = False

            while time.monotonic() < deadline:
                wait(0.5)
                after_frame = grab()
                after = cargo_state(after_frame)

                if "slots" not in after:
                    previous_packed = None
                    continue

                after_packed = {
                    slot["slot"]
                    for slot in after["slots"]
                    if slot["state"] == "packed"
                }

                added = after_packed - before_packed

                # ช่องเดิมต้องยังอยู่ และมีช่องใหม่เพิ่มหนึ่งช่อง
                progressed = (
                    before_packed.issubset(after_packed)
                    and len(added) == 1
                )

                # ต้องเห็นผลตรงกันสองภาพต่อเนื่อง
                if progressed and after_packed == previous_packed:
                    save_image("cargo_after_buy.png", after_frame)
                    print(f"Newly packed slot: {sorted(added)}")
                    print(f"Verified packed count: {len(after_packed)}/8")
                    verified = True
                    break

                previous_packed = after_packed

            if not verified:
                save_image("cargo_after_buy.png", grab())
                raise RuntimeError(
                    "Buy click sent, but packing progress was not verified. "
                    "No retry purchase."
                )

        elif args.reload:
            # โค้ดเดิมของสาขา reload อยู่ต่อจากนี้
            print("Reload click sent once. Waiting for the slot to update.")
            wait(3)
            save_image("cargo_after_reload.png", grab())
            print("Screenshot saved. Slot completion is not yet verified.")
            
        elif args.contract:
            print("Contract click sent once. Waiting for cargo screen.")
            wait(3)
            save_image("cargo_after_contract.png", grab())
            print("Screenshot saved. Cargo screen is not yet verified.")

        else:
            print("Go sent once. Waiting 20 seconds for travel.")
            wait(20)
            save_image("cargo_after_go.png", grab())
            print("Travel screenshot saved. NPC arrival is not yet verified.")


if __name__ == "__main__":
    main()