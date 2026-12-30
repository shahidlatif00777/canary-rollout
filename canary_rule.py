"""Canary stop rules. Standard library only.

All counts are totals from minute 0 up to the current minute, for the SAME minutes
in the old and the new version.
"""

def worse(old_requests, old_bad, new_requests, new_bad,
          factor=2.0, min_requests=200, min_gap=0.0, min_bad=1):
    """True if the new version has clearly more bad requests than the old one.

    All of these must hold:
      new version has at least min_requests requests and min_bad bad ones,
      its bad share is MORE than factor times the old share,
      and MORE than the old share + min_gap (0.01 = one percentage point).
    """
    if old_requests == 0 or new_requests < max(min_requests, 1) or new_bad < min_bad:
        return False
    old_share, new_share = old_bad / old_requests, new_bad / new_requests
    return new_share > factor * old_share and new_share - old_share > min_gap


def error_rule(old, new, **limits):
    """Simple rule (steps 4 to 7). old and new are (requests, errors_5xx)."""
    return "stop" if worse(*old, *new, **limits) else "go on"


# Final rule: which limits each check uses.
FINAL = {
    "5xx":  dict(factor=4.0, min_requests=100, min_gap=0.01,  min_bad=5),
    "4xx":  dict(factor=3.0, min_requests=200, min_gap=0.05,  min_bad=10),
    "slow": dict(factor=1.5, min_requests=200, min_gap=0.10,  min_bad=30),
}


WARMUP_MINUTES = 1   # leave minute 0 out of the totals: caches are still filling


def full_rule(old, new, expected=(), limits=FINAL):
    """old and new map route -> {"requests": n, "5xx": n, "4xx": n, "slow": n}.
    "slow" means slower than 200 ms. expected holds changes announced in advance,
    for example "4xx:/v1/upload". Returns (decision, reason).
    """
    def total(group, key):
        return sum(r[key] for r in group.values())

    for kind, cfg in limits.items():
        # "all routes together" is checked for 5xx only
        if kind == "5xx" and worse(total(old, "requests"), total(old, kind),
                                   total(new, "requests"), total(new, kind), **cfg):
            return "stop", "5xx on all routes"
        for route in sorted(new):
            if route not in old or f"{kind}:{route}" in expected:
                continue
            if worse(old[route]["requests"], old[route][kind],
                     new[route]["requests"], new[route][kind], **cfg):
                return "stop", f"{kind} on {route}"
    return "go on", ""
