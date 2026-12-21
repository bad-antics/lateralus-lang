# Rosetta Code — Lateralus Implementations

Canonical programming tasks implemented in Lateralus. Each file is a
self-contained `.ltl` you can run with `lateralus run <file>`.

These are deliberate ports of tasks that appear on
[rosettacode.org](https://rosettacode.org) — useful both as a comparative
reference and as discoverability ("Rosetta Code in X" searches).

## Tasks

| Task                        | File                                        | Showcases                        |
|-----------------------------|---------------------------------------------|----------------------------------|
| FizzBuzz                    | [`fizzbuzz.ltl`](fizzbuzz.ltl)              | control flow                     |
| Luhn Checksum               | [`luhn.ltl`](luhn.ltl)                      | digit arithmetic, integer mod    |
| Levenshtein Distance        | [`levenshtein.ltl`](levenshtein.ltl)        | 2-D dp, string distance          |
| Roman Numerals (to/from)    | [`roman.ltl`](roman.ltl)                    | table-driven conversion          |
| Sieve of Eratosthenes       | [`sieve.ltl`](sieve.ltl)                    | list mutation, number theory     |
| Caesar Cipher               | [`caesar.ltl`](caesar.ltl)                  | char arithmetic                  |
| 0/1 Knapsack                | [`knapsack.ltl`](knapsack.ltl)              | dynamic programming              |
| N-Queens                    | [`nqueens.ltl`](nqueens.ltl)                | recursion + backtracking         |
| Topological Sort            | [`topological_sort.ltl`](topological_sort.ltl) | graphs, Kahn's algorithm     |
| Huffman Coding              | [`huffman.ltl`](huffman.ltl)                | trees + greedy                   |
| JSON Mini Parser            | [`json_mini.ltl`](json_mini.ltl)            | recursive-descent parsing        |
| SHA-256                     | [`sha256.ltl`](sha256.ltl)                  | hashing, NIST test vectors       |
| MD5                         | [`md5.ltl`](md5.ltl)                        | checksums, RFC 1321 vectors      |
| Base64 Encode / Decode      | [`base64.ltl`](base64.ltl)                  | RFC 4648, bit packing            |
| CRC-32                      | [`crc32.ltl`](crc32.ltl)                    | table-driven checksums           |
| Binary Search               | [`binary_search.ltl`](binary_search.ltl)    | divide and conquer               |
| Quicksort                   | [`quicksort.ltl`](quicksort.ltl)            | in-place partitioning            |
| Merge Sort                  | [`mergesort.ltl`](mergesort.ltl)            | divide and conquer, stable       |
| Longest Common Subsequence  | [`longest_common_subsequence.ltl`](longest_common_subsequence.ltl) | 2-D dp, traceback |
| Hamming Distance            | [`hamming_distance.ltl`](hamming_distance.ltl) | char / bit comparison         |
| Run-length Encoding         | [`run_length_encoding.ltl`](run_length_encoding.ltl) | compression, string parsing |
| Collatz Sequence            | [`collatz.ltl`](collatz.ltl)                | iterative sequences              |
| Coin Change (min coins)     | [`coin_change.ltl`](coin_change.ltl)        | bottom-up dp                     |
| Longest Increasing Subseq.  | [`longest_increasing_subsequence.ltl`](longest_increasing_subsequence.ltl) | dp + reconstruction |
| Knuth-Morris-Pratt          | [`knuth_morris_pratt.ltl`](knuth_morris_pratt.ltl) | linear string search    |
| Pascal's Triangle           | [`pascals_triangle.ltl`](pascals_triangle.ltl) | row generation, sum identity  |
| Ackermann Function          | [`ackermann.ltl`](ackermann.ltl)            | deep recursion                   |
| Ugly Numbers                | [`ugly_numbers.ltl`](ugly_numbers.ltl)      | three-pointer merge              |
| One-time Pad (XOR)          | [`one_time_pad.ltl`](one_time_pad.ltl)      | symmetric cipher, hex I/O        |
| Bin Packing (FFD)           | [`bin_packing.ltl`](bin_packing.ltl)        | greedy packing, insertion sort   |
| Dijkstra's Algorithm        | [`dijkstra.ltl`](dijkstra.ltl)              | shortest paths, greedy selection |
| A* Search                   | [`a_star.ltl`](a_star.ltl)                  | grid pathfinding, heuristics     |

## Verifying

Every file ends with `main()` that exercises the reference answer. No
external input required.

```sh
for f in examples/rosetta/*.ltl; do
  echo "== $f =="
  lateralus run "$f"
done
```

All 32 files were verified against a fresh checkout of the interpreter
(`bin/ltlc run`) — every one exits 0 and prints its expected values.

## Why Rosetta Code matters

Rosetta Code entries are a low-friction way for a language to show up
next to Python/Go/Rust/Haskell in side-by-side comparisons. They're also
small enough that a reviewer can read them in 30 seconds and form an
opinion.

If you want to port more tasks, see [`BOUNTIES.md`](../../BOUNTIES.md)
— "rosetta-20" is a $150 bounty for 20 additional canonical tasks.