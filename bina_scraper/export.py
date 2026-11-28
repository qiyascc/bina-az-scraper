from __future__ import annotations

import csv
import io
import json
from typing import Any, Iterable, TextIO

FORMATS = ("json", "jsonl", "csv")


def as_dict(obj: Any) -> Any:
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    return obj


def flatten(row: dict) -> dict:
    out = {}
    for key, value in row.items():
        if isinstance(value, list):
            if value and isinstance(value[0], dict):
                out[key] = " | ".join(v.get("name", "") for v in value)
            else:
                out[key] = " | ".join(str(v) for v in value)
        elif isinstance(value, dict):
            out[key] = json.dumps(value, ensure_ascii=False)
        else:
            out[key] = value
    return out


class Writer:
    def __init__(self, stream: TextIO, fmt: str = "json", pretty: bool = True):
        if fmt not in FORMATS:
            raise ValueError(f"format must be one of {', '.join(FORMATS)}")
        self.stream = stream
        self.fmt = fmt
        self.pretty = pretty
        self.rows: list[dict] = []
        self._csv = None

    def write(self, obj: Any) -> None:
        row = as_dict(obj)
        if self.fmt == "json":
            self.rows.append(row)
        elif self.fmt == "jsonl":
            self.stream.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
            self.stream.flush()
        else:
            flat = flatten(row) if isinstance(row, dict) else {"value": row}
            if self._csv is None:
                self._csv = csv.DictWriter(self.stream, fieldnames=list(flat.keys()), extrasaction="ignore")
                self._csv.writeheader()
            self._csv.writerow(flat)
            self.stream.flush()

    def write_all(self, items: Iterable[Any]) -> int:
        n = 0
        for item in items:
            self.write(item)
            n += 1
        return n

    def close(self, single: bool = False) -> None:
        if self.fmt == "json":
            if single and not self.rows:
                return
            data: Any = self.rows[0] if single and len(self.rows) == 1 else self.rows
            json.dump(data, self.stream, ensure_ascii=False, indent=2 if self.pretty else None, default=str)
            self.stream.write("\n")
            self.stream.flush()


def dumps(items: Iterable[Any], fmt: str = "json") -> str:
    buf = io.StringIO()
    w = Writer(buf, fmt)
    w.write_all(items)
    w.close()
    return buf.getvalue()
