# Canary Rollout Controller (Task 4)

A rule that decides "stop" or "go on" while a new release gets a small share of traffic.
Kathavan Audio is a fictional company used for this training task.

## Run
    pip install matplotlib
    python run_all.py          # all tries, results.csv, R01 table, chart
    python -m unittest -v      # tests

## Files
- `REPORT.md`: the rule, its mistakes and what a person must decide
- `canary_rule.py`: the rule
- `test_canary_rule.py`: three tests
- `history/`: the 40 past releases

![Error share for R01 and R26](chart_R01_R26.png)
