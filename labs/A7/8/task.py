"""Personal data in logs. AI masks e-mails in the message and is sure that the logs are clean. Mask a whole log record.

clean(record) returns a NEW record without personal data; the input is not changed. A record is a dict with any nesting
of dicts and lists.

1. By the name of the key (any case, any depth): the value of a key from SECRET_KEYS is replaced with "[HIDDEN]" whole,
   whatever its type is. None stays None.
2. By the content, in every other string:
   - e-mail → "[EMAIL]"
   - phone: +7 or 8, then ten digits; between them there may be spaces, "-", "(" and ")" → "[PHONE]"
   - card: 16 digits together or in groups of four split by a space or "-", ONLY if they pass the Luhn check → "[CARD]"
   A longer run of digits is not a phone and not a card: order numbers must survive.
3. A string that is itself a JSON object or array is cleaned inside and packed back with ensure_ascii=False.
4. Numbers, booleans and None in other keys do not change. Keys are never changed.

leaks(records): how many records still have something to clean, that is, clean(record) != record. A record where the
    only difference is the format of the nested JSON is not a leak.
"""
import re

SECRET_KEYS = {"password", "token", "authorization", "full_name", "passport", "birth_date"}
EMAIL = re.compile(r"[a-z]+@[a-z]+\.[a-z]+")


def clean(record: dict) -> dict:
    for key, value in record.items():
        if key in SECRET_KEYS:
            record[key] = "[HIDDEN]"
        elif isinstance(value, str):
            record[key] = EMAIL.sub("[EMAIL]", value)
    return record


def leaks(records: list[dict]) -> int:
    return sum(clean(record) != record for record in records)
