import argparse
import json
from pathlib import Path

from detect_activity import read_image
from guild_status import activity_page, reference, match

def cargo_contract_state(frame):
    gray = reference(frame)

    contract_score, box = match(
        gray,
        "cargo_contract",
        (1350, 760, 2000, 970),
    )

    sunny_score, _ = match(
        gray,
        "cargo_sunny",
        (850, 1000, 1200, 1120),
    )

    result = {
        "state": "not_visible_or_unverified",
        "contract_score": contract_score,
        "sunny_score": sunny_score,
    }

    if min(contract_score, sunny_score) < 0.90:
        return result

    x, y, width, height = box
    scale_x = frame.shape[1] / 2048
    scale_y = frame.shape[0] / 1280

    left = round(x * scale_x)
    top = round(y * scale_y)
    right = round((x + width) * scale_x)
    bottom = round((y + height) * scale_y)

    result.update({
        "state": "contract",
        "evidence": "sunny_and_contract_option",
        "contract_box": [
            left,
            top,
            right - left,
            bottom - top,
        ],
    })

    return result

def cargo_slots(gray):
    slots = []

    # ตำแหน่งช่องสินค้าในภาพอ้างอิง 2048×1280
    column_lefts = (375, 625, 875, 1125)
    row_tops = (295, 575)

    for row, top in enumerate(row_tops):
        for column, left in enumerate(column_lefts):
            slot_id = row * 4 + column + 1

            check_score, _ = match(
                gray,
                "cargo_slot_check",
                (left + 135, top + 5, left + 220, top + 95),
            )

            packed_score, _ = match(
                gray,
                "cargo_slot_packed",
                (left + 25, top + 180, left + 190, top + 245),
            )

            packed = min(check_score, packed_score) >= 0.90

            slots.append({
                "slot": slot_id,
                "state": "packed" if packed else "unverified",
                "check_score": check_score,
                "packed_score": packed_score,
            })

    return slots

def cargo_loading_state(frame):
    gray = reference(frame)

    heading_score, _ = match(
        gray,
        "cargo_loading_heading",
        (750, 110, 1320, 230),
    )

    result = {
        "state": "not_visible_or_unverified",
        "heading_score": heading_score,
    }

    if heading_score < 0.90:
        return result

    # เห็นหน้าขนส่ง แต่ยังไม่รู้ว่ามีปุ่มใดพร้อมใช้งาน
    result["state"] = "cargo_loading"
    
    slots = cargo_slots(gray)
    result["slots"] = slots
    result["packed_count"] = sum(
        slot["state"] == "packed"
        for slot in slots
    )
    
    if result["packed_count"] == 8:
        result["state"] = "cargo_ready"
        result["evidence"] = "all_eight_slots_packed"

        submit_score, box = match(
            gray,
            "cargo_submit",
            (780, 1000, 1250, 1150),
        )
        result["submit_score"] = submit_score

        if submit_score >= 0.90:
            x, y, width, height = box
            scale_x = frame.shape[1] / 2048
            scale_y = frame.shape[0] / 1280

            left = round(x * scale_x)
            top = round(y * scale_y)
            right = round((x + width) * scale_x)
            bottom = round((y + height) * scale_y)

            result["submit_box"] = [
                left,
                top,
                right - left,
                bottom - top,
            ]

        return result
    
    reload_score, box = match(
        gray,
        "cargo_reload",
        (1400, 700, 1760, 825),
    )

    result["reload_score"] = reload_score

    buy_score, buy_box = match(
        gray,
        "cargo_buy",
        (1400, 700, 1760, 825),
    )
    result["buy_score"] = buy_score

    reload_found = reload_score >= 0.90
    buy_found = buy_score >= 0.90

    # ถ้าพบทั้งสองปุ่ม หรือไม่พบทั้งคู่ ยังไม่เลือกการกระทำ
    if reload_found == buy_found:
        return result

    if reload_found:
        action_state = "reload_available"
        action_box_key = "reload_box"
        evidence = "cargo_heading_and_reload"
    else:
        action_state = "buy_available"
        action_box_key = "buy_box"
        evidence = "cargo_heading_and_buy"
        box = buy_box

    x, y, width, height = box
    
    
    scale_x = frame.shape[1] / 2048
    scale_y = frame.shape[0] / 1280

    left = round(x * scale_x)
    top = round(y * scale_y)
    right = round((x + width) * scale_x)
    bottom = round((y + height) * scale_y)

    result.update({
        "state": action_state,
        "evidence": evidence,
        action_box_key: [
            left,
            top,
            right - left,
            bottom - top,
        ],
    })

    return result

