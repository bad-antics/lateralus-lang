# Quota drift summary

This example ports a small Python program that summarizes namespace resource-quota usage. Each snapshot row has a namespace and CPU and memory hard/used values. Rows for the same namespace are aggregated before computing percentages.

## Usage

Run the reference implementation with `py -3 examples/quota_drift_reference.py`. Run the Lateralus port with `lateralus run examples/quota_drift.ltl`.

The output is deterministic and has one line per namespace:

`namespace|cpu=percent|memory=percent|status`

`status` is `ok` below 80 percent, `near` from 80 through 100 percent, and `over` above 100 percent. A zero quota is treated as zero usage so an incomplete snapshot does not create an infinite percentage.

## Pinned cases

`tests/quota_drift_tutorial.ltl` covers duplicate namespace rows, missing or zero quotas, the near threshold, over-capacity usage, and deterministic namespace ordering. The expected lines are compared exactly, which makes a changed rounding or status boundary visible.

## Reproduction

```text
py -3 examples/quota_drift_reference.py
lateralus run examples/quota_drift.ltl
lateralus test tests/quota_drift_tutorial.ltl
```
