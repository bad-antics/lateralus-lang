# Kaprekar Routine Census

Port of a ~38-line idiomatic Python reference to Lateralus.

## Description

For every 4-digit start (0000–9999), counts steps to reach 6174 (Kaprekar's constant), excluding repdigits (numbers like 1111, 2222, etc. that never converge).

## Pinned Output

```
Converged: 9990
Max steps: 7
Histogram: 1/383/576/2400/1272/1518/1656/2184
```

## Verification

```bash
lateralus c kaprekar.ltl
./kaprekar > output.txt
diff output.txt expected_output.txt
```

## Disclosure

Prepared with AI assistance (Muse). All code and output verified locally before submission.

## Algorithm

1. For each number 0–9999:
   - Skip if it's a repdigit (all digits same)
   - Sort digits descending, sort digits ascending
   - Subtract: desc - asc
   - Repeat until reaching 6174
   - Count iterations

2. Build histogram of step counts

## Disclosure

Prepared with AI assistance (Muse). All code and output verified locally before submission.
