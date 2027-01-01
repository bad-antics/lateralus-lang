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


## Hashes, codecs, formats, and search (rosetta-20)

Twenty additional solutions covering the lanes Lateralus is strongest
in. Each file is self-contained (no imports), ends with `main()`, and
self-verifies with `assert_eq` against known reference answers before
printing them.

### Hashes

| Task | File | Rosetta Code |
|------|------|--------------|
| CRC-32 | [`crc32.ltl`](crc32.ltl) | https://rosettacode.org/wiki/CRC-32 |
| SHA-1 | [`sha1.ltl`](sha1.ltl) | https://rosettacode.org/wiki/SHA-1 |
| SHA-256 | [`sha256.ltl`](sha256.ltl) | https://rosettacode.org/wiki/SHA-256 |
| MD5 | [`md5.ltl`](md5.ltl) | https://rosettacode.org/wiki/MD5 |

### Codecs

| Task | File | Rosetta Code |
|------|------|--------------|
| Base58Check encoding | [`base58check.ltl`](base58check.ltl) | https://rosettacode.org/wiki/Base58Check_encoding |
| Vigenère cipher | [`vigenere_cipher.ltl`](vigenere_cipher.ltl) | https://rosettacode.org/wiki/Vigen%C3%A8re_cipher |
| Morse code | [`morse_code.ltl`](morse_code.ltl) | https://rosettacode.org/wiki/Morse_code |
| Gray code | [`gray_code.ltl`](gray_code.ltl) | https://rosettacode.org/wiki/Gray_code |
| Burrows–Wheeler transform | [`burrows_wheeler.ltl`](burrows_wheeler.ltl) | https://rosettacode.org/wiki/Burrows%E2%80%93Wheeler_transform |

### Formats

| Task | File | Rosetta Code |
|------|------|--------------|
| CSV to HTML translation | [`csv_to_html.ltl`](csv_to_html.ltl) | https://rosettacode.org/wiki/CSV_to_HTML_translation |
| CSV data manipulation | [`csv_data_manipulation.ltl`](csv_data_manipulation.ltl) | https://rosettacode.org/wiki/CSV_data_manipulation |
| S-expressions | [`s_expressions.ltl`](s_expressions.ltl) | https://rosettacode.org/wiki/S-expressions |
| Balanced brackets | [`balanced_brackets.ltl`](balanced_brackets.ltl) | https://rosettacode.org/wiki/Balanced_brackets |
| Read a configuration file | [`read_configuration_file.ltl`](read_configuration_file.ltl) | https://rosettacode.org/wiki/Read_a_configuration_file |
| Tokenize a string with escaping | [`tokenize_with_escaping.ltl`](tokenize_with_escaping.ltl) | https://rosettacode.org/wiki/Tokenize_a_string_with_escaping |

### Search

| Task | File | Rosetta Code |
|------|------|--------------|
| Boyer-Moore string search | [`boyer_moore_search.ltl`](boyer_moore_search.ltl) | https://rosettacode.org/wiki/Boyer-Moore_string_search |
| Floyd-Warshall algorithm | [`floyd_warshall.ltl`](floyd_warshall.ltl) | https://rosettacode.org/wiki/Floyd-Warshall_algorithm |
| Breadth-first search | [`breadth_first_search.ltl`](breadth_first_search.ltl) | https://rosettacode.org/wiki/Breadth-first_search |
| Depth-first search | [`depth_first_search.ltl`](depth_first_search.ltl) | https://rosettacode.org/wiki/Depth-first_search |
| Binary search tree | [`binary_search_tree.ltl`](binary_search_tree.ltl) | https://rosettacode.org/wiki/Binary_search_tree |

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
