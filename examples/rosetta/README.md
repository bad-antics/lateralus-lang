# Rosetta Code — Lateralus Implementations

Canonical programming tasks implemented in Lateralus. Each file is a
self-contained `.ltl` you can run with `lateralus run <file>` and
self-verify with `lateralus test <file>`.

These are deliberate ports of tasks that appear on
[rosettacode.org](https://rosettacode.org) — useful both as a comparative
reference and as discoverability ("Rosetta Code in X" searches).

## Tasks (20)

| Task | File | Rosetta Code |
|---|---|---|
| FizzBuzz | [`fizzbuzz.ltl`](fizzbuzz.ltl) | [Rosetta](https://rosettacode.org/wiki/FizzBuzz) |
| Luhn checksum | [`luhn.ltl`](luhn.ltl) | [Rosetta](https://rosettacode.org/wiki/Luhn_test_of_credit_card_numbers) |
| Levenshtein distance | [`levenshtein.ltl`](levenshtein.ltl) | [Rosetta](https://rosettacode.org/wiki/Levenshtein_distance) |
| Roman numerals | [`roman.ltl`](roman.ltl) | [Rosetta](https://rosettacode.org/wiki/Roman_numerals) |
| Sieve of Eratosthenes | [`sieve.ltl`](sieve.ltl) | [Rosetta](https://rosettacode.org/wiki/Sieve_of_Eratosthenes) |
| Caesar cipher | [`caesar.ltl`](caesar.ltl) | [Rosetta](https://rosettacode.org/wiki/Caesar_cipher) |
| 0/1 knapsack | [`knapsack.ltl`](knapsack.ltl) | [Rosetta](https://rosettacode.org/wiki/Knapsack_problem/0-1) |
| N-Queens | [`nqueens.ltl`](nqueens.ltl) | [Rosetta](https://rosettacode.org/wiki/N-queens_problem) |
| Topological sort | [`topological_sort.ltl`](topological_sort.ltl) | [Rosetta](https://rosettacode.org/wiki/Topological_sort) |
| Huffman coding | [`huffman.ltl`](huffman.ltl) | [Rosetta](https://rosettacode.org/wiki/Huffman_coding) |
| JSON mini parser | [`json_mini.ltl`](json_mini.ltl) | [Rosetta](https://rosettacode.org/wiki/JSON) |
| Base64 encode/decode | [`base64.ltl`](base64.ltl) | [Rosetta](https://rosettacode.org/wiki/Base64) |
| Hex dump | [`hex_dump.ltl`](hex_dump.ltl) | [Rosetta](https://rosettacode.org/wiki/Hex_dump) |
| SHA-256 | [`sha256.ltl`](sha256.ltl) | [Rosetta](https://rosettacode.org/wiki/SHA-256) |
| BLAKE2s | [`blake2s.ltl`](blake2s.ltl) | [related: SHA-256](https://rosettacode.org/wiki/SHA-256) |
| HMAC | [`hmac.ltl`](hmac.ltl) | [related: SHA-256](https://rosettacode.org/wiki/SHA-256) |
| MD5 | [`md5.ltl`](md5.ltl) | [Rosetta](https://rosettacode.org/wiki/MD5) |
| Palindrome detection | [`palindrome.ltl`](palindrome.ltl) | [Rosetta](https://rosettacode.org/wiki/Palindrome_detection) |
| Anagram detection | [`anagram.ltl`](anagram.ltl) | [Rosetta](https://rosettacode.org/wiki/Anagrams/Deranged_anagrams) |
| Word frequency | [`word_frequency.ltl`](word_frequency.ltl) | [Rosetta](https://rosettacode.org/wiki/Word_frequency) |

## Verifying

Every file has an `@test` block; run them all:

```sh
for f in examples/rosetta/*.ltl; do
  lateralus test "$f"
done
```

All 20 pass.
