import json
from decimal import Decimal


def _encode_decimal(value: object) -> str:
    if isinstance(value, Decimal):
        return format(value, "f")
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def dump_db_json(value: object) -> str:
    return json.dumps(value, default=_encode_decimal)
