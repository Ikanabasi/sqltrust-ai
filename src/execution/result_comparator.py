import math
import json
import hashlib

from decimal import Decimal
from datetime import date, datetime, time


def normalize_value(value):

    if value is None:

        return ["null", None]

    if isinstance(value, bool):

        return ["boolean", value]

    if isinstance(
        value,
        (int, float, Decimal)
    ):

        if isinstance(value, float):

            if not math.isfinite(value):

                return ["number", str(value)]

        number = Decimal(str(value))

        if not number.is_finite():

            return ["number", str(number)]

        if number == 0:

            number = Decimal(0)

        return [
            "number",
            format(number.normalize(), "f")
        ]

    if isinstance(
        value,
        (date, datetime, time)
    ):

        return [
            type(value).__name__,
            value.isoformat()
        ]

    if isinstance(value, str):

        return ["text", value]

    if isinstance(value, bytes):

        return ["bytes", value.hex()]

    if isinstance(value, (list, tuple)):

        return [
            "array",
            [normalize_value(v) for v in value]
        ]

    return [
        type(value).__name__,
        str(value)
    ]


def normalize_result(rows, column_count):

    normalized_rows = []

    for row in rows:

        normalized_row = [
            normalize_value(value)
            for value in row
        ]

        serialized = json.dumps(
            normalized_row,
            ensure_ascii=False,
            separators=(",", ":")
        )

        normalized_rows.append(
            serialized
        )

    return {
        "column_count": column_count,

        "rows": sorted(
            normalized_rows
        )
    }


def result_fingerprint(rows, column_count):

    normalized = normalize_result(
        rows,
        column_count
    )

    serialized = json.dumps(
        normalized,
        ensure_ascii=False,
        sort_keys=True
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def results_match(result_a, result_b):

    if (
        result_a["status"] != "SUCCESS"
        or result_b["status"] != "SUCCESS"
    ):

        return False

    return normalize_result(
        result_a["rows"],
        len(result_a["columns"])
    ) == normalize_result(
        result_b["rows"],
        len(result_b["columns"])
    )