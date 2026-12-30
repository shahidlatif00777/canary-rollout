# Canary stop rule

## The rule
Once a minute, add up the requests since minute 1 (minute 0 is left out, because caches are still filling). Compare the new version with the old one over the same minutes. **Stop** if any check below is true.

| Check | New version has at least | New share is more than | and higher by more than |
|---|---|---|---|
| Server errors (5xx), all routes or one route | 100 requests, 5 errors | 4 x old | 1 point |
| Client errors (4xx), one route, unless announced | 200 requests, 10 errors | 3 x old | 5 points |
| Slower than 200 ms, one route | 200 requests, 30 slow | 1.5 x old | 10 points |

## Results on 40 past releases
| Try | Bad stopped (of 10) | Good stopped (of 30) |
|---|---|---|
| 1. 5xx only: 2x old, 200 requests | 8 | 17 |
| 2. plus at least 5 errors | 7 | 7 |
| 3. 3x, 100 requests, 5 errors, +1 point | 5 | 1 |
| 4. 2x, 500 requests, +1 point | 5 | 0 |
| 5. per route: 5xx, 4xx and slow | 9 | 3 |
| 6. as 5, with 5xx 4x and 4xx needing 200 requests | 9 | 1 |
| **7. as 6, ignoring minute 0 (chosen)** | **9** | **0** |

## Its mistakes
- **Missed: R08.** About 1 in 20 requests became very slow. The share slower than 200 ms rose by less than the 10-point limit.
- **9 and 0 is too optimistic.** I chose the checks and limits while looking at all 40 runs, so there is no untouched data to test them on. Expect worse on new releases.
- **Some limits are fragile.** Asking for a 2-point rise in 5xx errors instead of 1 catches only 7. Asking for no rise at all stops 4 good releases.
- **It can be blind.** With little traffic the minimum counts are reached late or never. A new version that receives or records no requests gets "go on".
- A real fault that only shows in minute 0 is not counted.

## What a person must still decide
- Which changes are expected, and announce them **before** the rollout.
- Whether a stop is caused by the release or by something else, such as a database failover.
- What to do when there is too little traffic to judge: wait, or go on.
- Problems these numbers cannot see: wrong content, lost data, or faults that start after the rollout ends.
- How many false stops are acceptable for each missed bad release.
- Whether to release again after a stop.
