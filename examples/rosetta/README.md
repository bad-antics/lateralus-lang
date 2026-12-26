# Rosetta Code — Lateralus Implementations

Canonical programming tasks implemented in Lateralus. Each file is a
self-contained `.ltl` you can run with `lateralus run <file>`.

These are deliberate ports of tasks that appear on
[rosettacode.org](https://rosettacode.org) — useful both as a comparative
reference and as discoverability ("Rosetta Code in X" searches).

## Tasks

| Task                        | File                                        | Rosetta URL                                                  | Showcases                        |
|-----------------------------|---------------------------------------------|--------------------------------------------------------------|----------------------------------|
| FizzBuzz                    | [`fizzbuzz.ltl`](fizzbuzz.ltl)              | https://rosettacode.org/wiki/FizzBuzz                        | control flow                     |
| Luhn Checksum               | [`luhn.ltl`](luhn.ltl)                      | https://rosettacode.org/wiki/Luhn_test_of_credit_card_numbers | digit arithmetic, integer mod    |
| Levenshtein Distance        | [`levenshtein.ltl`](levenshtein.ltl)        | https://rosettacode.org/wiki/Levenshtein_distance            | 2-D dp, string distance          |
| Roman Numerals (to/from)    | [`roman.ltl`](roman.ltl)                    | https://rosettacode.org/wiki/Roman_numerals/Encode           | table-driven conversion          |
| Sieve of Eratosthenes       | [`sieve.ltl`](sieve.ltl)                    | https://rosettacode.org/wiki/Sieve_of_Eratosthenes           | list mutation, number theory     |
| Caesar Cipher               | [`caesar.ltl`](caesar.ltl)                  | https://rosettacode.org/wiki/Caesar_cipher                   | char arithmetic                  |
| 0/1 Knapsack                | [`knapsack.ltl`](knapsack.ltl)              | https://rosettacode.org/wiki/Knapsack_algorithm/0-1          | dynamic programming              |
| N-Queens                    | [`nqueens.ltl`](nqueens.ltl)                | https://rosettacode.org/wiki/N-Queens                        | recursion + backtracking         |
| Topological Sort            | [`topological_sort.ltl`](topological_sort.ltl) | https://rosettacode.org/wiki/Topological_sort              | graphs, Kahn's algorithm     |
| Huffman Coding              | [`huffman.ltl`](huffman.ltl)                | https://rosettacode.org/wiki/Huffman_coding                  | trees + greedy                   |
| JSON Mini Parser            | [`json_mini.ltl`](json_mini.ltl)            | https://rosettacode.org/wiki/JSON                            | recursive-descent parsing        |
| Binary Search               | [`binary_search.ltl`](binary_search.ltl)    | https://rosettacode.org/wiki/Binary_search                   | search, integer division         |
| Linear Search               | [`linear_search.ltl`](linear_search.ltl)    | https://rosettacode.org/wiki/Linear_search                   | search, linear scan              |
| ROT13 Cipher                | [`rot13.ltl`](rot13.ltl)                    | https://rosettacode.org/wiki/ROT-13                          | substitution cipher              |
| Atbash Cipher               | [`atbash.ltl`](atbash.ltl)                  | https://rosettacode.org/wiki/Atbash_cipher                   | substitution cipher              |
| URL Encode                  | [`url_encode.ltl`](url_encode.ltl)          | https://rosettacode.org/wiki/URL_encoding                    | percent-encoding, codecs         |
| FNV-1a Hash                 | [`fnv_hash.ltl`](fnv_hash.ltl)              | https://rosettacode.org/wiki/FNV_hash                        | hash function                    |
| HTML Escape                 | [`html_escape.ltl`](html_escape.ltl)        | https://rosettacode.org/wiki/HTML_entities                   | entity escaping                  |
| Palindrome                  | [`palindrome.ltl`](palindrome.ltl)          | https://rosettacode.org/wiki/Palindrome_detection            | string symmetry                  |
| Base32 Encode               | [`base32_encode.ltl`](base32_encode.ltl)    | https://rosettacode.org/wiki/Base32                          | codec                            |
| ROT47                       | [`rot47.ltl`](rot47.ltl)                    | https://rosettacode.org/wiki/ROT47                           | substitution cipher              |
| Hamming Distance            | [`hamming_distance.ltl`](hamming_distance.ltl) | https://rosettacode.org/wiki/Hamming_distance              | string distance                  |
| Longest Common Subsequence  | [`longest_common_subsequence.ltl`](longest_common_subsequence.ltl) | https://rosettacode.org/wiki/Longest_common_subsequence | DP |
| Run-Length Encode           | [`run_length_encode.ltl`](run_length_encode.ltl) | https://rosettacode.org/wiki/Run-length_encoding           | codec                            |
| Soundex                     | [`soundex.ltl`](soundex.ltl)                | https://rosettacode.org/wiki/Soundex                         | phonetic encoding                |
| Caesar Cipher Brute Force   | [`caesar_bruteforce.ltl`](caesar_bruteforce.ltl) | https://rosettacode.org/wiki/Caesar_cipher                 | search, brute force              |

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
