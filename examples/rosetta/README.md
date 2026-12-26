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
|| Topological Sort            | [`topological_sort.ltl`](topological_sort.ltl) | graphs, Kahn's algorithm     |
|| Huffman Coding              | [`huffman.ltl`](huffman.ltl)                | trees + greedy                   |
|| JSON Mini Parser            | [`json_mini.ltl`](json_mini.ltl)            | recursive-descent parsing        |
|| Palindrome Detection        | [`palindrome.ltl`](palindrome.ltl)          | string comparison                |
|| Rot-13 Cipher               | [`rot13.ltl`](rot13.ltl)                    | char arithmetic                  |
|| Greatest Common Divisor     | [`gcd.ltl`](gcd.ltl)                        | Euclidean algorithm              |
|| Primality Test              | [`primality.ltl`](primality.ltl)            | trial division                   |
|| Binary Search               | [`binary_search.ltl`](binary_search.ltl)    | divide and conquer               |
|| Tower of Hanoi              | [`hanoi.ltl`](hanoi.ltl)                    | recursion                        |
|| Factorial                   | [`factorial.ltl`](factorial.ltl)            | iteration                        |
|| Bubble Sort                 | [`bubble_sort.ltl`](bubble_sort.ltl)        | sorting                          |
|| Insertion Sort              | [`insertion_sort.ltl`](insertion_sort.ltl)  | sorting                          |
|| Linear Search               | [`linear_search.ltl`](linear_search.ltl)    | search                           |
|| Sum of Digits               | [`sum_digits.ltl`](sum_digits.ltl)          | digit arithmetic                 |
|| Reverse a String            | [`reverse_string.ltl`](reverse_string.ltl)  | string manipulation              |
|| Leap Year                   | [`leap_year.ltl`](leap_year.ltl)            | conditional logic                |
|| Collatz Sequence            | [`collatz.ltl`](collatz.ltl)                | number theory                    |
|| Caesar Cipher Brute Force   | [`caesar_brute.ltl`](caesar_brute.ltl)      | all 26 shifts                    |
|| Sieve of Eratosthenes       | [`sieve_rosetta.ltl`](sieve_rosetta.ltl)    | prime generation                 |
|| Decimal to Hexadecimal      | [`decimal_to_hex.ltl`](decimal_to_hex.ltl)  | base conversion                  |
|| Hamming Distance            | [`hamming.ltl`](hamming.ltl)                | string comparison                |
|| Integer to Roman            | [`int_to_roman.ltl`](int_to_roman.ltl)      | table-driven conversion          |
|| Fibonacci Iterative         | [`fib_iter.ltl`](fib_iter.ltl)              | iteration                        |
|| Nth Prime                   | [`nth_prime.ltl`](nth_prime.ltl)            | prime generation                 |
|| Maximum Subarray Sum        | [`max_subarray.ltl`](max_subarray.ltl)      | Kadane's algorithm               |
|| String to Integer (atoi)    | [`atoi.ltl`](atoi.ltl)                      | string parsing                   |
|| Longest Common Prefix       | [`longest_common_prefix.ltl`](longest_common_prefix.ltl) | string prefix   |
||

## Verifying
Every file ends with `main()` that exercises the reference answer. No
external input required.

```sh
for f in examples/rosetta/*.ltl; do
  echo "== $f =="
  lateralus run "$f"
done
```

## Why Rosetta Code matters

Rosetta Code entries are a low-friction way for a language to show up
next to Python/Go/Rust/Haskell in side-by-side comparisons. They're also
small enough that a reviewer can read them in 30 seconds and form an
opinion.

If you want to port more tasks, see [`BOUNTIES.md`](../../BOUNTIES.md)
— "rosetta-20" is a $300 bounty for 20 additional canonical tasks.
