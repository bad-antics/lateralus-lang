# Rosetta Code — Lateralus Implementations

Canonical programming tasks implemented in Lateralus. Each file is a
self-contained `.ltl` you can run with `lateralus run <file>`.

These are deliberate ports of tasks that appear on
[rosettacode.org](https://rosettacode.org) — useful both as a comparative
reference and as discoverability ("Rosetta Code in X" searches).

## Tasks

| Task                              | File                                                | Rosetta URL                                                    | Showcases                         |
|-----------------------------------|-----------------------------------------------------|----------------------------------------------------------------|-----------------------------------|
| FizzBuzz                          | [`fizzbuzz.ltl`](fizzbuzz.ltl)                      | <https://rosettacode.org/wiki/FizzBuzz>                        | control flow                      |
| Luhn Checksum                     | [`luhn.ltl`](luhn.ltl)                              | <https://rosettacode.org/wiki/Luhn_test_of_credit_card_numbers> | digit arithmetic, integer mod     |
| Levenshtein Distance              | [`levenshtein.ltl`](levenshtein.ltl)                | <https://rosettacode.org/wiki/Levenshtein_distance>            | 2-D dp, string distance           |
| Roman Numerals (to/from)          | [`roman.ltl`](roman.ltl)                            | <https://rosettacode.org/wiki/Roman_numerals>                  | table-driven conversion           |
| Sieve of Eratosthenes             | [`sieve.ltl`](sieve.ltl)                            | <https://rosettacode.org/wiki/Sieve_of_Eratosthenes>           | list mutation, number theory      |
| Caesar Cipher                     | [`caesar.ltl`](caesar.ltl)                          | <https://rosettacode.org/wiki/Caesar_cipher>                   | char arithmetic                   |
| 0/1 Knapsack                      | [`knapsack.ltl`](knapsack.ltl)                      | <https://rosettacode.org/wiki/Knapsack_problem/0-1>            | dynamic programming               |
| N-Queens                          | [`nqueens.ltl`](nqueens.ltl)                        | <https://rosettacode.org/wiki/N-queens_problem>                | recursion + backtracking          |
| Topological Sort                  | [`topological_sort.ltl`](topological_sort.ltl)      | <https://rosettacode.org/wiki/Topological_sort>                | graphs, Kahn's algorithm          |
| Huffman Coding                    | [`huffman.ltl`](huffman.ltl)                        | <https://rosettacode.org/wiki/Huffman_coding>                  | trees + greedy                    |
| JSON Mini Parser                  | [`json_mini.ltl`](json_mini.ltl)                    | <https://rosettacode.org/wiki/JSON>                            | recursive-descent parsing         |
| Base64                            | [`base64.ltl`](base64.ltl)                          | <https://rosettacode.org/wiki/Base64>                          | binary-to-text encoding           |
| ROT13                             | [`rot13.ltl`](rot13.ltl)                            | <https://rosettacode.org/wiki/ROT13>                           | char arithmetic                   |
| Run-Length Encoding               | [`run_length_encoding.ltl`](run_length_encoding.ltl)| <https://rosettacode.org/wiki/Run-length_encoding>             | simple compression                |
| URL Encoding                      | [`url_encoding.ltl`](url_encoding.ltl)              | <https://rosettacode.org/wiki/URL_encoding>                    | percent encoding / decoding       |
| LZW Compression                   | [`lzw_compression.ltl`](lzw_compression.ltl)        | <https://rosettacode.org/wiki/LZW_compression>                 | dictionary compression            |
| CRC-32                            | [`crc32.ltl`](crc32.ltl)                            | <https://rosettacode.org/wiki/CRC-32>                          | bitwise checksums, tables         |
| Adler-32                          | [`adler32.ltl`](adler32.ltl)                        | <https://rosettacode.org/wiki/Adler-32>                        | modular checksum                  |
| FNV Hash                          | [`fnv_hash.ltl`](fnv_hash.ltl)                      | <https://rosettacode.org/wiki/FNV_hash>                        | 32/64-bit hashing                 |
| MD5                               | [`md5.ltl`](md5.ltl)                                | <https://rosettacode.org/wiki/MD5>                             | cryptographic digest vectors      |
| SHA-256                           | [`sha256.ltl`](sha256.ltl)                          | <https://rosettacode.org/wiki/SHA-256>                         | cryptographic digest vectors      |
| Hex Dump                          | [`hex_dump.ltl`](hex_dump.ltl)                      | <https://rosettacode.org/wiki/Hex_dump>                        | byte formatting                   |
| CSV Parsing                       | [`csv_parse.ltl`](csv_parse.ltl)                    | <https://rosettacode.org/wiki/CSV_data_manipulation>           | state-machine parsing, quoting    |
| Binary Search                     | [`binary_search.ltl`](binary_search.ltl)            | <https://rosettacode.org/wiki/Binary_search>                   | divide-and-conquer search         |
| Knuth-Morris-Pratt                | [`kmp_search.ltl`](kmp_search.ltl)                  | <https://rosettacode.org/wiki/Knuth-Morris-Pratt_algorithm>    | prefix-function string search     |
| Breadth-First Search              | [`bfs.ltl`](bfs.ltl)                                | <https://rosettacode.org/wiki/Breadth-first_search>            | queues, graph traversal           |
| Dijkstra's Algorithm              | [`dijkstra.ltl`](dijkstra.ltl)                      | <https://rosettacode.org/wiki/Dijkstra%27s_algorithm>          | greedy shortest paths             |
| Quicksort                         | [`quicksort.ltl`](quicksort.ltl)                    | <https://rosettacode.org/wiki/Sorting_algorithms/Quicksort>    | in-place partitioning             |
| Merge Sort                        | [`merge_sort.ltl`](merge_sort.ltl)                  | <https://rosettacode.org/wiki/Sorting_algorithms/Merge_sort>   | stable recursive sorting          |
| Towers of Hanoi                   | [`towers_of_hanoi.ltl`](towers_of_hanoi.ltl)        | <https://rosettacode.org/wiki/Towers_of_Hanoi>                 | recursion                         |
| Palindrome Detection              | [`palindrome.ltl`](palindrome.ltl)                  | <https://rosettacode.org/wiki/Palindrome_detection>            | normalization, two-pointer scan   |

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
