import csv
from pathlib import Path
H = Path(__file__).parent / "history"
SLOW = ["b400", "b800", "b1600", "binf"]   # slower than 200 ms

def read(name):
    with open(H / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def load():
    """run -> minute -> group -> route -> counts. Drops exact duplicate rows and
    the trailing slash that some route names have."""
    runs, seen = {}, set()
    for row in read("canary_metrics.csv"):
        key = tuple(row.values())
        if key in seen:
            continue
        seen.add(key)
        slot = runs.setdefault(row["run_id"], {}).setdefault(int(row["minute"]), {"baseline": {}, "canary": {}})
        c = slot[row["group"]].setdefault(row["route"].rstrip("/"), dict.fromkeys(["requests", "5xx", "4xx", "slow"], 0))
        c["requests"] += int(row["requests"])
        c["5xx"] += int(row["errors_5xx"])
        c["4xx"] += int(row["errors_4xx"])
        c["slow"] += sum(int(row[b]) for b in SLOW)
    return runs

def running_totals(minutes, skip=0):
    """Yield (minute, old, new) with totals since minute number `skip`."""
    acc = {"baseline": {}, "canary": {}}
    for minute in sorted(m for m in minutes if m >= skip):
        for group, routes in minutes[minute].items():
            for route, counts in routes.items():
                t = acc[group].setdefault(route, dict.fromkeys(counts, 0))
                for k, v in counts.items():
                    t[k] += v
        yield minute, acc["baseline"], acc["canary"]
