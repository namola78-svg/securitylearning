import re
from datetime import date

def validate_booking(payload):
    # 파싱된 Python 객체를 받는 독립 학습 예제다.
    def reject(field, reason):
        return {"ok": False, "code": "INVALID_INPUT",
                "field": field, "reason": reason}

    if type(payload) is not dict:
        return reject("payload", "OBJECT_REQUIRED")
    required = {"start_date", "end_date", "seats"}
    if set(payload) != required:
        return reject("payload", "FIELDS")

    seats = payload["seats"]
    if type(seats) is not int:  # bool과 실수도 거부
        return reject("seats", "TYPE")
    if not 1 <= seats <= 5:
        return reject("seats", "RANGE")

    parsed = {}
    for field in ("start_date", "end_date"):
        value = payload[field]
        if type(value) is not str or len(value) != 10:
            return reject(field, "DATE_FORMAT")
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) is None:
            return reject(field, "DATE_FORMAT")
        try:
            parsed[field] = date.fromisoformat(value)
        except ValueError:
            return reject(field, "CALENDAR_DATE")

    if parsed["end_date"] <= parsed["start_date"]:
        return reject("end_date", "DATE_ORDER")

    return {"ok": True, "code": "ACCEPTED"}
