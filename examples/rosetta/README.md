# Rosetta Code — Lateralus Implementations

Canonical programming tasks implemented in Lateralus. Each file is a
self-contained `.ltl` you can run with `lateralus run <file>`.

These are deliberate ports of tasks that appear on
[rosettacode.org](https://rosettacode.org) — useful both as a comparative
reference and as discoverability ("Rosetta Code in X" searches).

## Tasks

| Task                        | File                                        | Rosetta Code |
|-----------------------------|---------------------------------------------|--------------|
| FizzBuzz                    | [`fizzbuzz.ltl`](fizzbuzz.ltl)              | [FizzBuzz](https://rosettacode.org/wiki/FizzBuzz) |
| Luhn Checksum               | [`luhn.ltl`](luhn.ltl)                      | [Luhn test of credit card numbers](https://rosettacode.org/wiki/Luhn_test_of_credit_card_numbers) |
| Levenshtein Distance        | [`levenshtein.ltl`](levenshtein.ltl)        | [Levenshtein distance](https://rosettacode.org/wiki/Levenshtein_distance) |
| Roman Numerals (to/from)    | [`roman.ltl`](roman.ltl)                    | [Roman numerals/Encode](https://rosettacode.org/wiki/Roman_numerals/Encode) |
| Sieve of Eratosthenes       | [`sieve.ltl`](sieve.ltl)                    | [Sieve of Eratosthenes](https://rosettacode.org/wiki/Sieve_of_Eratosthenes) |
| Caesar Cipher               | [`caesar.ltl`](caesar.ltl)                  | [Caesar cipher](https://rosettacode.org/wiki/Caesar_cipher) |
| 0/1 Knapsack                | [`knapsack.ltl`](knapsack.ltl)              | [Knapsack problem/0-1](https://rosettacode.org/wiki/Knapsack_problem/0-1) |
| N-Queens                    | [`nqueens.ltl`](nqueens.ltl)                | [N-queens problem](https://rosettacode.org/wiki/N-queens_problem) |
| Topological Sort            | [`topological_sort.ltl`](topological_sort.ltl) | [Topological sort](https://rosettacode.org/wiki/Topological_sort) |
| Huffman Coding              | [`huffman.ltl`](huffman.ltl)                | [Huffman coding](https://rosettacode.org/wiki/Huffman_coding) |
| JSON Mini Parser            | [`json_mini.ltl`](json_mini.ltl)            | [JSON](https://rosettacode.org/wiki/JSON) |
| Fibonacci Sequence          | [`fibonacci_sequence.ltl`](fibonacci_sequence.ltl) | [Fibonacci sequence](https://rosettacode.org/wiki/Fibonacci_sequence) |
| Factorial                   | [`factorial.ltl`](factorial.ltl)            | [Factorial](https://rosettacode.org/wiki/Factorial) |
| Greatest Common Divisor     | [`greatest_common_divisor.ltl`](greatest_common_divisor.ltl) | [Greatest common divisor](https://rosettacode.org/wiki/Greatest_common_divisor) |
| Least Common Multiple       | [`least_common_multiple.ltl`](least_common_multiple.ltl) | [Least common multiple](https://rosettacode.org/wiki/Least_common_multiple) |
| Binary Search               | [`binary_search.ltl`](binary_search.ltl)    | [Binary search](https://rosettacode.org/wiki/Binary_search) |
| Bubble Sort                 | [`bubble_sort.ltl`](bubble_sort.ltl)        | [Bubble sort](https://rosettacode.org/wiki/Sorting_algorithms/Bubble_sort) |
| Quicksort                   | [`quicksort.ltl`](quicksort.ltl)            | [Quicksort](https://rosettacode.org/wiki/Sorting_algorithms/Quicksort) |
| Towers of Hanoi             | [`towers_of_hanoi.ltl`](towers_of_hanoi.ltl) | [Towers of Hanoi](https://rosettacode.org/wiki/Towers_of_Hanoi) |
| Vigenère Cipher             | [`vigenere_cipher.ltl`](vigenere_cipher.ltl) | [Vigenère cipher](https://rosettacode.org/wiki/Vigen%C3%A8re_cipher) |
| Run-length Encoding         | [`run_length_encoding.ltl`](run_length_encoding.ltl) | [Run-length encoding](https://rosettacode.org/wiki/Run-length_encoding) |
| Palindrome Detection        | [`palindrome_detection.ltl`](palindrome_detection.ltl) | [Palindrome detection](https://rosettacode.org/wiki/Palindrome_detection) |
| Reverse a String            | [`reverse_a_string.ltl`](reverse_a_string.ltl) | [Reverse a string](https://rosettacode.org/wiki/Reverse_a_string) |
| Count Substring Occurrences | [`count_occurrences_of_a_substring.ltl`](count_occurrences_of_a_substring.ltl) | [Count occurrences of a substring](https://rosettacode.org/wiki/Count_occurrences_of_a_substring) |
| Longest Common Subsequence  | [`longest_common_subsequence.ltl`](longest_common_subsequence.ltl) | [Longest common subsequence](https://rosettacode.org/wiki/Longest_common_subsequence) |
| Hailstone Sequence          | [`hailstone_sequence.ltl`](hailstone_sequence.ltl) | [Hailstone sequence](https://rosettacode.org/wiki/Hailstone_sequence) |
| Happy Numbers               | [`happy_numbers.ltl`](happy_numbers.ltl)    | [Happy numbers](https://rosettacode.org/wiki/Happy_numbers) |
| Perfect Numbers             | [`perfect_numbers.ltl`](perfect_numbers.ltl) | [Perfect numbers](https://rosettacode.org/wiki/Perfect_numbers) |
| Kaprekar Numbers            | [`kaprekar_numbers.ltl`](kaprekar_numbers.ltl) | [Kaprekar numbers](https://rosettacode.org/wiki/Kaprekar_numbers) |
| Narcissistic Numbers        | [`narcissistic_numbers.ltl`](narcissistic_numbers.ltl) | [Narcissistic decimal number](https://rosettacode.org/wiki/Narcissistic_decimal_number) |
| Arithmetic Mean             | [`arithmetic_mean.ltl`](arithmetic_mean.ltl) | [Arithmetic mean](https://rosettacode.org/wiki/Averages/Arithmetic_mean) |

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

Rosetta Code entries are a low-friction way for a language to show up in
"how do I do X in language Y" searches and side-by-side comparisons with
other implementations of the same task.
