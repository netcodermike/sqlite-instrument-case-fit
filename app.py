"""Compare synthetic instrument and case dimensions with SQLite."""
import json
from pathlib import Path
import sqlite3
import sys

QUERY = Path(__file__).with_name("case_fit.sql")


def whole(value, label, minimum=1):
    if type(value) is not int or not minimum <= value <= 10000:
        raise ValueError(f"{label} must be an integer from {minimum} to 10000.")
    return value


def identifier(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("IDs must be nonblank strings.")
    return value.strip()


def dimensions(entry):
    return tuple(whole(entry[key], key) for key in ("lengthMm", "widthMm", "heightMm"))


def compare(data):
    if not isinstance(data["instruments"], list) or not isinstance(data["cases"], list):
        raise ValueError("Use arrays for instruments and cases.")
    instruments = []
    for entry in data["instruments"]:
        if type(entry["canQuarterTurn"]) is not bool:
            raise ValueError("canQuarterTurn must be true or false.")
        instruments.append((identifier(entry["id"]), *dimensions(entry),
                            whole(entry["paddingMm"], "paddingMm", 0), int(entry["canQuarterTurn"])))
    cases = [(identifier(entry["id"]), *dimensions(entry)) for entry in data["cases"]]
    with sqlite3.connect(":memory:") as database:
        database.executescript("""
            CREATE TABLE instruments (
                instrument TEXT PRIMARY KEY, length_mm INTEGER NOT NULL, width_mm INTEGER NOT NULL,
                height_mm INTEGER NOT NULL, padding INTEGER NOT NULL, can_turn INTEGER NOT NULL
            );
            CREATE TABLE cases (
                case_id TEXT PRIMARY KEY, length_mm INTEGER NOT NULL, width_mm INTEGER NOT NULL, height_mm INTEGER NOT NULL
            );
        """)
        database.executemany("INSERT INTO instruments VALUES (?, ?, ?, ?, ?, ?)", instruments)
        database.executemany("INSERT INTO cases VALUES (?, ?, ?, ?)", cases)
        rows = database.execute(QUERY.read_text(encoding="utf-8")).fetchall()
    matches = {instrument[0]: [] for instrument in instruments}
    for name, case, turned, along, across, vertical, volume in rows:
        matches[name].append(dict(case=case, quarterTurn=bool(turned), clearanceMm=[along, across, vertical],
                                  volumeMm3=volume))
    return {"instruments": [{"id": name, "fits": matches[name]} for name in sorted(matches)]}


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("Usage: python app.py input.json")
        print(json.dumps(compare(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))))
    except (OSError, TypeError, ValueError, KeyError, sqlite3.Error) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
