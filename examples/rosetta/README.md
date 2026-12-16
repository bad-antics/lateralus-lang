# Rosetta Code — Lateralus Implementations

Canonical programming tasks implemented in Lateralus. Each file is a
self-contained `.ltl` you can run with `lateralus run <file>` and
self-verify with `lateralus test <file>`.

These are deliberate ports of tasks that appear on
[rosettacode.org](https://rosettacode.org) — useful both as a comparative
reference and as discoverability ("Rosetta Code in X" searches).

## Tasks (20)

| Task | File | Showcases |
|---|---|---|
| FizzBuzz | [`fizzbuzz.ltl`](fizzbuzz.ltl) | control flow |
| Luhn checksum | [`luhn.ltl`](luhn.ltl) | digit arithmetic |
| Levenshtein distance | [`levenshtein.ltl`](levenshtein.ltl) | 2-D DP |
| Roman numerals | [`roman.ltl`](roman.ltl) | table-driven conversion |
| Sieve of Eratosthenes | [`sieve.ltl`](sieve.ltl) | list mutation |
| Caesar cipher | [`caesar.ltl`](caesar.ltl) | char arithmetic |
| 0/1 knapsack | [`knapsack.ltl`](knapsack.ltl) | dynamic programming |
| N-Queens | [`nqueens.ltl`](nqueens.ltl) | recursion + backtracking |
| Topological sort | [`topological_sort.ltl`](topological_sort.ltl) | Kahn's algorithm |
| Huffman coding | [`huffman.ltl`](huffman.ltl) | trees + greedy |
| JSON mini parser | [`json_mini.ltl`](json_mini.ltl) | recursive descent |
| Base64 encode/decode | [`base64.ltl`](base64.ltl) | built-in codec |
| Hex dump | [`hex_dump.ltl`](hex_dump.ltl) | built-in hex |
| SHA-256 | [`sha256.ltl`](sha256.ltl) | built-in hash |
| BLAKE2s | [`blake2s.ltl`](blake2s.ltl) | built-in hash |
| HMAC | [`hmac.ltl`](hmac.ltl) | built-in MAC |
| MD5 | [`md5.ltl`](md5.ltl) | built-in hash |
| Palindrome detection | [`palindrome.ltl`](palindrome.ltl) | string reverse |
| Anagram detection | [`anagram.ltl`](anagram.ltl) | char sort |
| Word frequency | [`word_frequency.ltl`](word_frequency.ltl) | string split + counting |

## Verifying

Every file has an `@test` block; run them all:

```sh
for f in examples/rosetta/*.ltl; do
  lateralus test "$f"
done
```

All 20 pass.
