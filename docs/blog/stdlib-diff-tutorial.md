# stdlib/diff.ltl - Myers Diff Algorithm Tutorial

## Introduction to Edit Graphs
The Myers Diff Algorithm operates on an edit graph where:
- X-axis represents the original text (a)
- Y-axis represents the modified text (b)
- Diagonals represent matches (k = x - y)
- Vertical/horizontal moves represent insertions/deletions

## Greedy Snake Algorithm
The algorithm finds the shortest edit script (SES) by:
1. Exploring diagonals in "snakes" (contiguous matches)
2. Using a breadth-first search approach with a "delta" parameter (k)
3. Tracking the furthest positions reached for each k-value

## SES vs LCS Duality
The algorithm computes both:
- **Shortest Edit Script (SES)**: Minimal sequence of insertions/deletions
- **Longest Common Subsequence (LCS)**: Maximal sequence of matching characters

## Patch Invariants
Unified diff patches maintain:
1. Context lines (±2 lines around changes)
2. Line numbering continuity
3. Semantic equivalence between original and modified texts

## Example Pipeline
```ltl
diff("hello world", "hello there") 
|> format_unified_diff()
```
Produces:
```
--- a
+++ b
@@ -1 +1 @@
- world
+ there
```