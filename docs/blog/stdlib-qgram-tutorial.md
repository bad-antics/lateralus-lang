# Q-gram Fuzzy Matching in Lateralus: stdlib/qgram.ltl

## 1. Introduction

Fuzzy string matching answers "which of these strings is *almost* the
query?" — spell-check candidates, near-duplicate detection, typo-tolerant
search. The gold-standard distance is Levenshtein (covered in the
`stdlib/levenshtein.ltl` tutorial), but its `O(n·m)` dynamic program is
too expensive to run against every document in a large corpus.

**Q-grams** — overlapping character n-grams — are the classic cheap
prefilter: two similar strings share most of their q-grams, so a set
overlap or Jaccard score ranks candidates in `O(n)` per comparison, and an
inverted index makes corpus-wide lookup sublinear. `stdlib/qgram.ltl`
implements the whole pipeline: gram extraction, pairwise overlap and
Jaccard, plus an inverted index with ranked query.

## 2. How Q-grams Work

A q-gram is a substring of length `q`. `"abcde"` at `q=2` yields
`ab, bc, cd, de`. The module pads the input with `q−1` copies of `\x01`
on **both** ends before sliding the window, so boundary grams like
`\x01a` and `e\x01` carry positional information — `"abc"` and `"zabc"`
do not produce identical gram sets.

Three similarity measures sit on top:

- `qgram_overlap(a, b, q)` — count of `a`'s grams that appear in `b`'s
  gram *set*. Note the asymmetry: it counts `a`-side positions, so
  `overlap(a,b)` and `overlap(b,a)` can differ when gram multiplicities
  differ.
- `qgram_jaccard(a, b, q)` — `|A ∩ B| / |A ∪ B|` over the gram *sets*,
  in `[0,1]`. Symmetric; `1.0` for identical gram sets.
- `qgram_build_index(docs, q)` / `qgram_query(index, text, q)` — an
  inverted index `gram → [doc_ids]` (deduplicated per doc) and a ranked
  `[doc_id, score]` result list sorted by shared-gram count.

## 3. The `stdlib/qgram.ltl` API

| Function | Signature | Returns |
| :--- | :--- | :--- |
| `qgram_qgrams` | `(text, q) -> list` | Padded overlapping grams; `[]` for `q <= 0` |
| `qgram_overlap` | `(a, b, q) -> int` | Count of `a`'s grams present in `b` |
| `qgram_jaccard` | `(a, b, q) -> float` | Set Jaccard in `[0,1]`; `0.0` when union empty |
| `qgram_build_index` | `(docs, q) -> dict` | `gram → [doc_id, …]` |
| `qgram_query` | `(index, text, q) -> list` | `[[doc_id, score], …]` sorted desc |

## 4. Pinned Vectors

`tests/stdlib_qgram_tutorial.ltl` pins the padding scheme and every
public function, verified against an independent Python reimplementation.
Highlights:

| Call | Result | Why |
| :--- | :--- | :--- |
| `qgrams("abc", 2)` | `[\x01a, ab, bc, c\x01]` | one `\x01` pad each side, 4 windows |
| `qgrams("abc", 3)` | 5 grams, middle is `"abc"` | two `\x01` pads each side |
| `qgrams("", 2)` | `["\x01\x01"]` | empty text still yields one padded gram |
| `qgrams("abc", 0)` | `[]` | non-positive q short-circuits |
| `overlap("abc","abc",2)` | `4` | every gram matches |
| `overlap("abc","abd",2)` | `2` | shared `\x01a`, `ab` |
| `jaccard("abc","abc",2)` | `1.0` | identical sets |
| `jaccard("abc","abd",2)` | `≈0.333` | 2 shared / 6 union |
| `jaccard("abc","xyz",2)` | `0.0` | disjoint sets |
| `jaccard("","",2)` | `1.0` | both `{\x01\x01}` — identical |
| `jaccard("abc","abc",0)` | `0.0` | empty union → defined as 0 |
| `build_index(["abab"],2)["ab"]` | `[0]` | per-doc dedup — `ab` twice, doc once |

## 5. Running the Example

`examples/qgram_tutorial.ltl` extracts grams, scores pairs, and runs a
four-document fuzzy search for `"kitten"`:

```shell
$ python -m lateralus_lang check examples/qgram_tutorial.ltl
✓ examples/qgram_tutorial.ltl: OK
$ python -m lateralus_lang check tests/stdlib_qgram_tutorial.ltl
✓ tests/stdlib_qgram_tutorial.ltl: OK
```

## 6. Going Further

- Production pattern: `jaccard`/`overlap` as a cheap filter over the
  inverted index, then `levenshtein_distance` on the top-k candidates
  for an exact answer — grams rank, DP decides.
- q-gram similarity degrades on very short strings (< q chars produce
  mostly padding); fall back to exact comparison there.
- For token-level (word) rather than character-level similarity, split
  on whitespace first and index tokens instead of character grams.
