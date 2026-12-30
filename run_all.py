"""Steps 2 to 7: python run_all.py  (charts need matplotlib)."""
import csv
import copy
from data import load, read, running_totals
from canary_rule import error_rule, full_rule, FINAL, WARMUP_MINUTES

runs = load()
outcome = {r["run_id"]: r["outcome"] for r in read("outcomes.csv")}
expected = {r["run_id"]: [x.strip() for x in r["expected_changes"].split(";") if x.strip()]
            for r in read("canary_runs.csv")}

def totals(group, key):
    return sum(r["requests"] for r in group.values()), sum(r[key] for r in group.values())

def share(group):
    n, bad = totals(group, "5xx")
    return bad / n if n else float("nan")

def replay(decide, skip=0):
    """run -> (first minute with 'stop', reason). Runs never stopped are left out."""
    stopped = {}
    for run_id, minutes in runs.items():
        for minute, old, new in running_totals(minutes, skip):
            decision, why = decide(run_id, old, new)
            if decision == "stop":
                stopped[run_id] = (minute, why)
                break
    return stopped

def simple(**limits):
    return lambda i, o, n: (error_rule(totals(o, "5xx"), totals(n, "5xx"), **limits), "5xx on all routes")

def full(limits):
    return lambda i, o, n: full_rule(o, n, expected[i], limits)

before = copy.deepcopy(FINAL)           # limits of try 5
before["5xx"]["factor"] = 3.0
before["4xx"]["min_requests"] = 100

TRIES = [
    ("1 example rule: 2x, 200 requests", simple(factor=2, min_requests=200), 0),
    ("2 same, and at least 5 errors", simple(factor=2, min_requests=200, min_bad=5), 0),
    ("3 3x, 100 req, 5 errors, +1 point", simple(factor=3, min_requests=100, min_bad=5, min_gap=.01), 0),
    ("4 2x, 500 requests, +1 point", simple(factor=2, min_requests=500, min_gap=.01), 0),
    ("5 per route: 5xx, 4xx, slow", full(before), 0),
    ("6 as 5, 5xx 4x, 4xx needs 200", full(FINAL), 0),
    ("7 as 6, ignore minute 0 (chosen)", full(FINAL), WARMUP_MINUTES),
]

if __name__ == "__main__":
    bad = sum(v == "bad" for v in outcome.values())
    print(f"{'try':<36}bad stopped   good stopped")
    for name, decide, skip in TRIES:
        s = replay(decide, skip)
        c = sum(outcome[i] == "bad" for i in s)
        print(f"{name:<36}{c:>2} / {bad:<8}{len(s) - c:>2} / {len(outcome) - bad}")

    final = replay(full(FINAL), WARMUP_MINUTES)
    with open("results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run_id", "outcome", "decision", "minute", "reason"])
        for i in sorted(runs):
            minute, why = final.get(i, ("", ""))
            w.writerow([i, outcome[i], "stop" if i in final else "go on", minute, why])
    print("\nFinal rule:", {i: final[i] for i in sorted(final)})

    with open("r01_error_share.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["minute", "old_requests", "old_5xx", "old_share", "new_requests", "new_5xx", "new_share"])
        for m, g in sorted(runs["R01"].items()):
            o, n = totals(g["baseline"], "5xx"), totals(g["canary"], "5xx")
            w.writerow([m, *o, round(o[1] / o[0], 4), *n, round(n[1] / n[0], 4)])

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharey=True)
    for ax, run_id, title in zip(axes, ["R01", "R26"], ["R01 (good)", "R26 (bad: memory leak)"]):
        minutes = sorted(runs[run_id])
        for group, label in [("baseline", "old version"), ("canary", "new version")]:
            ax.plot(minutes, [100 * share(runs[run_id][m][group]) for m in minutes], marker="o", label=label)
        ax.set_title(title)
        ax.set_ylabel("5xx errors (% of requests)")
        ax.set_xlabel("minute")
        ax.set_xlim(-0.5, 14.5)
        ax.grid(alpha=.3)
        ax.legend()
    fig.tight_layout()
    fig.savefig("chart_R01_R26.png", dpi=130)
