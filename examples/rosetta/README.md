# Rosetta Code — Lateralus Implementations

Canonical programming tasks implemented in Lateralus. Each file is a
self-contained `.ltl` you can run with `lateralus run <file>`.

These are deliberate ports of tasks that appear on
[rosettacode.org](https://rosettacode.org) — useful both as a comparative
reference and as discoverability ("Rosetta Code in X" searches).

## Tasks (36 total)

### Search Algorithms
| Task                        | File                                        | Rosetta URL | Showcases                        |
|-----------------------------|---------------------------------------------|-------------|----------------------------------|
| Binary Search               | [`binary_search.ltl`](binary_search.ltl)    | [Link](https://rosettacode.org/wiki/Binary_search) | search, divide-and-conquer |
| Linear Search               | [`linear_search.ltl`](linear_search.ltl)    | [Link](https://rosettacode.org/wiki/Linear_search) | sequential search |
| Quickselect                 | [`quickselect.ltl`](quickselect.ltl)        | [Link](https://rosettacode.org/wiki/Quickselect) | selection algorithm |
| Dijkstra's Algorithm        | [`dijkstra.ltl`](dijkstra.ltl)              | [Link](https://rosettacode.org/wiki/Dijkstra's_algorithm) | graph search, shortest path |
| A* Search                   | [`a_star.ltl`](a_star.ltl)                  | [Link](https://rosettacode.org/wiki/A*_search_algorithm) | heuristic search, pathfinding |

### Sorting Algorithms
| Task                        | File                                        | Rosetta URL | Showcases                        |
|-----------------------------|---------------------------------------------|-------------|----------------------------------|
| Bubble Sort                 | [`bubble_sort.ltl`](bubble_sort.ltl)        | [Link](https://rosettacode.org/wiki/Sorting_algorithms/Bubble_sort) | simple comparison sort |
| Insertion Sort              | [`insertion_sort.ltl`](insertion_sort.ltl)  | [Link](https://rosettacode.org/wiki/Sorting_algorithms/Insertion_sort) | incremental sorting |
| Selection Sort              | [`selection_sort.ltl`](selection_sort.ltl)  | [Link](https://rosettacode.org/wiki/Sorting_algorithms/Selection_sort) | minimum finding |
| Merge Sort                  | [`merge_sort.ltl`](merge_sort.ltl)          | [Link](https://rosettacode.org/wiki/Sorting_algorithms/Merge_sort) | divide-and-conquer |
| Heap Sort                   | [`heap_sort.ltl`](heap_sort.ltl)            | [Link](https://rosettacode.org/wiki/Sorting_algorithms/Heapsort) | heap data structure |

### Hashes & Codecs
| Task                        | File                                        | Rosetta URL | Showcases                        |
|-----------------------------|---------------------------------------------|-------------|----------------------------------|
| Base64 Encoding             | [`base64.ltl`](base64.ltl)                  | [Link](https://rosettacode.org/wiki/Base64_encoding) | binary-to-text encoding |
| URL Encoding                | [`url_encoding.ltl`](url_encoding.ltl)      | [Link](https://rosettacode.org/wiki/URL_encoding) | percent-encoding |
| ROT13                       | [`rot13.ltl`](rot13.ltl)                    | [Link](https://rosettacode.org/wiki/ROT13) | symmetric cipher |
| CRC32                       | [`crc32.ltl`](crc32.ltl)                    | [Link](https://rosettacode.org/wiki/CRC-32) | checksum algorithm |
| MD5 Hash                    | [`md5.ltl`](md5.ltl)                        | [Link](https://rosettacode.org/wiki/MD5) | cryptographic hash |
| SHA-256 Hash                | [`sha256.ltl`](sha256.ltl)                  | [Link](https://rosettacode.org/wiki/SHA-256) | cryptographic hash |
| Run-Length Encoding         | [`run_length_encoding.ltl`](run_length_encoding.ltl) | [Link](https://rosettacode.org/wiki/Run-length_encoding) | compression |

### Formats & Parsers
| Task                        | File                                        | Rosetta URL | Showcases                        |
|-----------------------------|---------------------------------------------|-------------|----------------------------------|
| CSV Parser                  | [`csv_parser.ltl`](csv_parser.ltl)          | [Link](https://rosettacode.org/wiki/CSV_data_manipulation) | data format parsing |
| INI Parser                  | [`ini_parser.ltl`](ini_parser.ltl)          | [Link](https://rosettacode.org/wiki/INI_file) | configuration parsing |
| JSON Mini Parser            | [`json_mini.ltl`](json_mini.ltl)            | [Link](https://rosettacode.org/wiki/JSON) | recursive-descent parsing |

### Classic Algorithms
| Task                        | File                                        | Rosetta URL | Showcases                        |
|-----------------------------|---------------------------------------------|-------------|----------------------------------|
| FizzBuzz                    | [`fizzbuzz.ltl`](fizzbuzz.ltl)              | [Link](https://rosettacode.org/wiki/FizzBuzz) | control flow |
| Fibonacci Sequence          | [`fibonacci.ltl`](fibonacci.ltl)            | [Link](https://rosettacode.org/wiki/Fibonacci_sequence) | recursion, sequences |
| Greatest Common Divisor     | [`gcd.ltl`](gcd.ltl)                        | [Link](https://rosettacode.org/wiki/Greatest_common_divisor) | number theory, Euclidean algorithm |
| Prime Factorization         | [`prime_factors.ltl`](prime_factors.ltl)    | [Link](https://rosettacode.org/wiki/Prime_factorization) | number theory |
| Collatz Conjecture          | [`collatz.ltl`](collatz.ltl)                | [Link](https://rosettacode.org/wiki/Hailstone_sequence) | sequences, iteration |
| Tower of Hanoi              | [`hanoi.ltl`](hanoi.ltl)                    | [Link](https://rosettacode.org/wiki/Towers_of_Hanoi) | recursion |
| Palindrome Detection        | [`palindrome.ltl`](palindrome.ltl)          | [Link](https://rosettacode.org/wiki/Palindrome_detection) | string manipulation |
| Luhn Checksum               | [`luhn.ltl`](luhn.ltl)                      | [Link](https://rosettacode.org/wiki/Luhn_test_of_credit_card_numbers) | digit arithmetic, integer mod |
| Levenshtein Distance        | [`levenshtein.ltl`](levenshtein.ltl)        | [Link](https://rosettacode.org/wiki/Levenshtein_distance) | 2-D dp, string distance |
| Roman Numerals (to/from)    | [`roman.ltl`](roman.ltl)                    | [Link](https://rosettacode.org/wiki/Roman_numerals/Decode) | table-driven conversion |
| Sieve of Eratosthenes       | [`sieve.ltl`](sieve.ltl)                    | [Link](https://rosettacode.org/wiki/Sieve_of_Eratosthenes) | list mutation, number theory |
| Caesar Cipher               | [`caesar.ltl`](caesar.ltl)                  | [Link](https://rosettacode.org/wiki/Caesar_cipher) | char arithmetic |
| 0/1 Knapsack                | [`knapsack.ltl`](knapsack.ltl)              | [Link](https://rosettacode.org/wiki/Knapsack_problem/0-1) | dynamic programming |
| N-Queens                    | [`nqueens.ltl`](nqueens.ltl)                | [Link](https://rosettacode.org/wiki/N-queens_problem) | recursion + backtracking |
| Topological Sort            | [`topological_sort.ltl`](topological_sort.ltl) | [Link](https://rosettacode.org/wiki/Topological_sort) | graphs, Kahn's algorithm |
| Huffman Coding              | [`huffman.ltl`](huffman.ltl)                | [Link](https://rosettacode.org/wiki/Huffman_coding) | trees + greedy |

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
— "rosetta-20" is a $150 bounty for 20 additional canonical tasks.