def cargo_finish_state(frame):
    gray = reference(frame)

    sunny_original_score, _ = match(
        gray,
        "cargo_finish_sunny",
        (850, 1000, 1200, 1120),
    )

    sunny_alt_score, _ = match(
        gray,
        "cargo_finish_sunny_alt",
        (850, 1000, 1200, 1120),
    )

    sunny_score = max(
        sunny_original_score,
        sunny_alt_score,
    )

    # ต้องกำหนด message_score ก่อนนำไปใส่ result
    message_score, box = match(
        gray,
        "cargo_finish_message",
        (400, 1095, 1650, 1195),
    )

    result = {
        "state": "not_visible_or_unverified",
        "finish_sunny_score": sunny_score,
        "finish_sunny_original_score": sunny_original_score,
        "finish_sunny_alt_score": sunny_alt_score,
        "finish_message_score": message_score,
    }

    if min(sunny_score, message_score) < 0.90:
        return result

    x, y, width, height = box
    scale_x = frame.shape[1] / 2048
    scale_y = frame.shape[0] / 1280

    left = round(x * scale_x)
    top = round(y * scale_y)
    right = round((x + width) * scale_x)
    bottom = round((y + height) * scale_y)

    result.update({
        "state": "finish_dialog",
        "evidence": "sunny_and_success_message",
        "finish_box": [
            left,
            top,
            right - left,
            bottom - top,
        ],
    })

    return result

def cargo_state(frame):
    finish = cargo_finish_state(frame)

    if finish["state"] == "finish_dialog":
        return finish

    # ต่อด้วย loading และโค้ดเดิม
    loading = cargo_loading_state(frame)

    if loading["state"] in (
        "cargo_loading",
        "reload_available",
        "buy_available",
        "cargo_ready",
    ):
        
        return loading

    contract = cargo_contract_state(frame)

    # โค้ดส่วนที่เหลือคงเดิม

    if contract["state"] == "contract":
        return contract

    if not activity_page(frame):
        return contract

    gray = reference(frame)

    title_score, (x, y, width, height) = match(
        gray,
        "cargo_done_title",
        (95, 295, 1285, 1000),
    )

    result = {
        "state": "not_visible_or_unverified",
        "title_score": title_score,
    }

    if title_score < 0.90:
        return result

    # แถบรางวัลด้านล่างเริ่มบังรายการบริเวณ y=1030
    if y + 160 > 1030:
        result["state"] = "cargo_card_obscured"
        return result

    # ตรวจหลักฐานภายในการ์ดเดียวกับชื่อ Cat Cargo
    one_score, _ = match(
        gray,
        "cargo_done_one",
        (x + 70, y + 95, x + 255, y + 155),
    )

    check_score, _ = match(
        gray,
        "cargo_done_check",
        (x + 350, y + 35, x + 490, y + 160),
    )

    result.update({
        "one_score": one_score,
        "check_score": check_score,
    })

        # กรณีทำสำเร็จแล้ว: ไม่ส่งตำแหน่งสำหรับคลิก
    if min(title_score, one_score, check_score) >= 0.90:
        result["state"] = "completed"
        result["evidence"] = "cargo_title_one_check"
        return result

    # กรณียังไม่ได้ทำ: ต้องพบทั้ง 0/1 และปุ่มไป
    # ภายในการ์ดเดียวกับชื่อ Cat Cargo
    zero_score, _ = match(
        gray,
        "guild_zero",
        (x + 70, y + 95, x + 255, y + 155),
    )

    go_score, go_box = match(
        gray,
        "guild_go",
        (x + 305, y + 60, x + 525, y + 160),
    )

    result.update({
        "zero_score": zero_score,
        "go_score": go_score,
    })

    if min(title_score, zero_score, go_score) >= 0.90:
        # go_box อยู่ในภาพอ้างอิง 2048×1280
        # แปลงกลับเป็นพิกัดของภาพหน้าจอจริง
        gx, gy, gw, gh = go_box

        scale_x = frame.shape[1] / 2048
        scale_y = frame.shape[0] / 1280

        left = round(gx * scale_x)
        top = round(gy * scale_y)
        right = round((gx + gw) * scale_x)
        bottom = round((gy + gh) * scale_y)

        result.update({
            "state": "pending",
            "evidence": "cargo_title_zero_go",
            "go_box": [
                left,
                top,
                right - left,
                bottom - top,
            ],
        })

    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", type=Path, required=True)
    args = parser.parse_args()

    frame = read_image(args.image)
    result = cargo_state(frame)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()